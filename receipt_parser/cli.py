'''Command-line entry point for receipt parsing.'''
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .model import ReceiptParseError
from .parser import filter_failed, load_receipts


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog='receipt',
        description='Print gas used and log counts from transaction receipt JSON.',
    )
    parser.add_argument('path', type=Path, help='JSON file containing one or more receipts')
    parser.add_argument(
        '--failed-only',
        action='store_true',
        help='only print receipts with status 0',
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        receipts = load_receipts(args.path)
    except ReceiptParseError as exc:
        print(f'receipt: {exc}', file=sys.stderr)
        return 2

    selected = filter_failed(receipts) if args.failed_only else receipts
    for receipt in selected:
        print(
            f'{receipt.transaction_hash} '
            f'status={receipt.status} '
            f'gas_used={receipt.gas_used} '
            f'logs={receipt.log_count}'
        )
    if not selected:
        print('receipt: no matching receipts', file=sys.stderr)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
