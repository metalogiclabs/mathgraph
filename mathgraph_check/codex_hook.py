"""Replay and trace adopted behavioral claims while an agent edits a POSIX worktree."""

from __future__ import annotations

import argparse
import contextlib
import difflib
import fcntl
import hashlib
import importlib.machinery as machinery
import json
import os
import re
import shlex
import stat
import subprocess
import sys
import tempfile
from pathlib import Path

from . import assurance_history as history
from . import task
from . import casebook as cases, change_scope, discovery
from .claim_impact import (
    ALTERNATIVE,
    MANIFEST,
    RECHECK,
    UNKNOWN,
    classify_routes,
    read_manifest,
    read_routes,
)


def digest(value):
    return hashlib.sha256(value).hexdigest()


def dump(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=True, allow_nan=False)


def read_json(path):
    return json.loads(path.read_text())


def save(path, value):
    with tempfile.NamedTemporaryFile(mode="w", dir=path.parent, delete=False) as stream:
        temp = Path(stream.name)
        try:
            json.dump(value, stream, ensure_ascii=True, allow_nan=False)
            stream.flush()
            os.fsync(stream.fileno())
        except BaseException:
            temp.unlink(missing_ok=True)
            raise
    os.replace(temp, path)


@contextlib.contextmanager
def locked(state):
    state.mkdir(mode=0o700, parents=True, exist_ok=True)
    with (state / "lock").open("a") as guard:
        fcntl.flock(guard, fcntl.LOCK_EX)
        yield


def fingerprint(path):
    try:
        if path.resolve() != path or not stat.S_ISREG(path.lstat().st_mode):
            return None
        return [digest(path.read_bytes()), stat.S_IMODE(path.stat().st_mode)]
    except (FileNotFoundError, NotADirectoryError):
        return None


def directory_snapshot(directory):
    """Inventory regular files in a declared source directory, including new working files."""
    members = {}
    try:
        if directory.resolve() != directory or not directory.is_dir():
            return None
        pending = [directory]
        while pending:
            for path in pending.pop().iterdir():
                if path.name == ".git" or path.is_symlink():
                    return None
                if path.is_dir():
                    pending.append(path)
                else:
                    mark = fingerprint(path)
                    if mark is None:
                        return None
                    members[path.relative_to(directory).as_posix()] = mark
    except (OSError, RuntimeError):
        return None
    return members


def import_snapshot(root, spec):
    """Resolve a top-level source import in the declared CPython filesystem search order."""
    name = spec["module"]
    if machinery.BuiltinImporter.find_spec(name) or machinery.FrozenImporter.find_spec(
        name
    ):
        return None
    try:
        for location in spec["roots"]:
            directory = root / location
            if directory.resolve() != directory:
                return None
            try:
                directory.stat()
            except FileNotFoundError:
                continue
            if not directory.is_dir() or not os.access(directory, os.R_OK | os.X_OK):
                return None
            # A fresh FileFinder avoids stale directory timestamps and never imports project code.
            finder = machinery.FileFinder(
                directory.as_posix(),
                (machinery.ExtensionFileLoader, machinery.EXTENSION_SUFFIXES),
                (machinery.SourceFileLoader, machinery.SOURCE_SUFFIXES),
                (machinery.SourcelessFileLoader, machinery.BYTECODE_SUFFIXES),
            )
            selected = finder.find_spec(name)
            if (
                selected is None or selected.origin is None
            ):  # a namespace can yield to a later module
                continue
            path = directory / (name + ".py")
            if selected.origin != str(path) or not isinstance(
                selected.loader, machinery.SourceFileLoader
            ):
                return None
            mark = fingerprint(path)
            return (
                {"origin": path.relative_to(root).as_posix(), "file": mark}
                if mark
                else None
            )
    except (OSError, RuntimeError):
        return None
    return None


def snapshot(root, paths, imports=None):
    marks = {}
    for name in paths:
        if imports and name in imports:
            marks[name] = import_snapshot(root, imports[name])
        elif name.endswith("/"):
            marks[name] = directory_snapshot(root / name)
        else:
            marks[name] = fingerprint(root / name)
    return marks


