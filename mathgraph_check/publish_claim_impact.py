"""Publish the base-owned impact declaration on an open PR, using trusted controller code."""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import re
import subprocess

from .claim_impact import MANIFEST, RECHECK, UNKNOWN, compare, entries, git, markdown

CHECK_NAME = "MathGraph Check / claim dependency impact"
APP_ID = 5308912


def api(endpoint, *, body=None, method="GET", paginate=False):
    args = ["gh", "api", "--method", method, endpoint]
    if paginate:
        args += ["--paginate", "--slurp"]
    if body is not None:
        args += ["--input", "-"]
    raw = subprocess.check_output(args, input=json.dumps(body).encode() if body is not None else None)
    return json.loads(raw)


def publish(repository, number, expected_head, output):
    root = f"repos/{repository}"
    endpoint = f"{root}/pulls/{number}"
    pr = api(endpoint)
    base, head = pr["base"]["sha"], pr["head"]["sha"]

    def current(p):
        return (p["state"] == "open" and p["base"]["repo"]["full_name"] == repository
                and p["base"]["sha"] == base and p["head"]["sha"] == head)

    if not current(pr) or head != expected_head:
        return
    # Fetch objects only. The working tree and the running Python code stay on the controller.
    git("fetch", "--no-tags", "--depth=1", "origin", base)
    if not entries(base, [MANIFEST]):
        return
    unknown = None
    if pr["mergeable"] is False:
        unknown = "Resolve merge conflicts to compute the integrated dependency change."
    else:
        try:
            git("fetch", "--no-tags", "--depth=2", "origin", f"refs/pull/{number}/merge")
            merged, parent, topic = git("rev-list", "-1", "--parents", "FETCH_HEAD").decode().split()
            if (parent, topic) != (base, head):
                raise ValueError("Merge preview does not match the current base and head.")
            report = compare(base, merged)
        except (ValueError, subprocess.CalledProcessError) as error:
            unknown = "Could not compare the adopted declaration and the exact merge preview. See the workflow log."
            print(f"Impact unavailable: {error}", flush=True)
    if unknown:
        report = {"base": base, "head": head, "status": UNKNOWN, "reason": unknown}
        title, summary = UNKNOWN + " · claim dependency impact", unknown
    else:
        report["head"] = head
        count = sum(row["status"] == RECHECK for row in report["claims"])
        unknowns = sum(row["status"] == UNKNOWN for row in report["claims"])
        title = f"{count} of {len(report['claims'])} claims need rechecking"
        if unknowns:
            title += f" · {unknowns} unknown"
        summary = markdown(report)
    output.mkdir(parents=True, exist_ok=True)
    (output / f"pr-{number}.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    run_url = f"https://github.com/{repository}/actions/runs/{os.environ['GITHUB_RUN_ID']}"
    footer = f"\n\nPR head `{head}` · [Full comparison and JSON receipt]({run_url})."
    if len((summary + footer).encode()) > 64000:
        summary = summary.encode()[:62000].decode(errors="ignore").rsplit("\n", 1)[0] + "\n\nSee the receipt for all claims."
    summary += footer
    with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as target:
        print(summary, file=target)
    key = f"claim-impact:{number}:{base}:{head}"
    pages = api(f"{root}/commits/{head}/check-runs?app_id={APP_ID}&filter=all&per_page=100", paginate=True)
    prior = next((check for page in pages for check in page["check_runs"]
                  if check["external_id"] == key and check["app"]["id"] == APP_ID), None)
    if not current(api(endpoint)):
        return
    payload = {"name": CHECK_NAME, "external_id": key, "status": "completed", "conclusion": "neutral",
               "details_url": run_url, "output": {"title": title, "summary": summary}}
    if prior:
        endpoint = f"{root}/check-runs/{prior['id']}"
        saved = api(endpoint, method="PATCH", body=payload)
    else:
        saved = api(f"{root}/check-runs", method="POST", body={**payload, "head_sha": head})
    check = api(f"{root}/check-runs/{saved['id']}")
    if (check["app"]["id"] != APP_ID or check["head_sha"] != head or check["external_id"] != key
            or check["output"]["summary"] != summary or check["output"]["title"] != title):
        raise RuntimeError("Published check failed identity or output readback")
    print(check["html_url"], title, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("head")
    parser.add_argument("--pr", type=int)
    parser.add_argument("--output", type=Path, default=Path("claim-impact-receipts"))
    args = parser.parse_args()
    repository = os.environ["GITHUB_REPOSITORY"]
    if not re.fullmatch("[a-f0-9]{40}", args.head):
        parser.error("expected an exact GitHub commit SHA")
    if args.pr is None:
        pages = api(f"repos/{repository}/commits/{args.head}/pulls?per_page=100", paginate=True)
        numbers = [p["number"] for page in pages for p in page
                   if p["state"] == "open" and p["head"]["sha"] == args.head]
    else:
        numbers = [args.pr]
    for number in numbers:
        publish(repository, number, args.head, args.output)
