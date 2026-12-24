import unittest
from pathlib import Path
from check import parse


class FeedTest(unittest.TestCase):
    def test_roundtrip_fields(self):
        text = Path('sample.csv').read_text(encoding='utf8')
        self.assertEqual(len(text.splitlines()), 4)
        self.assertEqual(parse(text), (';', [['007', 'tea; green', '12,50'],
                                             ['008', 'two\nlines', '0,35']], 1285))

    def test_other_delimiters(self):
        for sep in [',', '\t']:
            self.assertEqual(parse(f'sku{sep}label{sep}amount\n001{sep}x{sep}"0,09"')[2], 9)

    def test_reject(self):
        for row in ['001;x;1,234', '001;"x;0,00', '001;x;0,00;extra', '']:
            with self.subTest(row=row), self.assertRaises(ValueError):
                parse('sku;label;amount\n' + row)