def check(root, checker, claim, timeout):
    diagnostic = {}
    try:
        result = subprocess.run(
            [str(checker), claim],
            cwd=root,
            capture_output=True,
            check=False,
            timeout=timeout,
        )
        if result.stderr and result.stderr.strip():
            diagnostic = {"checker_stderr_tail": cases.stderr_tail(result.stderr)}
        if result.returncode not in (0, 1):
            return {
                "status": "UNKNOWN",
                "reason": f"checker exit {result.returncode}",
                **diagnostic,
            }
        values = cases.parse(result.stdout)
        if not isinstance(values, dict) or set(values) not in (
            {"expected", "observed"},
            {"expected", "observed", "case"},
        ):
            raise ValueError(
                "expected one JSON object with expected and observed fields"
            )
        matches = dump(values["observed"]) == dump(values["expected"])
        if matches != (result.returncode == 0):
            raise ValueError("checker exit and observations disagree")
        return {"status": "PASS" if matches else "FAIL", **values}
    except (ValueError, OSError, subprocess.TimeoutExpired) as error:
        return {
            "status": "UNKNOWN",
            "reason": type(error).__name__ + ": " + str(error)[:200],
            **diagnostic,
        }


def source_text(root, name, mark):
    if not mark:
        return None
    if isinstance(mark, dict) and isinstance(mark.get("origin"), str):
        name, mark = mark["origin"], mark["file"]
    path = root / name
    if path.resolve() != path or not path.is_file():
        return None
    with path.open("rb") as stream:
        data = stream.read(131073)
    if len(data) > 131072 or digest(data) != mark[0] or b"\x00" in data:
        return None
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError:
        return None


def casebook_intact(config):
    book = config.get("casebook")
    return book is None or fingerprint(Path(book["path"])) == book["mark"]


def controller_intact(config):
    return (
        fingerprint(Path(config["root"]) / MANIFEST) == config["manifest_mark"]
        and fingerprint(Path(config["checker"])) == config["checker_mark"]
        and casebook_intact(config)
        and ("discovery" not in config or
             fingerprint(Path(config["discovery"]["path"])) == config["discovery"]["mark"])
        and ("task" not in config or fingerprint(Path(config["task_path"])) == config["task_mark"])
    )


def adopt(root, state, checker, timeout, explain_inputs=(), *, casebook=None, task_file=None, scope=None, discover=None, initial_check=False):
    root = root.resolve(strict=True)
    checker = checker.resolve(strict=True)
    if not os.access(checker, os.X_OK) or state.resolve().is_relative_to(root):
        raise ValueError(
            "use an executable checker and a state directory outside the worktree"
        )
    manifest = root / MANIFEST
    with locked(state):
        manifest_mark = fingerprint(manifest)
        text = manifest.read_text()
        labels, routes, imports = read_manifest(text)
        paths = sorted({p for r in routes for p in r.evidence})
        before = snapshot(root, paths, imports)
        if any(not before[p] or before[p]["origin"] != p for p in imports):
            raise ValueError(
                "an enrolled Python import must resolve to its declared source input"
            )
        checker_mark = fingerprint(checker)
        if (
            not labels
            or not manifest_mark
            or not checker_mark
            or None in before.values()
        ):
            raise ValueError(
                "adoption requires named claims and readable evidence files or source directories"
            )
        impact = classify_routes(labels, routes, paths, set(), set())
        if any(row["status"] == UNKNOWN for row in impact):
            raise ValueError("each claim needs a complete declared route at adoption")
        excerpts = {}
        for name in sorted(set(explain_inputs)):
            if name not in before:
                raise ValueError("source context must name a declared input")
            value = source_text(root, name, before[name])
            if value is None:
                raise ValueError("source context requires UTF-8 text up to 128 KiB")
            excerpts[name] = value
        book = None
        if casebook is not None:
            path = (root / casebook).absolute()
            mark = fingerprint(path)
            if mark is None:
                raise ValueError("casebook must be a regular file")
            book = {"path": str(path), "mark": mark, "claims": cases.load(path, labels)}
        if task_file is not None:
            task_path = task_file.resolve(strict=True)
            task_mark = fingerprint(task_path)
            raw = task_path.read_bytes()
            if not task_mark or digest(raw) != task_mark[0] or task_path.is_relative_to(root):
                raise ValueError("use a reviewed task file outside the worktree")
            contract = task.load(raw, labels)
        if scope is not None:
            if book or task_file is None:
                raise ValueError("scope requires --task and replaces --casebook")
            path = scope.resolve(strict=True)
            mark = fingerprint(path)
            raw = path.read_bytes()
            if path.is_relative_to(root) or not mark or digest(raw) != mark[0]:
                raise ValueError("use a pinned scope outside the worktree")
            claims, (cid, original), info = change_scope.compile_scope(raw, contract)
            if cases.observe(root, checker, cid, original, timeout)["status"] != "PASS":
                raise ValueError("achievement inputs disagree with the reviewed baseline")
            book = {"path": str(path), "mark": mark, "claims": claims, "scope": info}
        probe = None
        if discover is not None:
            source = discover.resolve(strict=True)
            mark = fingerprint(source)
            raw = source.read_bytes()
            if source.is_relative_to(root) or not mark or mark[0] != digest(raw):
                raise ValueError("use an external discovery plan")
            plan, inputs = discovery.load(raw, labels)
            probe = {**plan, "path": str(source), "mark": mark, "inputs": inputs}
            probe["before"] = discovery.measure(root, checker, probe, timeout)
        baseline = {cid: check(root, checker, cid, timeout) for cid in sorted(labels)}
        if book:
            for cid, examples in book["claims"].items():
                observed = cases.observe(root, checker, cid, examples, timeout)
                baseline[cid] = cases.combine(baseline[cid], observed)
        if task_file is not None:
            task.verify_baseline(contract, baseline)
            if fingerprint(task_path) != task_mark:
                raise ValueError("task changed during enrollment")
        elif any(row["status"] != "PASS" for row in baseline.values()):
            raise ValueError("baseline did not pass: " + dump(baseline))
        if (
            before != snapshot(root, paths, imports)
            or manifest_mark != fingerprint(manifest)
            or checker_mark != fingerprint(checker)
            or (probe and fingerprint(source) != probe["mark"])
            or (book and fingerprint(path) != mark)
        ):
            raise ValueError("inputs changed during adoption")
        config = {
            "version": 1,
            "root": str(root),
            "checker": str(checker),
            "timeout": timeout,
            "checker_mark": checker_mark,
            "manifest_mark": manifest_mark,
            "manifest": text,
            "baseline": baseline,
            "inputs": before,
        }
        if task_file is not None:
            config.update(task=contract, task_path=str(task_path), task_mark=task_mark)
        if initial_check:
            config["initial_check"] = True
        if probe:
            config["discovery"] = probe
        if book:
            config["casebook"] = book
        if imports:
            config["python_imports"] = imports
        if excerpts:
            config["source_text"] = excerpts
        config["id"] = digest(dump(config).encode())
        history.archive_adoption(state, config, save)
        save(state / "adoption.json", config)
        if task_file is not None:
            return {"adoption": config["id"], "task": task.summarize(contract, baseline),
                    "baseline": {k: v["status"] for k, v in baseline.items()}}
        return {"adoption": config["id"], "passed": sorted(baseline)}


