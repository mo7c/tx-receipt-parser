'''Dataclasses and validation helpers for transaction receipts.'''
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Mapping, Sequence


class ReceiptParseError(ValueError):
    '''Raised when receipt JSON cannot be interpreted.'''


def _pick(raw: Mapping[str, Any], *names: str) -> Any:
    for name in names:
        if name in raw:
            return raw[name]
    return None


def _as_text(value: Any, field: str, *, required: bool = True) -> str:
    if value is None:
        if required:
            raise ReceiptParseError(f'missing {field}')
        return ''
    if not isinstance(value, str):
        raise ReceiptParseError(f'{field} must be a string')
    return value


def _as_int(value: Any, field: str) -> int:
    if isinstance(value, bool):
        raise ReceiptParseError(f'{field} must be an integer')
    if isinstance(value, int):
        return value
    if isinstance(value, str) and value.strip():
        text = value.strip()
        try:
            return int(text, 16) if text.lower().startswith('0x') else int(text, 10)
        except ValueError as exc:
            raise ReceiptParseError(f'{field} must be an integer') from exc
    raise ReceiptParseError(f'{field} must be an integer')


def _as_logs(value: Any) -> tuple['ReceiptLog', ...]:
    if value is None:
        return ()
    if not isinstance(value, Sequence) or isinstance(value, (str, bytes)):
        raise ReceiptParseError('logs must be an array')
    return tuple(ReceiptLog.from_mapping(item, index) for index, item in enumerate(value))


@dataclass(frozen=True)
class ReceiptLog:
    address: str
    topics: tuple[str, ...] = ()
    data: str = '0x'

    @classmethod
    def from_mapping(cls, raw: Any, index: int = 0) -> 'ReceiptLog':
        if not isinstance(raw, Mapping):
            raise ReceiptParseError(f'logs[{index}] must be an object')
        address = _as_text(_pick(raw, 'address'), f'logs[{index}].address')
        topics_raw = _pick(raw, 'topics') or []
        if not isinstance(topics_raw, Sequence) or isinstance(topics_raw, (str, bytes)):
            raise ReceiptParseError(f'logs[{index}].topics must be an array')
        topics = tuple(_as_text(topic, f'logs[{index}].topics') for topic in topics_raw)
        data = _as_text(_pick(raw, 'data') or '0x', f'logs[{index}].data', required=False)
        return cls(address=address, topics=topics, data=data)


@dataclass(frozen=True)
class Receipt:
    transaction_hash: str
    block_number: int
    status: int
    gas_used: int
    cumulative_gas_used: int
    from_address: str
    to_address: str
    logs: tuple[ReceiptLog, ...] = ()

    @property
    def succeeded(self) -> bool:
        return self.status == 1

    @property
    def log_count(self) -> int:
        return len(self.logs)

    @classmethod
    def from_mapping(cls, raw: Any, index: int = 0) -> 'Receipt':
        if not isinstance(raw, Mapping):
            raise ReceiptParseError(f'receipts[{index}] must be an object')
        transaction_hash = _as_text(
            _pick(raw, 'transactionHash', 'transaction_hash', 'hash'),
            f'receipts[{index}].transactionHash',
        )
        status = _as_int(_pick(raw, 'status'), f'receipts[{index}].status')
        gas_used = _as_int(_pick(raw, 'gasUsed', 'gas_used'), f'receipts[{index}].gasUsed')
        cumulative = _as_int(
            _pick(raw, 'cumulativeGasUsed', 'cumulative_gas_used'),
            f'receipts[{index}].cumulativeGasUsed',
        )
        block_raw = _pick(raw, 'blockNumber', 'block_number')
        block_number = (
            _as_int(block_raw, f'receipts[{index}].blockNumber')
            if block_raw is not None
            else 0
        )
        from_address = _as_text(_pick(raw, 'from', 'from_address'), f'receipts[{index}].from')
        to_address = _as_text(
            _pick(raw, 'to', 'to_address'), f'receipts[{index}].to', required=False
        )
        return cls(
            transaction_hash=transaction_hash,
            block_number=block_number,
            status=status,
            gas_used=gas_used,
            cumulative_gas_used=cumulative,
            from_address=from_address,
            to_address=to_address,
            logs=_as_logs(_pick(raw, 'logs')),
        )
