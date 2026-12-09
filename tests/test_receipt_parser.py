'''Tests for receipt parsing and CLI output.'''
import io
import json
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from receipt_parser.cli import main
from receipt_parser.model import ReceiptParseError
from receipt_parser.parser import filter_failed, load_receipts, parse_receipts, summarize

SAMPLE = [
    {
        'transactionHash': '0xabc',
        'blockNumber': '0x10',
        'status': '0x1',
        'gasUsed': '0x5208',
        'cumulativeGasUsed': '0x5208',
        'from': '0xsender',
        'to': '0xreceiver',
        'logs': [
            {'address': '0xcontract', 'topics': ['0x1', '0x2'], 'data': '0x00'},
        ],
    },
    {
        'transactionHash': '0xdef',
        'blockNumber': 17,
        'status': 0,
        'gasUsed': 21000,
        'cumulativeGasUsed': 42000,
        'from': '0xsender',
        'to': '0xother',
        'logs': [],
    },
]


class ParseTests(unittest.TestCase):
    def test_parses_hex_quantities(self):
        receipts = parse_receipts(SAMPLE)
        self.assertEqual(receipts[0].gas_used, 21000)
        self.assertEqual(receipts[0].block_number, 16)
        self.assertEqual(receipts[0].log_count, 1)

    def test_filter_failed(self):
        receipts = parse_receipts(SAMPLE)
        failed = filter_failed(receipts)
        self.assertEqual([receipt.transaction_hash for receipt in failed], ['0xdef'])

    def test_summarize(self):
        summary = summarize(parse_receipts(SAMPLE))
        self.assertEqual(summary, {'receipts': 2, 'failed': 1, 'gas_used': 42000, 'logs': 1})

    def test_accepts_object_wrapper(self):
        receipts = parse_receipts({'receipts': SAMPLE})
        self.assertEqual(len(receipts), 2)

    def test_missing_gas_used_is_rejected(self):
        with self.assertRaises(ReceiptParseError):
            parse_receipts([{'transactionHash': '0x1', 'status': 1, 'cumulativeGasUsed': 1, 'from': '0xa'}])

    def test_loads_from_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'receipts.json'
            path.write_text(json.dumps(SAMPLE), encoding='utf-8')
            receipts = load_receipts(path)
        self.assertEqual(receipts[1].transaction_hash, '0xdef')


class CliTests(unittest.TestCase):
    def test_prints_receipt_lines(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'receipts.json'
            path.write_text(json.dumps(SAMPLE), encoding='utf-8')
            out = io.StringIO()
            err = io.StringIO()
            with redirect_stdout(out), redirect_stderr(err):
                code = main([str(path)])
        self.assertEqual(code, 0)
        self.assertIn('0xabc', out.getvalue())
        self.assertIn('gas_used=21000', out.getvalue())
        self.assertEqual(err.getvalue(), '')

    def test_failed_only_filters_success(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'receipts.json'
            path.write_text(json.dumps(SAMPLE), encoding='utf-8')
            out = io.StringIO()
            with redirect_stdout(out):
                code = main([str(path), '--failed-only'])
        self.assertEqual(code, 0)
        self.assertNotIn('0xabc', out.getvalue())
        self.assertIn('0xdef', out.getvalue())

    def test_bad_json_returns_two(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'bad.json'
            path.write_text('{not json', encoding='utf-8')
            err = io.StringIO()
            with redirect_stderr(err):
                code = main([str(path)])
        self.assertEqual(code, 2)
        self.assertIn('receipt:', err.getvalue())


if __name__ == '__main__':
    unittest.main()
