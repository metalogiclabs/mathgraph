"""Opt-in transport test against a real Codex CLI and a loopback-only scripted model."""

import argparse
import gzip
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path


def hooked_project(project, state, checker, *, casebook=False, defer=False):
    project.mkdir()
    subprocess.run(["git", "init", "-q", str(project)], check=True)
    (project / "position.txt").write_text("east\n")
    (project / ".mathgraph").mkdir()
    (project / ".mathgraph/claim-dependencies.json").write_text(
        json.dumps(
            {
                "version": 1,
                "claims": {"second": "Second item is east"},
                "routes": [{"conclusion": "second", "inputs": ["position.txt"]}],
            }
        )
    )
    prefix = (
        "#!"
        + sys.executable
        + "\nimport json, pathlib, sys\nvalue=pathlib.Path('position.txt').read_text().strip()\n"
    )
    extra = []
    if casebook:
        book = project / ".mathgraph/cases.json"
        book.write_text(
            json.dumps(
                {
                    "version": 1,
                    "claims": {
                        "second": {"second-label": {"input": 2, "expected": "east"}}
                    },
                }
            )
        )
        extra = ["--casebook", str(book)]
        checker.write_text(
            prefix
            + (
                "if sys.argv[2:] == ['--observe-cases']:\n"
                "    inputs=json.load(sys.stdin)['inputs']\n"
                "    print(json.dumps({'observed': {k: value if pos == 2 else None for k, pos in inputs.items()}}))\n"
                "else:\n"
                "    print(json.dumps({'expected':True,'observed':bool(value)}))\n"
                "    sys.exit(int(not value))\n"
            )
        )
    else:
        checker.write_text(
            prefix
            + "print(json.dumps({'expected':'east','observed':value}))\nsys.exit(int(value!='east'))\n"
        )
    checker.chmod(0o755)
    command = [sys.executable, "-I", "-m", "mathgraph_check.codex_hook"]
    subprocess.run(
        command
        + [
            "adopt",
            "--root",
            str(project),
            "--state",
            str(state),
            "--checker",
            str(checker),
            *extra,
        ],
        check=True,
        stdout=subprocess.DEVNULL,
    )
    registered = json.loads(
        subprocess.check_output(command + ["install", "--state", str(state)] + (["--defer"] if defer else []), text=True)
    )
    return registered["handler"]["hooks"][0]["command"]


def reviewed_config(cli, project, expected_cmd):
    """Ask Codex for this exact fresh fixture hook's identity; trust only that definition."""
    trust_project = [
        "-c",
        "projects." + json.dumps(str(project)) + '.trust_level="trusted"',
    ]
    proc = subprocess.Popen(
        [cli, "app-server", "--stdio", *trust_project],
        cwd=project,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        text=True,
    )

    def call(num, method, params):
        proc.stdin.write(
            json.dumps({"id": num, "method": method, "params": params}) + "\n"
        )
        proc.stdin.flush()
        for line in proc.stdout:
            msg = json.loads(line)
            if msg.get("id") == num:
                if "error" in msg:
                    raise RuntimeError(msg["error"])
                return msg["result"]
        raise RuntimeError("Codex app-server exited before " + method)

    try:
        call(
            1,
            "initialize",
            {
                "clientInfo": {"name": "mathgraph-test", "version": "1"},
                "capabilities": {"experimentalApi": True},
            },
        )
        call(
            2,
            "config/value/write",
            {
                "keyPath": "projects." + json.dumps(str(project)) + ".trust_level",
                "mergeStrategy": "replace",
                "value": "trusted",
            },
        )
        info = call(3, "hooks/list", {"cwds": [str(project)]})
        rows = [h for group in info["data"] for h in group["hooks"]]
        candidates = [
            h
            for h in rows
            if h.get("command") == expected_cmd
            and h.get("eventName") == "postToolUse"
            and Path(h["sourcePath"]).resolve() == project / ".codex/hooks.json"
        ]
        if len(candidates) != 1:
            raise RuntimeError("expected one exact fixture hook: " + str(info)[:2500])
        selected = candidates[0]
        if not selected["enabled"] or selected["source"] != "project":
            raise RuntimeError("fixture hook disabled or from wrong source")
        call(
            4,
            "config/value/write",
            {
                "keyPath": "hooks.state."
                + json.dumps(selected["key"])
                + ".trusted_hash",
                "mergeStrategy": "replace",
                "value": selected["currentHash"],
            },
        )
        return trust_project
    finally:
        proc.terminate()
        proc.wait(timeout=10)


