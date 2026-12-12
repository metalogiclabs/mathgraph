"""Local reviewed task contracts. Catalogue links are questions, never verdicts."""

from . import catalogue
from .assurance_history import identifier
from .casebook import needs_retry, parse


def load(raw, labels):
    doc = parse(raw)
    if (not isinstance(doc, dict) or set(doc) != {"version", "objective", "claims"}
            or type(doc["version"]) is not int or doc["version"] != 1):
        raise ValueError("expected a version 1 task contract")
    if not isinstance(doc["objective"], str) or not 1 <= len(doc["objective"].strip()) <= 500:
        raise ValueError("expected a short task objective")
    claims = doc["claims"]
    if not isinstance(claims, dict) or claims.keys() != labels.keys():
        raise ValueError("assign every declared claim exactly once")
    prompts = {p["id"]: p["title"] for p in catalogue.load()[0]["items"]}
    linked = set()
    for name, row in claims.items():
        if (not isinstance(row, dict) or set(row) != {"role", "prompts", "action"}
                or row["role"] not in ("preserve", "achieve")
                or not isinstance(row["action"], str) or not 1 <= len(row["action"].strip()) <= 240):
            raise ValueError("invalid role or action for " + name)
        ids = row["prompts"]
        if (not isinstance(ids, list) or not ids
                or any(type(i) is not int or i not in prompts for i in ids)
                or len(set(ids)) != len(ids)):
            raise ValueError("expected unique catalogue IDs for " + name)
        linked.update(ids)
    if {v["role"] for v in claims.values()} != {"preserve", "achieve"}:
        raise ValueError("require both preservation and achievement")
    return {**doc, "catalogue_sha256": catalogue.CATALOGUE_SHA256,
            "linked_questions": {str(i): prompts[i] for i in sorted(linked)},
            "unassessed": sorted(prompts.keys() - linked)}


def verify_baseline(task, baseline):
    for cid, claim in task["claims"].items():
        required = "PASS" if claim["role"] == "preserve" else "FAIL"
        if needs_retry(baseline[cid]) or baseline[cid]["status"] != required:
            raise ValueError(f"{cid} requires a reproduced {required} at task enrollment")


def summarize(task, results):
    claims = task["claims"]
    statuses = {k: "UNKNOWN" if k not in results or needs_retry(results[k])
                else results[k]["status"] for k in claims}
    outstanding = sorted((k for k in claims if statuses[k] != "PASS"),
                         key=lambda k: (statuses[k] != "UNKNOWN", claims[k]["role"] != "preserve", k))
    summary = {"objective": task["objective"], "open": outstanding,
               "scope": "reviewed checks only", "unassessed_prompts": len(task["unassessed"])}
    if not outstanding:
        return {**summary, "status": "READY_FOR_REVIEW",
                "next": "Independently verify the exact revision and review unmet requirements."}
    first = outstanding[0]
    item = claims[first]
    action = ("Obtain fresh evidence before changing the implementation."
              if statuses[first] == "UNKNOWN" else item["action"])
    return {**summary, "status": "UNKNOWN" if statuses[first] == "UNKNOWN" else "OPEN",
            "claim": first, "role": item["role"], "prompts": item["prompts"], "next": action}


def withdrawal(config, rows):
    """Compare consecutive full replays, never editing or reverting the subject."""
    if "task" not in config or len(rows) < 4:
        raise ValueError("need four full task replays in one session")
    series = rows[-4:]
    base = identifier(config["inputs"])
    original = config["baseline"]
    receipts = [row["receipt"] for row in series]
    for row, receipt in zip(series, receipts):
        if (row["kind"] != "Replay" or receipt["adoption"] != config["id"]
                or not receipt.get("snapshot") or receipt.get("results", {}).keys() != original.keys()):
            raise ValueError("incomplete or mixed task replays")
    a, b, c, d = receipts
    if (a["snapshot"] != base or c["snapshot"] != base or b["snapshot"] == base
            or b["snapshot"] != d["snapshot"]
            or any(identifier(r["results"]) != identifier(original) for r in (a, c))
            or identifier(b["results"]) != identifier(d["results"])
            or any(v["status"] != "PASS" for v in d["results"].values())):
        raise ValueError("expected exact original, repaired, withdrawn and restored observations")
    return {"status": "WITHDRAWAL_REPRODUCED", "adoption": config["id"],
            "scope": "declared inputs and local observations only",
            "snapshot": d["snapshot"], "entries": [row["id"] for row in series]}


def plan(root, paths, repository, revision, contract):
    """Keep documentation candidates and reviewed links distinct in a single inventory."""
    from .claim_discovery import discover
    from .claim_impact import MANIFEST, read_routes

    raw = (root / MANIFEST).read_bytes()
    labels, _ = read_routes(raw)
    reviewed = load(contract.read_bytes(), labels)
    review = discover(root, paths, repository=repository, revision=revision, adopted=labels)
    review["objective"] = reviewed["objective"]
    review["catalogue_sha256"] = reviewed["catalogue_sha256"]
    review["contract_id"] = identifier(reviewed)
    review["manifest"] = parse(raw)
    review["questions"] = []
    for question in catalogue.load()[0]["items"]:
        linked = sorted(k for k, v in reviewed["claims"].items() if question["id"] in v["prompts"])
        review["questions"].append({
            "id": question["id"], "title": question["title"], "prompt": question["prompt"],
            "linked_claims": linked, "status": "LINKED_FOR_REVIEW" if linked else "UNASSESSED",
        })
    return review
