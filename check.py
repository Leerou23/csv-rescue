"""Read-only preflight for one supplier's agreed CSV format."""
import argparse
import csv
import io
import json
from pathlib import Path
import re

HEADER = ["sku", "label", "amount"]


class Hold(ValueError):
    def __init__(self, code, record=None):
        super().__init__(code)
        self.code, self.record = code, record


def parse(text):
    text = text.removeprefix("\ufeff")
    stream = io.StringIO(text, newline="")
    header = stream.readline()
    candidates = []
    for sep in (",", ";", "\t"):
        try:
            if next(csv.reader([header], delimiter=sep, strict=True)) == HEADER:
                candidates.append(sep)
        except csv.Error:
            continue
    if len(candidates) != 1:
        raise Hold("HEADER")
    sep, = candidates
    # csv.reader(strict=True) still permits quotes inside unquoted fields.
    field = rf'(?:"(?:[^"]|"")*"|[^{sep}"\r\n]*)'
    syntax = re.compile(rf'{field}(?:{sep}{field})*')
    reader = csv.reader(stream, delimiter=sep, strict=True)
    records, seen, total = [], set(), 0
    while True:
        start = stream.tell()
        number = len(records) + 1
        try:
            row = next(reader)
        except StopIteration:
            break
        except csv.Error:
            raise Hold("CSV_SYNTAX", number) from None
        raw = text[start:stream.tell()].rstrip("\r\n")
        if not syntax.fullmatch(raw):
            raise Hold("CSV_SYNTAX", number)
        if len(row) != 3:
            raise Hold("WIDTH", number)
        sku, _, amount = row
        if not sku.strip():
            raise Hold("EMPTY_SKU", number)
        if sku in seen:
            raise Hold("DUPLICATE_SKU", number)
        seen.add(sku)
        if not re.fullmatch(r"[0-9]+,[0-9]{2}", amount):
            raise Hold("DECIMAL", number)
        if len(amount) > 21:
            raise Hold("AMOUNT_LIMIT", number)
        total += int(amount.replace(",", ""))
        records.append(row)
    if not records:
        raise Hold("EMPTY_FEED")
    return sep, records, total


def check(path, expected_count=None, expected_cents=None):
    try:
        with path.open(encoding="utf-8", newline="") as source:
            sep, rows, cents = parse(source.read())
    except Hold as error:
        return dict(status="HOLD", code=error.code, record=error.record)
    except (OSError, UnicodeError):
        return dict(status="HOLD", code="INPUT", record=None)
    mismatches = []
    if expected_count is not None and len(rows) != expected_count:
        mismatches.append("count")
    if expected_cents is not None and cents != expected_cents:
        mismatches.append("total_cents")
    return dict(status="HOLD" if mismatches else "READY_FOR_REVIEW",
                code="CONTROL" if mismatches else "OK", record=None,
                delimiter=sep, records=len(rows), total_cents=cents,
                mismatches=mismatches)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path)
    parser.add_argument("--explain", action="store_true", help="Replay local Knolo evidence")
    parser.add_argument("--expected-count", type=int)
    parser.add_argument("--expected-cents", type=int)
    args = parser.parse_args()
    if any(v is not None and v < 0 for v in (args.expected_count, args.expected_cents)):
        parser.error("Controls must be nonnegative")
    report = check(args.file, args.expected_count, args.expected_cents)
    if args.explain:
        from evidence import explain
        report["evidence"] = explain(report["code"])
        if report["evidence"]["status"] == "UNVERIFIED":
            report["status"] = "HOLD"
    print(json.dumps(report, ensure_ascii=True))
    return int(report["status"] == "HOLD")


if __name__ == "__main__":
    raise SystemExit(main())
