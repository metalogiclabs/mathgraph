"""Publish a verified L4YAML pilot verdict on the fork PR head."""
import base64
import json
import os
import time
from urllib.parse import urlencode
import urllib.request

REPO = "metalogiclabs/L4YAML"
BASE = "dc06ab96a78dea842e11b5f7caa2348013ea74fe"
WORKFLOW = ".github/workflows/mathgraph-key-identity.yml"
CLAIM = ".mathgraph/claims/python-mapping-key-identity.json"
APP_ID = 5308912
ROOT = "https://github.com/" + REPO
NAME = "MathGraph Check / historical sensitivity"


def api(path, method="GET", body=None):
    req = urllib.request.Request(
        "https://api.github.com/repos/" + REPO + path,
        method=method,
        headers={"Authorization": "Bearer " + (os.environ["PUBLIC_READ_TOKEN"] if path.startswith(("/actions/", "/contents/")) else os.environ["APP_TOKEN"]),
                 "Accept": "application/vnd.github+json", "Content-Type": "application/json"},
        data=None if body is None else json.dumps(body).encode(),
    )
    with urllib.request.urlopen(req, timeout=30) as response:
        return json.load(response)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def publish(number, run_id):
    pr = api(f"/pulls/{number}")
    head = pr["head"]["sha"]
    require(pr["state"] == "open" and pr["base"]["sha"] == BASE and
            (pr["head"]["repo"] or {}).get("full_name") == REPO, "outside frozen fork pilot")
    files = api(f"/pulls/{number}/files")
    require(pr["changed_files"] == 1 and len(files) == 1 and
            files[0]["filename"] == ".mathgraph/key-case.json" and
            files[0]["status"] == "modified", "trial requires a fixture-only change")
    run = api(f"/actions/runs/{run_id}")
    require(run["path"] == WORKFLOW and run["event"] == "pull_request" and
            run["head_sha"] == head and run["conclusion"] in ("success", "failure") and
            any(x["number"] == number and x["base"]["sha"] == BASE and
                x["head"]["sha"] == head for x in run["pull_requests"]),
            "no completed workflow for the current PR pair")
    jobs = api(f"/actions/runs/{run_id}/attempts/{run['run_attempt']}/jobs")["jobs"]
    measure = next(j for j in jobs if j["name"] == "measure")
    verdicts = [j["name"].removeprefix("Evidence ") for j in jobs
                if j["name"].startswith("Evidence ") and j["conclusion"] == "success"]
    require(len(verdicts) == 1 and verdicts[0] in ("WEAKENED", "RETAINED", "REPAIRED CASE FAILS", "UNKNOWN"),
            "unrecognized or absent verdict")
    verdict = verdicts[0]
    if verdict == "REPAIRED CASE FAILS":
        steps = {step["name"]: step["conclusion"] for step in measure["steps"]}
        require(run["conclusion"] == measure["conclusion"] == "failure" and
                steps.get("Run proposed test on repaired binding") == "failure" and
                steps.get("Compare historical sensitivity") == "success",
                "the ordinary failure must be confirmed by the completed comparison")
    elif verdict != "UNKNOWN":
        require(run["conclusion"] == "success" and measure["conclusion"] == "success" and
                all(any(step["name"] == name and step["conclusion"] == "success" for step in measure["steps"])
                    for name in ("Run proposed test on repaired binding", "Compare historical sensitivity")),
                "ordinary test and comparison must both finish")
    description = {
        "WEAKENED": "The proposed test passes on the historical binding that lost key identity. The previous test caught the defect. Both tests pass on the repaired binding.",
        "RETAINED": "Both tests detect the historical discrepancy and pass on the repaired binding.",
        "REPAIRED CASE FAILS": "The proposed fixture fails on the repaired binding. The base fixture still distinguishes the historical and repaired bindings.",
        "UNKNOWN": "The completed comparison did not establish sensitivity for this pair.",
    }[verdict]
    if verdict == "WEAKENED":
        def fixture(ref):
            data = api("/contents/.mathgraph/key-case.json?ref=" + ref)
            return json.loads(base64.b64decode(data["content"]))["key"]
        if fixture(BASE) == "a\x00b" and fixture(head) == "ab":
            description += " The second key changed from `a\\0b` to `ab`."
    summary = (description + "\n\n[Four measurements](" + measure["html_url"] + ") · "
               + f"[Claim]({ROOT}/blob/{BASE}/{CLAIM}) · [Claim history]({ROOT}/commits/{BASE}/{CLAIM}) · "
               + f"[Fixture change]({pr['html_url']}/files)\n\nBase `{BASE}` · Head `{head}`.")
    key = f"key-identity:{number}:{BASE}:{head}"
    checks = api(f"/commits/{head}/check-runs?app_id={APP_ID}&per_page=100")["check_runs"]
    prior = next((c for c in checks if c["external_id"] == key), None)
    payload = {"name": NAME, "external_id": key, "status": "completed", "conclusion": "neutral",
               "details_url": run["html_url"], "output": {"title": verdict + " · Python mapping key identity", "summary": summary}}
    current = api(f"/pulls/{number}")
    require(current["state"] == "open" and current["head"]["sha"] == head and
            current["base"]["sha"] == BASE, "PR superseded before publication")
    if prior and all(prior.get(k) == payload[k] for k in ("name", "status", "conclusion", "details_url")) and all(prior["output"].get(k) == v for k, v in payload["output"].items()):
        return "already published"
    saved = (api(f"/check-runs/{prior['id']}", "PATCH", payload) if prior else
             api("/check-runs", "POST", {**payload, "head_sha": head}))
    check = api(f"/check-runs/{saved['id']}")
    require(check["app"]["id"] == APP_ID and check["head_sha"] == head and
            check["output"]["summary"] == summary and check["output"]["title"] == payload["output"]["title"],
            "published check failed readback")
    print(verdict, check["html_url"], flush=True)
    return "published"


