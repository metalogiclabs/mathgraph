"""Build the identical, offline editing workspace from pinned sources."""

import ast
import json
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
MCAP = Path("robo_orchard_lab/dataset/experimental/mcap")


def assemble(lab, core, root):
    root.mkdir(parents=True)
    for file in ("discover.py", "test_public.py", "public.py"):
        shutil.copyfile(HERE / file, root / file)
    for file in ("reader.py", "messages.py"):
        target = root / MCAP / file
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(lab / MCAP / file, target)
    util = Path("robo_orchard_core/utils")
    (root / util).mkdir(parents=True)
    for file in (
        "config.py",
        "distributed.py",
        "logging.py",
        "patches.py",
        "registry.py",
    ):
        shutil.copyfile(core / util / file, root / util / file)
    for parent in (lab, core):
        target = root / ("LICENSE-" + parent.name)
        shutil.copyfile(parent / "LICENSE", target)
    file = lab / "tests/test_robo_orchard_lab/dataset/mcap/test_mcap_reader.py"
    src = file.read_text()
    cls = next(
        n
        for n in ast.parse(src).body
        if isinstance(n, ast.ClassDef) and n.name == "TestMakeIterMsgConfig"
    )
    (root / "upstream_range_tests.py").write_text(
        "from public import MakeIterMsgArgs, McapReader\n"
        + ast.get_source_segment(src, cls)
        + "\n"
    )

    before = {p.relative_to(root).as_posix() for p in root.rglob("*.py")}
    shutil.copyfile(HERE / "application.py", root / "application.py")
    after = {p.relative_to(root).as_posix() for p in root.rglob("*.py")}
    (root / "changed-modules.json").write_text(json.dumps(sorted(after - before)))


if __name__ == "__main__":
    assemble(*map(Path, sys.argv[1:]))
