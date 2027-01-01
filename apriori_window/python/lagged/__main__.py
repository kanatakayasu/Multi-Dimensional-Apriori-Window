"""CLI matching the Rust pair miner's text input and JSONL output."""

import argparse
import json
import sys

from .common import CooccurrenceParameters, Parameters, RangeParameters, read_baskets
from .prototype import mine


def main():
    parser = argparse.ArgumentParser(description="Fixed-lag or lag-range two-basket Apriori-Window")
    parser.add_argument("--input", required=True)
    parser.add_argument("--window-span", required=True, type=int, help="closed span W: [s,s+W]")
    parser.add_argument("--threshold", required=True, type=int)
    parser.add_argument("--lag", type=int, help="nonnegative fixed lag; 0 emits ordinary itemsets; default 1")
    parser.add_argument("--min-lag", type=int, help="inclusive lower lag bound; requires --max-lag")
    parser.add_argument("--max-lag", type=int, help="inclusive upper lag bound; requires --min-lag")
    parser.add_argument("--max-length", type=int, help="total left + right size, or itemset size at lag 0; default unlimited")
    parser.add_argument("--output", help="JSONL path; default stdout")
    parser.add_argument("--reference", action="store_true", help="use exhaustive small-input oracle")
    args = parser.parse_args()
    try:
        miner = mine
        if args.min_lag is not None or args.max_lag is not None:
            if args.min_lag is None or args.max_lag is None or args.lag is not None:
                raise ValueError("--min-lag and --max-lag must be supplied together without --lag")
            params = RangeParameters(args.window_span, args.threshold, args.min_lag,
                                     args.max_lag, args.max_length)
            from .range_prototype import mine as miner
        else:
            params = Parameters(args.window_span, args.threshold,
                                1 if args.lag is None else args.lag, args.max_length)
        if params.lag_bounds == (0, 0):
            params = CooccurrenceParameters(args.window_span, args.threshold, args.max_length)
            from .ordinary_prototype import mine as miner
        if args.reference:
            from .reference import mine as miner
        records = miner(read_baskets(args.input), params)
        if args.output:
            with open(args.output, "w", encoding="utf-8") as output:
                for record in records:
                    print(json.dumps(record, separators=(",", ":")), file=output)
        else:
            for record in records:
                print(json.dumps(record, separators=(",", ":")))
    except (OSError, ValueError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
