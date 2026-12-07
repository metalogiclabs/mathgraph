#!/usr/bin/env python3
"""Run the actual Rust consumer; compiler/tool/transport errors remain UNKNOWN."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time


def main():
    root = Path.cwd()
    claim = sys.argv[1]
    if claim not in {"filtered-frame", "mixed-refusal", "homogeneous"}:
        raise ValueError("unknown claim")
    work = Path(os.environ["NYX_ASSURANCE_WORK"]).resolve()
    if work.is_relative_to(root):
        raise ValueError("generated work must be outside the consumer checkout")
    toolchain = json.loads((root / ".mathgraph/native/toolchain.json").read_text())
    for tool in ("rustc", "cargo"):
        actual = subprocess.check_output([tool, "--version", "--verbose"], text=True)
        if actual != toolchain[tool]:
            raise ValueError("native toolchain changed since adoption")
    log = work / "native-observations" / (str(time.time_ns()) + "-" + claim)
    log.parent.mkdir(exist_ok=True)
    command = ["cargo", "run", "--locked", "--quiet", "--manifest-path",
               str(root / ".mathgraph/native/Cargo.toml"), "--", claim, str(root)]
    # Cargo is invoked outside Nyx so its platform-specific .cargo settings do not apply.
    # No compiled evaluator or surrogate exporter is substituted for the Rust consumer.
    result = subprocess.run(command, cwd=work, capture_output=True, timeout=600)
    log.with_suffix(".stdout").write_bytes(result.stdout)
    log.with_suffix(".stderr").write_bytes(result.stderr)
    binary = Path(os.environ["CARGO_TARGET_DIR"]) / "debug/mathgraph-nyx-probe"
    log.with_suffix(".json").write_text(json.dumps({
        "command": command, "returncode": result.returncode,
        "binary_sha256": hashlib.sha256(binary.read_bytes()).hexdigest() if binary.exists() else None,
        "stdout_sha256": hashlib.sha256(result.stdout).hexdigest(),
        "stderr_sha256": hashlib.sha256(result.stderr).hexdigest(),
    }, indent=2) + "\n")
    if result.returncode not in (0, 1):
        sys.stderr.buffer.write(result.stderr[-6000:])
        return 2
    # Require a well-formed native observation; MathGraph checks exit/verdict consistency.
    value = json.loads(result.stdout)
    if set(value) != {"case", "expected", "observed"}:
        raise ValueError("malformed native observation")
    print(json.dumps(value, allow_nan=False))
    return result.returncode


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ValueError, KeyError, subprocess.SubprocessError) as exc:
        print(str(exc), file=sys.stderr)
        sys.exit(2)
