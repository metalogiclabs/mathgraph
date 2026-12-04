"""Find a finite SQLite counterexample to equality of two result-row sets."""

import hashlib
import json
import math
import os
import sqlite3
import tempfile
import time
from contextlib import closing
from functools import lru_cache
from pathlib import Path

from .codex_hook import dump

VERSION = "mathgraph.sqlite-counterexample.v1"
MAX_EDITS = 8
MAX_ROWS = 100_000
ALLOWED_FUNCTIONS = {
    "abs",
    "avg",
    "cast",
    "coalesce",
    "count",
    "dense_rank",
    "glob",
    "ifnull",
    "instr",
    "length",
    "like",
    "lower",
    "ltrim",
    "max",
    "min",
    "nullif",
    "rank",
    "replace",
    "round",
    "rtrim",
    "strftime",
    "substr",
    "substring",
    "sum",
    "total",
    "trim",
    "typeof",
    "upper",
}


def quote(name):
    return '"' + name.replace('"', '""') + '"'


def select(db, sql, tables):
    def authorize(action, first, second, database, source):
        allowed = (
            action == sqlite3.SQLITE_SELECT
            or (
                action == sqlite3.SQLITE_READ
                and database in ("main", None)
                and first in tables
            )
            or (action == sqlite3.SQLITE_FUNCTION and second in ALLOWED_FUNCTIONS)
        )
        return sqlite3.SQLITE_OK if allowed else sqlite3.SQLITE_DENY

    deadline = time.monotonic() + 10
    db.set_authorizer(authorize)
    db.set_progress_handler(lambda: int(time.monotonic() > deadline), 1000)
    try:
        rows = db.execute(sql).fetchmany(MAX_ROWS + 1)
        if len(rows) > MAX_ROWS:
            raise ValueError("query exceeded the row budget")
        return rows
    finally:
        db.set_authorizer(None)
        db.set_progress_handler(None, 0)


def row_key(row):
    # SQLite returns INTEGER and REAL values that can compare equal. Encode them
    # canonically. A tagged blob cannot collide with any SQLite scalar.
    values = []
    for value in row:
        if isinstance(value, bytes):
            value = {"blob_hex": value.hex()}
        elif isinstance(value, float):
            if not math.isfinite(value):
                raise ValueError("non-finite result")
            if value.is_integer():
                value = int(value)
        values.append(value)
    return dump(values)


def compare(db, queries, tables):
    left, right = ({row_key(r) for r in select(db, sql, tables)} for sql in queries)
    result = {}
    for name, rows, other in (("reference", left, right), ("candidate", right, left)):
        only = sorted(rows - other)
        result[name] = {
            "rows": len(rows),
            "sha256": hashlib.sha256(dump(sorted(rows)).encode()).hexdigest(),
            "only_count": len(only),
            "only_examples": [json.loads(row) for row in only[:8]],
        }
    return result


def schema(db):
    columns = {}
    editable = {}
    foreign_keys = set()
    for table, kind, without_rowid in db.execute(
        """SELECT name,type,wr FROM pragma_table_list WHERE schema='main'"""
    ):
        if kind != "table" or table.lower().startswith("sqlite_"):
            continue
        info = db.execute(
            "SELECT name,type,pk,hidden FROM pragma_table_xinfo(?)", (table,)
        ).fetchall()
        names = {c.lower(): c for c, *_ in info}
        columns[table.lower()] = (table, names)
        for parent, child_col, parent_col in db.execute(
            'SELECT "table","from","to" FROM pragma_foreign_key_list(?)', (table,)
        ):
            foreign_keys.add((table.lower(), child_col.lower()))
            if parent_col:
                foreign_keys.add((parent.lower(), parent_col.lower()))
        triggered = db.execute(
            "SELECT 1 FROM sqlite_schema WHERE type='trigger' AND tbl_name=? COLLATE NOCASE",
            (table,),
        ).fetchone()
        if without_rowid or triggered or any(hidden for _, _, _, hidden in info):
            continue
        rid = next((n for n in ("rowid", "_rowid_", "oid") if n not in names), None)
        if rid is None:
            continue
        unique = set()
        for (index,) in db.execute(
            'SELECT name FROM pragma_index_list(?) WHERE "unique"', (table,)
        ):
            unique.update(
                r[0]
                for r in db.execute("SELECT name FROM pragma_index_info(?)", (index,))
            )
        for col, typ, pk, _ in info:
            if pk or col in unique or None in unique:
                continue
            if any(
                s in typ.upper() for s in ("INT", "REAL", "FLOA", "DOUB", "NUM", "DEC")
            ):
                editable[table.lower(), col.lower()] = (table, col, rid)
    for key in foreign_keys:
        editable.pop(key, None)
    return columns, editable