def inspect_edit(state, event, *, replay=False, only=None):
    """Evaluate adopted evidence and atomically record the observation for this session."""
    if event.get("hook_event_name") not in (
        "PostToolUse",
        "PreToolUse",
        "Stop",
        "Replay",
    ):
        return None
    with locked(state):
        config = read_json(state / "adoption.json")
        history.archive_adoption(state, config, save)  # supports older local adoptions
        root = Path(config["root"])
        cwd = event.get("cwd") or os.environ.get("DEVIN_PROJECT_DIR")
        if not cwd or not Path(cwd).resolve().is_relative_to(root):
            return None
        session = event.get("session_id")
        if not isinstance(session, str) or not session:
            raise ValueError("missing session identity")
        memo = state / ("session-" + digest(session.encode()) + ".json")
        previous = read_json(memo) if memo.exists() else {}
        same_adoption = previous.get("adoption") == config["id"]
        checker = Path(config["checker"])
        labels, routes = read_routes(config["manifest"])
        if only is not None and only not in labels:
            raise ValueError("unknown claim: " + only)

        def uncertain(reason):
            receipt = {"status": "UNKNOWN", "reason": reason, "adoption": config["id"]}
            history.append(
                state,
                memo,
                previous,
                {"adoption": config["id"], "pending": sorted(labels)},
                receipt,
                event,
                save,
            )
            return receipt

        if not controller_intact(config):
            if "task" in config and fingerprint(Path(config["task_path"])) != config["task_mark"]:
                return uncertain("task contract changed since adoption")
            if "discovery" in config:
                return uncertain("checker, declaration or discovery inputs changed since adoption")
            return uncertain(
                "adopted casebook changed"
                if not casebook_intact(config)
                else "checker or declaration changed since adoption"
            )
        before = config["inputs"]
        imports = config.get("python_imports", {})
        current = snapshot(root, before, imports)
        signature = digest(dump(current).encode())
        if (
            same_adoption
            and previous.get("signature") == signature
            and not replay
            and not previous.get("retry_unknown")
        ):
            return None
        pending = set(previous.get("pending", [])) if same_adoption else set()
        changed = {name for name in current if current[name] != before[name]}
        impact = classify_routes(labels, routes, list(before), set(), changed)
        unavailable = {
            p
            for p in changed
            if (p.endswith("/") or p in imports) and current[p] is None
        }
        unsupported = set()
        if unavailable:
            remaining = classify_routes(
                labels, routes, list(before), unavailable, set()
            )
            unsupported = {row["id"] for row in remaining if row["status"] == UNKNOWN}
        initial = config.get("initial_check", False) and not same_adoption
        outcomes, alternatives, reasons = {}, {}, {}
        for row in impact:
            cid = row["id"]
            if only is not None and cid != only:
                continue
            if (initial or "task" in config or "discovery" in config or replay
                    or cid in pending or row["status"] in (RECHECK, UNKNOWN)):
                if cid in unsupported or (("task" in config or "discovery" in config) and None in current.values()):
                    outcome = {
                        "status": "UNKNOWN",
                        "reason": "no complete route with available source inputs",
                    }
                else:
                    outcome = check(root, checker, cid, config["timeout"])
                baseline = config["baseline"][cid]
                fixed = ("expected", "case")
                if "expected" in outcome and any(
                    (key in outcome) != (key in baseline)
                    or dump(outcome.get(key)) != dump(baseline.get(key))
                    for key in fixed
                ):
                    outcome = {
                        "status": "UNKNOWN",
                        "reason": "the witness case or expected observation changed since adoption",
                        "adopted": {
                            key: baseline[key] for key in fixed if key in baseline
                        },
                        "proposed_observation": outcome,
                    }
                examples = config.get("casebook", {}).get("claims", {}).get(cid)
                if examples and cid not in unsupported:
                    observed = cases.observe(
                        root, checker, cid, examples, config["timeout"]
                    )
                    outcome = cases.combine(outcome, observed)
                outcomes[cid] = outcome
                reasons[cid] = {
                    "claim": labels[cid],
                    "changed_inputs": row["changed_inputs"],
                    "via_claims": row["via_claims"],
                    "previously_unresolved": cid in pending,
                }
            elif row["status"] == ALTERNATIVE:
                alternatives[cid] = row["intact_routes"]
        deltas = {}
        if any(v["status"] != "PASS" for v in outcomes.values()):
            for name, old in config.get("source_text", {}).items():
                if name in changed:
                    new = source_text(root, name, current[name])
                    if new is not None:
                        diff = difflib.unified_diff(
                            old.splitlines(),
                            new.splitlines(),
                            fromfile="adopted/" + name,
                            tofile="edited/"
                            + (current[name]["origin"] if name in imports else name),
                            n=1,
                            lineterm="",
                        )
                        deltas[name] = "\n".join(diff)[:1600]
        advisory = None
        if "discovery" in config and only is None and outcomes:
            if any(v["status"] != "PASS" for v in outcomes.values()):
                advisory = {"status": "DEFERRED", "reason": "resolve enrolled checks first"}
            else:
                advisory = discovery.inspect(root, checker, config["discovery"], config["timeout"])
        if snapshot(root, before, imports) != current or not controller_intact(config):
            return uncertain("inputs changed while checks were running")
        receipt = {
            "adoption": config["id"],
            "snapshot": signature,
            "changed": sorted(changed),
            "results": outcomes,
            "surviving_routes": alternatives,
            "recheck_reasons": reasons,
        }
        if advisory:
            receipt["discovery"] = advisory
        if "task" in config:
            receipt["task"] = task.summarize(config["task"], outcomes)
            scope = config.get("casebook", {}).get("scope")
            if scope:
                change_scope.review(scope, receipt["task"], outcomes, reasons)
                if same_adoption and previous.get("head") and only is None:
                    prior = history.read_object(state, "observations", previous["head"])
                    if prior["session"] != session or prior["receipt"]["adoption"] != config["id"]:
                        raise ValueError("scope history belongs to another session or adoption")
                    changes = change_scope.transitions(prior["receipt"], receipt)
                    if changes:
                        receipt["task"]["history"] = {"previous": previous["head"], **changes}
        directory_changes = {}
        for name in sorted(changed):
            if name.endswith("/") and current[name] is not None:
                old, new = before[name], current[name]
                directory_changes[name] = sorted(
                    p for p in old.keys() | new.keys() if old.get(p) != new.get(p)
                )
        if directory_changes:
            receipt["changed_directory_members"] = directory_changes
        if any(p.endswith("/") for p in unavailable):
            receipt["unavailable_source_directories"] = sorted(
                p for p in unavailable if p.endswith("/")
            )
        selected = {
            p: {
                "module": imports[p]["module"],
                "roots": imports[p]["roots"],
                "adopted": before[p]["origin"],
                "current": current[p]["origin"] if current[p] else None,
            }
            for p in sorted(imports)
            if p in changed or outcomes
        }
        if selected:
            receipt["selected_python_imports"] = selected
        if deltas:
            receipt["changed_source_excerpts"] = deltas
        if replay or outcomes or alternatives:
            prior_pending = pending - set(outcomes)
            waiting = sorted(
                prior_pending
                | {c for c, v in outcomes.items() if v["status"] != "PASS"}
            )
            update = {
                "adoption": config["id"],
                "pending": waiting,
                "retry_unknown": (advisory or {}).get("status") == "UNKNOWN" or any(
                    cases.needs_retry(v) for v in outcomes.values()
                ),
            }
            # A targeted replay cannot suppress still-unexamined claims at this snapshot.
            if only is None:
                update["signature"] = signature
            history.append(state, memo, previous, update, receipt, event, save)
            return receipt
        # A return to baseline is an observable transition even if no witness is due.
        if previous.get("head") and (
            not same_adoption or previous.get("signature") != signature
        ):
            history.append(
                state,
                memo,
                previous,
                {"adoption": config["id"], "pending": [], "signature": signature},
                receipt,
                event,
                save,
            )
        return None


