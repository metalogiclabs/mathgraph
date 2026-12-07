"""Durable, project-scoped assurance history over existing adopted witnesses.

Receipts are authenticated producer reports, not independently executed proofs.
No record enters the mathematical terminal-form kernel through this store.
"""
from __future__ import annotations

import contextlib
import hashlib
import hmac
import re
import secrets
import sqlite3
import time
from pathlib import Path

from .assurance_history import identifier
from .casebook import parse
from .claim_impact import ALTERNATIVE, INTACT, classify_routes, read_routes


class Conflict(ValueError):
    """A branch moved or a contract change needs review."""


def encoded(value):
    import json

    return json.dumps(value, sort_keys=True, ensure_ascii=True, allow_nan=False)


def name(value):
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,99}", value):
        raise ValueError("expected a short project or assurance branch name")
    return value


def text(value, limit=4000):
    if not isinstance(value, str) or not value.strip() or len(value) > limit:
        raise ValueError("expected nonempty bounded text")
    return value


def sha(value):
    if not isinstance(value, str) or not re.fullmatch(r"[a-f0-9]{64}", value):
        raise ValueError("expected a SHA-256 identity")
    return value


def token_hash(value):
    return hashlib.sha256(value.encode()).hexdigest()


def contract_identity(contract):
    # The native adoption also binds checkout paths and measurement inputs.
    # A new measurement identity alone must not pretend the requirement changed.
    return identifier({key: value for key, value in contract.items() if key != "native_adoption"})


def validate_result(row, baseline=None, examples=None):
    if not isinstance(row, dict) or row.get("status") not in {"PASS", "FAIL", "UNKNOWN"}:
        raise ValueError("invalid observation status")
    if row["status"] == "UNKNOWN":
        return
    primary = row.get("checker_status", row["status"])
    if primary not in {"PASS", "FAIL", "UNKNOWN"}:
        raise ValueError("invalid checker status")
    if primary != "UNKNOWN":
        if not {"expected", "observed"} <= row.keys():
            raise ValueError("a determinate observation needs expected and observed values")
        match = encoded(row["expected"]) == encoded(row["observed"])
        if match != (primary == "PASS"):
            raise ValueError("observation contradicts its verdict")
        if baseline and any(
            (key in row) != (key in baseline)
            or encoded(row.get(key)) != encoded(baseline.get(key))
            for key in ("case", "expected")
        ):
            raise ValueError("observation changed the adopted question or answer")
    book = row.get("casebook")
    if examples:
        if not isinstance(book, dict) or book.get("status") not in {"PASS", "FAIL", "UNKNOWN"}:
            raise ValueError("missing casebook observation")
        if book.get("total") != len(examples):
            raise ValueError("casebook coverage differs from adoption")
        if book["status"] != "UNKNOWN":
            failures = book.get("failures")
            if not isinstance(failures, dict) or not failures.keys() <= examples.keys():
                raise ValueError("invalid casebook failures")
            if book.get("passed") != len(examples) - len(failures):
                raise ValueError("invalid casebook count")
            if (not failures) != (book["status"] == "PASS"):
                raise ValueError("casebook contradicts its verdict")
            for key, failed in failures.items():
                if not isinstance(failed, dict) or not {"input", "expected", "observed"} <= failed.keys():
                    raise ValueError("incomplete casebook counterexample")
                if any(encoded(failed[k]) != encoded(examples[key][k]) for k in ("input", "expected")):
                    raise ValueError("casebook question changed")
                if encoded(failed["observed"]) == encoded(failed["expected"]):
                    raise ValueError("casebook failure has matching values")
    elif book is not None:
        raise ValueError("unadopted casebook")
    statuses = {primary, book["status"]} if book else {primary}
    combined = "FAIL" if "FAIL" in statuses else "UNKNOWN" if "UNKNOWN" in statuses else "PASS"
    if combined != row["status"]:
        raise ValueError("inconsistent combined verdict")


