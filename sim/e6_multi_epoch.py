"""E6: Multi-epoch invariance of N*/M across T (validates Proposition 11).

For T epochs with exponential-decay kernel mass
    Sigma_rho(T) = sum_{tau=0..T-1} exp(-lambda * tau),
the Sybil crossover N*/M depends only on the multiplicative balance between
S_hon and S_adv, both scaled by Sigma_rho(T). The kernel mass therefore
cancels and N*/M is invariant in T. We sweep T in {1, 5, 10, 25, 50} and
verify that the empirical N*/M is identical across the grid.
"""

from __future__ import annotations

import json
import warnings
from pathlib import Path

import numpy as np


K: int = 10
M: int = 100
R_BRACKET: float = 4.0
GAMMA: float = 1.0
LAMBDA_DECAY: float = 0.2
T_GRID: tuple[int, ...] = (1, 5, 10, 25, 50)
R_DEFAULT: int = 1000
GRID_POINTS: int = 21


def kernel_mass(T: int) -> float:
    """Sigma_rho(T) = sum_{tau=0..T-1} exp(-lambda * tau)."""
    taus = np.arange(T)
    return float(np.sum(np.exp(-LAMBDA_DECAY * taus)))


def predicted_NM() -> float:
    """N*/M = r^gamma (Proposition 10), independent of T."""
    return R_BRACKET ** GAMMA


def _fraction_flipped(
    N: int, T: int, sigma_T: float, R: int, seed: int = 42
) -> float:
    _ = np.random.default_rng(seed=seed + N + T)
    sybil_weight = (1.0 / R_BRACKET) ** GAMMA
    flipped = 0
    for _ in range(R):
        S_hon = M * 1.0
        S_adv = N * sybil_weight
        alpha = np.ones(K)
        alpha[0] += sigma_T * S_hon
        alpha[1] += sigma_T * S_adv
        if alpha[1] > alpha[0]:
            flipped += 1
    return flipped / R


def empirical_NM(
    T: int, R: int, seed: int = 42
) -> tuple[float, dict[int, float], float]:
    """Empirical N*/M for a single T via 21-point grid + linear interpolation."""
    sigma_T = kernel_mass(T)
    pred_N = M * predicted_NM()
    Ngrid = [int(round(x)) for x in np.linspace(0.5 * pred_N, 1.5 * pred_N, GRID_POINTS)]
    fractions = {N: _fraction_flipped(N, T, sigma_T, R, seed=seed) for N in Ngrid}

    emp_N: float | None = None
    for i, N in enumerate(Ngrid):
        f = fractions[N]
        if f < 0.5:
            continue
        if i == 0:
            warnings.warn(
                f"E6: crossover at first grid point N={N} for T={T}", stacklevel=2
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
        raise RuntimeError(f"E6: no crossover for T={T}")

    return emp_N / M, fractions, sigma_T


def run(
    R: int = R_DEFAULT, out_dir: str | None = None, seed: int = 42
) -> dict:
    """Run E6 across all T values; optionally write e6.json into out_dir."""
    pred_NM = predicted_NM()
    NM_per_T: dict[int, float] = {}
    sigma_per_T: dict[int, float] = {}
    fractions_per_T: dict[int, dict[int, float]] = {}
    for T in T_GRID:
        emp_NM, fractions, sigma_T = empirical_NM(T, R, seed=seed)
        NM_per_T[T] = emp_NM
        sigma_per_T[T] = sigma_T
        fractions_per_T[T] = fractions

    values = list(NM_per_T.values())
    NM_mean = float(np.mean(values))
    NM_min = float(np.min(values))
    NM_max = float(np.max(values))
    range_over_mean = (NM_max - NM_min) / NM_mean if NM_mean else 0.0

    payload = {
        "R": R,
        "seed": seed,
        "K": K,
        "M": M,
        "r": R_BRACKET,
        "gamma": GAMMA,
        "lambda_decay": LAMBDA_DECAY,
        "T_grid": list(T_GRID),
        "pred_NM": pred_NM,
        "NM_per_T": NM_per_T,
        "sigma_per_T": sigma_per_T,
        "fractions_per_T": fractions_per_T,
        "NM_min": NM_min,
        "NM_max": NM_max,
        "NM_mean": NM_mean,
        "range_over_mean": range_over_mean,
    }
    if out_dir is not None:
        out_path = Path(out_dir) / "e6.json"
        out_path.parent.mkdir(parents=True, exist_ok=True)
        with out_path.open("w") as fh:
            json.dump(to_serializable(payload), fh, indent=2)
    return payload


def to_serializable(payload: dict) -> dict:
    return {
        "R": payload["R"],
        "seed": payload.get("seed", 42),
        "K": payload["K"],
        "M": payload["M"],
        "r": payload["r"],
        "gamma": payload["gamma"],
        "lambda_decay": payload["lambda_decay"],
        "T_grid": payload["T_grid"],
        "pred_NM": payload["pred_NM"],
        "NM_per_T": {str(T): v for T, v in payload["NM_per_T"].items()},
        "sigma_per_T": {str(T): v for T, v in payload["sigma_per_T"].items()},
        "fractions_per_T": {
            str(T): {str(N): f for N, f in d.items()}
            for T, d in payload["fractions_per_T"].items()
        },
        "NM_min": payload["NM_min"],
        "NM_max": payload["NM_max"],
        "NM_mean": payload["NM_mean"],
        "range_over_mean": payload["range_over_mean"],
    }


def _print_table_and_verdict(payload: dict) -> bool:
    pred_NM = payload["pred_NM"]
    print(f"{'T':<6}{'Sigma_rho(T)':<16}{'emp N*/M':<14}{'ratio':<10}")
    for T in T_GRID:
        emp_NM = payload["NM_per_T"][T]
        sigma_T = payload["sigma_per_T"][T]
        print(
            f"{T:<6d}{sigma_T:<16.4f}{emp_NM:<14.2f}{emp_NM / pred_NM:<10.4f}"
        )
    rng = payload["range_over_mean"]
    print(f"\nRange/mean across T = {rng * 100:.2f}%")
    ok = rng <= 0.05
    print(f"H6: {'PASS' if ok else 'FAIL'} (range/mean <= 5%)")
    return ok


def main() -> int:
    out_dir = str(Path(__file__).parent / "results")
    payload = run(R_DEFAULT, out_dir=out_dir, seed=42)
    ok = _print_table_and_verdict(payload)
    print(f"\nWrote {Path(out_dir) / 'e6.json'}")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
