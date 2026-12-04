import json
import sqlite3
import subprocess
import sys
from contextlib import closing
from pathlib import Path

import pytest

from mathgraph_check.sqlite_counterexample import find

ALL = "SELECT name FROM entries WHERE eligible=1 AND score=(SELECT MAX(score) FROM entries WHERE eligible=1)"
ONE = "SELECT e.name FROM entries AS e WHERE e.eligible=1 ORDER BY e.score DESC LIMIT 1"


@pytest.fixture
def database(tmp_path):
    path = tmp_path / "example.sqlite"
    with closing(sqlite3.connect(path)) as db:
        db.executescript("""
            CREATE TABLE entries(name TEXT, score INTEGER, eligible INTEGER);
            INSERT INTO entries VALUES ('outside', 99, 0), ('first', 9, 1), ('next', 8, 1);
        """)
    return path


def cli(*args):
    run = subprocess.run(
        [
            sys.executable,
            "-m",
            "mathgraph_check.codex_hook",
            "counterexample",
            *map(str, args),
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    return run.returncode, json.loads(run.stdout)


def files(path):
    ref, cand = path / "ref.sql", path / "cand.sql"
    ref.write_text(ALL)
    cand.write_text(ONE)
    return ref, cand


def test_find_and_replay(database, tmp_path):
    original = database.read_bytes()
    ref, cand = files(tmp_path)
    receipt = tmp_path / "result.json"
    code, found = cli(
        "--database",
        database,
        "--reference",
        ref,
        "--candidate",
        cand,
        "--receipt",
        receipt,
    )
    assert code == 0 and found["status"] == "COUNTEREXAMPLE"
    assert found["baseline"]["reference"] == found["baseline"]["candidate"]
    assert found["edit"] == dict(table="entries", column="score", rowid=3, old=8, new=9)
    assert found["changed"]["reference"]["only_examples"] == [["next"]]
    assert found["changed"]["candidate"]["only_count"] == 0
    assert cli("--database", database, "--replay", receipt) == (
        0,
        {"status": "REPLAYED", "observation": found},
    )
    assert database.read_bytes() == original
    found["edit"]["old"] = 7
    receipt.write_text(json.dumps(found))
    code, replay = cli("--database", database, "--replay", receipt)
    assert code == 2 and replay["status"] == "UNKNOWN"


def test_snapshot_binds_even_unqueried_committed_wal_data(database, tmp_path):
    ref, cand = files(tmp_path)
    receipt = tmp_path / "result.json"
    with closing(sqlite3.connect(database)) as writer:
        writer.execute("PRAGMA journal_mode=WAL")
        writer.execute("CREATE TABLE other(x)")
        code, first = cli(
            "--database",
            database,
            "--reference",
            ref,
            "--candidate",
            cand,
            "--receipt",
            receipt,
        )
        assert code == 0
        writer.execute("INSERT INTO other VALUES(3)")
        writer.commit()
        assert cli("--database", database, "--replay", receipt)[0] == 2
        assert find(database, ALL, ONE)["edit"] == first["edit"]


def test_existing_difference_and_set_semantics(database):
    found = find(database, "SELECT 1 UNION ALL SELECT 1.0", "SELECT 2")
    assert found["status"] == "BASELINE_DIFFERENCE" and found["attempted_edits"] == 0
    assert found["baseline"]["reference"]["only_examples"] == [[1]]
    assert (
        find(database, "SELECT 1 UNION ALL SELECT 1.0", "SELECT 1")["status"]
        == "UNKNOWN"
    )


def test_same_scalar_reduction_keeps_all_ties(database):
    other = ALL.replace(
        "MAX(score) FROM entries WHERE eligible=1",
        "score FROM entries WHERE eligible=1 ORDER BY score DESC LIMIT 1",
    )
    result = find(database, ALL, other)
    assert result["status"] == "UNKNOWN" and result["attempted_edits"] == 1


@pytest.mark.parametrize(
    "ddl",
    [
        "CREATE UNIQUE INDEX iscore ON entries(score)",
        "CREATE TRIGGER reflect AFTER UPDATE ON entries BEGIN UPDATE entries SET eligible=0; END",
        "ALTER TABLE entries ADD COLUMN computed INT GENERATED ALWAYS AS (score + 1) VIRTUAL",
    ],
)
def test_avoid_structural_columns_and_indirect_changes(database, ddl):
    with closing(sqlite3.connect(database)) as db:
        db.execute(ddl)
    r = find(database, ALL, ONE)
    assert r["status"] == "UNKNOWN" and r["attempted_edits"] == 0


def test_explicit_key_and_rowid_alias(database):
    with closing(sqlite3.connect(database)) as db:
        db.execute("ALTER TABLE entries ADD COLUMN rowid TEXT")
    assert find(database, ALL, ONE)["edit"]["rowid"] == 3


def test_cli_keeps_input_files_and_refuses_writes(database, tmp_path):
    ref, cand = files(tmp_path)
    original = database.read_bytes()
    opts = ["--database", database, "--reference", ref, "--candidate", cand]
    assert cli(*opts, "--receipt", database)[0] == 2
    cand.write_text("DELETE FROM entries")
    assert cli(*opts)[0] == 2
    assert database.read_bytes() == original


def test_wall_clock_data_abstains(database):
    with pytest.raises(sqlite3.Error):
        find(database, "SELECT strftime('%S', 'now')", "SELECT 1")


def test_foreign_key_metric_is_ineligible(database):
    with closing(sqlite3.connect(database)) as db:
        db.executescript("""
            CREATE TABLE levels(score INTEGER PRIMARY KEY);
            CREATE TABLE linked(name TEXT, score INTEGER REFERENCES levels(score));
            INSERT INTO levels VALUES (5),(8);
            INSERT INTO linked VALUES ('a',5),('b',8);
        """)
    ref = "SELECT name FROM linked WHERE score=(SELECT MIN(score) FROM linked)"
    candidate = "SELECT name FROM linked ORDER BY score LIMIT 1"
    result = find(database, ref, candidate)
    assert result["status"] == "UNKNOWN" and result["attempted_edits"] == 0


def test_rejected_edit_is_rolled_back_before_next(database):
    with closing(sqlite3.connect(database)) as db:
        db.executescript("""
            CREATE TABLE ranks(name TEXT, score INTEGER CHECK(name!='second' OR score<10));
            INSERT INTO ranks VALUES ('first',10),('second',9),('third',8);
        """)
    ref = "SELECT name FROM ranks WHERE score=(SELECT MAX(score) FROM ranks)"
    ranked = "SELECT name FROM ranks ORDER BY score DESC LIMIT 1"
    result = find(database, ref, ranked)
    assert result["status"] == "COUNTEREXAMPLE" and result["attempted_edits"] == 2
    assert result["changed"]["reference"]["only_examples"] == [["third"]]
