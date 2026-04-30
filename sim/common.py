"""Shared utilities for simulation experiments E3-E6.

Functions in this module are the building blocks reused across
`e3_sybil`, `e4_convergence`, `e5_dp_zk`, and `e6_multi_epoch`:

  * total_variation       - TV distance between two discrete distributions.
  * brier_score           - Sum of squared probability errors.
  * sample_s2_weights     - Scenario S2: truncated log-normal credentials.
  * sample_s3_weights     - Scenario S3: bimodal credentials (heavy tail).
  * weighted_dirichlet_alpha - Per equation (3): weighted Dirichlet update.
  * s2_moments_analytic   - Analytic E[w], E[w^2] for S2 (used in tests).
"""

from __future__ import annotations

import math

import numpy as np
from scipy import stats
from scipy.integrate import quad


# Scenario S2 parameters (truncated log-normal LN(mu, sigma) on [a, b]).
_S2_MU: float = -0.4
_S2_SIGMA: float = 0.5
_S2_LO: float = 0.3
_S2_HI: float = 1.0

# Scenario S3 parameters (bimodal credentials).
_S3_HIGH_VAL: float = 1.0
_S3_LOW_VAL: float = 0.3
_S3_HIGH_PROB: float = 0.2


def total_variation(p: np.ndarray, q: np.ndarray) -> float:
    """TV distance between two distributions. Asserts both sum to ~1."""
    p = np.asarray(p, dtype=float)
    q = np.asarray(q, dtype=float)
    assert math.isclose(p.sum(), 1.0, abs_tol=1e-9), f"p sums to {p.sum()}, not 1"
    assert math.isclose(q.sum(), 1.0, abs_tol=1e-9), f"q sums to {q.sum()}, not 1"
    return 0.5 * float(np.abs(p - q).sum())


def brier_score(p_hat: np.ndarray, p_star: np.ndarray) -> float:
    """Sum_k (p_hat_k - p_star_k)^2."""
    p_hat = np.asarray(p_hat, dtype=float)
    p_star = np.asarray(p_star, dtype=float)
    return float(np.sum((p_hat - p_star) ** 2))


def sample_s2_weights(n: int, rng: np.random.Generator) -> np.ndarray:
    """Truncated log-normal LN(mu=-0.4, sigma=0.5) on [0.3, 1.0]."""
    accepted: list[np.ndarray] = []
    total = 0
    while total < n:
        proposals = rng.lognormal(mean=_S2_MU, sigma=_S2_SIGMA, size=2 * n)
        mask = (proposals >= _S2_LO) & (proposals <= _S2_HI)
        kept = proposals[mask]
        accepted.append(kept)
        total += kept.size
    return np.concatenate(accepted)[:n]


def sample_s3_weights(n: int, rng: np.random.Generator) -> np.ndarray:
    """20% w=1.0, 80% w=0.3 (heavy-tail scenario)."""
    is_high = rng.random(n) < _S3_HIGH_PROB
    return np.where(is_high, _S3_HIGH_VAL, _S3_LOW_VAL)


def weighted_dirichlet_alpha(
    prior: np.ndarray, cats: np.ndarray, weights: np.ndarray
) -> np.ndarray:
    """alpha_k = prior_k + sum_i w_i * 1[cats_i = k]."""
    alpha = np.asarray(prior, dtype=float).copy()
    cats = np.asarray(cats, dtype=int)
    weights = np.asarray(weights, dtype=float)
    np.add.at(alpha, cats, weights)
    return alpha


def s2_moments_analytic() -> tuple[float, float]:
    """Analytic E[w], E[w^2] for the S2 truncated log-normal."""
    scale = math.exp(_S2_MU)
    z = stats.lognorm.cdf(_S2_HI, s=_S2_SIGMA, scale=scale) - stats.lognorm.cdf(
        _S2_LO, s=_S2_SIGMA, scale=scale
    )
    pdf = lambda x: stats.lognorm.pdf(x, s=_S2_SIGMA, scale=scale)
    e_w, _ = quad(lambda x: x * pdf(x), _S2_LO, _S2_HI)
    e_w2, _ = quad(lambda x: (x ** 2) * pdf(x), _S2_LO, _S2_HI)
    return e_w / z, e_w2 / z