def validate_contract(contract):
    if not isinstance(contract, dict) or set(contract) != {
        "version", "native_adoption", "manifest", "baseline", "checker_mark",
        "casebook", "purpose", "conditions", "unresolved",
    } or contract["version"] != 1:
        raise ValueError("invalid assurance contract")
    sha(contract["native_adoption"])
    labels, routes = read_routes(contract["manifest"])
    baseline, book = contract["baseline"], contract["casebook"]
    if not isinstance(baseline, dict) or baseline.keys() != labels.keys():
        raise ValueError("baseline must cover every adopted claim")
    if not isinstance(book, dict) or not book.keys() <= labels.keys():
        raise ValueError("casebook names an unadopted claim")
    for cid, examples in book.items():
        if not isinstance(examples, dict) or not examples:
            raise ValueError("empty casebook")
        for key, case in examples.items():
            if not key or not isinstance(case, dict) or set(case) != {"input", "expected"}:
                raise ValueError("invalid adopted case")
    for cid, row in baseline.items():
        validate_result(row, examples=book.get(cid))
        if row["status"] != "PASS":
            raise ValueError("adoption needs passing baseline observations")
    mark = contract["checker_mark"]
    if not isinstance(mark, list) or len(mark) != 2 or type(mark[1]) is not int:
        raise ValueError("invalid witness identity")
    sha(mark[0])
    text(contract["purpose"])
    for field in ("conditions", "unresolved"):
        if not isinstance(contract[field], list) or len(contract[field]) > 100:
            raise ValueError("expected bounded conditions and unresolved questions")
        for item in contract[field]:
            text(item)
    # Check complete routes and reject unrooted dependency cycles at adoption.
    paths = sorted({p for r in routes for p in r.evidence})
    if any(row["status"] == "Unknown" for row in classify_routes(labels, routes, paths, set(), set())):
        raise ValueError("adoption has no complete dependency route")
    return labels, routes


def validate_observation(payload, contract):
    receipt, source = payload["receipt"], payload["source"]
    if not isinstance(source, dict) or set(source) != {"commit", "dirty", "adapter_sha256"}:
        raise ValueError("invalid source identity")
    if not isinstance(source["commit"], str) or not re.fullmatch(r"[a-f0-9]{40}|[a-f0-9]{64}", source["commit"]):
        raise ValueError("expected a complete Git commit identity")
    if type(source["dirty"]) is not bool:
        raise ValueError("dirty must be a Boolean")
    sha(source["adapter_sha256"])
    if not isinstance(receipt, dict) or receipt.get("adoption") != contract["native_adoption"]:
        raise ValueError("receipt does not name its native adoption")
    if receipt.get("status") == "UNKNOWN":
        return
    sha(receipt.get("snapshot"))
    results = receipt.get("results")
    if not isinstance(results, dict) or results.keys() != contract["baseline"].keys():
        raise ValueError("publish requires a full replay of all adopted claims")
    for cid, row in results.items():
        validate_result(row, contract["baseline"][cid], contract["casebook"].get(cid))


