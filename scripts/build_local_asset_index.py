#!/usr/bin/env python3
"""Build an offline local-asset index without downloading or executing resources."""
from pathlib import Path
import argparse
import json
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src" / "automation"))
from local_asset_index import build_index, write_report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, required=True)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--verify-hashes", action="store_true",
                        help="Read all candidate file contents and verify their recorded SHA-256.")
    parser.add_argument("--report", type=Path, help="Optional JSON summary path.")
    args = parser.parse_args()
    result = build_index(args.archive, args.output, args.verify_hashes)
    if args.report:
        write_report(result, args.report)
    print(json.dumps(result, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
