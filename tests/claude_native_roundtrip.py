"""Run Claude Code's real edit and feedback loop with a local Messages API fixture."""

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from codex_native_roundtrip import hooked_project


def run(cli):
    with tempfile.TemporaryDirectory() as tmp:
        directory = Path(tmp).resolve()
        root, state = directory / "project", directory / "state"
        hooked_project(root, state, directory / "checker")
        install = [
            sys.executable,
            "-I",
            "-m",
            "mathgraph_check.codex_hook",
            "install",
            "--state",
            str(state),
            "--agent",
            "claude",
        ]
        config = json.loads(subprocess.check_output(install))["path"]
        target = root / "position.txt"
        observations = []

        class Messages(BaseHTTPRequestHandler):
            def log_message(self, *_args):
                pass

            def do_POST(self):
                request = json.loads(
                    self.rfile.read(int(self.headers["content-length"]))
                )
                if self.path.split("?")[0].endswith("count_tokens"):
                    self.send_response(200)
                    self.end_headers()
                    self.wfile.write(b'{"input_tokens":100}')
                    return
                # Inspect only messages on requests carrying the fixture's editing tools.
                if not any(t.get("name") == "Edit" for t in request.get("tools", [])):
                    tool, args = None, {}
                else:
                    raw = json.dumps(request["messages"], ensure_ascii=False).replace(
                        '\\"', '"'
                    )
                    fail = '"second": "FAIL"' in raw and '"observed": "west"' in raw
                    passed = '"second": "PASS"' in raw and '"observed": "east"' in raw
                    value = target.read_text().strip()
                    observations.append(
                        {"file": value, "failure_visible": fail, "pass_visible": passed}
                    )
                    if len(observations) == 1:
                        tool, args = "Read", {"file_path": str(target)}
                    elif len(observations) == 2:
                        tool, args = (
                            "Edit",
                            {
                                "file_path": str(target),
                                "old_string": "east",
                                "new_string": "west",
                            },
                        )
                    elif len(observations) == 3 and value == "west" and fail:
                        tool, args = (
                            "Edit",
                            {
                                "file_path": str(target),
                                "old_string": "west",
                                "new_string": "east",
                            },
                        )
                    else:
                        tool, args = None, {}
                usage = {"input_tokens": 100, "output_tokens": 20}
                stop = "tool_use" if tool else "end_turn"
                block = (
                    {
                        "type": "tool_use",
                        "id": "tool_" + str(len(observations)),
                        "name": tool,
                        "input": args,
                    }
                    if tool
                    else {"type": "text", "text": "Done."}
                )
                msg = {
                    "id": "msg_fixture",
                    "type": "message",
                    "role": "assistant",
                    "model": request.get("model"),
                    "content": [block],
                    "usage": usage,
                    "stop_reason": stop,
                    "stop_sequence": None,
                }
                self.send_response(200)
                if not request.get("stream"):
                    self.send_header("content-type", "application/json")
                    self.end_headers()
                    self.wfile.write(json.dumps(msg).encode())
                    return
                self.send_header("content-type", "text/event-stream")
                self.end_headers()

                def emit(kind, **data):
                    self.wfile.write(
                        (
                            "event: "
                            + kind
                            + "\ndata: "
                            + json.dumps({"type": kind, **data})
                            + "\n\n"
                        ).encode()
                    )

                emit(
                    "message_start", message={**msg, "content": [], "stop_reason": None}
                )
                if tool:
                    emit(
                        "content_block_start",
                        index=0,
                        content_block={**block, "input": {}},
                    )
                    emit(
                        "content_block_delta",
                        index=0,
                        delta={
                            "type": "input_json_delta",
                            "partial_json": json.dumps(args),
                        },
                    )
                else:
                    emit(
                        "content_block_start",
                        index=0,
                        content_block={"type": "text", "text": ""},
                    )
                    emit(
                        "content_block_delta",
                        index=0,
                        delta={"type": "text_delta", "text": "Done."},
                    )
                emit("content_block_stop", index=0)
                emit(
                    "message_delta",
                    delta={"stop_reason": stop, "stop_sequence": None},
                    usage={"output_tokens": 20},
                )
                emit("message_stop")

        with ThreadingHTTPServer(("127.0.0.1", 0), Messages) as server:
            threading.Thread(target=server.serve_forever, daemon=True).start()
            env = {
                key: os.environ[key]
                for key in ("PATH", "HOME", "TMPDIR")
                if key in os.environ
            }
            env.update(
                CLAUDE_CONFIG_DIR=str(directory / "profile"),
                ANTHROPIC_BASE_URL=f"http://127.0.0.1:{server.server_port}",
                ANTHROPIC_API_KEY="loopback-fixture",
                CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC="1",
            )
            try:
                client = subprocess.run(
                    [
                        cli,
                        "-p",
                        "Run the editing fixture.",
                        "--model",
                        "claude-sonnet-4-5",
                        "--tools",
                        "Read,Edit",
                        "--allowedTools",
                        "Read,Edit",
                        "--settings",
                        config,
                        "--setting-sources",
                        "",
                        "--no-session-persistence",
                    ],
                    cwd=root,
                    env=env,
                    capture_output=True,
                    text=True,
                    timeout=90,
                    check=False,
                )
            finally:
                server.shutdown()
        if (
            client.returncode
            or len(observations) != 4
            or not observations[2]["failure_visible"]
            or not observations[3]["pass_visible"]
            or target.read_text().strip() != "east"
        ):
            raise RuntimeError(
                f"Claude round trip incomplete: {observations} {client.stdout[-400:]} {client.stderr[-400:]}"
            )
        return {
            "cli": subprocess.check_output([cli, "--version"], text=True).strip(),
            "provider": "scripted loopback Messages API",
            "observations": observations,
        }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cli", default=shutil.which("claude") or "claude")
    parser.add_argument("--receipt", type=Path, required=True)
    args = parser.parse_args()
    receipt = run(args.cli)
    args.receipt.write_text(json.dumps(receipt, indent=2) + "\n")
    print(json.dumps(receipt))
