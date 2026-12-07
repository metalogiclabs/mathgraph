"""Read-only comparison of a Nyx coverage trial with equally informed CI.

Reclassifies the same native logs; this is not a second native execution or an
independent/blinded source selection. Never promotes finite coverage to safety.
"""
import argparse
import json
import re
from pathlib import Path

from mathgraph_check.assurance_store import verify_export


def verdict(code, stdout, test):
    selected = re.findall(r"^test " + re.escape(test) + r" \.\.\. (ok|FAILED)$", stdout, re.M)
    summaries = re.findall(r"^test result: (ok|FAILED)\. (\d+) passed; (\d+) failed;", stdout, re.M)
    if selected == ["ok"] and summaries == [("ok", "1", "0")] and code == 0:
        return "PASS"
    if selected == ["FAILED"] and summaries == [("FAILED", "0", "1")] and code == 101:
        return "FAIL"
    return "UNKNOWN"


def aggregate(values):
    values = list(values)
    return "FAIL" if "FAIL" in values else "UNKNOWN" if not values or "UNKNOWN" in values else "PASS"


def audit(directory):
    report = json.loads((directory / "qualification.json").read_text())
    history = json.loads((directory / "history.json").read_text())
    integrity = verify_export(history, report["history"]["head"])
    indexed = {}
    for path in (directory / "native-logs").glob("*.json"):
        row = json.loads(path.read_text())
        if "source_commit" not in row or "test" not in row:
            raise ValueError("native observation lacks source/test identity")
        actual = verdict(row.get("returncode"), row.get("stdout", ""), row["test"])
        if actual != row["status"]:
            raise ValueError("native log verdict contradicts process evidence")
        indexed.setdefault((row["source_commit"], row["test"]), set()).add(actual)
    events = {event["id"]: event for event in history["events"]}
    comparisons = []
    for label, stage in report["events"].items():
        event = events[stage["head"]]
        if event["source"]["commit"] != stage["commit"] or event["reason"] != label:
            raise ValueError("reported stage does not match retained history")
        if not event["contract"]["unresolved"]:
            raise ValueError("repository adequacy was silently resolved")
        ci = {}
        for claim, baseline in event["contract"]["baseline"].items():
            observations = indexed.get((stage["commit"], baseline["case"]), set())
            ci[claim] = next(iter(observations)) if len(observations) == 1 else "UNKNOWN"
        if ci != stage["claims"] or aggregate(ci.values()) != stage["status"]:
            raise ValueError("equal-evidence CI and published assurance decisions differ: " + label)
        comparisons.append({"stage": label, "claims": ci, "status": aggregate(ci.values())})
    panels = {}
    for panel, rows in report["matrix"].items():
        for name, row in rows.items():
            stage = report["events"][panel + ":" + name]
            if row["declared_status"] != stage["status"] or row["claims"] != stage["claims"]:
                raise ValueError("coverage matrix contradicts the audited native stage")
        failures = [name for name, row in rows.items() if row["declared_status"] == "FAIL"]
        misses = [name for name, row in rows.items() if row["declared_status"] == "PASS"]
        unknowns = [name for name, row in rows.items() if row["declared_status"] == "UNKNOWN"]
        panels[panel] = {"seeded_changes": len(rows), "detected": failures,
                         "not_detected_by_declared_cases": misses, "unknown": unknowns}
    holdout = report["matrix"]["original"]["seeded-vx-times-two"]["holdout"]
    stage = report["events"]["original:seeded-vx-times-two"]
    case = holdout.get("observation", {}).get("case")
    if holdout["status"] != "FAIL" or indexed.get((stage["commit"], case)) != {"FAIL"}:
        raise ValueError("claimed coverage gap lacks a native separating holdout")
    if report["repository_adequacy"] != "UNRESOLVED":
        raise ValueError("finite samples improperly promoted repository adequacy")
    if (report["harmless_control"] != report["events"]["harmless-documentation"]["status"]
            or report["build_error_control"] != report["events"]["native-build-error"]["status"]):
        raise ValueError("reported controls contradict audited native stages")
    rejected = (directory / "rejected-expansion.txt").read_text()
    if "409" not in rejected or "review" not in rejected:
        raise ValueError("missing rejection of unreviewed coverage expansion")
    return {"status": "WARRANTED_BOUNDED", "history": integrity, "panels": panels,
            "equal_evidence_ci_comparator": "TIE", "comparisons": comparisons,
            "harmless_control": report["harmless_control"], "build_error_control": report["build_error_control"],
            "unreviewed_expansion": "REJECTED", "repository_adequacy": "UNRESOLVED",
            "boundary": "Read-only reclassification of retained native logs and verified producer history. Known seeded changes; not blinded, not a second native run, no measured review-time advantage or general completeness claim."}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--evidence", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    result = audit(args.evidence)
    with args.out.open("x") as stream:
        json.dump(result, stream, indent=2)
        stream.write("\n")
    print(json.dumps(result, indent=2))