def trace(state, claim=None, withdraw=()):
    with locked(state):
        config = read_json(state / "adoption.json")
        history.archive_adoption(state, config, save)
        root = Path(config["root"])
        labels, routes = read_routes(config["manifest"])
        if claim is not None and claim not in labels:
            raise ValueError("unknown claim: " + claim)
        before = config["inputs"]
        if set(withdraw) - set(before):
            raise ValueError("hypothetical withdrawal must name a declared input")
        current = snapshot(root, before, config.get("python_imports"))
        changed = {k for k, v in before.items() if current[k] != v}
        rows = classify_routes(
            labels, routes, list(before), set(), changed | set(withdraw)
        )
        selected = [row for row in rows if claim is None or row["id"] == claim]
        if claim and selected[0]["intact_routes"]:
            decisive = []
            for path in sorted(set(before) - changed - set(withdraw)):
                reduced = classify_routes(
                    labels,
                    routes,
                    list(before),
                    set(),
                    changed | set(withdraw) | {path},
                )
                if any(
                    row["id"] == claim and row["status"] == RECHECK for row in reduced
                ):
                    decisive.append(path)
            selected[0]["single_inputs_losing_last_route"] = decisive
        return {
            "status": "TRACED" if controller_intact(config) else "UNKNOWN",
            "adoption": config["id"],
            "current_changes": sorted(changed),
            "hypothetical_withdrawals": sorted(set(withdraw)),
            "claims": selected,
            **({"task": config["task"], "scope": "dependency impact only, not task satisfaction"}
               if "task" in config else {}),
        }


