# tx-receipt-parser

`tx-receipt-parser` reads Ethereum-style transaction receipt JSON and reports the gas used and log count for each transaction. It can show only failed receipts, which is useful when scanning a block export for reverted calls.

## Quick start

```sh
git clone https://github.com/mo7c/tx-receipt-parser.git
cd tx-receipt-parser
python -m receipt_parser.cli receipts.json
```

A receipt file may be a JSON array or an object with a `receipts` array.

```json
[
  {
    "transactionHash": "0xabc",
    "blockNumber": "0x10",
    "status": "0x1",
    "gasUsed": "0x5208",
    "cumulativeGasUsed": "0x5208",
    "from": "0xsender",
    "to": "0xreceiver",
    "logs": [
      {
        "address": "0xcontract",
        "topics": ["0x1", "0x2"],
        "data": "0x00"
      }
    ]
  }
]
```

```text
0xabc status=1 gas_used=21000 logs=1
```

## Options

| Option | Meaning |
| --- | --- |
| `path` | Receipt JSON file to read. |
| `--failed-only` | Print only receipts with `status=0`. |
| `--help` | Show argument help and exit. |

Exit codes: `0` for a successful read, `2` for invalid JSON or missing fields.

## How it works

The parser accepts snake_case and camelCase field names. Integer values can be JSON numbers or hex strings such as `"0x5208"`. Each log entry contributes to the reported `logs` count, while `gas_used` comes from `gasUsed` or `gas_used`.

## Output format

Each selected receipt prints one line:

```text
<transactionHash> status=<0|1> gas_used=<integer> logs=<integer>
```

With `--failed-only`, successful receipts are skipped. If no receipts match, a short message goes to stderr and the exit code remains `0`.

## Project layout

- `receipt_parser/model.py` defines the receipt and log dataclasses.
- `receipt_parser/parser.py` loads JSON and filters failed receipts.
- `receipt_parser/cli.py` provides the `receipt` command.
- `tests/test_receipt_parser.py` covers parsing, filtering, and CLI output.

## Development and tests

```sh
python -m unittest discover -s tests -v
```

The project uses only the Python standard library.

## Limitations and license

Receipts are read from local files; no RPC endpoint is contacted. The tool reports values from the supplied JSON and does not verify signatures or chain state. Released under the MIT License.
