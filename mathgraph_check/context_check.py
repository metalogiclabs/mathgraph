"""Check finite cached/uncached context relations from a trusted native collector.

This evaluator does not discover a project's intended semantics or execute a
report-selected plugin. Source identity and collector execution remain trust roots.
"""
from __future__ import annotations

import argparse
import hashlib
import html
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile

from .casebook import parse
from .claim_profile import profile

SCHEMA = "mathgraph.context-observations.v1"
SEQUENCES = {"ABA": "ABA", "BAB": "BAB", "AAA": "AAA", "BBB": "BBB"}
BOUNDARY = (
    "Finite cached/uncached observations in the declared public projection. "
    "A trusted collector and an applicable cache-transparency contract are required. "
    "No exhaustive discovery, owner ratification, deployed effect or universal correctness."
)


def encoded(value):
    return json.dumps(value, sort_keys=True, allow_nan=False)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def observation(value):
    if not isinstance(value, dict) or len(value) != 1 or not set(value) <= {"returned", "raised"}:
        raise ValueError("each call must record one returned or raised observation")
    encoded(value)
    return value


def evaluate(raw, revision):
    """Rebuild verdicts from complete raw calls; never trust an imported verdict."""
    if not re.fullmatch(r"[a-f0-9]{40}", revision):
        raise ValueError("a full subject revision is required")
    data = parse(raw)
    if not isinstance(data, dict) or data.get("schema") != SCHEMA or data.get("revision") != revision:
        raise ValueError("collector schema or subject revision mismatch")
    dimensions = data.get("dimensions")
    if not isinstance(dimensions, list) or not dimensions or not all(isinstance(row, dict) for row in dimensions):
        raise ValueError("a nonempty dimension inventory is required")
    ids = [row.get("id") for row in dimensions]
    if any(not isinstance(cid, str) or not re.fullmatch(r"[a-zA-Z0-9._-]+", cid) for cid in ids) or len(ids) != len(set(ids)):
        raise ValueError("dimension IDs must be unique and stable")
    contract = {"boundary": BOUNDARY, "claims": {
        row["id"]: {"expectation": "Caching preserves the fresh public result across " + row["id"] + " contexts."}
        for row in dimensions
    }}
    contract_raw = (encoded(contract) + "\n").encode()
    outcomes, cases = {}, {}
    for row in dimensions:
        cid = row["id"]
        outcome = {"status": "UNKNOWN", "method": "native cached/uncached metamorphic comparison",
                   "reference": "observations.json#" + cid, "scope": BOUNDARY}
        try:
            if row.get("reason"):
                raise ValueError(row["reason"])
            fresh = row["fresh"]
            if not isinstance(fresh, dict) or set(fresh) != {"A", "B"} or any(not isinstance(v, list) or len(v) != 2 for v in fresh.values()):
                raise ValueError("two uncached repeats of both contexts are required")
            for repeats in fresh.values():
                for value in repeats:
                    observation(value)
                if encoded(repeats[0]) != encoded(repeats[1]):
                    raise ValueError("uncached observations are not repeatable")
            if encoded(fresh["A"][0]) == encoded(fresh["B"][0]):
                raise ValueError("fixture does not distinguish these contexts")
            sequences = row["sequences"]
            if not isinstance(sequences, dict) or set(sequences) != set(SEQUENCES):
                raise ValueError("both mixed orders and same-context controls are required")
            failures, case_rows = {}, {}
            for name, order in SEQUENCES.items():
                sequence = sequences[name]
                actual = sequence["observed"]
                if not isinstance(actual, list) or len(actual) != len(order):
                    raise ValueError("sequence did not execute every requested call")
                # Cache activity is observed independently of returned values.
                if type(sequence.get("cache_hits")) is not int or sequence["cache_hits"] < 0:
                    raise ValueError("cache activity was not measured")
                for index, (context, value) in enumerate(zip(order, actual)):
                    observation(value)
                    key = name + "-" + str(index)
                    expected = fresh[context][0]
                    case_rows[key] = {"input": {"sequence": name, "index": index, "context": context}, "expected": expected}
                    if encoded(expected) != encoded(value):
                        failures[key] = {**case_rows[key], "observed": value}
            controls = [k for k in failures if k.startswith(("AAA-", "BBB-"))]
            hits = sum(sequence["cache_hits"] for sequence in sequences.values())
            aliases = [key for key, failure in failures.items()
                       if encoded(failure["observed"]) == encoded(fresh["B" if failure["input"]["context"] == "A" else "A"][0])]
            status = "FAIL" if failures else "PASS"
            outcome.update(status=status, total=len(case_rows), passed=len(case_rows)-len(failures),
                           failures=failures, control_failures=controls,
                           cache_hits=hits, alias_cases=aliases,
                           distinct_contexts=True,
                           pattern="CONTEXT_ALIASING_CANDIDATE" if aliases and not controls else "NO_ALIAS_OBSERVED" if not failures else "CONTROL_FAILURE" if controls else "CONTEXT_MISMATCH")
            cases[cid] = case_rows
        except (KeyError, TypeError, ValueError) as exc:
            outcome["reason"] = str(exc)
        outcomes[cid] = outcome
    # A valid implementation may deliberately bypass caching for some contexts.
    # Still require a real cache hit in the complete panel before reporting PASS.
    if not any(row.get("cache_hits", 0) > 0 for row in outcomes.values()):
        for row in outcomes.values():
            if row["status"] == "PASS":
                row.update(status="UNKNOWN", reason="no cache hit observed in the panel; transparency was not exercised")
    observation_record = {"revision": revision, "contract_sha256": digest(contract_raw), "claims": outcomes}
    evidence = profile(contract_raw, observation_record, revision=revision)
    statuses = [row["status"] for row in outcomes.values()]
    status = "FAIL" if "FAIL" in statuses else "UNKNOWN" if "UNKNOWN" in statuses else "PASS"
    return {"schema": "mathgraph.context-check.v1", "status": status, "revision": revision,
            "repository": data.get("repository"), "observations_sha256": digest(raw),
            "evidence_profile": evidence, "claims": outcomes,
            "contract": contract, "casebook": {"version": 1, "claims": cases}, "boundary": BOUNDARY}


