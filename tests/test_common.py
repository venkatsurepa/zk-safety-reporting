"""Unit tests for sim.common."""

from __future__ import annotations

import math

import numpy as np
import pytest

from sim import common


# --- 1. total_variation -----------------------------------------------------


def test_tv_uniform_self_zero():
    p = np.full(10, 0.1)
    assert math.isclose(common.total_variation(p, p), 0.0, rel_tol=1e-12, abs_tol=1e-12)


def test_tv_disjoint_point_masses_one():
    tv = common.total_variation([1, 0, 0, 0], [0, 1, 0, 0])
    assert math.isclose(tv, 1.0, rel_tol=1e-12, abs_tol=1e-12)


def test_tv_two_atoms_self_zero():
    tv = common.total_variation([0.5, 0.5], [0.5, 0.5])
    assert math.isclose(tv, 0.0, rel_tol=1e-12, abs_tol=1e-12)


# --- 2. brier_score ---------------------------------------------------------


def test_brier_self_zero():
    p = np.array([0.2, 0.3, 0.5])
    assert common.brier_score(p, p) == 0.0


def test_brier_disjoint_two():
    assert common.brier_score([1, 0], [0, 1]) == 2.0


# --- 3. sample_s2_weights ---------------------------------------------------


def test_s2_analytic_moments_match_paper_targets():
    e_w, e_w2 = common.s2_moments_analytic()
    assert abs(e_w - 0.6211) < 1e-3, f"E[w] analytic = {e_w}"
    assert abs(e_w2 - 0.4199) < 1e-3, f"E[w^2] analytic = {e_w2}"


def test_s2_empirical_mean_matches_analytic():
    rng = np.random.default_rng(2026)
    n = 1_000_000
    samples = common.sample_s2_weights(n, rng)
    e_w_analytic, _ = common.s2_moments_analytic()
    diff = abs(samples.mean() - e_w_analytic)
    # 5 * sigma_w / sqrt(N) with sigma_w ~ 0.185 and N = 1e6 -> ~9.25e-4
    assert diff < 9.25e-4, f"|empirical - analytic| = {diff}"


def test_s2_samples_within_bounds():
    rng = np.random.default_rng(2026)
    samples = common.sample_s2_weights(10_000, rng)
    assert np.all(samples >= 0.3)
    assert np.all(samples <= 1.0)


def test_s2_returns_exactly_n_samples():
    rng = np.random.default_rng(2026)
    for n in (1, 7, 100, 1_000, 10_000):
        samples = common.sample_s2_weights(n, rng)
        assert samples.shape == (n,), f"got shape {samples.shape} for n={n}"


# --- 4. sample_s3_weights ---------------------------------------------------


def test_s3_only_two_values():
    rng = np.random.default_rng(2026)
    samples = common.sample_s3_weights(10_000, rng)
    unique = set(np.unique(samples).tolist())
    assert unique <= {0.3, 1.0}


def test_s3_high_fraction_close_to_0_2():
    rng = np.random.default_rng(2026)
    n = 100_000
    samples = common.sample_s3_weights(n, rng)
    frac_high = samples[samples == 1.0].size / n
    assert 0.19 <= frac_high <= 0.21, f"frac at 1.0 = {frac_high}"
    assert np.isclose(frac_high, 0.2, atol=0.01)


# --- 5. weighted_dirichlet_alpha --------------------------------------------


def test_weighted_dirichlet_alpha_unit_weights():
    alpha = common.weighted_dirichlet_alpha(
        prior=np.array([1, 1, 1]),
        cats=np.array([0, 0, 1, 2, 2]),
        weights=np.array([1, 1, 1, 1, 1]),
    )
    np.testing.assert_array_equal(alpha, np.array([3.0, 2.0, 3.0]))


def test_weighted_dirichlet_alpha_fractional_weight():
    alpha = common.weighted_dirichlet_alpha(
        prior=np.array([1, 1]),
        cats=np.array([0]),
        weights=np.array([0.5]),
    )
    np.testing.assert_allclose(alpha, np.array([1.5, 1.0]))
