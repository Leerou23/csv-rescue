"""Validate the documented three-column feed without guessing its locale."""
import csv
import io
import re
import sys
from pathlib import Path


def parse(text):
    candidates = []
    for sep in (',', ';', '\t'):
        try:
            rows = list(csv.reader(io.StringIO(text, newline=''), delimiter=sep, strict=True))
        except csv.Error:
            continue
        if (len(rows) > 1 and rows[0] == ['sku', 'label', 'amount']
                and all(len(row) == 3 for row in rows)):
            candidates.append((sep, rows[1:]))
    if len(candidates) != 1:
        raise ValueError('Check header, field count and quotes. Refusing to guess.')
    sep, records = candidates[0]
    total = 0
    for i, (_, _, amount) in enumerate(records, 1):
        if not re.fullmatch(r'[0-9]+,[0-9]{2}', amount):
            raise ValueError(f'Record {i} needs a decimal comma and two digits')
        total += int(amount.replace(',', ''))
    return sep, records, total


if __name__ == '__main__':
    with Path(sys.argv[1]).open(encoding='utf-8-sig', newline='') as source:
        delimiter, data, cents = parse(source.read())
    print(f'delimiter={delimiter!r} records={len(data)} total_cents={cents}')
