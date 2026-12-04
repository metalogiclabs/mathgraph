import json
import subprocess
from pathlib import Path


def reviewed_config(cli, project, expected_cmd):
    """Ask Codex for this exact fresh fixture hook's identity; trust only that definition."""
    trust_project = [
        "-c",
        "projects." + json.dumps(str(project)) + '.trust_level="trusted"',
    ]
    proc = subprocess.Popen(
        [cli, "app-server", *trust_project],
        cwd=project,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        text=True,
    )

    def call(num, method, params):
        proc.stdin.write(
            json.dumps({"id": num, "method": method, "params": params}) + "\n"
        )
        proc.stdin.flush()
        for line in proc.stdout:
            msg = json.loads(line)
            if msg.get("id") == num:
                if "error" in msg:
                    raise RuntimeError(msg["error"])
                return msg["result"]
        raise RuntimeError("Codex app-server exited before " + method)

    try:
        call(
            1,
            "initialize",
            {
                "clientInfo": {"name": "mathgraph-test", "version": "1"},
                "capabilities": {"experimentalApi": True},
            },
        )
        call(
            2,
            "config/value/write",
            {
                "keyPath": "projects." + json.dumps(str(project)) + ".trust_level",
                "mergeStrategy": "replace",
                "value": "trusted",
            },
        )
        info = call(3, "hooks/list", {"cwds": [str(project)]})
        rows = [h for group in info["data"] for h in group["hooks"]]
        candidates = [
            h
            for h in rows
            if h.get("command") == expected_cmd
            and h.get("eventName") == "postToolUse"
            and Path(h["sourcePath"]).resolve() == project / ".codex/hooks.json"
        ]
        if len(candidates) != 1:
            raise RuntimeError("expected one exact fixture hook: " + str(info)[:2500])
        selected = candidates[0]
        if not selected["enabled"] or selected["source"] != "project":
            raise RuntimeError("fixture hook disabled or from wrong source")
        call(
            4,
            "config/value/write",
            {
                "keyPath": "hooks.state."
                + json.dumps(selected["key"])
                + ".trusted_hash",
                "mergeStrategy": "replace",
                "value": selected["currentHash"],
            },
        )
        return trust_project
    finally:
        proc.terminate()
        proc.wait(timeout=10)
