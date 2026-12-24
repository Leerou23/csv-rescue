"""Exercise the real CLI and Knolo replay, with isolated corruption fixtures."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from check import parse

ROOT = Path(__file__).resolve().parent
SAMPLE = (ROOT / "sample.csv").read_bytes()


class Review(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.temp = Path(temp.name)

    def cli(self, data, *args, ready=False, root=ROOT):
        path = self.temp / "private-supplier.csv"
        path.write_bytes(data)
        result = subprocess.run([sys.executable, root / "check.py", path, *args],
                                cwd=self.temp, capture_output=True, timeout=40)
        self.assertEqual(result.returncode, 0 if ready else 1, result.stderr)
        self.assertEqual(result.stderr, b"")
        self.assertEqual(path.read_bytes(), data)
        for private in (b"private-supplier", b"SECRET", b"1,234", b"tea; green"):
            self.assertNotIn(private, result.stdout)
        doc = json.loads(result.stdout)
        self.assertEqual(doc["status"], "READY_FOR_REVIEW" if ready else "HOLD")
        return doc

    def test_delimiters_bom_crlf_quoted_text(self):
        for delim in (",", ";", "\t"):
            text = ('\ufeffsku|label|amount\r\n007|"a""b|c\r\nd"|"12,50"\r\n'
                    '008|x|"0,35"\r\n').replace("|", delim)
            sep, rows, total = parse(text)
            self.assertEqual((sep, rows[0], total),
                             (delim, ["007", 'a"b'+delim+'c\r\nd', "12,50"], 1285))

    def test_feed_contract(self):
        for row, code in [('x;a', 'WIDTH'), ('x;b;0,00;more', 'WIDTH'),
                          (' ;b;0,00', 'EMPTY_SKU'), ('007;x;2,00', 'DUPLICATE_SKU'),
                          ('9;"open;0,00', 'CSV_SYNTAX'), ('9;x"y;0,00', 'CSV_SYNTAX'),
                          ('9;x;1.50', 'DECIMAL'), ('9;x;１,25', 'DECIMAL')]:
            with self.subTest(row=row):
                result = self.cli(SAMPLE + row.encode())
                self.assertEqual((result["code"], result["record"]), (code, 3))
        self.assertEqual(self.cli(b"sku;label;amount\n")["code"], "EMPTY_FEED")
        self.assertEqual(self.cli(b"\xff")["code"], "INPUT")

    def test_replay(self):
        ok = self.cli(SAMPLE, "--explain", "--expected-count", "2",
                      "--expected-cents", "1285", ready=True)
        self.assertEqual((ok["records"], ok["total_cents"]), (2, 1285))
        for data, code, name, number in [
            ((ROOT / "ambiguous.csv").read_bytes(), "DECIMAL", "decimal", 1),
            (SAMPLE + b'999;SECRET;7,123', "DECIMAL", "decimal", 3),
            (SAMPLE + b'999;"SECRET;7,00', "CSV_SYNTAX", "multiline", 3),
            (SAMPLE.replace(b'sku;', b'SECRET;'), "HEADER", "separator", None),
        ]:
            with self.subTest(name=name):
                doc = self.cli(data, "--explain")
                self.assertEqual((doc["code"], doc["record"]), (code, number))
                ev = doc["evidence"]
                self.assertEqual(ev["status"], "VERIFIED_RETRIEVAL")
                self.assertEqual(ev["note"], f"notes/{name}.md")
                self.assertEqual(ev["citation"]["version"], "knolo-verified-answer-v1")

    def test_missing_record(self):
        short = SAMPLE.split(b"008;")[0]
        self.cli(short, ready=True)
        doc = self.cli(short, "--expected-count", "2", "--expected-cents", "1285", "--explain")
        self.assertEqual(doc["mismatches"], ["count", "total_cents"])
        self.assertEqual(doc["evidence"], {"status": "NO_RULE"})
        self.assertEqual(self.cli(SAMPLE, "--expected-cents", "999")["mismatches"], ["total_cents"])

    def test_fail_closed(self):
        root = self.temp / "copy"
        root.mkdir()
        for path in ("evidence.py", "check.py", "rules.json"):
            shutil.copy(ROOT / path, root)
        for path in ("proof", "notes"):
            shutil.copytree(ROOT / path, root / path)
        bad = (ROOT / "ambiguous.csv").read_bytes()
        def reject(data):
            doc = self.cli(data, "--explain", root=root)
            self.assertEqual(doc["evidence"], {"status": "UNVERIFIED"})
        reject(SAMPLE)  # CLI dependency absent
        (root / "node_modules").symlink_to(ROOT / "node_modules", target_is_directory=True)
        self.cli(SAMPLE, "--explain", root=root, ready=True)
        # This is a genuinely valid receipt, but for a different query and note.
        subprocess.run([root / "node_modules/.bin/knolo", "receipt", "verify",
                        "proof/multiline.json", "--pack", "proof/files.v5"],
                       cwd=root, check=True, capture_output=True)
        for path, replacement in [
            ("proof/query.json", (root / "proof/multiline.json").read_bytes()),
            ("notes/decimal.md", None), ("notes/decimal.md", b"wrong rule"),
            ("proof/query.json", None), ("rules.json", b"{}"),
            ("proof/files.v5", (root / "proof/files.v5").read_bytes() + b"!"),
        ]:
            with self.subTest(path=path):
                target = root / path
                if replacement is None:
                    target.unlink()
                else:
                    target.write_bytes(replacement)
                reject(bad)
                if path == "proof/files.v5":
                    reject(SAMPLE)
                shutil.copy(ROOT / path, target)
