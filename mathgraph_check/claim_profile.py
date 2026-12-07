"""Summarize a fixed claim inventory and recorded evidence, without executing it.

This is a read-only profile, not an evidence verifier or an owner-authentication
mechanism. Initially failed and unassessed claims remain in the denominator.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re

from .casebook import parse


def counts(rows):
    result = {"total": len(rows), "supported": 0, "failed": 0, "unknown": 0}
    for row in rows:
        result[{"PASS": "supported", "FAIL": "failed", "UNKNOWN": "unknown"}[row["status"]]] += 1
    n = result["total"]
    result["support_percent"] = 100 * result["supported"] / n if n else None
    result["assessment_percent"] = 100 * (result["supported"] + result["failed"]) / n if n else None
    return result


def profile(contract_raw, observation, *, revision, review=None):
    if not re.fullmatch(r"[a-f0-9]{40}|[a-f0-9]{64}", revision):
        raise ValueError("request a complete source revision")
    contract = parse(contract_raw)
    if not isinstance(contract, dict):
        raise ValueError("inventory must be an object")
    claims = contract.get("claims")
    if not isinstance(claims, dict) or any(not isinstance(k, str) or not k for k in claims):
        raise ValueError("inventory needs stable claim identifiers")
    for row in claims.values():
        if not isinstance(row, dict) or not isinstance(row.get("expectation"), str) or not row["expectation"].strip():
            raise ValueError("each claim needs an explicit expectation")
        if "critical" in row and type(row["critical"]) is not bool:
            raise ValueError("criticality must be an explicit Boolean")
    contract_sha = hashlib.sha256(contract_raw).hexdigest()
    if not isinstance(observation, dict) or not isinstance(observation.get("claims", {}), dict):
        raise ValueError("expected recorded claim observations")
    recorded = observation.get("claims", {})
    if not recorded.keys() <= claims.keys():
        raise ValueError("observation names claims outside this inventory")
    confirmed = set()
    if review is not None:
        if not isinstance(review, dict):
            raise ValueError("review must be an object")
        if review.get("contract_sha256") != contract_sha:
            raise ValueError("review names a different inventory")
        selected = review.get("confirmed_claims")
        if (not isinstance(selected, list) or not all(isinstance(x, str) for x in selected)
                or len(set(selected)) != len(selected) or not set(selected) <= claims.keys()
                or not isinstance(review.get("reviewer"), str) or not review["reviewer"].strip()
                or not isinstance(review.get("reference"), str) or not review["reference"].strip()):
            raise ValueError("review needs unique claim identifiers, a reviewer and a reference")
        confirmed = set(selected)
    applicable = observation.get("revision") == revision and observation.get("contract_sha256") == contract_sha
    rows = {}
    for cid, claim in claims.items():
        evidence = recorded.get(cid, {})
        if (not isinstance(evidence, dict) or not isinstance(evidence.get("status", "UNKNOWN"), str)
                or evidence.get("status", "UNKNOWN") not in {"PASS", "FAIL", "UNKNOWN"}):
            raise ValueError("invalid recorded evidence status")
        status = evidence.get("status", "UNKNOWN") if applicable else "UNKNOWN"
        reason = "" if applicable else "No matching source revision and inventory observation"
        if status != "UNKNOWN" and not all(isinstance(evidence.get(k), str) and evidence[k].strip()
                                            for k in ("method", "reference", "scope")):
            status, reason = "UNKNOWN", "Conclusive observation lacks a method, scope or evidence reference"
        rows[cid] = {"expectation": claim["expectation"], "status": status,
                     "review": "RECORDED_CONFIRMED" if cid in confirmed else "PENDING",
                     "method": evidence.get("method"), "reference": evidence.get("reference"),
                     "scope": evidence.get("scope"),
                     "reason": reason, "critical": claim.get("critical", False)}
    return {"schema": "mathgraph.claim-evidence-profile.v1", "contract_sha256": contract_sha,
            "requested_revision": revision, "recorded_revision": observation.get("revision"),
            "declared_boundary": contract.get("boundary"),
            "proposed_inventory": counts(list(rows.values())),
            "recorded_confirmed_inventory": counts([row for cid, row in rows.items() if cid in confirmed]),
            "pending_review": sorted(set(claims) - confirmed),
            "failed_claims": sorted(cid for cid, row in rows.items() if row["status"] == "FAIL"),
            "critical_failures": sorted(cid for cid, row in rows.items() if row["status"] == "FAIL" and row["critical"]),
            "claims": rows, "review": review,
            "boundary": "Counts of recorded support within this exact inventory and revision. Producer evidence and reviewer identity require external authentication. No execution, requirement completeness, correctness probability, owner intent or comparative utility is established."}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--contract", type=Path, required=True)
    parser.add_argument("--observation", type=Path, required=True)
    parser.add_argument("--revision", required=True)
    parser.add_argument("--review", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        result = profile(args.contract.read_bytes(), parse(args.observation.read_bytes()), revision=args.revision,
                         review=parse(args.review.read_bytes()) if args.review else None)
        with args.out.open("x") as stream:
            json.dump(result, stream, indent=2, allow_nan=False)
            stream.write("\n")
        return 0
    except (OSError, ValueError) as error:
        print(json.dumps({"status": "UNKNOWN", "reason": str(error)}))
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
