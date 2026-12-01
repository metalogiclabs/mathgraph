"""Publish a verified L4YAML pilot verdict on the fork PR head."""
import base64
import json
import os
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
            pr["head"]["repo"]["full_name"] == REPO, "outside frozen fork pilot")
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
    require(len(verdicts) == 1 and verdicts[0] in ("WEAKENED", "RETAINED", "UNKNOWN"),
            "unrecognized or absent verdict")
    verdict = verdicts[0]
    if verdict != "UNKNOWN":
        require(run["conclusion"] == "success" and measure["conclusion"] == "success" and
                all(any(step["name"] == name and step["conclusion"] == "success" for step in measure["steps"])
                    for name in ("Run proposed test on repaired binding", "Compare historical sensitivity")),
                "ordinary test and comparison must both finish")
    description = {
        "WEAKENED": "The proposed test passes on the historical binding that lost key identity. The previous test caught the defect. Both tests pass on the repaired binding.",
        "RETAINED": "Both tests detect the historical discrepancy and pass on the repaired binding.",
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
    saved = (api(f"/check-runs/{prior['id']}", "PATCH", payload) if prior else
             api("/check-runs", "POST", {**payload, "head_sha": head}))
    check = api(f"/check-runs/{saved['id']}")
    require(check["app"]["id"] == APP_ID and check["head_sha"] == head and
            check["output"]["summary"] == summary and check["output"]["title"] == payload["output"]["title"],
            "published check failed readback")
    print(verdict, check["html_url"])


if __name__ == "__main__":
    publish(int(os.environ["PILOT_PR"]), int(os.environ["PILOT_RUN"]))