class Store:
    def __init__(self, path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.connect() as db:
            version = db.execute("PRAGMA user_version").fetchone()[0]
            if version not in (0, 1):
                raise ValueError("unsupported assurance database version")
            db.executescript("""
                CREATE TABLE IF NOT EXISTS projects (
                    id TEXT PRIMARY KEY, title TEXT NOT NULL, repository TEXT NOT NULL,
                    reader_hash TEXT NOT NULL, writer_hash TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS events (
                    project TEXT NOT NULL REFERENCES projects(id), id TEXT NOT NULL,
                    body TEXT NOT NULL, PRIMARY KEY(project,id));
                CREATE TABLE IF NOT EXISTS refs (
                    project TEXT NOT NULL REFERENCES projects(id), name TEXT NOT NULL,
                    head TEXT NOT NULL, PRIMARY KEY(project,name));
                PRAGMA user_version=1;
            """)

    @contextlib.contextmanager
    def connect(self):
        db = sqlite3.connect(self.path, timeout=30)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys=ON")
        try:
            with db:
                yield db
        finally:
            db.close()

    def create_project(self, project, title, repository):
        project, title, repository = name(project), text(title, 240), text(repository, 2000)
        reader, writer = secrets.token_urlsafe(32), secrets.token_urlsafe(32)
        with self.connect() as db:
            try:
                db.execute("INSERT INTO projects VALUES (?,?,?,?,?)",
                           (project, title, repository, token_hash(reader), token_hash(writer)))
            except sqlite3.IntegrityError as exc:
                raise Conflict("project already exists") from exc
        return {"id": project, "read_token": reader, "write_token": writer}

    def authorize(self, project, token, write=False):
        with self.connect() as db:
            row = db.execute("SELECT * FROM projects WHERE id=?", (name(project),)).fetchone()
        hashed = token_hash(token)
        if row and (hmac.compare_digest(row["writer_hash"], hashed)
                    or not write and hmac.compare_digest(row["reader_hash"], hashed)):
            return
        raise PermissionError("invalid project credential")

    def rotate_project(self, project):
        reader, writer = secrets.token_urlsafe(32), secrets.token_urlsafe(32)
        with self.connect() as db:
            cursor = db.execute("UPDATE projects SET reader_hash=?,writer_hash=? WHERE id=?",
                                (token_hash(reader), token_hash(writer), name(project)))
            if not cursor.rowcount:
                raise ValueError("project not found")
        return {"id": project, "read_token": reader, "write_token": writer}

    def projects(self):
        with self.connect() as db:
            return [dict(row) for row in db.execute("SELECT id,title,repository FROM projects ORDER BY id")]

    def _event(self, db, project, ref):
        row = db.execute("SELECT body FROM events WHERE project=? AND id=?", (project, sha(ref))).fetchone()
        if row is None:
            raise ValueError("missing assurance event")
        body = parse(row["body"])
        if identifier(body) != ref:
            raise ValueError("assurance event digest mismatch")
        return {"id": ref, **body}

    def append(self, project, branch, payload):
        project, branch = name(project), name(branch)
        if not isinstance(payload, dict) or not {"parent", "kind", "reason"} <= payload.keys():
            raise ValueError("expected parent, kind and reason")
        parent, kind = payload["parent"], payload["kind"]
        if parent is not None:
            sha(parent)
        text(payload["reason"])
        with self.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("SELECT head FROM refs WHERE project=? AND name=?", (project, branch)).fetchone()
            current = row["head"] if row else None
            # A new branch may fork from any existing event in this project.
            if row and parent != current:
                raise Conflict("assurance branch moved; read its head and retry")
            previous = self._event(db, project, parent) if parent else None
            if kind == "observation":
                if set(payload) != {"parent", "kind", "reason", "contract", "receipt", "source", "reviewed"}:
                    raise ValueError("invalid observation fields")
                contract = payload["contract"]
                validate_contract(contract)
                validate_observation(payload, contract)
                changed = previous is None or contract_identity(previous["contract"]) != contract_identity(contract)
                if changed and payload["reviewed"] is not True:
                    raise Conflict("new or changed requirement needs explicit adoption review")
                body = {**payload, "withdrawn": [], "contract_changed": changed}
            elif kind == "withdrawal":
                if set(payload) != {"parent", "kind", "reason", "paths"} or previous is None:
                    raise ValueError("withdrawal needs a prior observation and paths")
                labels, routes = validate_contract(previous["contract"])
                paths = {p for route in routes for p in route.evidence}
                withdrawn = payload["paths"]
                if (not isinstance(withdrawn, list) or not withdrawn
                        or not all(isinstance(x, str) for x in withdrawn) or not set(withdrawn) <= paths):
                    raise ValueError("withdrawal must name declared evidence inputs")
                body = {**payload, "contract": previous["contract"], "receipt": previous["receipt"],
                        "source": previous["source"], "contract_changed": False,
                        "withdrawn": sorted(set(previous["withdrawn"]) | set(withdrawn))}
            else:
                raise ValueError("unsupported assurance event")
            body.update(project=project, branch=branch, at_ns=time.time_ns(),
                        contract_version=contract_identity(body["contract"]),
                        authority="authenticated project writer; producer-reported observations")
            ref = identifier(body)
            db.execute("INSERT INTO events VALUES (?,?,?)", (project, ref, encoded(body)))
            db.execute("INSERT INTO refs VALUES (?,?,?) ON CONFLICT(project,name) DO UPDATE SET head=excluded.head",
                       (project, branch, ref))
        return {"id": ref, **body}

    def event(self, project, ref):
        with self.connect() as db:
            return self._event(db, name(project), ref)

    def refs(self, project):
        with self.connect() as db:
            return [dict(row) for row in db.execute("SELECT name,head FROM refs WHERE project=? ORDER BY name", (name(project),))]

    def history(self, project, branch):
        project, branch = name(project), name(branch)
        with self.connect() as db:
            row = db.execute("SELECT head FROM refs WHERE project=? AND name=?", (project, branch)).fetchone()
            ref = row["head"] if row else None
            seen, events = set(), []
            while ref:
                if ref in seen:
                    raise ValueError("assurance history contains a cycle")
                seen.add(ref)
                event = self._event(db, project, ref)
                if event["project"] != project:
                    raise ValueError("assurance history crosses projects")
                events.append(event)
                ref = event["parent"]
        return list(reversed(events))

    def current(self, project, branch, revision=None):
        events = self.history(project, branch)
        if not events:
            return {"status": "UNKNOWN", "head": None, "claims": {}, "reason": "no recorded observation"}
        return self.assess(events[-1], revision)

    def assess(self, event, revision=None):
        contract, receipt = event["contract"], event["receipt"]
        labels, routes = read_routes(contract["manifest"])
        paths = sorted({p for r in routes for p in r.evidence})
        impact = classify_routes(labels, routes, paths, set(event["withdrawn"]), set())
        supported = {r["id"] for r in impact if r["status"] in (INTACT, ALTERNATIVE)}
        mismatch = revision is not None and (revision != event["source"]["commit"] or event["source"]["dirty"])
        claims = {}
        for cid, label in labels.items():
            result = receipt.get("results", {}).get(cid, {"status": "UNKNOWN"})
            status = result["status"] if cid in supported and not mismatch else "UNKNOWN"
            claims[cid] = {"statement": label, "status": status, "observation": result,
                           "gap": "requested revision has no matching clean observation" if mismatch
                           else "support withdrawn" if cid not in supported
                           else "Observed behavior differs from the adopted expectation" if status == "FAIL"
                           else receipt.get("reason", result.get("reason", "")),
                           "next_check": "Run and publish a fresh check for the requested revision" if mismatch
                           else "Re-establish withdrawn support or qualify an independent route" if cid not in supported
                           else "Review the counterexample and repair the implementation, or review an intentional requirement change" if status == "FAIL"
                           else "Resolve the missing observation before relying on this claim" if status == "UNKNOWN" else ""}
        statuses = {v["status"] for v in claims.values()}
        status = "UNKNOWN" if "UNKNOWN" in statuses else "FAIL" if "FAIL" in statuses else "PASS"
        return {"status": status, "head": event["id"], "event": event, "claims": claims,
                "outcome_status": "UNRESOLVED" if contract["unresolved"] else "NOT_INDEPENDENTLY_ASSESSED",
                "boundary": "Last recorded finite observations; not a live checkout or a universal correctness proof."}

    def compare(self, project, before, after):
        a, b = self.event(project, before), self.event(project, after)
        left, _ = read_routes(a["contract"]["manifest"])
        right, _ = read_routes(b["contract"]["manifest"])
        left_states, right_states = self.assess(a)["claims"], self.assess(b)["claims"]
        return {"before": before, "after": after,
                "contract_changed": contract_identity(a["contract"]) != contract_identity(b["contract"]),
                "purpose": {"before": a["contract"]["purpose"], "after": b["contract"]["purpose"]},
                "changed_contract_fields": [key for key in sorted(a["contract"])
                                            if key != "native_adoption" and a["contract"][key] != b["contract"][key]],
                "claims": {cid: {"before": left.get(cid), "after": right.get(cid),
                                  "before_status": left_states.get(cid, {}).get("status"),
                                  "after_status": right_states.get(cid, {}).get("status"),
                                  "before_observation": a["receipt"].get("results", {}).get(cid),
                                  "after_observation": b["receipt"].get("results", {}).get(cid)}
                           for cid in sorted(left.keys() | right.keys())}}

    def backup(self, destination):
        target = Path(destination)
        if target.exists() or target.resolve() == self.path.resolve():
            raise ValueError("backup destination must be a new file")
        with self.connect() as db, sqlite3.connect(target) as copy:
            db.backup(copy)


def verify_export(bundle, expected_head):
    """Offline integrity against an independently retained head; not issuer authentication."""
    sha(expected_head)
    if not isinstance(bundle, dict) or set(bundle) != {"schema", "events"} or bundle["schema"] != 1:
        raise ValueError("invalid history export")
    events = bundle["events"]
    if not isinstance(events, list) or not events or events[-1].get("id") != expected_head:
        raise ValueError("export does not match the retained head")
    parent, project = None, events[0].get("project")
    for event in events:
        ref = event.get("id")
        if identifier({k: v for k, v in event.items() if k != "id"}) != ref:
            raise ValueError("export event digest mismatch")
        if event["parent"] != parent or event["project"] != project:
            raise ValueError("export lineage mismatch")
        validate_contract(event["contract"])
        validate_observation(event, event["contract"])
        parent = ref
    return {"status": "INTEGRITY_CHECKED", "head": expected_head, "events": len(events),
            "boundary": "Integrity relative to the supplied head; producer assertions are not independently re-executed."}
