"""Prepare two passing Git revisions whose clean merge breaks the consumer's claim."""

import json
import subprocess
from pathlib import Path


def prepare(repo):
    def git(*args):
        return subprocess.check_output(
            ["git", "-C", str(repo), *args], text=True
        ).strip()

    if (repo / ".git").exists():
        raise ValueError("use a disposable directory outside an existing checkout")
    git("init", "-q", "-b", "consumer-base")
    git("config", "user.email", "fixture@example.invalid")
    git("config", "user.name", "MathGraph consumer fixture")
    producer = repo / "producer.py"
    reader = repo / "reader.py"
    producer.write_text('sample = (12, "items")\n')
    reader.write_text(
        'def count(sample):\n    value, unit = sample\n    return value * 2 if unit == "pairs" else value\n'
    )
    declaration = repo / ".mathgraph/claim-dependencies.json"
    declaration.parent.mkdir()
    declaration.write_text(
        json.dumps(
            {
                "version": 1,
                "claims": {"count": "The sample contains twelve items"},
                "routes": [
                    {"conclusion": "count", "inputs": ["producer.py", "reader.py"]}
                ],
            }
        )
    )
    checker = repo / "witness"
    checker.write_text(
        "#!/usr/local/bin/python3\nimport json, sys\nfrom pathlib import Path\n"
        "sys.path.insert(0, str(Path.cwd()))\nfrom producer import sample\nfrom reader import count\n"
        "observed = count(sample)\nprint(json.dumps({'expected': 12, 'observed': observed}))\n"
        "sys.exit(int(observed != 12))\n"
    )
    checker.chmod(0o755)
    git("add", ".mathgraph", "witness", "reader.py", "producer.py")
    git("commit", "-qm", "Adopt the sample count")
    git("switch", "-qc", "consumer-proposal")
    reader.write_text(
        "def count(sample):\n    value, unit = sample\n    return value\n"
    )
    git("commit", "-qam", "Simplify the item reader")
    proposed = git("rev-parse", "HEAD")
    git("switch", "-q", "consumer-base")
    producer.write_text('sample = (6, "pairs")\n')
    git("commit", "-qam", "Express the same sample in pairs")
    base = git("rev-parse", "HEAD")
    git("merge", "--no-ff", "-qm", "Integrate proposal", proposed)
    merged = git("rev-parse", "HEAD")
    assert git("rev-parse", "HEAD^1") == base and git("rev-parse", "HEAD^2") == proposed
    return {"base": base, "proposed": proposed, "merged": merged}


if __name__ == "__main__":
    for key, value in prepare(Path.cwd()).items():
        print(f"{key}={value}")
