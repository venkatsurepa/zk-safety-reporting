"""E5: DP-ZK utility gap (validates Section 5.5).

For each epsilon in {0.5, 1.0, 2.0, 4.0}, simulate the differentially-private
mechanism alongside the ZK protocol and report the empirical gap in posterior
utility. Compare against the closed-form prediction from Section 5.5 and
report the ratio (empirical / predicted) per epsilon.

Per-cell seeding:
    seed_cell(i) = MASTER_SEED + 5_000 + 1000 * epsilon_index + i
"""

from __future__ import annotations


def run(R: int = 1000, quick: bool = False) -> dict:
    """Run E5 across all epsilon values and return per-epsilon ratios.

    Args:
        R: Number of replications per epsilon.
        quick: If True, run a reduced replication count.

    Returns:
        dict with keys "epsilons", "empirical_gap", "predicted_gap", "ratios".
    """
    raise NotImplementedError


def empirical_gap(epsilon: float, R: int, rng) -> float:
    """Estimate empirical DP-ZK gap at a single epsilon."""
    raise NotImplementedError


def predicted_gap(epsilon: float) -> float:
    """Closed-form DP-ZK gap from Section 5.5."""
    raise NotImplementedError
