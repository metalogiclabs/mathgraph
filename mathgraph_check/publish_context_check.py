"""Rebuild a finite context report before using the existing MathGraph App transport."""
import argparse
import base64
import hashlib
import json
import os
from pathlib import Path
import re

from .casebook import parse
from .context_check import evaluate, markdown
from .publish_claim_impact import api, APP_ID
from .publish_nyx_check import readback_check

DIMENSIONS = {"prune_choices", "strict", "sort_signals", "custom_sort_signals", "local_sort_signals", "input_file"}
SUBJECT_REPOSITORIES = {"cantools/cantools", "metalogiclabs/cantools"}
CHECK_NAME = "MathGraph Check / Context distinctions"


def resolve_subject(number, head):
    if number <= 0 or not re.fullmatch(r"[a-f0-9]{40}", head):
        raise ValueError("exact owned PR identity required")
    repository = "metalogiclabs/mathgraph"
    pr = api(f"repos/{repository}/pulls/{number}")
    if (pr["state"] != "open" or pr["head"]["sha"] != head
            or pr["head"]["repo"]["full_name"] != repository
            or pr["base"]["repo"]["full_name"] != repository):
        raise ValueError("PR head or owned repository changed")
    file = api(f"repos/{repository}/contents/.mathgraph/context-subject.json?ref={head}")
    if file.get("encoding") != "base64":
        raise ValueError("PR does not declare the checked external subject")
    declaration = parse(base64.b64decode(file.get("content", "")))
    if (not isinstance(declaration, dict) or set(declaration) != {"schema", "repository", "revision"}
            or declaration["schema"] != "mathgraph.context-subject.v1"
            or not isinstance(declaration["repository"], str)
            or declaration["repository"] not in SUBJECT_REPOSITORIES
            or not isinstance(declaration["revision"], str)
            or not re.fullmatch(r"[a-f0-9]{40}", declaration["revision"])):
        raise ValueError("PR does not declare a supported exact external subject")
    return declaration


def validate(directory, revision, subject_repository="cantools/cantools"):
    raw = (directory / "observations.json").read_bytes()
    data = parse(raw)
    if subject_repository not in SUBJECT_REPOSITORIES or data.get("repository") != subject_repository:
        raise ValueError("unsupported collector subject")
    ids = [row.get("id") for row in data.get("dimensions", [])]
    if set(ids) != DIMENSIONS or len(ids) != len(DIMENSIONS):
        raise ValueError("collector omitted or changed the trusted dimension inventory")
    rebuilt = evaluate(raw, revision)
    if parse((directory / "report.json").read_bytes()) != rebuilt:
        raise ValueError("report differs from independently rebuilt raw observations")
    if parse((directory / "casebook.json").read_bytes()) != rebuilt["casebook"]:
        raise ValueError("casebook differs from the raw observations")
    return rebuilt


def payload(directory, revision, head, url, subject_repository="cantools/cantools"):
    if not re.fullmatch(r"[a-f0-9]{40}", head):
        raise ValueError("exact App check head required")
    report = validate(directory, revision, subject_repository)
    return {"name": CHECK_NAME, "head_sha": head, "status": "completed",
            # PASS is a finite observation, with independent owner review pending.
            "conclusion": "failure" if report["status"] == "FAIL" else "neutral",
            "details_url": url,
            "output": {"title": report["status"] + " · bounded context-preservation experiment",
                       "summary": markdown(report) + "\nThis check qualifies the transfer experiment on the separately pinned cantools subject. It does not assess every behavior of this PR.\n"}}


def publish(directory, revision, number, head, *, require_declaration=False, receipt=None, subject_repository="cantools/cantools"):
    # An owned PR can declare the pinned external dependency it asks Check to assess.
    # Never attach an external-subject result as a claim about all PR behavior.
    repository = "metalogiclabs/mathgraph"
    endpoint = f"repos/{repository}/pulls/{number}"
    if number <= 0:
        raise ValueError("positive PR number required")
    def current():
        pr = api(endpoint)
        return (pr["state"] == "open" and pr["head"]["sha"] == head
                and pr["head"]["repo"]["full_name"] == repository
                and pr["base"]["repo"]["full_name"] == repository)
    if not current():
        raise ValueError("PR head or owned repository changed")
    if require_declaration:
        expected = {"schema": "mathgraph.context-subject.v1", "repository": subject_repository, "revision": revision}
        if resolve_subject(number, head) != expected:
            raise ValueError("PR does not declare the exact checked external subject")
    url = f"https://github.com/{repository}/actions/runs/{os.environ['GITHUB_RUN_ID']}"
    body = payload(directory, revision, head, url, subject_repository)
    if not current():
        raise ValueError("PR changed before App publication")
    saved = api(f"repos/{repository}/check-runs", method="POST", body=body)
    check = readback_check(f"repos/{repository}/check-runs/{saved['id']}")
    if (any(check.get(key) != body[key] for key in ("name", "head_sha", "conclusion", "status"))
            or any(check.get("output", {}).get(key) != body["output"][key] for key in ("title", "summary"))
            or check["app"]["id"] != APP_ID):
        raise RuntimeError("App check identity or result readback mismatch")
    if receipt is not None:
        saved_receipt = {"schema": "mathgraph.context-publication.v1", "check_id": check["id"],
                         "app_id": check["app"]["id"], "head_sha": head, "subject_revision": revision,
                         "repository": repository, "subject_repository": subject_repository, "pr": number, "html_url": check["html_url"],
                         "conclusion": check["conclusion"], "title": check["output"]["title"],
                         "native_status": body["output"]["title"].split(" ")[0],
                         "summary": check["output"]["summary"],
                         "summary_sha256": hashlib.sha256(check["output"]["summary"].encode()).hexdigest(),
                         "subject_declaration_checked": require_declaration}
        with receipt.open("x") as target:
            json.dump(saved_receipt, target, indent=2)
            target.write("\n")
    return check["html_url"]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--directory", type=Path, required=True)
    parser.add_argument("--repository", default="cantools/cantools", choices=sorted(SUBJECT_REPOSITORIES))
    parser.add_argument("--revision", required=True)
    parser.add_argument("--head", required=True)
    parser.add_argument("--pr", required=True, type=int)
    parser.add_argument("--require-declaration", action="store_true")
    parser.add_argument("--receipt", type=Path)
    args = parser.parse_args()
    print(publish(args.directory, args.revision, args.pr, args.head,
                  require_declaration=args.require_declaration, receipt=args.receipt, subject_repository=args.repository))
