# CSV Rescue • a supplier feed before human review

A semicolon inside a name, a line break inside another, and a comma in
every amount. Four physical lines make two products. The operator can
check the export locally before anyone touches an ERP.

## Reproduce the decision

Use Python 3.10+, Node 24 and npm on Linux or macOS. From this folder:

    python3 check.py sample.csv --expected-count 2 --expected-cents 1285
    npm ci --ignore-scripts --no-audit --no-fund
    python3 check.py ambiguous.csv --explain

The first command needs only Python. It prints READY_FOR_REVIEW, 2 records
and 1285 cents. SKU 007 stays text in memory. The second installs the pinned
dependencies for replay. The last command intentionally exits 1 with HOLD,
DECIMAL, record 1 and notes/decimal.md. Only one amount changed, from
12,50 to 1,234. Get the supplier to clarify precision and grouping.
See [both actual reports](proof/demo.json).

    python3 check.py sample.csv --explain
    python3 check.py sample.csv --expected-count 3
    npm test

The count mismatch intentionally exits 1. Use independently trusted controls.
A feed missing a syntactically valid row can otherwise pass. Matching totals
and counts alone cannot prove that all expected products are present.

## Scope and boundaries

- Small UTF-8 exports, optional BOM, a single header line with fields
  sku, label, amount in that order. Comma, tab or semicolon. Use CSV
  quoting, doubled quotes and exactly three fields. At least one data row.
- This example supplier requires a nonblank SKU, unique by exact text,
  and a nonnegative amount with 1–18 ASCII digits before a decimal
  comma and exactly two after. No group separators. Labels may be empty.
  The first failed row is 1-based after the header, including quoted newlines
  in the same record. No attempt to reconstruct digits already lost.
- Exit 0 only means ready for human review. Exit 1 means hold, exit 2
  indicates incorrect arguments. No writes to the CSV, automatic import,
  remote model, server, or accounting integration. Treat aggregates,
  row numbers, local filenames in shell history and reports as sensitive.
- Python checks the data. With --explain it passes only an internal code
  to the replay step. Knolo sees public artifacts only. The CLI independently
  verifies and cites the saved public query against proof/files.v5.
  The application binds the reviewed rules.json digest, exact note bytes,
  first returned object, query and bundle bytes to the expected route.
  The excerpt is an exact sentence from that note. The citation attests
  retrieval integrity, never the CSV, arithmetic or permission to release.
  Trust the reviewed code and CLI. Review and repin all affected files
  before accepting new rules or receipts.

| Code | Public query | First note | Bundle → verify and cite |
| --- | --- | --- | --- |
| DECIMAL | decimal comma | decimal.md | [query](proof/query.json) → [output](proof/output.txt) |
| HEADER, WIDTH, OK | one column | separator.md | [separator](proof/separator.json) → [output](proof/separator.txt) |
| CSV_SYNTAX | phantom record | multiline.md | [multiline](proof/multiline.json) → [output](proof/multiline.txt) |

On OK only the structural delimiter rule is cited. A mapped but missing,
mismatched or unverifiable artifact gives HOLD and UNVERIFIED with no
advice. Unmapped failures (including operator controls and SKU checks)
stay HOLD with NO_RULE. Without --explain only the CSV is checked.

## Independent replay

    node_modules/.bin/knolo receipt verify proof/query.json --pack proof/files.v5
    node_modules/.bin/knolo receipt cite proof/query.json --pack proof/files.v5

The two commands can also verify the other bundles. Swapping a valid
multiline receipt into the decimal path fails the application check.
The tests exercise this case in a temporary copy. The smoke test also
builds a fresh image from notes/ and runs three live MCP searches over
stdio, checking the first object, excerpt and note before exporting,
verifying and citing new receipts.

- sha256 883630c9bc81f9845106f7296375d5737a0ee1a94626850ec9767b47d7e271c2
- stateRoot sha256-570dfef4a568dacb21b199e6d00cfc9459b1ac77aa9552227fb2345f777eb901

Original synthetic fixtures and notes. Apache-2.0.
Produced and tested with OpenAI Codex. Knolo challenge #294, Lane 3.
