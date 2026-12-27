"""Audit public workbook identity coverage; no propulsion performance ranking."""
import json
import re
import sys
from collections import Counter
from pathlib import Path
from openpyxl import load_workbook

RUN_LABELS = {"run", "runnumber", "runnum", "runno", "runid"}
POINT_LABELS = {"point", "pointnumber", "pointnum", "pointno", "pointid", "testpoint",
                "testpointnumber", "testpointno", "pt", "ptnum", "ptno"}


def norm(value):
    return re.sub(r"[^a-z0-9]", "", str(value).casefold()) if value is not None else ""


def key(value):
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, int):
        return str(value)
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    s = str(value).strip()
    if re.fullmatch(r"[+-]?\d+(?:\.0+)?", s):
        return str(int(float(s)))
    return s or None


def inspect(path):
    book = load_workbook(path, read_only=True, data_only=True)
    try:
        sheet = book.worksheets[0]
        candidates = []
        for number, row in enumerate(sheet.iter_rows(max_row=16, values_only=True), 1):
            run = [i for i, v in enumerate(row) if norm(v) in RUN_LABELS]
            point = [i for i, v in enumerate(row) if norm(v) in POINT_LABELS]
            if len(run) == 1:
                candidates.append((len(point) == 1, number, run[0],
                                   point[0] if len(point) == 1 else None,
                                   str(row[run[0]]), str(row[point[0]]) if len(point) == 1 else None))
        if not candidates:
            return {"file": path.name, "status": "UNKNOWN_no_unambiguous_run_header"}, set()
        # Prefer a unique joint run/point header; do not guess among tied headers.
        best = [c for c in candidates if c[0] == max(x[0] for x in candidates)]
        if len(best) != 1:
            return {"file": path.name, "status": "UNKNOWN_multiple_candidate_headers",
                    "candidate_rows": [c[1] for c in best]}, set()
        _, header, run_idx, point_idx, run_name, point_name = best[0]
        runs = Counter()
        pairs = Counter()
        rows = missing_run = missing_point = 0
        for row in sheet.iter_rows(min_row=header+1, values_only=True):
            if not any(v is not None for v in row):
                continue
            rows += 1
            run = key(row[run_idx]) if run_idx < len(row) else None
            if run is None:
                missing_run += 1
                continue
            runs[run] += 1
            if point_idx is not None:
                point = key(row[point_idx]) if point_idx < len(row) else None
                if point is None:
                    missing_point += 1
                else:
                    pairs[(run, point)] += 1
        return {"file": path.name, "status": "key_inventory",
                "header_row": header, "run_header": run_name, "point_header": point_name,
                "data_rows_nonempty": rows, "missing_run": missing_run,
                "distinct_run_keys": len(runs),
                "distinct_run_point_keys": len(pairs) if point_idx is not None else None,
                "duplicate_run_point_rows": sum(v-1 for v in pairs.values()) if point_idx is not None else None,
                "missing_point": missing_point if point_idx is not None else None}, set(runs)
    finally:
        book.close()


def main():
    directory = Path(sys.argv[1])
    matrix, mruns = inspect(directory / "test-matrix.xlsx")
    data, druns = inspect(directory / "data.xlsx")
    result = {"scope": "public source run-key inventory; data lineage only",
              "matrix": matrix, "data": data}
    if matrix["status"] == data["status"] == "key_inventory":
        result["common_run_keys"] = len(mruns & druns)
        result["data_only_run_keys"] = len(druns - mruns)
        result["matrix_only_run_keys"] = len(mruns - druns)
        result["coverage_status"] = "all_data_keys_found_in_matrix" if druns <= mruns else "UNKNOWN_unmatched_keys_require_documentation"
    else:
        result["coverage_status"] = "UNKNOWN_header_identification"
    result["physical_validation"] = "not performed"
    text = json.dumps(result, indent=2, sort_keys=True)
    print(text)
    Path("identity-receipt.json").write_text(text + "\n")


if __name__ == "__main__":
    main()