def pages(path, field=None):
    separator = "&" if "?" in path else "?"
    page = 1
    while True:
        response = api(f"{path}{separator}per_page=100&page={page}")
        items = response[field] if field else response
        yield from items
        if len(items) < 100:
            return
        page += 1


def discover():
    results = []
    for pr in pages("/pulls?state=open&base=pilot%2Fmathgraph-key-evidence"):
        if pr["base"]["sha"] != BASE or (pr["head"]["repo"] or {}).get("full_name") != REPO:
            continue
        number = pr["number"]
        changed = api(f"/pulls/{number}/files?per_page=2")
        if len(changed) != 1 or changed[0]["filename"] != ".mathgraph/key-case.json" or changed[0]["status"] != "modified":
            continue
        params = urlencode({"event": "pull_request", "head_sha": pr["head"]["sha"]})
        path = "/actions/workflows/mathgraph-key-identity.yml/runs?" + params
        for run in pages(path, "workflow_runs"):
            if not any(p["number"] == number and p["head"]["sha"] == pr["head"]["sha"] and
                       p["base"]["sha"] == BASE for p in run["pull_requests"]):
                continue
            # The newest matching run owns this head, including while being retried.
            if run["status"] == "completed" and run["conclusion"] in ("success", "failure"):
                try:
                    results.append(publish(number, run["id"]))
                except ValueError:
                    current = api(f"/pulls/{number}")
                    if current["state"] == "open" and current["head"]["sha"] == pr["head"]["sha"] and current["base"]["sha"] == BASE:
                        raise
            break
    return results


if __name__ == "__main__":
    minutes = int(os.environ.get("PILOT_WATCH_MINUTES", "0"))
    if not 0 <= minutes <= 40:
        raise ValueError("watch window exceeds token lifetime budget")
    deadline = time.monotonic() + minutes * 60
    while True:
        results = discover()
        print("Discovery", results, flush=True)
        if time.monotonic() >= deadline or "published" in results:
            break
        time.sleep(min(45, max(0, deadline - time.monotonic())))
