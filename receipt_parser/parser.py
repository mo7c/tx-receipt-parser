'''JSON loading and receipt filtering.'''
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Mapping, Sequence

from .model import Receipt, ReceiptParseError


def load_receipts(path: Path | str) -> tuple[Receipt, ...]:
    source = Path(path)
    try:
        payload = json.loads(source.read_text(encoding='utf-8'))
    except OSError as exc:
        raise ReceiptParseError(f'cannot read {source}: {exc}') from exc
    except json.JSONDecodeError as exc:
        raise ReceiptParseError(f'invalid json in {source}: {exc.msg}') from exc
    return parse_receipts(payload)


def parse_receipts(payload: Any) -> tuple[Receipt, ...]:
    if isinstance(payload, Mapping):
        if 'receipts' in payload:
            items = payload['receipts']
        elif any(key in payload for key in ('transactionHash', 'transaction_hash', 'hash')):
            items = [payload]
        else:
            raise ReceiptParseError('object must contain a receipts array')
    elif isinstance(payload, Sequence) and not isinstance(payload, (str, bytes)):
        items = payload
    else:
        raise ReceiptParseError('receipt file must contain an object or array')
    if not isinstance(items, Sequence) or isinstance(items, (str, bytes)):
        raise ReceiptParseError('receipts must be an array')
    return tuple(Receipt.from_mapping(item, index) for index, item in enumerate(items))


def filter_failed(receipts: Sequence[Receipt]) -> tuple[Receipt, ...]:
    return tuple(receipt for receipt in receipts if not receipt.succeeded)


def summarize(receipts: Sequence[Receipt]) -> dict[str, int]:
    return {
        'receipts': len(receipts),
        'failed': sum(1 for receipt in receipts if not receipt.succeeded),
        'gas_used': sum(receipt.gas_used for receipt in receipts),
        'logs': sum(receipt.log_count for receipt in receipts),
    }
