"""Dispatch the existing live Check from a reviewed default-branch request."""
import argparse
import json
from pathlib import Path
import re
import subprocess

from .casebook import parse
from .publish_context_check import resolve_subject


def plan(raw):
    request = parse(raw)
    if (not isinstance(request, dict)
            or set(request) != {"schema", "pr", "head", "request_id"}
            or request["schema"] != "mathgraph.context-live-request.v1"
            or type(request["pr"]) is not int or request["pr"] <= 0
            or not isinstance(request["head"], str) or not re.fullmatch(r"[a-f0-9]{40}", request["head"])
            or not isinstance(request["request_id"], str)
            or not re.fullmatch(r"[a-zA-Z0-9._-]{1,128}", request["request_id"])):
        raise ValueError("invalid exact live Check request")
    return request


def dispatch(raw):
    request = plan(raw)
    subject = resolve_subject(request["pr"], request["head"])
    subprocess.run(["gh", "workflow", "run", "check-context-distinction.yml", "--repo", "metalogiclabs/mathgraph",
                    "--ref", "main", "--json"],
                   input=json.dumps({"publish": "true", "pr": str(request["pr"]), "head": request["head"]}),
                   text=True, check=True)
    return {"request": request, "subject": subject, "dispatch": "ACCEPTED_BY_GITHUB_CLI",
            "boundary": "Dispatch acceptance is not native execution or App publication; verify the resulting run and check."}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--request", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(dispatch(args.request.read_bytes()), indent=2))