def routes(tree, columns, editable):
    from sqlglot import exp
    from sqlglot.optimizer.scope import traverse_scope

    extrema, ordered = set(), {}
    for scope in traverse_scope(tree):
        node = scope.expression
        if not isinstance(node, exp.Select):
            continue
        sources = scope.selected_sources
        if any(
            not isinstance(src, exp.Table) or src.name.lower() not in columns
            for _, src in sources.values()
        ):
            continue

        def owners(col):
            return [
                (alias, src.name.lower())
                for alias, (_, src) in sources.items()
                if (not col.table or alias.lower() == col.table.lower())
                and col.name.lower() in columns[src.name.lower()][1]
            ]

        def resolve(col):
            if not isinstance(col, exp.Column):
                return None
            matches = owners(col)
            if len(matches) == 1:
                alias, name = matches[0]
                target = editable.get((name, col.name.lower()))
                if target:
                    return alias, target
            return None

        for agg in scope.find_all(exp.Min, exp.Max):
            found = resolve(agg.this)
            if found and not agg.expressions:
                extrema.add((found[1], isinstance(agg, exp.Max)))
        order = node.args.get("order")
        if (
            not order
            or not node.args.get("limit")
            or any(
                node.args.get(k)
                for k in ("group", "having", "qualify", "offset", "with", "windows")
            )
        ):
            continue
        term = order.expressions[0]
        found = resolve(term.this)
        if not found or (
            scope.is_correlated_subquery
            and any(len(owners(col)) != 1 for col in scope.external_columns)
        ):
            continue
        alias, target = found
        cohort = node.copy()
        cohort.set(
            "expressions",
            [
                exp.column(target[2], table=alias, quoted=True),
                exp.column(target[1], table=alias, quoted=True),
            ],
        )
        for key in ("order", "limit", "distinct"):
            cohort.set(key, None)
        ordered[target, bool(term.args.get("desc"))] = cohort.sql(dialect="sqlite")
    return extrema, ordered


def find_on_copy(db, queries, snapshot):
    import sqlglot
    from sqlglot import exp

    trees = []
    for sql in queries:
        statements = sqlglot.parse(sql, read="sqlite")
        if len(statements) != 1 or not isinstance(statements[0], exp.Query):
            raise ValueError("supply one read-only SELECT query per file")
        tree = statements[0]
        trees.append(tree)
    columns, editable = schema(db)
    tables = {table for table, _ in columns.values()}
    baseline = compare(db, queries, tables)
    receipt = dict(
        version=VERSION,
        snapshot_sha256=snapshot,
        sqlite_version=sqlite3.sqlite_version,
        comparison="distinct unordered rows",
        reference_sql=queries[0],
        candidate_sql=queries[1],
        baseline=baseline,
        attempted_edits=0,
    )
    if baseline["reference"]["only_count"] or baseline["candidate"]["only_count"]:
        return dict(receipt, status="BASELINE_DIFFERENCE")
    left, right = (routes(tree, columns, editable) for tree in trees)
    matches = [
        (key, sql)
        for extremes, orders in ((left[0], right[1]), (right[0], left[1]))
        for key, sql in orders.items()
        if key in extremes
    ]
    if not matches:
        return dict(
            receipt,
            status="UNKNOWN",
            reason="no supported extrema and ordered-limit pair",
        )
    ((table, col, rid), desc), cohort = sorted(matches)[0]
    rows = select(db, cohort, tables)
    numeric = {
        rowid: val for rowid, val in rows if rowid is not None and val is not None
    }
    if any(
        not isinstance(v, (int, float)) or not math.isfinite(v)
        for v in numeric.values()
    ):
        return dict(
            receipt,
            status="UNKNOWN",
            reason="cohort contains a nonnumeric ranking value",
        )
    ordered = sorted(numeric.items(), key=lambda r: (-r[1] if desc else r[1], r[0]))
    if ordered:
        extreme = ordered[0][1]
        candidates = [(i, v) for i, v in ordered if v != extreme][:MAX_EDITS]
        for rowid, old in candidates:
            receipt["attempted_edits"] += 1
            db.execute("SAVEPOINT trial")
            try:
                before_changes = db.total_changes
                table_sql, col_sql, rid_sql = map(quote, (table, col, rid))
                db.execute(
                    f"UPDATE {table_sql} SET {col_sql}=? WHERE {rid_sql}=? AND {col_sql} IS ?",
                    (extreme, rowid, old),
                )
                observed = db.execute(
                    f"SELECT {col_sql} FROM {table_sql} WHERE {rid_sql}=?", (rowid,)
                ).fetchone()
                if db.total_changes != before_changes + 1 or observed != (extreme,):
                    raise ValueError("could not verify exactly one changed cell")
                after = compare(db, queries, tables)
                if after["reference"]["only_count"] or after["candidate"]["only_count"]:
                    return dict(
                        receipt,
                        status="COUNTEREXAMPLE",
                        changed=after,
                        edit=dict(
                            table=table, column=col, rowid=rowid, old=old, new=extreme
                        ),
                    )
            except sqlite3.IntegrityError:
                pass  # An edit rejected by SQLite is not a witness.
            finally:
                db.execute("ROLLBACK TO trial")
                db.execute("RELEASE trial")
    return dict(
        receipt,
        status="UNKNOWN",
        reason="no distinguishing edit within the search budget",
    )


