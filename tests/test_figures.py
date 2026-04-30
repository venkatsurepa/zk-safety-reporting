"""Tests that figure generation succeeds and produces non-trivial PNGs.

Claude Code can't see images, so we verify:
  - each PNG file exists,
  - each PNG is at least 5KB (i.e. not an empty/error stub),
  - matplotlib emitted no warnings during plotting.

We run the experiments at a low R into a tmp dir to keep the test fast.
"""

from __future__ import annotations

import warnings
from pathlib import Path

import pytest

from sim import e3_sybil, e4_convergence, e5_dp_zk, e6_multi_epoch, figures


@pytest.fixture(scope="module")
def figs_dir(tmp_path_factory: pytest.TempPathFactory) -> Path:
    res_dir = tmp_path_factory.mktemp("results")
    out_dir = tmp_path_factory.mktemp("figures")

    e3_sybil.run(R=50, out_dir=str(res_dir))
    e4_convergence.run(R=50, out_dir=str(res_dir))
    e5_dp_zk.run(R=50, out_dir=str(res_dir))
    e6_multi_epoch.run(R=50, out_dir=str(res_dir))

    with warnings.catch_warnings(record=True) as captured:
        warnings.simplefilter("always")
        figures.fig_sybil(str(res_dir / "e3.json"), str(out_dir / "sybil.png"))
        figures.fig_convergence(
            str(res_dir / "e4.json"), str(out_dir / "convergence.png")
        )
        figures.fig_pareto(str(res_dir / "e5.json"), str(out_dir / "pareto.png"))

    mpl_warnings = [
        w
        for w in captured
        if "matplotlib" in (w.filename or "").lower()
        or "matplotlib" in str(w.category).lower()
    ]
    assert not mpl_warnings, (
        "matplotlib emitted warnings: "
        + "; ".join(f"{w.category.__name__}: {w.message}" for w in mpl_warnings)
    )
    return out_dir


def test_sybil_png_exists_and_nontrivial(figs_dir: Path) -> None:
    p = figs_dir / "sybil.png"
    assert p.exists(), f"missing: {p}"
    assert p.stat().st_size > 5 * 1024, f"too small: {p.stat().st_size} bytes"


def test_convergence_png_exists_and_nontrivial(figs_dir: Path) -> None:
    p = figs_dir / "convergence.png"
    assert p.exists(), f"missing: {p}"
    assert p.stat().st_size > 5 * 1024, f"too small: {p.stat().st_size} bytes"


def test_pareto_png_exists_and_nontrivial(figs_dir: Path) -> None:
    p = figs_dir / "pareto.png"
    assert p.exists(), f"missing: {p}"
    assert p.stat().st_size > 5 * 1024, f"too small: {p.stat().st_size} bytes"
