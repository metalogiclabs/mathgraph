"""Content-addressed history for local assurance observations. Call under the state lock."""

import hashlib
import json
import re
import time


def identifier(value):
    canonical = json.dumps(value, sort_keys=True, ensure_ascii=True, allow_nan=False)
    return hashlib.sha256(canonical.encode()).hexdigest()


def read_object(state, collection, ref):
    if not isinstance(ref, str) or not re.fullmatch(r"[a-f0-9]{64}", ref):
        raise ValueError("invalid receipt reference")
    value = json.loads((state / collection / (ref + ".json")).read_text())
    if identifier(value) != ref:
        raise ValueError("assurance history digest mismatch: " + ref)
    return value


def put_object(state, collection, value, save):
    ref = identifier(value)
    directory = state / collection
    directory.mkdir(exist_ok=True)
    path = directory / (ref + ".json")
    if path.exists():
        read_object(state, collection, ref)
    else:
        save(path, value)
    return ref


def archive_adoption(state, config, save):
    body = {k: v for k, v in config.items() if k != "id"}
    if identifier(body) != config["id"]:
        raise ValueError("adoption digest mismatch")
    return put_object(state, "adoptions", body, save)


def append(state, memo, previous, update, receipt, event, save):
    """Commit an immutable observation first, then replace the session head atomically."""
    session = event["session_id"]
    entry = {
        "session": session,
        "at_ns": time.time_ns(),
        "kind": event.get("hook_event_name"),
        "tool": event.get("tool_name"),
        "parent": previous.get("head"),
        "receipt": receipt,
    }
    head = put_object(state, "observations", entry, save)
    save(memo, {**update, "session": session, "head": head})
    return head


def read_session(state, session):
    memo = state / ("session-" + hashlib.sha256(session.encode()).hexdigest() + ".json")
    if not memo.is_file():
        return []
    current = json.loads(memo.read_text())
    ref = current.get("head")
    if not ref:
        raise ValueError(
            "this session predates receipt history; replay once to begin recording"
        )
    entries = []
    seen = set()
    while ref:
        if ref in seen:
            raise ValueError("repeated history reference")
        seen.add(ref)
        event = read_object(state, "observations", ref)
        if event["session"] != session:
            raise ValueError("receipt belongs to another session")
        read_object(state, "adoptions", event["receipt"]["adoption"])
        entries.append({"id": ref, **event})
        ref = event["parent"]
    return list(reversed(entries))