def wait_for_settled_request(state, seen):
    """Let a real callback on the same inputs deliver the completed worker result."""
    deadline = time.monotonic() + 15
    while time.monotonic() < deadline:
        for path in state.glob("deferred-*/request.json"):
            job = json.loads(path.read_text())
            if job["snapshot"] in seen and "result" in job:
                return job["result"]
        time.sleep(0.05)
    return {}


def model_fixture(records, deferred_state=None):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_GET(self):
            self.send_error(404)

        def do_POST(self):
            raw = self.rfile.read(int(self.headers.get("Content-Length", 0)))
            encoding = self.headers.get("Content-Encoding")
            if encoding == "gzip":
                raw = gzip.decompress(raw)
            if encoding == "zstd":
                raw = subprocess.check_output(["zstd", "-q", "-dc"], input=raw)
            request = json.loads(raw)
            contexts = []
            for item in request.get("input", []):
                if not isinstance(item, dict) or item.get("role") != "developer":
                    continue
                for segment in item.get("content", []):
                    if isinstance(
                        segment, dict
                    ) and "MathGraph edit assurance." in segment.get("text", ""):
                        contexts.append(segment["text"])
            stage = len(records)
            seen = contexts[-1] if contexts else ""
            record = {"request": stage + 1, "hook_in_developer_context": bool(seen)}
            if stage == 0:
                record["request_fields"] = sorted(request)
                record["advertised_tools"] = [
                    (
                        t.get("type"),
                        t.get("name"),
                        [x.get("name") for x in t.get("tools", [])],
                    )
                    for t in request.get("tools", [])
                ]
            desired = ([None, "PENDING", "FAIL", "PENDING", "PASS"]
                       if deferred_state is not None else [None, "FAIL", "PASS"])
            verdict = next((v for v in ("FAIL", "PASS") if f'"second": "{v}"' in seen), None)
            if '"status": "PENDING"' in seen:
                verdict = "PENDING"
            valid = stage < len(desired) and verdict == desired[stage]
            if verdict == "FAIL":
                valid = (valid and '"expected": "east"' in seen and '"observed": "west"' in seen
                         and '"checker_status": "PASS"' in seen and 'case "second-label" (1/1 failed)' in seen)
            if verdict:
                record["verdict"] = verdict
            if valid and verdict == "PENDING":
                settled = wait_for_settled_request(deferred_state, seen)
                record["worker_result"] = settled.get("results", {}).get("second", {}).get("status")
                record["snapshot"] = settled.get("snapshot")
                record["generation"] = settled.get("generation")
                valid = record["worker_result"] == desired[stage + 1]
            if valid and deferred_state is not None and verdict in ("FAIL", "PASS"):
                snapshot = records[-1].get("snapshot")
                valid = bool(snapshot and snapshot in seen)
            record["validated"] = valid
            records.append(record)
            if valid and stage < len(desired) - 1:
                if verdict == "PENDING":
                    # This neutral edit asks the installed handler for the same snapshot again.
                    edit = ("*** Begin Patch\n*** Add File: poll-" + str(stage)
                            + ".txt\n+poll\n*** End Patch")
                else:
                    old, new = ("east", "west") if stage == 0 else ("west", "east")
                    edit = ("*** Begin Patch\n*** Update File: position.txt\n@@\n-"
                            + old + "\n+" + new + "\n*** End Patch")
                item = {
                    "type": "custom_tool_call",
                    "call_id": "edit" + str(stage),
                    "name": "apply_patch",
                    "input": edit,
                }
                for tool in request.get("tools", []):
                    if tool.get("type") == "namespace" and any(
                        t.get("name") == "apply_patch" for t in tool.get("tools", [])
                    ):
                        item["namespace"] = tool["name"]
            else:
                item = {
                    "type": "message",
                    "role": "assistant",
                    "id": "end",
                    "content": [{"type": "output_text", "text": "Finished."}],
                }
            rid = "fixture" + str(stage)
            events = [
                {"type": "response.created", "response": {"id": rid}},
                {"type": "response.output_item.done", "item": item},
                {
                    "type": "response.completed",
                    "response": {
                        "id": rid,
                        "usage": {
                            "input_tokens": 0,
                            "output_tokens": 0,
                            "total_tokens": 0,
                        },
                    },
                },
            ]
            body = "".join(
                "event: " + e["type"] + "\ndata: " + json.dumps(e) + "\n\n"
                for e in events
            ).encode()
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    return Handler


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--receipt", type=Path)
    parser.add_argument("--deferred-receipt", type=Path)
    args = parser.parse_args()
    profile = Path(os.environ.get("CODEX_HOME", Path.home() / ".codex"))
    if any(
        (profile / name).exists() for name in ("auth.json", "config.toml", "hooks.json")
    ):
        raise RuntimeError(
            "This opt-in integration test requires a disposable runner with a fresh Codex profile."
        )
    cli = shutil.which("codex")
    if not cli:
        raise RuntimeError("codex executable required")
    run_roundtrip(cli, args.receipt)
    if args.deferred_receipt:
        run_roundtrip(cli, args.deferred_receipt, defer=True)


