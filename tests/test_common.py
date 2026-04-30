"""Tests for sim.common (RNG determinism, scenario draws, scoring helpers)."""

from __future__ import annotations

import pytest

from sim import common


def test_master_seed_is_42():
    assert common.MASTER_SEED == 42


@pytest.mark.skip(reason="stub — implementations land in prompt 2+")
def test_make_rng_is_deterministic():
    """Same (experiment, cell_id) should produce identical draws across calls."""
    raise NotImplementedError


@pytest.mark.skip(reason="stub — implementations land in prompt 2+")
def test_make_rng_distinct_for_distinct_cells():
    """Distinct cell_ids should yield distinct draws (no accidental collisions)."""
    raise NotImplementedError


@pytest.mark.skip(reason="stub — implementations land in prompt 2+")
def test_draw_scenario_shapes():
    """draw_scenario returns shape (n,) for each of S1, S2, S3."""
    raise NotImplementedError


@pytest.mark.skip(reason="stub — implementations land in prompt 2+")
def test_brier_score_perfect_prediction():
    """Brier score is 0 when probs match outcomes exactly."""
    raise NotImplementedError
