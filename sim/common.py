"""Shared utilities for simulation experiments.

This module is the single source of truth for:
  * Master seed (42) and per-experiment seed derivation.
  * Distributional draws for scenarios S1, S2, S3.
  * Brier-score and posterior helpers reused across E3-E6.
  * JSON I/O for results.

Per-cell seeds are derived deterministically from MASTER_SEED so that any
single experiment can be re-run in isolation and still match the bundled
results.json. See each experiment module's docstring for its exact formula.
"""

from __future__ import annotations

MASTER_SEED: int = 42


def make_rng(experiment: str, cell_id: int = 0):
    """Return a numpy Generator seeded deterministically for (experiment, cell_id).

    Args:
        experiment: One of "e3", "e4", "e5", "e6".
        cell_id: Per-cell index within the experiment.

    Returns:
        numpy.random.Generator seeded from MASTER_SEED, experiment tag, and cell_id.
    """
    raise NotImplementedError


def draw_scenario(scenario: str, n: int, rng):
    """Draw n weights from scenario S1 / S2 / S3.

    Args:
        scenario: "S1", "S2", or "S3".
        n: Number of draws.
        rng: numpy Generator (typically from make_rng).

    Returns:
        numpy.ndarray of shape (n,) with sample weights w_i.
    """
    raise NotImplementedError


def brier_score(probs, outcomes):
    """Mean squared error between predicted probabilities and 0/1 outcomes."""
    raise NotImplementedError


def posterior_update(prior_alpha, prior_beta, weighted_obs):
    """Beta-Bernoulli posterior update under credential-weighted observations."""
    raise NotImplementedError


def write_results(payload: dict, path: str) -> None:
    """Write a results payload to JSON with stable key ordering."""
    raise NotImplementedError


def read_results(path: str) -> dict:
    """Load a previously written results payload from JSON."""
    raise NotImplementedError