def run_roundtrip(cli, receipt_path, *, defer=False):
    with tempfile.TemporaryDirectory(dir=Path.home()) as td:
        base = Path(td).resolve()
        repo = base / "repo"
        state = base / "state"
        cmd = hooked_project(repo, state, base / "checker", casebook=True, defer=defer)
        cfg = reviewed_config(cli, repo, cmd)
        records = []
        server = ThreadingHTTPServer(("127.0.0.1", 0), model_fixture(records, state if defer else None))
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            catalog = json.loads(
                subprocess.check_output(
                    [cli, "debug", "models", "--bundled"], text=True
                )
            )
            model = next(
                m["slug"]
                for m in catalog["models"]
                if m.get("apply_patch_tool_type") == "freeform"
                and m.get("tool_mode") != "code_mode_only"
            )
            config = {
                "model_provider": "fixture",
                "model": model,
                "model_providers.fixture.name": "Loopback fixture",
                "model_providers.fixture.base_url": f"http://127.0.0.1:{server.server_port}/v1",
                "model_providers.fixture.wire_api": "responses",
                "model_providers.fixture.requires_openai_auth": False,
                "model_providers.fixture.supports_websockets": False,
            }
            for key, value in config.items():
                cfg += ["-c", key + "=" + json.dumps(value)]
            proc = subprocess.run(
                [
                    cli,
                    "exec",
                    "--json",
                    "--ephemeral",
                    "-C",
                    str(repo),
                    "-s",
                    "workspace-write",
                    "--add-dir",
                    str(repo),
                    *cfg,
                    "Make the proposed edit, then act on the observed result.",
                ],
                cwd=repo,
                capture_output=True,
                text=True,
                timeout=210,
                check=False,
            )
        finally:
            server.shutdown()
            server.server_close()
        receipt = {
            "codex": subprocess.check_output([cli, "--version"], text=True).strip(),
            "provider": "deterministic local Responses fixture",
            "requests": records,
            "exit": proc.returncode,
            "restored": (repo / "position.txt").read_text() == "east\n",
        }
        print(json.dumps(receipt), flush=True)
        if receipt_path:
            receipt_path.write_text(json.dumps(receipt, indent=2) + "\n")
        if (
            proc.returncode != 0
            or len(records) != (5 if defer else 3)
            or not receipt["restored"]
            or not all(row["validated"] for row in records)
        ):
            raise RuntimeError(
                "native round trip failed: "
                + proc.stderr[-700:]
                + " "
                + proc.stdout[-1300:]
            )


if __name__ == "__main__":
    main()