def markdown(report):
    lines = ["# MathGraph Check · Context distinctions", "", "**" + report["status"] + "**",
             "", f"Subject: `{report['repository']}` at `{report['revision']}`", "",
             "| Context dimension | Result | Observation |", "|---|---|---|"]
    for cid, row in report["claims"].items():
        detail = row.get("reason") or f"{row['passed']}/{row['total']} calls agree; {row['pattern']}"
        lines.append("| " + cid + " | " + row["status"] + " | " + detail.replace("|", "\\|").replace("\n", " ") + " |")
    lines += ["", report["boundary"], "", "Owner review remains pending. Unsupported or incomplete dimensions remain UNKNOWN."]
    for cid, row in report["claims"].items():
        if row.get("failures"):
            lines += ["", "## " + cid + " counterexamples", "", "```json", json.dumps(row["failures"], indent=2), "```"]
    return "\n".join(lines) + "\n"


def write_report(raw, revision, output):
    report = evaluate(raw, revision)
    output.mkdir(parents=True, exist_ok=False)
    (output / "observations.json").write_bytes(raw)
    (output / "report.json").write_text(json.dumps(report, indent=2) + "\n")
    (output / "casebook.json").write_text(json.dumps(report["casebook"], indent=2) + "\n")
    text = markdown(report)
    (output / "report.md").write_text(text)
    (output / "report.html").write_text(
        '<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width">'
        '<title>MathGraph Check · Context distinctions</title><style>body{font:16px/1.5 system-ui;max-width:1050px;margin:2em auto;padding:1em}pre{white-space:pre-wrap;overflow-wrap:anywhere}</style>'
        '<h1>MathGraph Check · Context distinctions</h1><pre>' + html.escape(text) + '</pre></html>'
    )
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--observations", type=Path)
    source.add_argument("--root", type=Path, help="clean trusted cantools checkout; executes the packaged native collector")
    parser.add_argument("--python", default=sys.executable, help="native interpreter with cantools dependencies installed")
    parser.add_argument("--timeout", type=int, default=90)
    parser.add_argument("--repository", default="cantools/cantools", choices=["cantools/cantools", "metalogiclabs/cantools"])
    parser.add_argument("--revision", required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        if args.timeout <= 0:
            raise ValueError("positive native timeout required")
        if args.observations:
            raw = args.observations.read_bytes()
        else:
            from . import context_cantools
            with tempfile.TemporaryDirectory(prefix="mathgraph-context-observer-") as work:
                observed = Path(work) / "observations.json"
                native = subprocess.run([args.python, "-I", "-B", str(Path(context_cantools.__file__).resolve()),
                                         "--root", str(args.root.resolve()), "--revision", args.revision,
                                         "--repository", args.repository, "--callbacks", "--out", str(observed)], capture_output=True, timeout=args.timeout)
                if native.returncode:
                    raise ValueError("native collector failed: " + native.stderr.decode("utf-8", "replace")[-500:])
                raw = observed.read_bytes()
        report = write_report(raw, args.revision, args.out)
        print(encoded({"status": report["status"], "report": str(args.out / "report.html")}))
        return {"PASS": 0, "FAIL": 1, "UNKNOWN": 2}[report["status"]]
    except (OSError, ValueError, subprocess.TimeoutExpired) as exc:
        print(encoded({"status": "UNKNOWN", "reason": str(exc)}))
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
