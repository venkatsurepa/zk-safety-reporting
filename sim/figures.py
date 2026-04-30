"""Plotting helpers: regenerate paper figures from sim/results/results.json.

Usage:
    python -m sim.figures
"""

from __future__ import annotations


def main() -> int:
    """Load results.json and emit the four headline figures into sim/figures/."""
    raise NotImplementedError


def figure_e3(results: dict, out_path: str) -> None:
    """E3: empirical vs predicted N*/M across gamma."""
    raise NotImplementedError


def figure_e4(results: dict, out_path: str) -> None:
    """E4: Brier convergence per scenario."""
    raise NotImplementedError


def figure_e5(results: dict, out_path: str) -> None:
    """E5: DP-ZK gap ratio across epsilon."""
    raise NotImplementedError


def figure_e6(results: dict, out_path: str) -> None:
    """E6: N*/M trace across epochs."""
    raise NotImplementedError


if __name__ == "__main__":
    raise SystemExit(main())
