"""E4: Convergence-rate Brier scores at n=10000 (validates Lemma 13).

For each scenario in {S1, S2, S3}, simulate R replicates of:
    p_star ~ Dir(1,...,1)
    cats ~ Cat(p_star)^n
    weights per scenario (S1=ones, S2=truncated LN, S3=bimodal)
    alpha = ones(K) + weighted update
    p_hat = alpha / sum(alpha)
    brier = sum_k (p_hat_k - p_star_k)^2

Predicted Brier at large n:  asymp_factor / (n_eff_ratio * n)
with asymp_factor = 1 - 2/(K+1) = 9/11 for K=10.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from sim.common import (
    brier_score,
    sample_s2_weights,
    sample_s3_weights,
    weighted_dirichlet_alpha,
)


K: int = 10
R_DEFAULT: int = 1000
N_GRID: tuple[int, ...] = (10, 30, 100, 300, 1000, 3000, 10000)
SCENARIOS: tuple[str, ...] = ("S1", "S2", "S3")
N_EFF_RATIOS: dict[str, float] = {"S1": 1.000, "S2": 0.919, "S3": 0.712}
ASYMP_FACTOR: float = 1.0 - 2.0 / (K + 1)


def predicted_brier(scenario: str, n: int) -> float:
    """Lemma-13 prediction: asymp_factor / (n_eff_ratio(scenario) * n)."""
    return ASYMP_FACTOR / (N_EFF_RATIOS[scenario] * n)


def measured_brier(scenario: str, n: int, R: int, seed: int = 42) -> float:
    """Mean Brier over R replicates at (scenario, n) using the spec'd seed."""
    scenario_idx = SCENARIOS.index(scenario)
    n_idx = N_GRID.index(n)
    rng = np.random.default_rng(seed=seed + 1000 * scenario_idx + n_idx)
    prior = np.ones(K)
    briers = np.empty(R, dtype=float)
    for r in range(R):
        p_star = rng.dirichlet(prior)
        cats = rng.choice(K, size=n, p=p_star)
        if scenario == "S1":
            w = np.ones(n)
        elif scenario == "S2":
            w = sample_s2_weights(n, rng)
        else:
            w = sample_s3_weights(n, rng)
        alpha = weighted_dirichlet_alpha(prior, cats, w)
        p_hat = alpha / alpha.sum()
        briers[r] = brier_score(p_hat, p_star)
    return float(briers.mean())


def run(
    R: int = R_DEFAULT, out_dir: str | None = None, seed: int = 42
) -> dict:
    """Run E4 across all scenarios and n; optionally write e4.json into out_dir."""
    results: dict[str, dict] = {}
    for scenario in SCENARIOS:
        n_data: dict[int, dict] = {}
        for n in N_GRID:
            pred = predicted_brier(scenario, n)
            meas = measured_brier(scenario, n, R, seed=seed)
            n_data[n] = {
                "pred_brier": pred,
                "meas_brier": meas,
                "ratio": meas / pred,
            }
        results[scenario] = {
            "n_eff_ratio": N_EFF_RATIOS[scenario],
            "n_data": n_data,
        }
    payload = {
        "R": R,
        "seed": seed,
        "K": K,
        "asymp_factor": ASYMP_FACTOR,
        "n_grid": list(N_GRID),
        "scenarios": list(SCENARIOS),
        "results": results,
    }
    if out_dir is not None:
        out_path = Path(out_dir) / "e4.json"
        out_path.parent.mkdir(parents=True, exist_ok=True)
        with out_path.open("w") as fh:
            json.dump(to_serializable(payload), fh, indent=2)
    return payload


def to_serializable(payload: dict) -> dict:
    out_results: dict[str, dict] = {}
    for scenario, r in payload["results"].items():
        out_results[scenario] = {
            "n_eff_ratio": r["n_eff_ratio"],
            "n_data": {str(n): v for n, v in r["n_data"].items()},
        }
    return {
        "R": payload["R"],
        "seed": payload.get("seed", 42),
        "K": payload["K"],
        "asymp_factor": payload["asymp_factor"],
        "n_grid": payload["n_grid"],
        "scenarios": payload["scenarios"],
        "results": out_results,
    }


def _print_full_table(payload: dict) -> None:
    print("Measured Brier x 1e5 across n:")
    header = f"{'scenario':<10}" + "".join(f"{n:>10}" for n in N_GRID)
    print(header)
    for scenario in SCENARIOS:
        row = f"{scenario:<10}"
        for n in N_GRID:
            meas = payload["results"][scenario]["n_data"][n]["meas_brier"]
            row += f"{meas * 1e5:>10.2f}"
        print(row)


def _print_verdict_table(payload: dict) -> bool:
    print("\nVerdict at n=10000 (target tolerance: ratio in [0.9, 1.1]):")
    print(f"{'scenario':<10}{'pred x 1e5':<14}{'meas x 1e5':<14}{'ratio':<10}")
    all_pass = True
    for scenario in SCENARIOS:
        r = payload["results"][scenario]["n_data"][10_000]
        ratio = r["ratio"]
        if not (0.9 <= ratio <= 1.1):
            all_pass = False
        print(
            f"{scenario:<10}"
            f"{r['pred_brier'] * 1e5:<14.2f}"
            f"{r['meas_brier'] * 1e5:<14.2f}"
            f"{ratio:<10.4f}"
        )
    print(f"\nH4: {'PASS' if all_pass else 'FAIL'} (all three ratios in [0.9, 1.1])")
    return all_pass


def main() -> int:
    out_dir = str(Path(__file__).parent / "results")
    payload = run(R_DEFAULT, out_dir=out_dir, seed=42)
    _print_full_table(payload)
    ok = _print_verdict_table(payload)
    print(f"\nWrote {Path(out_dir) / 'e4.json'}")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
