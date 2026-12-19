"""Local CSV quality checks and offline reports."""

import argparse
import csv
import hashlib
import html
import json
import math
import sys
from pathlib import Path

MAX_ROWS = 250_000
MAX_COLS = 256
MAX_BYTES = 32 * 1024 * 1024


def is_number(value):
    try:
        return math.isfinite(float(value))
    except ValueError:
        return False


def profile(stream, numeric=()):
    reader = csv.reader(stream, strict=True)
    names = [s.strip() for s in next(reader, [])]
    if not names or not all(names) or len(names) != len(set(names)):
        raise ValueError("Provide a header with unique, nonempty column names.")
    if len(names) > MAX_COLS:
        raise ValueError("Too many columns.")
    numeric = set(numeric)
    if numeric.difference(names):
        raise ValueError("Requested numeric column missing from header.")
    columns = [dict(name=n, missing=0, numbers=0, invalid=0) for n in names]
    seen = set()
    rows = duplicates = 0
    for raw in reader:
        if not raw:
            continue
        rows += 1
        if rows > MAX_ROWS:
            raise ValueError("Row limit exceeded.")
        if len(raw) != len(names):
            raise ValueError(f"Wrong number of fields near line {reader.line_num}.")
        row = [s.strip() for s in raw]
        key = hashlib.sha256(json.dumps(row, ensure_ascii=False).encode()).digest()
        if key in seen:
            duplicates += 1
        seen.add(key)
        for col, value in zip(columns, row):
            if not value:
                col["missing"] += 1
            elif is_number(value):
                col["numbers"] += 1
            elif col["name"] in numeric:
                col["invalid"] += 1
    if not rows:
        raise ValueError("No data rows.")
    for col in columns:
        present = rows - col["missing"]
        count = col["numbers"]
        col["kind"] = ("empty" if not present else "numeric" if count == present
                       else "mixed" if count else "text")
    missing = sum(c["missing"] for c in columns)
    invalid = sum(c["invalid"] for c in columns)
    return dict(rows=rows, duplicates=duplicates, missing=missing, invalid=invalid,
                columns=columns, numeric_checks=sorted(numeric),
                status="review" if duplicates or missing or invalid else "pass")


def dashboard(report):
    rows = report["rows"]
    cards = "".join(f'<div>{label}<b>{report[key]:,}</b></div>'
                    for key, label in [("rows", "Rows"), ("duplicates", "Repeats"),
                                       ("missing", "Missing cells"), ("invalid", "Invalid numbers")])
    body = ""
    for col in report["columns"]:
        pct = 100 * (rows - col["missing"]) / rows
        body += (f'<tr><th>{html.escape(col["name"])}</th><td>{col["kind"]}</td>'
                 f'<td><progress max="100" value="{pct}"></progress> {pct:.1f}%</td>'
                 f'<td>{col["missing"]}</td><td>{col["invalid"]}</td></tr>')
    checks = html.escape(", ".join(report["numeric_checks"]) or "none")
    return f"""<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'">
<title>CSV Lens | Data quality</title><style>
body{{background:#eef4f5;color:#142f40;font:16px/1.5 system-ui;margin:7vh auto;padding:0 5%;max-width:990px}}
header{{color:#086b63;font-weight:700;letter-spacing:.14em}}h1{{font-size:clamp(30px,5vw,50px);margin:.4em 0}}
section{{display:grid;grid-template-columns:repeat(auto-fit,minmax(145px,1fr));gap:12px}}
div,article{{background:white;border-radius:13px;padding:20px}}b{{display:block;font-size:32px}}
article{{margin-top:20px;overflow:auto}}table{{width:100%;text-align:left;border-collapse:collapse}}
td,th{{border-bottom:1px solid #dee8eb;padding:14px 10px;overflow-wrap:anywhere}}
progress{{accent-color:#078376;width:85px}}p{{color:#476274}}
</style><header>CSV LENS / LOCAL REPORT</header>
<h1>{"Review needed" if report["status"] == "review" else "Checks passed"}</h1>
<section>{cards}</section><article><table><thead><tr><th>Column</th><th>Type</th>
<th>Filled</th><th>Missing</th><th>Invalid</th></tr></thead><tbody>{body}</tbody></table>
<p>Numeric checks cover {checks}. Repeats exclude the first occurrence.</p></article></html>"""


def main(args=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("--numeric", action="append", default=[], metavar="COLUMN")
    parser.add_argument("--html", type=Path, help="Create a new offline HTML report")
    parser.add_argument("--strict", action="store_true", help="Exit 1 on quality issues")
    options = parser.parse_args(args)
    try:
        source = options.source
        if not source.is_file() or source.stat().st_size > MAX_BYTES:
            raise ValueError("Expected a regular CSV file up to 32 MiB.")
        with source.open(encoding="utf-8-sig", newline="") as stream:
            report = profile(stream, options.numeric)
        if options.html:
            with options.html.open("x", encoding="utf-8") as output:
                output.write(dashboard(report))
    except (OSError, ValueError, csv.Error) as exc:
        print(f"CSV Lens: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(report, indent=2))
    return int(options.strict and report["status"] != "pass")


if __name__ == "__main__":
    sys.exit(main())
