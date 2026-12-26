"""Small exact-arithmetic fixture used to exercise clean replay."""
from __future__ import annotations

import argparse
import json
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    payload = json.loads(Path(args.input).read_text(encoding="utf-8"))
    values = payload.get("values")
    if payload.get("operation") != "exact_integer_summary" or not isinstance(values, list):
        raise SystemExit("unsupported fixture input")
    if not values or any(not isinstance(value, int) or isinstance(value, bool) for value in values):
        raise SystemExit("values must be a non-empty list of integers")
    product = 1
    for value in values:
        product *= value
    result = {"count": len(values), "product": product, "sum": sum(values)}
    Path(args.output).write_text(
        json.dumps(result, sort_keys=True, separators=(",", ":")) + "\n",
        encoding="utf-8",
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
