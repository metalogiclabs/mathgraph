"""Publish existing local witness receipts to a shared assurance history."""
from __future__ import annotations

import argparse
import hashlib
import os
import subprocess
import sys
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlencode, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

from . import assurance_history as history
from . import codex_hook as hook
from .assurance_store import Store, encoded, name, verify_export
from .casebook import parse


COMMANDS = {"serve", "project", "rotate-project", "publish", "history", "diff", "withdraw", "backup", "service-status", "verify-history"}


class NoRedirects(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise ValueError("assurance endpoint redirected; configure its final trusted origin")


def request(service, path, token, payload=None):
    url = urlsplit(service)
    if (url.scheme not in {"http", "https"} or not url.netloc or url.username
            or url.password or url.query or url.fragment):
        raise ValueError("expected an HTTP(S) service origin without credentials")
    if url.scheme == "http" and url.hostname not in {"127.0.0.1", "localhost", "::1"}:
        raise ValueError("remote assurance services require HTTPS")
    req = Request(service.rstrip("/") + path,
                  data=encoded(payload).encode() if payload is not None else None,
                  headers={"Authorization": "Bearer " + token, "Content-Type": "application/json"})
    try:
        with build_opener(NoRedirects).open(req, timeout=45) as response:
            return parse(response.read())
    except HTTPError as exc:
        body = parse(exc.read())
        raise ValueError(f"service {exc.code}: {body.get('error', 'request rejected')}") from exc


def git_identity(root):
    def git(*args):
        return subprocess.check_output(["git", "-C", str(root), *args], stderr=subprocess.PIPE).decode().strip()
    return {"commit": git("rev-parse", "HEAD"), "dirty": bool(git("status", "--porcelain=v1", "--untracked-files=all"))}


def collect(state, *, previous=None, purpose=None, conditions=None, unresolved=None):
    """Full replay via the installed adapter; keep paths and source excerpts local."""
    state = Path(state).resolve()
    config = hook.read_json(state / "adoption.json")
    root = Path(config["root"])
    if "task" in config:
        raise ValueError("task contracts are local only")
    before = git_identity(root)
    session = "assurance-service"
    receipt = hook.inspect_edit(state, hook.event_for_command(state, session, "Replay"), replay=True)
    after = git_identity(root)
    if before != after:
        raise ValueError("Git identity changed while collecting evidence; retry the current revision")
    with hook.locked(state):
        entries = history.read_session(state, session)
        if not entries or entries[-1]["receipt"] != receipt:
            raise ValueError("local receipt changed before publication")
        adoption = history.read_object(state, "adoptions", receipt["adoption"])
    # Use the archived adoption matching this exact receipt, never a new local contract.
    prior = previous or {}
    wanted = purpose if purpose is not None else prior.get("purpose", "Purpose has not yet been reviewed")
    pending = unresolved if unresolved is not None else prior.get(
        "unresolved", [] if purpose else ["Confirm the purpose and sufficiency of the adopted examples"]
    )
    contract = {"version": 1, "native_adoption": receipt["adoption"],
                "manifest": adoption["manifest"], "baseline": adoption["baseline"],
                "checker_mark": adoption["checker_mark"],
                "casebook": adoption.get("casebook", {}).get("claims", {}),
                "purpose": wanted,
                "conditions": conditions if conditions is not None else prior.get("conditions", []),
                "unresolved": pending}
    modules = ("codex_hook.py", "casebook.py", "claim_impact.py", "warrant_resolution.py", "assurance_history.py")
    source = {**after, "adapter_sha256": history.identifier({
        item: hashlib.sha256(Path(hook.__file__).with_name(item).read_bytes()).hexdigest() for item in modules
    })}
    return {"contract": contract, "receipt": receipt, "source": source}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="mode", required=True)
    serve = sub.add_parser("serve", help="run a persistent assurance history service")
    serve.add_argument("--database", type=Path, required=True)
    serve.add_argument("--host", default="127.0.0.1")
    serve.add_argument("--port", type=int, default=int(os.environ.get("PORT", "8766")))
    serve.add_argument("--token-env", default="MATHGRAPH_ASSURANCE_ADMIN_TOKEN")
    backup = sub.add_parser("backup")
    backup.add_argument("--database", type=Path, required=True)
    backup.add_argument("--out", type=Path, required=True)
    verify = sub.add_parser("verify-history")
    verify.add_argument("--file", type=Path, required=True)
    verify.add_argument("--head", required=True)
    project = sub.add_parser("project")
    project.add_argument("--id", required=True)
    project.add_argument("--title", required=True)
    project.add_argument("--repository", required=True)
    rotate = sub.add_parser("rotate-project")
    rotate.add_argument("--project", required=True)
    modes = [project, rotate]
    for mode in ("publish", "history", "diff", "withdraw", "service-status"):
        cmd = sub.add_parser(mode)
        modes.append(cmd)
        cmd.add_argument("--project", required=True)
        cmd.add_argument("--branch", default="main")
        if mode == "publish":
            cmd.add_argument("--state", type=Path, required=True)
            cmd.add_argument("--reviewed", action="store_true")
            cmd.add_argument("--purpose")
            cmd.add_argument("--condition", action="append")
            cmd.add_argument("--unresolved", action="append")
            cmd.add_argument("--clear-unresolved", action="store_true")
            cmd.add_argument("--from-event", help="fork a new assurance branch from this event")
        if mode in ("publish", "withdraw"):
            cmd.add_argument("--reason", required=True)
        if mode == "withdraw":
            cmd.add_argument("--path", action="append", required=True)
        if mode == "diff":
            cmd.add_argument("--before", required=True)
            cmd.add_argument("--after", required=True)
        if mode == "service-status":
            cmd.add_argument("--revision")
        if mode == "history":
            cmd.add_argument("--out", type=Path)
    for cmd in modes:
        cmd.add_argument("--service", required=True)
        cmd.add_argument("--token-env", default="MATHGRAPH_ASSURANCE_ADMIN_TOKEN" if cmd in (project, rotate) else "MATHGRAPH_ASSURANCE_TOKEN")
    args = parser.parse_args(argv)
    try:
        if args.mode == "verify-history":
            print(encoded(verify_export(parse(args.file.read_bytes()), args.head)))
            return 0
        if args.mode == "backup":
            if not args.database.is_file():
                raise ValueError("database does not exist")
            Store(args.database).backup(args.out)
            print(encoded({"backup": str(args.out), "status": "created"}))
            return 0
        token = os.environ.get(args.token_env, "")
        if len(token) < 32:
            raise ValueError("set " + args.token_env + " to a credential of at least 32 characters")
        if args.mode == "serve":
            from .assurance_service import make_server

            server = make_server(args.database, token, args.host, args.port)
            print(encoded({"service": "mathgraph-assurance", "host": server.server_address[0],
                           "port": server.server_address[1], "database": str(args.database)}), flush=True)
            try:
                server.serve_forever()
            finally:
                server.server_close()
            return 0
        if args.mode == "project":
            result = request(args.service, "/api/v1/projects", token,
                             {"id": args.id, "title": args.title, "repository": args.repository})
        elif args.mode == "rotate-project":
            result = request(args.service, "/api/v1/projects/" + name(args.project) + "/credentials", token, {"rotate": True})
        else:
            base = "/api/v1/projects/" + name(args.project)
            branch = base + "/branches/" + name(args.branch)
            if args.mode == "history":
                result = request(args.service, branch + "/history", token)
                if args.out:
                    with args.out.open("x", encoding="utf-8") as stream:
                        stream.write(encoded({"schema": 1, **result}) + "\n")
                    result = {"file": str(args.out), "events": len(result["events"]),
                              "head": result["events"][-1]["id"] if result["events"] else None}
            elif args.mode == "diff":
                result = request(args.service, base + "/compare?" + urlencode({"before": args.before, "after": args.after}), token)
            elif args.mode == "service-status":
                result = request(args.service, branch + ("?" + urlencode({"revision": args.revision}) if args.revision else ""), token)
            else:
                current = request(args.service, branch, token)
                parent = current["head"]
                if args.mode == "publish":
                    if args.unresolved and args.clear_unresolved:
                        raise ValueError("choose unresolved questions or an explicit resolution, not both")
                    if args.from_event:
                        if parent:
                            raise ValueError("--from-event requires a new assurance branch")
                        parent = args.from_event
                        current = {"event": request(args.service, base + "/events/" + parent, token)}
                    collected = collect(args.state, previous=current.get("event", {}).get("contract"),
                                        purpose=args.purpose, conditions=args.condition,
                                        unresolved=[] if args.clear_unresolved else args.unresolved)
                    payload = {"kind": "observation", "parent": parent, "reason": args.reason,
                               "reviewed": args.reviewed, **collected}
                else:
                    payload = {"kind": "withdrawal", "parent": parent, "reason": args.reason, "paths": args.path}
                event = request(args.service, branch + "/events", token, payload)
                result = {"event": event["id"], "contract_changed": event["contract_changed"],
                          "current": request(args.service, branch, token)}
        print(encoded(result))
        return 0
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as exc:
        print(encoded({"status": "UNKNOWN", "error": str(exc)[:400]}))
        return 2


if __name__ == "__main__":
    sys.exit(main())
