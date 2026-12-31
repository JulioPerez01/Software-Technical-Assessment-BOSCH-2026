"""Run the manufacturing analytics batch from the command line."""

import argparse
import json
import sys
from pathlib import Path

from .pipeline import DEFAULT_OUTPUT, run_pipeline
from .processing import DEFAULT_CSV


def main(argv: list[str] | None = None) -> int:
    """Print metrics and input coverage, returning a nonzero code on failure."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=DEFAULT_CSV, help="Source CSV")
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT, help="Output JSON")
    args = parser.parse_args(argv)
    try:
        results = run_pipeline(args.input, args.output)
    except (OSError, ValueError, OverflowError) as error:
        print(f"Pipeline failed: {error}", file=sys.stderr)
        return 1
    print(json.dumps(results["metrics"], indent=2))
    print("Metric coverage:", results["metric_coverage"])
    if results["metric_coverage"]["unknown_defect_records"]:
        print("Unknown defect counts limit the defect total and defect record percentage.")
    print(f"Report: {args.output.resolve()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