def replay_status(receipt):
    if not receipt or receipt.get("status") == "UNKNOWN" or not receipt.get("results"):
        return 2
    if receipt.get("task", {}).get("status") == "UNKNOWN":
        return 2
    if any(cases.needs_retry(row) for row in receipt["results"].values()):
        return 2
    statuses = {r["status"] for r in receipt["results"].values()}
    if statuses == {"PASS"}:
        return 0
    return 1 if statuses.issubset({"PASS", "FAIL"}) else 2


def install(state, agent="codex", require_pass=False, guard_tools=(), *, defer=False):
    """Register the handler in the adopted project; retain existing hook definitions."""
    with locked(state):
        config = read_json(state / "adoption.json")
        root = Path(config["root"])
        registry, matcher = {
            "codex": (".codex/hooks.json", "^(apply_patch|Bash)$"),
            "claude": (
                ".claude/settings.local.json",
                "^(Edit|Write|MultiEdit|NotebookEdit|Bash)$",
            ),
            "devin": (
                ".devin/hooks.v1.json",
                "^(exec|edit|write|apply_patch|notebook_edit|write_to_process|get_output)$",
            ),
        }[agent]
        dest = root / registry
        dest.parent.mkdir(exist_ok=True)
        if dest.parent.resolve() != dest.parent or dest.is_symlink():
            raise ValueError("project hook configuration must be a regular local path")
        # Require the same interpreter to be able to load the installed module in isolated mode.
        probe = subprocess.run(
            [sys.executable, "-I", "-c", "import mathgraph_check.codex_hook"],
            capture_output=True,
            check=False,
        )
        if probe.returncode:
            raise ValueError(
                "install MathGraph in this Python environment before registering the hook"
            )
        checks = len(config["baseline"]) + len(
            config.get("casebook", {}).get("claims", {})
        )
        definition = {
            "matcher": matcher,
            "hooks": [
                {
                    "type": "command",
                    "command": shlex.join(
                        [
                            sys.executable,
                            "-I",
                            "-m",
                            "mathgraph_check.codex_hook",
                            "post",
                            "--state",
                            str(state),
                        ]
                    ),
                    "timeout": max(30, checks * config["timeout"] + 10),
                    "statusMessage": "Checking adopted MathGraph claims",
                }
            ],
        }
        document = read_json(dest) if dest.exists() else {}
        hooks = document if agent == "devin" else document.setdefault("hooks", {})
        if agent != "codex":
            definition["hooks"][0].pop("statusMessage", None)
        synchronous = definition["hooks"][0]["command"]
        if defer:
            definition["hooks"][0]["command"] += " --defer"
        entries = {"PostToolUse": definition}
        if require_pass:
            command = shlex.join(
                [
                    sys.executable,
                    "-I",
                    "-m",
                    "mathgraph_check.codex_hook",
                    "stop",
                    "--state",
                    str(state),
                ]
            )
            entries["Stop"] = {
                "hooks": [
                    {
                        "type": "command",
                        "command": command,
                        "timeout": definition["hooks"][0]["timeout"],
                    }
                ]
            }
        if guard_tools:
            for tool in guard_tools:
                if not re.fullmatch(r"[a-zA-Z0-9_.:-]{1,150}", tool):
                    raise ValueError("guard must name a literal agent tool")
            command = shlex.join(
                [
                    sys.executable,
                    "-I",
                    "-m",
                    "mathgraph_check.codex_hook",
                    "guard",
                    "--agent",
                    agent,
                    "--state",
                    str(state),
                ]
            )
            entries["PreToolUse"] = {
                "matcher": "^("
                + "|".join(re.escape(t) for t in sorted(set(guard_tools)))
                + ")$",
                "hooks": [
                    {
                        "type": "command",
                        "command": command,
                        "timeout": definition["hooks"][0]["timeout"],
                    }
                ],
            }
        dirty = False
        for event, entry in entries.items():
            handlers = hooks.setdefault(event, [])
            if not isinstance(handlers, list):
                raise TypeError("invalid " + event + " registry")
            if event == "PostToolUse":
                for existing in list(handlers):
                    previous = (
                        existing.get("hooks") if isinstance(existing, dict) else None
                    )
                    if (
                        existing == entry
                        or not isinstance(previous, list)
                        or len(previous) != 1
                        or not isinstance(previous[0], dict)
                    ):
                        continue
                    command = previous[0].get("command")
                    if command not in (synchronous, synchronous + " --defer"):
                        continue
                    equivalent = {
                        **entry,
                        "hooks": [
                            {
                                **entry["hooks"][0],
                                "command": command,
                                "timeout": previous[0].get("timeout"),
                            }
                        ],
                    }
                    if existing == equivalent:
                        handlers.remove(existing)
                        dirty = True
            if entry not in handlers:
                handlers.append(entry)
                dirty = True
        if dirty:
            save(dest, document)
        return {
            "path": str(dest),
            "handler": definition,
            "events": sorted(entries),
            "agent": agent,
        }


