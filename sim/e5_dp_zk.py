"""E5: DP-ZK utility gap (validates Section 5.5).

DP mechanism (per the paper, NOT standard per-category DP):
  Each individual report adds 1 + Lap(1/eps) to its category's alpha_k.
  Total noise on alpha_k after n_k reports is sum of n_k iid Laplace(1/eps).
  After accumulation, project alpha_k = max(alpha_min, alpha_k).
  This yields the predicted gap formula 2n / (eps^2 * (K + n)^2).

For each eps, simulate ZK (clean Bayesian update with weight 1) alongside
DP (same updates but with per-report Laplace noise + projection). Report the
empirical gap = mean(B_DP) - mean(B_ZK) and its ratio to the predicted gap.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from sim.common import brier_score


K: int = 10
N: int = 100
ALPHA_MIN: float = 0.5
R_DEFAULT: int = 1000
EPS_GRID: tuple[float, ...] = (0.1, 0.5, 1.0, 2.0, 5.0)
EPS_FOR_VERDICT: tuple[float, ...] = (0.5, 1.0, 2.0, 5.0)


def predicted_gap(eps: float) -> float:
    """Section-5.5 closed form: 2n / (eps^2 * (K + n)^2)."""
    return 2.0 * N / ((eps ** 2) * ((K + N) ** 2))


def empirical(eps: float, R: int, seed: int = 42) -> tuple[float, float, float]:
    """Returns (mean B_ZK, mean B_DP, gap = B_DP - B_ZK) for a single eps."""
    ei = EPS_GRID.index(eps)
    rng = np.random.default_rng(seed=seed + ei)
    prior = np.ones(K)
    briers_zk: list[float] = []
    briers_dp: list[float] = []
    for _ in range(R):
        p_star = rng.dirichlet(prior)
        cats = rng.choice(K, size=N, p=p_star)
        n_k = np.bincount(cats, minlength=K).astype(float)

        alpha_zk = np.ones(K) + n_k

        per_report_noise = rng.laplace(scale=1.0 / eps, size=N)
        alpha_dp = np.ones(K) + n_k.copy()
        for i in range(N):
            alpha_dp[cats[i]] += per_report_noise[i]
        alpha_dp = np.maximum(ALPHA_MIN, alpha_dp)

        briers_zk.append(brier_score(alpha_zk / alpha_zk.sum(), p_star))
        briers_dp.append(brier_score(alpha_dp / alpha_dp.sum(), p_star))

    mean_zk = float(np.mean(briers_zk))
    mean_dp = float(np.mean(briers_dp))
    return mean_zk, mean_dp, mean_dp - mean_zk


def run(
    R: int = R_DEFAULT, out_dir: str | None = None, seed: int = 42
) -> dict:
    """Run E5 across all eps values; optionally write e5.json into out_dir."""
    results: dict[float, dict] = {}
    for eps in EPS_GRID:
        b_zk, b_dp, gap = empirical(eps, R, seed=seed)
        pred = predicted_gap(eps)
        results[eps] = {
            "B_ZK": b_zk,
            "B_DP": b_dp,
            "gap": gap,
            "pred": pred,
            "ratio": gap / pred,
        }
    payload = {
        "R": R,
        "seed": seed,
        "K": K,
        "n": N,
        "alpha_min": ALPHA_MIN,
        "eps_grid": list(EPS_GRID),
        "results": results,
    }
    if out_dir is not None:
        out_path = Path(out_dir) / "e5.json"
        out_path.parent.mkdir(parents=True, exist_ok=True)
        with out_path.open("w") as fh:
            json.dump(to_serializable(payload), fh, indent=2)
    return payload


def to_serializable(payload: dict) -> dict:
    return {
        "R": payload["R"],
        "seed": payload.get("seed", 42),
        "K": payload["K"],
        "n": payload["n"],
        "alpha_min": payload["alpha_min"],
        "eps_grid": payload["eps_grid"],
        "results": {str(eps): r for eps, r in payload["results"].items()},
    }


def _print_table_and_verdict(payload: dict) -> bool:
    print(
        f"{'eps':<8}{'B_ZK':<12}{'B_DP':<12}{'gap':<14}{'pred':<14}{'ratio':<10}"
    )
    all_pass = True
    for eps in EPS_GRID:
        r = payload["results"][eps]
        ratio = r["ratio"]
        in_verdict = eps in EPS_FOR_VERDICT
        if in_verdict and not (0.5 <= ratio <= 2.0):
            all_pass = False
        marker = "" if in_verdict else "  (excluded)"
        print(
            f"{eps:<8.2f}"
            f"{r['B_ZK']:<12.5f}"
            f"{r['B_DP']:<12.5f}"
            f"{r['gap']:<14.5f}"
            f"{r['pred']:<14.5f}"
            f"{ratio:<10.4f}"
            f"{marker}"
        )
    print(
        f"\nH5: {'PASS' if all_pass else 'FAIL'} "
        f"(eps in {{0.5, 1, 2, 5}} ratios in [0.5, 2.0])"
    )
    return all_pass


def main() -> int:
    out_dir = str(Path(__file__).parent / "results")
    payload = run(R_DEFAULT, out_dir=out_dir, seed=42)
    ok = _print_table_and_verdict(payload)
    print(f"\nWrote {Path(out_dir) / 'e5.json'}")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
