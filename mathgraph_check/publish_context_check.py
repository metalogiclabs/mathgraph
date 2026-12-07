"""Rebuild a finite context report before using the existing MathGraph App transport."""
import argparse
import json
import os
from pathlib import Path
import re

from .casebook import parse
from .context_check import evaluate, markdown
from .publish_claim_impact import api, APP_ID
from .publish_nyx_check import readback_check

DIMENSIONS = {"prune_choices", "strict", "sort_signals", "custom_sort_signals", "local_sort_signals", "input_file"}
CHECK_NAME = "MathGraph Check / Context distinctions"


def validate(directory, revision):
    raw = (directory / "observations.json").read_bytes()
    data = parse(raw)
    if data.get("repository") != "cantools/cantools":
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


def payload(directory, revision, head, url):
    if not re.fullmatch(r"[a-f0-9]{40}", head):
        raise ValueError("exact App check head required")
    report = validate(directory, revision)
    return {"name": CHECK_NAME, "head_sha": head, "status": "completed",
            # PASS is a finite observation, with independent owner review pending.
            "conclusion": "failure" if report["status"] == "FAIL" else "neutral",
            "details_url": url,
            "output": {"title": report["status"] + " · bounded context-preservation experiment",
                       "summary": markdown(report) + "\nThis check qualifies the transfer experiment on the separately pinned cantools subject. It does not assess every behavior of this PR.\n"}}


def publish(directory, revision, number, head):
    # This qualification publishes only on our own Check implementation PR.
    # Adding an external App repository requires its own installation and rollout.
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
    url = f"https://github.com/{repository}/actions/runs/{os.environ['GITHUB_RUN_ID']}"
    body = payload(directory, revision, head, url)
    if not current():
        raise ValueError("PR changed before App publication")
    saved = api(f"repos/{repository}/check-runs", method="POST", body=body)
    check = readback_check(f"repos/{repository}/check-runs/{saved['id']}")
    if (any(check.get(key) != body[key] for key in ("name", "head_sha", "conclusion", "status"))
            or any(check.get("output", {}).get(key) != body["output"][key] for key in ("title", "summary"))
            or check["app"]["id"] != APP_ID):
        raise RuntimeError("App check identity or result readback mismatch")
    return check["html_url"]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--directory", type=Path, required=True)
    parser.add_argument("--revision", required=True)
    parser.add_argument("--head", required=True)
    parser.add_argument("--pr", required=True, type=int)
    args = parser.parse_args()
    print(publish(args.directory, args.revision, args.pr, args.head))