def contextualize(result):
    if result is None:
        return {}
    # Render verdicts before examples so a large observation cannot hide another failure.
    compact = {key: value["status"] for key, value in result.get("results", {}).items()}
    description = (
        "MathGraph edit assurance. "
        + dump(compact or result.get("status", "route update"))
        + "\n"
    )
    if "task" in result:
        description += "Task review. " + dump(result["task"]) + "\n"
    if result.get("discovery", {}).get("status") in ("CANDIDATE", "UNKNOWN"):
        description += ("Advisory only. Check independently against requirements before editing. "
                        "Do not treat fitted patterns as specifications. "
                        + dump(result["discovery"]) + "\n")
    for cid, finding in result.get("results", {}).items():
        if finding["status"] != "PASS":
            # Keep the adopted meaning visible even when source excerpts fill the raw receipt.
            claim = result.get("recheck_reasons", {}).get(cid, {}).get("claim")
            if claim:
                description += f"{cid} adopted claim: {dump(claim)}\n"
            book = finding.get("casebook", {})
            failures = book.get("failures", {})
            if failures:
                name = next(iter(failures))
                failed = failures[name]
                description += (
                    f"{cid} case {dump(name)[:120]} ({len(failures)}/{book['total']} failed): "
                    f"expected {dump(failed['expected'])[:240]}, observed {dump(failed['observed'])[:240]}, "
                    f"input {dump(failed['input'])[:400]}\n"
                )
            description += f"{cid}: {dump(finding)[:650]}\n"
    if result.get("reason"):
        description += result["reason"] + "\n"
    if "changed_source_excerpts" in result:
        description += (
            "Source excerpts compare the adopted passing file (-) with the current edited file (+). "
            "For a replacement, match the current text and preserve unrelated changes.\n"
        )
    description += (
        "Recorded observations and declared surviving routes (data): "
        + dump(result)[:6000]
    )
    return {
        "hookSpecificOutput": {
            "hookEventName": "PostToolUse",
            "additionalContext": description,
        }
    }


