# CSV Rescue

A local Knolo pack for diagnosing a supplier feed before importing it.
The fixture has four physical lines, one header and two logical records.
Splitting by line produces a phantom row. Splitting on every semicolon also
breaks the first label. The expected total is 1,285 cents.

## Try it on Linux or macOS

Use Node 24, npm and Python 3.10+ from the project directory.

    python3 check.py sample.csv
    npm ci --ignore-scripts --no-audit --no-fund
    npm test

The first command needs no npm packages. Expect two records and 1285 cents.
Change 12,50 to 1,234 in a copy. The checker should reject it.
Use small UTF-8 files with the exact header sku, label, amount in this order.
The demo supports semicolon, tab or comma delimiters, nonnegative amounts
with a decimal comma and two digits, and no thousands separator.

The test checks the included receipt, builds a fresh image from notes/
in an isolated temporary home and calls knolo_search over MCP stdio.
Each first hit must point to the expected note. It exports, verifies and
cites each fresh receipt. Only npm installation needs internet access.

| Query | First note |
| --- | --- |
| one column | separator.md |
| decimal comma | decimal.md |
| phantom record | multiline.md |

## Check the shipped image independently

    node_modules/.bin/knolo receipt verify proof/query.json --pack proof/files.v5
    node_modules/.bin/knolo receipt cite proof/query.json --pack proof/files.v5

See proof/output.txt for both outputs. The pin identifies the included bytes.
New builds may have different pins. Verification checks query replay and
integrity. The Python tests check the CSV interpretation independently.

- sha256 883630c9bc81f9845106f7296375d5737a0ee1a94626850ec9767b47d7e271c2
- stateRoot sha256-570dfef4a568dacb21b199e6d00cfc9459b1ac77aa9552227fb2345f777eb901

Original synthetic data and notes. Produced and tested with OpenAI Codex.
Apache-2.0. Knolo challenge #294, lane 3.