def find(database, reference, candidate):
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory) / "snapshot.sqlite"
        with closing(sqlite3.connect(path)) as db:
            with closing(
                sqlite3.connect(database.resolve().as_uri() + "?mode=ro", uri=True)
            ) as src:
                src.backup(db)
            with path.open("rb") as stream:
                digest = hashlib.sha256()
                for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                    digest.update(chunk)
            if sqlite3.sqlite_version_info < (3, 37):
                raise ValueError("SQLite 3.37 or later is required")
            db.execute("PRAGMA trusted_schema=OFF")
            db.execute("PRAGMA foreign_keys=ON")
            # SQLite also accepts 'now' in a date column. Restrict strftime at
            # execution time so the passage of time cannot manufacture a witness.
            with closing(sqlite3.connect(":memory:")) as dates:

                @lru_cache(maxsize=1024)
                def fixed_strftime(fmt, value):
                    if isinstance(value, str) and value.lower() == "now":
                        raise ValueError(
                            "wall-clock date outside the comparison contract"
                        )
                    return dates.execute(
                        "SELECT strftime(?, ?)", (fmt, value)
                    ).fetchone()[0]

                def date_function(*args):
                    if len(args) != 2:
                        raise ValueError(
                            "strftime requires a fixed date and no modifiers"
                        )
                    return fixed_strftime(*args)

                db.create_function("strftime", -1, date_function, deterministic=True)
                return find_on_copy(db, (reference, candidate), digest.hexdigest())


def command(args):
    try:
        import sqlglot
    except ImportError:
        raise ValueError(
            "install MathGraph with the sqlite extra: pip install 'mathgraph[sqlite]'"
        )
    try:
        if args.replay:
            record = json.loads(args.replay.read_text(encoding="utf-8"))
            if record["version"] != VERSION or record["status"] not in (
                "COUNTEREXAMPLE",
                "BASELINE_DIFFERENCE",
            ):
                raise ValueError("a v1 difference receipt is required")
            result = find(
                args.database, record["reference_sql"], record["candidate_sql"]
            )
            if dump(result) != dump(record):
                raise ValueError(
                    "receipt did not reproduce on this snapshot and SQLite runtime"
                )
            return {"status": "REPLAYED", "observation": result}
        result = find(
            args.database,
            args.reference.read_text(encoding="utf-8"),
            args.candidate.read_text(encoding="utf-8"),
        )
        if args.receipt:
            with tempfile.NamedTemporaryFile(
                dir=args.receipt.parent, mode="w", encoding="utf-8"
            ) as stream:
                stream.write(dump(result) + "\n")
                stream.flush()
                os.fsync(stream.fileno())
                # Publish only a complete receipt and never overwrite a source or a prior result.
                os.link(stream.name, args.receipt)
        return result
    except (sqlite3.Error, sqlglot.errors.SqlglotError) as err:
        raise ValueError(str(err)) from err
