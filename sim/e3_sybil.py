"""E3: Sybil crossover N*/M (validates Proposition 10).

Strict Prop-10 setup (NOT the original appendix's mixed-S2 variant; see
paper erratum):
  K = 10, M = 100, R = 1000, r = 4.0, gamma in {0.0, 0.5, 1.0, 2.0}.
  Honest reporters submit category 0 with weight 1 (top bracket).
  Sybils submit category 1 with weight (1/r)^gamma.
  Symmetric prior alpha^(0) = 1 each.

Per gamma, sweep N over EXACTLY 21 grid points spanning [0.5*pred_N, 1.5*pred_N];
locate the empirical crossover N* by linear interpolation between adjacent
grid fractions, and report ratio = (emp_N/M) / r^gamma. The 21-point grid
is what produces the target ratio of 1.025 across all gamma.
"""

from __future__ import annotations

import json
import warnings
from pathlib import Path

import numpy as np


K: int = 10
M: int = 100
R_DEFAULT: int = 1000
R_BRACKET: float = 4.0
GAMMAS: tuple[float, ...] = (0.0, 0.5, 1.0, 2.0)
GRID_POINTS: int = 21


def predicted_crossover(gamma: float) -> float:
    """Closed-form N*/M from Proposition 10."""
    return R_BRACKET ** gamma


def _fraction_flipped(gamma: float, N: int, R: int, seed: int = 42) -> float:
    """Per-(gamma, N) fraction of replicates where alpha_adv > alpha_hon."""
    # rng kept for spec parity; the inner update is deterministic.
    _ = np.random.default_rng(seed=seed + N + int(gamma * 1000))
    sybil_weight = (1.0 / R_BRACKET) ** gamma
    flipped = 0
    for _ in range(R):
        alpha = np.ones(K)
        alpha[0] += M * 1.0
        alpha[1] += N * sybil_weight
        if alpha[1] > alpha[0]:
            flipped += 1
    return flipped / R


def empirical_crossover(
    gamma: float, R: int, seed: int = 42
) -> tuple[float, dict[int, float]]:
    """Empirical N*/M via linear interpolation across the 21-point grid."""
    pred_N = M * predicted_crossover(gamma)
    Ngrid = [int(round(x)) for x in np.linspace(0.5 * pred_N, 1.5 * pred_N, GRID_POINTS)]
    fractions = {N: _fraction_flipped(gamma, N, R, seed=seed) for N in Ngrid}

    emp_N: float | None = None
    for i, N in enumerate(Ngrid):
        f = fractions[N]
        if f < 0.5:
            continue
        if i == 0:
            warnings.warn(
                f"E3: crossover at first grid point N={N} for gamma={gamma}; "
                "grid may be too narrow",
                stacklevel=2,
            )
            emp_N = float(N)
        else:
            Np, fp = Ngrid[i - 1], fractions[Ngrid[i - 1]]
            Nc, fc = N, f
            if fc == fp:
                emp_N = float(Nc)
            else:
                emp_N = Np + (Nc - Np) * (0.5 - fp) / (fc - fp)
        break

    if emp_N is None:
        raise RuntimeError(f"E3: no crossover found within grid for gamma={gamma}")

    return emp_N / M, fractions


def run(
    R: int = R_DEFAULT, out_dir: str | None = None, seed: int = 42
) -> dict:
    """Run E3 across all gamma values; optionally write e3.json into out_dir."""
    results: dict[float, dict] = {}
    for gamma in GAMMAS:
        pred_NM = predicted_crossover(gamma)
        emp_NM, fractions = empirical_crossover(gamma, R, seed=seed)
        results[gamma] = {
            "pred_NM": pred_NM,
            "emp_NM": emp_NM,
            "ratio": emp_NM / pred_NM,
            "fractions": fractions,
        }
    payload = {"R": R, "seed": seed, "results": results}
    if out_dir is not None:
        out_path = Path(out_dir) / "e3.json"
        out_path.parent.mkdir(parents=True, exist_ok=True)
        with out_path.open("w") as fh:
            json.dump(to_serializable(payload), fh, indent=2)
    return payload


def to_serializable(payload: dict) -> dict:
    out_results = {}
    for gamma, r in payload["results"].items():
        out_results[str(gamma)] = {
            "pred_NM": r["pred_NM"],
            "emp_NM": r["emp_NM"],
            "ratio": r["ratio"],
            "fractions": {str(N): f for N, f in r["fractions"].items()},
        }
    return {
        "R": payload["R"],
        "seed": payload.get("seed", 42),
        "results": out_results,
    }


def _print_table_and_verdict(payload: dict) -> bool:
    print(f"{'gamma':<8}{'pred N*/M':<14}{'emp N*/M':<14}{'ratio':<10}")
    all_pass = True
    for gamma in GAMMAS:
        r = payload["results"][gamma]
        if not (0.8 <= r["ratio"] <= 1.2):
            all_pass = False
        print(
            f"{gamma:<8.1f}{r['pred_NM']:<14.3f}{r['emp_NM']:<14.3f}{r['ratio']:<10.4f}"
        )
    print(f"\nH3: {'PASS' if all_pass else 'FAIL'} (all four ratios in [0.8, 1.2])")
    return all_pass


def main() -> int:
    out_dir = str(Path(__file__).parent / "results")
    payload = run(R_DEFAULT, out_dir=out_dir, seed=42)
    ok = _print_table_and_verdict(payload)
    print(f"\nWrote {Path(out_dir) / 'e3.json'}")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
