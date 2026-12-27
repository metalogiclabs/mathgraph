"""Public benchmark acquisition/integrity audit only.

Does not optimize hardware, infer or publish a proprietary architecture,
estimate flight performance, or treat a workbook as physical qualification.
"""
from pathlib import Path
import sys
from hashlib import sha256
import json
import math
import zipfile
from openpyxl import load_workbook


def digest(path):
    h = sha256()
    with path.open("rb") as file:
        for chunk in iter(lambda: file.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def inspect(path):
    with zipfile.ZipFile(path) as archive:
        assert archive.testzip() is None
        assert "xl/workbook.xml" in archive.namelist()
        zip_checks = len(archive.namelist())
    book = load_workbook(path, read_only=True, data_only=True)
    result = {"file": path.name, "sha256": digest(path), "bytes": path.stat().st_size,
              "zip_members_crc_checked": zip_checks, "sheets": []}
    try:
        for sheet in book.worksheets:
            rows = cells = numeric = nonfinite = errors = 0
            for row in sheet.iter_rows():
                used = [c for c in row if c.value is not None]
                if not used:
                    continue
                rows += 1
                cells += len(used)
                for c in used:
                    if c.data_type == "e":
                        errors += 1
                    if isinstance(c.value, (int, float)) and not isinstance(c.value, bool):
                        numeric += 1
                        nonfinite += not math.isfinite(c.value)
            result["sheets"].append({"name": sheet.title, "nonempty_rows": rows,
                                      "nonempty_cells": cells, "numeric_cells": numeric,
                                      "nonfinite_numeric_cells": nonfinite,
                                      "spreadsheet_error_cells": errors})
    finally:
        book.close()
    assert result["sheets"] and any(s["nonempty_rows"] for s in result["sheets"])
    return result


def main():
    directory = Path(sys.argv[1])
    files = [directory / name for name in
             ["variables.xlsx", "test-matrix.xlsx", "data.xlsx"]]
    assert all(p.is_file() and p.stat().st_size > 0 for p in files)
    reports = [inspect(p) for p in files]
    result = {
        "source": "https://www.nasa.gov/directorates/armd/aavp/armd-aavp-rvlt/multirotor-test-bed/",
        "report": "https://ntrs.nasa.gov/citations/20250004795",
        "scope": "raw public workbook download, archive CRC, independent spreadsheet parse and inventory",
        "status": "acquisition_and_integrity_pass",
        "workbooks": reports,
        "physical_validation": "not performed",
        "limitations": ["nonempty rows are not necessarily distinct test points",
                        "numeric-cell counts are not proof that units or measurement semantics are correct",
                        "the original report and variable definitions govern interpretation"]
    }
    print(json.dumps(result, indent=2, sort_keys=True))
    Path("benchmark-receipt.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")


if __name__ == "__main__":
    main()
