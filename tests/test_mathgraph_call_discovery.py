import json
import os
import py_compile
from pathlib import Path
import subprocess
import sys

import pytest

from mathgraph_check import codex_hook as hook


def command(*args, cwd, stdin=None):
    return subprocess.run(
        args, cwd=cwd, input=stdin, text=True, capture_output=True, timeout=15
    )


def generate(root, witness):
    return command(
        sys.executable,
        "-m",
        "mathgraph_check.codex_hook",
        "discover",
        "--root",
        str(root),
        "--source-root",
        "src",
        "--function",
        "sample:windows",
        "--claim",
        "windows",
        "--out",
        str(witness),
        cwd=Path(__file__).resolve().parents[1],
    )


def test_generated_witness_through_ordinary_replay_and_adoption(tmp_path):
    root = tmp_path / "project"
    src = root / "src"
    src.mkdir(parents=True)
    source = src / "sample.py"
    reference = (
        "def windows(seq, count=3):\n"
        '    """>>> list(windows([7, 4], 3))\n    [(7, 4, None)]\n    """\n'
        "    return iter([tuple(seq + [None] * (count - len(seq)))])\n"
    )
    source.write_text(reference)
    witness = tmp_path / "witness"
    made = generate(root, witness)
    assert made.returncode == 0, made.stdout + made.stderr
    assert json.loads(made.stdout)["cases"] >= 3
    original = witness.read_bytes()
    assert generate(root, witness).returncode == 2
    assert witness.read_bytes() == original
    book = root / "cases.json"
    book.write_text(
        command(sys.executable, str(witness), "--casebook", cwd=root).stdout
    )
    manifest = root / hook.MANIFEST
    manifest.parent.mkdir()
    manifest.write_text(
        json.dumps(
            {
                "version": 1,
                "claims": {"windows": "Returns a padded iterator"},
                "routes": [{"conclusion": "windows", "inputs": ["src/sample.py"]}],
            }
        )
    )
    state = tmp_path / "state"
    hook.adopt(root, state, witness, 5, casebook=book)
    for candidate in (
        reference.replace("return iter([", "return (["),
        reference.replace("windows(seq,", "windows(items,")
        .replace("seq +", "items +")
        .replace("len(seq)", "len(items)"),
    ):
        source.write_text(candidate)
        result = command(sys.executable, str(witness), cwd=root)
        assert result.returncode == 1, result.stderr
        receipt = hook.inspect_edit(
            state, hook.event_for_command(state, "editor", "Replay"), replay=True
        )
        assert hook.replay_status(receipt) == 1
        assert receipt["results"]["windows"]["casebook"]["failures"]
    source.write_text(reference)
    assert command(sys.executable, str(witness), cwd=root).returncode == 0


@pytest.mark.parametrize(
    "doc,body",
    [
        ("windows(lambda x: x)", "return callback(2)"),
        ("windows(1)", "return float('nan')"),
        ("windows(1)", "return iter(range(101))"),
    ],
)
def test_discovery_abstains_when_no_repeatable_supported_call(tmp_path, doc, body):
    src = tmp_path / "src"
    src.mkdir()
    (src / "sample.py").write_text(
        'def windows(callback):\n    """>>> ' + doc + '\n    """\n    ' + body + "\n"
    )
    witness = tmp_path / "witness"
    result = generate(tmp_path, witness)
    assert result.returncode == 2
    assert json.loads(result.stdout)["status"] == "UNKNOWN"
    assert not witness.exists()


def test_replay_observes_same_size_edits_with_the_original_timestamp(tmp_path):
    src = tmp_path / "src"
    src.mkdir()
    source = src / "sample.py"
    old = 'def windows(x):\n    """>>> windows(2)\n    3\n    """\n    return x + 1\n'
    source.write_text(old)
    stamp = source.stat()
    py_compile.compile(
        str(source),
        doraise=True,
        invalidation_mode=py_compile.PycInvalidationMode.TIMESTAMP,
    )
    witness = tmp_path / "witness"
    assert generate(tmp_path, witness).returncode == 0
    source.write_text(old.replace("x + 1", "x - 1"))
    os.utime(source, ns=(stamp.st_atime_ns, stamp.st_mtime_ns))
    result = command(sys.executable, str(witness), cwd=tmp_path)
    assert result.returncode == 1


def test_return_types_and_optional_callback_remain_observable(tmp_path):
    src = tmp_path / "src"
    src.mkdir()
    module = src / "sample.py"
    module.write_text(
        "def windows(values, callback=None):\n"
        '    """>>> windows([1], lambda x: x)\n    """\n'
        '    return {"first": (-0.0, values), "second": True}\n'
    )
    witness = tmp_path / "witness"
    assert generate(tmp_path, witness).returncode == 0
    book = json.loads(
        command(sys.executable, str(witness), "--casebook", cwd=tmp_path).stdout
    )
    examples = list(book["claims"]["windows"].values())
    assert any(c["input"] == {"args": [[1]], "kwargs": {}} for c in examples)
    expected = examples[0]["expected"]["returned"]
    assert expected == {
        "dict": [
            ["first", {"tuple": [{"float_hex": "-0x0.0p+0"}, {"list": [1]}]}],
            ["second", True],
        ]
    }
    module.write_text(module.read_text().replace("-0.0", "0.0"))
    assert command(sys.executable, str(witness), cwd=tmp_path).returncode == 1
