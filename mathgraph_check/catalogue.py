"""Navigate candidate prompts to existing checks, workflows and pinned evidence.

This module does not execute a verifier, fetch evidence, assess deployment or
promote a prompt into an established detection family.
"""
from __future__ import annotations

import argparse
import hashlib
from importlib.resources import files
import json
from pathlib import Path, PurePosixPath
import re

from .casebook import parse

CATALOGUE_SHA256 = "f8fad3747ed2360fdf5528861bffb8d7c1188bd77af7ef9abd69a00cdac3144b"
REPOSITORY = "https://github.com/metalogiclabs/mathgraph"


def source_url(source):
    if not re.fullmatch(r"[0-9a-f]{40}", source["commit"]):
        raise ValueError("source reference must pin a complete Git commit")
    path = PurePosixPath(source["path"])
    if path.is_absolute() or ".." in path.parts or str(path) != source["path"]:
        raise ValueError("source reference must name a repository-relative path")
    return REPOSITORY + "/blob/" + source["commit"] + "/" + str(path)


def load():
    data = files("mathgraph_check").joinpath("data")
    raw = data.joinpath("failure-catalogue-r3.json").read_bytes()
    if hashlib.sha256(raw).hexdigest() != CATALOGUE_SHA256:
        raise ValueError("historical catalogue bytes changed")
    catalogue = parse(raw)
    links = parse(data.joinpath("catalogue-links.json").read_bytes())
    if (catalogue["revision"] != "2026-11-26-r3"
            or [x["id"] for x in catalogue["items"]] != list(range(1, 105))
            or any(x["lifecycle"] != "CANDIDATE_PROMPT" for x in catalogue["items"])
            or links["catalogue_sha256"] != CATALOGUE_SHA256):
        raise ValueError("catalogue identity or candidate boundary changed")
    names = set()
    for group in ("historical_profiles", "capabilities", "examples"):
        for record in links[group]:
            if record["id"] in names:
                raise ValueError("duplicate link identity")
            names.add(record["id"])
            ids = record["prompt_ids"]
            if not ids or len(set(ids)) != len(ids) or any(type(i) is not int or not 1 <= i <= 104 for i in ids):
                raise ValueError("invalid prompt reference")
            if not record["boundary"]:
                raise ValueError("link needs a verification boundary")
            for source in record.get("sources", []) + record.get("workflows", []) + ([record["source"]] if "source" in record else []):
                source_url(source)
            q = record.get("qualification")
            if q and (q["source_commit"] != record["source"]["commit"] or type(q["run_id"]) is not int):
                raise ValueError("qualification does not bind the linked source")
    mapped = {i for p in links["historical_profiles"] for i in p["prompt_ids"]}
    if len(mapped) != 17 or sum(p["fixed_cases"] for p in links["historical_profiles"]) != 54:
        raise ValueError("historical mapping roster changed")
    return catalogue, links


def navigate(prompt=None):
    if prompt is not None and (type(prompt) is not int or not 1 <= prompt <= 104):
        raise ValueError("prompt must be an integer from 1 through 104")
    catalogue, links = load()
    items = []
    for item in catalogue["items"]:
        if prompt is not None and item["id"] != prompt:
            continue
        row = dict(item)
        for group in ("historical_profiles", "capabilities", "examples"):
            row[group] = [record for record in links[group] if item["id"] in record["prompt_ids"]]
        row.update(full_family_coverage="UNESTABLISHED", current_requalification="NOT_RUN_BY_NAVIGATOR",
                   residual="Links identify finite examples or relevant machinery. All other mechanisms, inputs and intended-use adequacy remain unassessed.")
        items.append(row)
    return {"schema": "mathgraph.catalogue-navigation.v1", "catalogue_revision": catalogue["revision"],
            "catalogue_sha256": CATALOGUE_SHA256, "inventory_commit": links["inventory_commit"],
            "authority": "REFERENCE_INDEX_ONLY", "permission": "NO_ACTION_AUTHORIZED",
            "complete_failure_coverage": False, "deployment": "NOT_ASSESSED",
            "counts": {"candidate_prompts": 104, "returned_prompts": len(items),
                       "historical_finite_profiles": 5, "historical_profile_mapped_prompts": 17,
                       "historical_profile_unmapped_prompts": 87, "historical_fixed_cases_per_arm": 54,
                       "capability_records": len(links["capabilities"]), "bounded_example_records": len(links["examples"]),
                       "fully_covered_families": 0}, "items": items}


def markdown(report):
    lines = ["# MathGraph assurance catalogue", "", "104 candidate prompts; historical five-profile mappings remain 17 / 87.",
             "Reference navigation only. No whole-family coverage, current replay or deployment is established.", ""]
    for item in report["items"]:
        lines += [f"## {item['id']:03d} — {item['title']}", "", item["prompt"], "", "Status: CANDIDATE_PROMPT. Full-family coverage: UNESTABLISHED.", ""]
        for group, title in (("historical_profiles", "Historical finite profiles"), ("examples", "Bounded evidence"), ("capabilities", "Existing Check / Actions mechanisms")):
            lines += ["### " + title, ""]
            if not item[group]:
                lines += ["No connection recorded in this index.", ""]
            for record in item[group]:
                sources = record.get("sources", []) + ([record["source"]] if "source" in record else [])
                source = sources[0]
                lines += [f"- [{record['title']}]({source_url(source)}) — {record['boundary']}"]
                if "result" in record:
                    lines += ["  Recorded result: " + record["result"]]
                if "qualification" in record:
                    q = record["qualification"]
                    lines += [f"  [Pinned qualification]({REPOSITORY}/actions/runs/{q['run_id']}) — recorded {q['recorded_conclusion']}; not replayed here."]
                for workflow in record.get("workflows", []):
                    lines += [f"  [Workflow definition]({source_url(workflow)})"]
            lines.append("")
        lines += ["Residual: " + item["residual"], ""]
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prompt", type=int, help="stable catalogue ID, 1..104; omit to return every candidate")
    parser.add_argument("--format", choices=("json", "markdown"), default="json")
    parser.add_argument("--out", type=Path, help="new output file; existing files are never replaced")
    args = parser.parse_args(argv)
    try:
        report = navigate(args.prompt)
        result = markdown(report) if args.format == "markdown" else json.dumps(report, indent=2) + "\n"
        if args.out:
            with args.out.open("x") as stream:
                stream.write(result)
        else:
            print(result, end="")
        return 0
    except (OSError, ValueError) as error:
        print(json.dumps({"status": "UNKNOWN", "error": str(error)}))
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
