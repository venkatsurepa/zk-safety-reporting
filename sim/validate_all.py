"""Top-level driver: runs E3-E6, writes results.json, prints master summary.

Usage:
    python -m sim.validate_all                  # full run, R=1000
    python -m sim.validate_all --quick          # smoke run, R=100
    python -m sim.validate_all --out path/...   # custom output dir
    python -m sim.validate_all --seed 42        # master seed (default 42)
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

from sim.common import s2_moments_analytic, sample_s2_weights, sample_s3_weights
from sim.e3_sybil import GAMMAS as E3_GAMMAS
from sim.e3_sybil import run as run_e3
from sim.e3_sybil import to_serializable as e3_to_serializable
from sim.e4_convergence import N_GRID as E4_N_GRID
from sim.e4_convergence import SCENARIOS as E4_SCENARIOS
from sim.e4_convergence import run as run_e4
from sim.e4_convergence import to_serializable as e4_to_serializable
from sim.e5_dp_zk import EPS_FOR_VERDICT as E5_EPS_VERDICT
from sim.e5_dp_zk import EPS_GRID as E5_EPS_GRID
from sim.e5_dp_zk import run as run_e5
from sim.e5_dp_zk import to_serializable as e5_to_serializable
from sim.e6_multi_epoch import run as run_e6
from sim.e6_multi_epoch import to_serializable as e6_to_serializable


DEFAULT_OUT_DIR = Path(__file__).parent / "results"
MOMENT_SEED = 2026
MOMENT_N = 1_000_000


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    p = argparse.ArgumentParser(prog="sim.validate_all")
    p.add_argument("--quick", action="store_true", help="R=100 instead of 1000 (~10s)")
    p.add_argument("--out", default=str(DEFAULT_OUT_DIR), help="output directory")
    p.add_argument("--seed", type=int, default=42, help="master seed (default 42)")
    return p.parse_args(argv)


def _verify_moments() -> dict:
    rng = np.random.default_rng(MOMENT_SEED)
    s2_samples = sample_s2_weights(MOMENT_N, rng)
    s2_e_w_an, s2_e_w2_an = s2_moments_analytic()
    s2_e_w_mc = float(s2_samples.mean())
    s2_e_w2_mc = float((s2_samples ** 2).mean())

    rng_s3 = np.random.default_rng(MOMENT_SEED)
    s3_samples = sample_s3_weights(MOMENT_N, rng_s3)
    s3_e_w_mc = float(s3_samples.mean())
    s3_e_w_an = 0.2 * 1.0 + 0.8 * 0.3  # = 0.44, exact

    return {
        "s2": {
            "E_w_analytic": s2_e_w_an,
            "E_w_mc": s2_e_w_mc,
            "E_w_diff": abs(s2_e_w_mc - s2_e_w_an),
            "E_w2_analytic": s2_e_w2_an,
            "E_w2_mc": s2_e_w2_mc,
            "E_w2_diff": abs(s2_e_w2_mc - s2_e_w2_an),
            "n_samples": MOMENT_N,
            "seed": MOMENT_SEED,
        },
        "s3": {
            "E_w_analytic": s3_e_w_an,
            "E_w_mc": s3_e_w_mc,
            "n_samples": MOMENT_N,
            "seed": MOMENT_SEED,
        },
    }


def _compute_verdicts(e3, e4, e5, e6) -> dict[str, bool]:
    h3 = all(0.8 <= e3["results"][g]["ratio"] <= 1.2 for g in E3_GAMMAS)
    h4 = all(
        0.9 <= e4["results"][s]["n_data"][10_000]["ratio"] <= 1.1
        for s in E4_SCENARIOS
    )
    h5 = all(
        0.5 <= e5["results"][eps]["ratio"] <= 2.0 for eps in E5_EPS_VERDICT
    )
    h6 = e6["range_over_mean"] <= 0.05
    return {"H3": h3, "H4": h4, "H5": h5, "H6": h6}


def _moment_verdicts(moments: dict) -> dict[str, bool]:
    return {
        "S2_E_w": moments["s2"]["E_w_diff"] < 1e-3,
        "S2_E_w2": moments["s2"]["E_w2_diff"] < 1e-3,
    }


def _print_master_summary(e3, e4, e5, e6, moments, verdicts, mom_verdicts) -> None:
    pad = lambda s, w: f"{s:<{w}}"
    print()
    print("Master Summary")
    print("==============")
    header = (
        f"{'Experiment':<14}{'Hypothesis':<16}{'Predicted':<13}"
        f"{'Measured':<13}{'Status':<40}"
    )
    print(header)
    print("-" * len(header))

    # E3
    for g in E3_GAMMAS:
        r = e3["results"][g]
        status = (
            f"PASS (ratio {r['ratio']:.3f} in [0.8, 1.2])"
            if 0.8 <= r["ratio"] <= 1.2
            else f"FAIL (ratio {r['ratio']:.3f})"
        )
        print(
            f"{pad(f'E3 gamma={g}', 14)}{pad('r^gamma', 16)}"
            f"{r['pred_NM']:<13.3f}{r['emp_NM']:<13.3f}{status:<40}"
        )

    # E4 (verdict at n=10000)
    for s in E4_SCENARIOS:
        r = e4["results"][s]["n_data"][10_000]
        ratio = r["ratio"]
        status = (
            f"PASS (ratio {ratio:.3f} in [0.9, 1.1])"
            if 0.9 <= ratio <= 1.1
            else f"FAIL (ratio {ratio:.3f})"
        )
        print(
            f"{pad(f'E4 {s} n=1e4', 14)}{pad('Brier ~ c/n', 16)}"
            f"{r['pred_brier']:<13.2e}{r['meas_brier']:<13.2e}{status:<40}"
        )

    # E5 (verdict at eps in {0.5, 1, 2, 5})
    for eps in E5_EPS_GRID:
        r = e5["results"][eps]
        ratio = r["ratio"]
        in_verdict = eps in E5_EPS_VERDICT
        if not in_verdict:
            status = f"INFO (ratio {ratio:.3f}, eps=0.1 excluded)"
        elif 0.5 <= ratio <= 2.0:
            status = f"PASS (ratio {ratio:.3f} in [0.5, 2.0])"
        else:
            status = f"FAIL (ratio {ratio:.3f})"
        print(
            f"{pad(f'E5 eps={eps}', 14)}{pad('2n/(eps^2 a0^2)', 16)}"
            f"{r['pred']:<13.2e}{r['gap']:<13.2e}{status:<40}"
        )

    # E6 (single row)
    rng = e6["range_over_mean"]
    status = f"PASS (<= 5%)" if rng <= 0.05 else f"FAIL ({rng * 100:.2f}%)"
    print(
        f"{pad('E6 range/mu', 14)}{pad('T-invariant', 16)}"
        f"{'0.00%':<13}{rng * 100:<13.2f}{status:<40}"
    )

    print()
    print("Distributional verification:")
    s2 = moments["s2"]
    s3 = moments["s3"]
    s2_w_status = "PASS" if mom_verdicts["S2_E_w"] else "FAIL"
    s2_w2_status = "PASS" if mom_verdicts["S2_E_w2"] else "FAIL"
    print(
        f"  - S2 E[w] analytic: {s2['E_w_analytic']:.6f}, "
        f"MC at {MOMENT_N:.0e} samples: {s2['E_w_mc']:.6f} "
        f"({s2_w_status}, |diff|={s2['E_w_diff']:.2e})"
    )
    print(
        f"  - S2 E[w^2] analytic: {s2['E_w2_analytic']:.6f}, "
        f"MC: {s2['E_w2_mc']:.6f} "
        f"({s2_w2_status}, |diff|={s2['E_w2_diff']:.2e})"
    )
    print(
        f"  - S3 E[w] = {s3['E_w_analytic']:.2f} (analytical, exact); "
        f"MC: {s3['E_w_mc']:.4f}"
    )

    print()
    statuses = [f"{k}: {'PASS' if v else 'FAIL'}" for k, v in verdicts.items()]
    overall = all(verdicts.values())
    print(
        f"All hypotheses ({', '.join(verdicts.keys())}): "
        f"{'PASS' if overall else 'FAIL'}  [{', '.join(statuses)}]"
    )


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    R = 100 if args.quick else 1000
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)

    print(f"Running E3-E6 with R={R}, seed={args.seed}, out_dir={out_dir} ...")
    e3 = run_e3(R=R, out_dir=str(out_dir), seed=args.seed)
    e4 = run_e4(R=R, out_dir=str(out_dir), seed=args.seed)
    e5 = run_e5(R=R, out_dir=str(out_dir), seed=args.seed)
    e6 = run_e6(R=R, out_dir=str(out_dir), seed=args.seed)
    moments = _verify_moments()

    verdicts = _compute_verdicts(e3, e4, e5, e6)
    mom_verdicts = _moment_verdicts(moments)

    results_all = {
        "config": {"R": R, "seed": args.seed, "quick": args.quick},
        "e3": e3_to_serializable(e3),
        "e4": e4_to_serializable(e4),
        "e5": e5_to_serializable(e5),
        "e6": e6_to_serializable(e6),
        "moments": moments,
        "verdict": {
            "H3": "PASS" if verdicts["H3"] else "FAIL",
            "H4": "PASS" if verdicts["H4"] else "FAIL",
            "H5": "PASS" if verdicts["H5"] else "FAIL",
            "H6": "PASS" if verdicts["H6"] else "FAIL",
            "all": "PASS" if all(verdicts.values()) else "FAIL",
        },
    }
    with (out_dir / "results.json").open("w") as fh:
        json.dump(results_all, fh, indent=2)

    _print_master_summary(e3, e4, e5, e6, moments, verdicts, mom_verdicts)
    print(f"\nWrote {out_dir}/results.json (and per-experiment e3..e6.json)")
    return 0 if all(verdicts.values()) else 1


if __name__ == "__main__":
    raise SystemExit(main())
