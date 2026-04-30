"""E4: Convergence-rate Brier scores at n=10000 (validates Lemma 13).

For each scenario in {S1, S2, S3}, simulate the credential-weighted Bayesian
posterior up to n=10000 reports and report the Brier score. The three values
are checked against the targets stated in Section 5.4 / Lemma 13.

Per-cell seeding:
    seed_cell(i) = MASTER_SEED + 4_000 + 1000 * scenario_index + i
"""

from __future__ import annotations


def run(R: int = 1000, n: int = 10_000, quick: bool = False) -> dict:
    """Run E4 across all scenarios and return per-scenario Brier scores.

    Args:
        R: Number of replications per scenario.
        n: Number of reports per replication (default 10_000 per the paper).
        quick: If True, run a reduced replication count.

    Returns:
        dict with keys "scenarios", "brier_mean", "brier_se".
    """
    raise NotImplementedError


def simulate_scenario(scenario: str, n: int, rng):
    """Run a single replication of scenario {S1,S2,S3} for n reports.

    Returns the Brier score for the final posterior.
    """
    raise NotImplementedError