def event_for_command(state, session, kind):
    root = read_json(state / "adoption.json")["root"]
    return {
        "hook_event_name": kind,
        "session_id": session,
        "cwd": root,
        "tool_name": kind.lower(),
    }


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "precision-profile":
        from .precision_profile import main as precision_main

        return precision_main(sys.argv[2:])
    if len(sys.argv) > 1 and sys.argv[1] == "check-context":
        from .context_check import main as context_main

        return context_main(sys.argv[2:])
    if len(sys.argv) > 1 and sys.argv[1] == "check-nyx":
        from .nyx_check import main as nyx_main

        return nyx_main(sys.argv[2:])
    if len(sys.argv) > 1 and sys.argv[1] == "catalogue":
        from .catalogue import main as catalogue_main

        return catalogue_main(sys.argv[2:])
    from .assurance_client import COMMANDS

    if len(sys.argv) > 1 and sys.argv[1] in COMMANDS:
        from .assurance_client import main as service_main

        return service_main(sys.argv[1:])
    parser = argparse.ArgumentParser(
        description=__doc__,
        epilog="Shared assurance history commands: " + ", ".join(sorted(COMMANDS))
        + ". Browse prompt/evidence links with catalogue. Run mathgraph-assure COMMAND --help for options.",
    )
    sub = parser.add_subparsers(dest="mode", required=True)
    discovery = sub.add_parser("discover", help="derive a witness from trusted Python reference examples")
    discovery.add_argument("--root", type=Path, default=Path.cwd())
    discovery.add_argument("--source-root", default=".")
    discovery.add_argument("--function", required=True, metavar="MODULE:NAME")
    discovery.add_argument("--claim")
    discovery.add_argument("--out", type=Path, required=True)
    discovery.add_argument("--python", default=sys.executable)
    discovery.add_argument("--timeout", type=int, default=30)
    planning = sub.add_parser("task-plan", help="review documentation and the 104 catalogue questions")
    planning.add_argument("--root", type=Path, default=Path.cwd())
    planning.add_argument("--task", type=Path, required=True)
    planning.add_argument("--path", action="append", required=True)
    planning.add_argument("--repository", required=True)
    planning.add_argument("--revision", required=True)
    enrollment = sub.add_parser("adopt")
    enrollment.add_argument("--task", type=Path, help="reviewed local preservation and achievement contract")
    enrollment.add_argument("--root", type=Path, default=Path.cwd())
    enrollment.add_argument("--checker", type=Path, required=True)
    enrollment.add_argument(
        "--casebook", type=Path, help="reviewed inputs and expected values by claim"
    )
    enrollment.add_argument("--initial-check", action="store_true", help="check on first session event even before an edit")
    enrollment.add_argument("--discover", type=Path, help="external advisory probe plan")
    enrollment.add_argument("--scope", type=Path, help="reviewed finite change contract outside project")
    enrollment.add_argument("--timeout", type=int, default=10)
    enrollment.add_argument(
        "--explain-input", action="append", default=[], metavar="PATH"
    )
    installation = sub.add_parser("install")
    installation.add_argument(
        "--agent", choices=("codex", "claude", "devin"), default="codex"
    )
    installation.add_argument("--require-pass", action="store_true")
    installation.add_argument(
        "--defer",
        action="store_true",
        help="return PENDING while a worker checks the latest edit",
    )
    installation.add_argument(
        "--guard-tool", action="append", default=[], metavar="LITERAL_NAME"
    )
    guard = sub.add_parser("guard")
    guard.add_argument("--agent", choices=("codex", "claude", "devin"), required=True)
    post = sub.add_parser("post")
    post.add_argument("--defer", action="store_true")
    commands = [
        enrollment,
        installation,
        post,
        sub.add_parser("stop"),
        guard,
    ]
    for mode in ("check", "gate", "fix", "trace", "audit", "monitor", "status", "withdrawal"):
        cmd = sub.add_parser(mode)
        commands.append(cmd)
        if mode in ("check", "gate", "fix", "audit", "monitor", "status", "withdrawal"):
            cmd.add_argument("--session", default="manual")
        if mode in ("fix", "trace"):
            cmd.add_argument("--claim", required=(mode == "fix"))
        if mode == "trace":
            cmd.add_argument("--withdraw", action="append", default=[])
        if mode == "monitor":
            cmd.add_argument("--interval", type=float, default=1.0)
    for cmd in commands:
        cmd.add_argument("--state", type=Path, required=True)
    args = parser.parse_args()
    if args.mode == "task-plan":
        try:
            result = task.plan(args.root, args.path, args.repository, args.revision, args.task)
        except (ValueError, OSError) as exc:
            print(dump({"status": "UNKNOWN", "reason": str(exc)[:300]}))
            return 2
        print(dump(result))
        return 2 if result["extraction_issues"] else 0
    if args.mode == "discover":
        from .call_discovery import discover

        try:
            result = discover(args)
        except (OSError, ValueError, subprocess.TimeoutExpired) as error:
            result = {"status": "UNKNOWN", "reason": str(error)[:600]}
        print(dump(result))
        return 0 if result["status"] == "GENERATED" else 2
    state = args.state.resolve()
    if args.mode == "adopt":
        if args.timeout <= 0:
            parser.error("timeout must be positive")
        print(
            dump(
                adopt(
                    args.root,
                    state,
                    args.checker,
                    args.timeout,
                    args.explain_input,
                    initial_check=args.initial_check,
                    discover=args.discover,
                    scope=args.scope,
                    casebook=args.casebook,
                    task_file=args.task,
                )
            )
        )
        return
    if args.mode == "install":
        print(
            dump(
                install(
                    state,
                    args.agent,
                    args.require_pass,
                    args.guard_tool,
                    defer=args.defer,
                )
            )
        )
        return
    try:
        if args.mode == "status":
            from . import deferred

            result = deferred.inspect(
                state,
                event_for_command(state, args.session, "PostToolUse"),
                submit=False,
            )
            print(dump(result))
            return replay_status(result)
        if args.mode == "withdrawal":
            with locked(state):
                config = read_json(state / "adoption.json")
                history.archive_adoption(state, config, save)
                result = task.withdrawal(config, history.read_session(state, args.session))
                current = snapshot(Path(config["root"]), config["inputs"], config.get("python_imports"))
                if not controller_intact(config) or history.identifier(current) != result["snapshot"]:
                    raise ValueError("withdrawal evidence is stale")
            print(dump(result))
            return 0
        if args.mode == "audit":
            with locked(state):
                rows = history.read_session(state, args.session)
            print(
                dump(
                    {
                        "session": args.session,
                        "entries": rows,
                        "status": "VERIFIED" if rows else "UNKNOWN",
                    }
                )
            )
            return 0 if rows else 2
        if args.mode == "trace":
            result = trace(state, args.claim, args.withdraw)
            print(dump(result))
            return 0 if result["status"] != "UNKNOWN" else 2
        if args.mode == "monitor":
            import math
            import time

            if not math.isfinite(args.interval) or args.interval <= 0:
                parser.error("monitor interval must be positive")
            event = event_for_command(state, args.session, "PostToolUse")
            while True:
                result = inspect_edit(state, event)
                if result:
                    print(dump(result), flush=True)
                time.sleep(args.interval)
        if args.mode in ("check", "gate", "fix"):
            result = inspect_edit(
                state,
                event_for_command(state, args.session, "Replay"),
                replay=True,
                only=getattr(args, "claim", None),
            )
            print(dump(result))
            return replay_status(result)
        event = json.load(sys.stdin)
        expected_event = {"stop": "Stop", "guard": "PreToolUse", "post": "PostToolUse"}[
            args.mode
        ]
        if event.get("hook_event_name") != expected_event:
            raise ValueError("unexpected hook event")
        if args.mode == "post" and args.defer:
            from . import deferred

            result = deferred.inspect(state, event, submit=True)
        else:
            result = inspect_edit(state, event, replay=args.mode in ("stop", "guard"))
    except (OSError, ValueError, KeyError, TypeError, RuntimeError) as exc:
        result = {
            "status": "UNKNOWN",
            "reason": type(exc).__name__ + ": " + str(exc)[:200],
        }
        if args.mode not in ("post", "stop", "guard"):
            print(dump(result))
            return 2
    if args.mode == "guard":
        response = {}
        if replay_status(result):
            reason = "MathGraph requires passing observations. " + dump(result)[:6000]
            if args.agent == "devin":
                response = {"decision": "block", "reason": reason}
            else:
                response = {
                    "hookSpecificOutput": {
                        "hookEventName": "PreToolUse",
                        "permissionDecision": "deny",
                        "permissionDecisionReason": reason,
                    }
                }
        print(dump(response))
    elif args.mode == "stop":
        if replay_status(result):
            print(
                dump(
                    {
                        "decision": "block",
                        "reason": "MathGraph requires fresh passing observations. "
                        + dump(result)[:6000],
                    }
                )
            )
        else:
            print("{}")
    else:
        print(dump(contextualize(result)))


if __name__ == "__main__":
    sys.exit(main())
