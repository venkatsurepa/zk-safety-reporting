"""Top-level driver: runs E3-E6 and writes sim/results/results.json.

Usage:
    python -m sim.validate_all            # full run, R=1000
    python -m sim.validate_all --quick    # smoke run, reduced R
"""

from __future__ import annotations

import argparse


def main(argv: list[str] | None = None) -> int:
    """Parse args, run E3-E6, write results.json, print PASS/FAIL summary.

    Returns:
        0 on success, non-zero if any experiment fails its tolerance check.
    """
    raise NotImplementedError


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    """Argparse: --quick flag, optional --output path."""
    raise NotImplementedError


if __name__ == "__main__":
    raise SystemExit(main())
