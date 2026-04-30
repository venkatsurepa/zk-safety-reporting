"""Plotting helpers: regenerate paper figures from sim/results/*.json.

Usage:
    python -m sim.figures
"""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # headless

import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402


DEFAULT_RESULTS = Path(__file__).parent / "results"
DEFAULT_FIGURES = Path(__file__).parent / "figures"


def fig_sybil(results_path: str, out_path: str) -> None:
    """E3: empirical fraction-flipped vs N/M for each gamma; predicted at vlines."""
    with open(results_path) as fh:
        data = json.load(fh)

    fig, ax = plt.subplots(figsize=(7, 5))
    items = sorted(data["results"].items(), key=lambda kv: float(kv[0]))
    cmap = plt.get_cmap("viridis")
    for i, (gamma_str, r) in enumerate(items):
        gamma = float(gamma_str)
        fractions = r["fractions"]
        N_strs = sorted(fractions.keys(), key=int)
        Ns = [int(s) for s in N_strs]
        fracs = [fractions[s] for s in N_strs]
        NMs = [N / 100.0 for N in Ns]  # M = 100
        color = cmap(i / max(1, len(items) - 1))
        ax.plot(
            NMs,
            fracs,
            marker="o",
            color=color,
            label=f"gamma={gamma}, pred N*/M={r['pred_NM']:.2f}",
        )
        ax.axvline(x=r["pred_NM"], color=color, linestyle="--", alpha=0.5)

    ax.set_xscale("log")
    ax.set_xlabel("N / M  (sybil count over honest count)")
    ax.set_ylabel("Fraction of replicates with alpha_adv > alpha_hon")
    ax.set_title("E3: Sybil crossover by attack-effort exponent gamma")
    ax.legend(fontsize=8, loc="lower right")
    ax.grid(alpha=0.3, which="both")
    fig.tight_layout()

    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=150)
    plt.close(fig)


def fig_convergence(results_path: str, out_path: str) -> None:
    """E4: log-log Brier vs n for S1/S2/S3, with slope -1 reference line."""
    with open(results_path) as fh:
        data = json.load(fh)

    fig, ax = plt.subplots(figsize=(7, 5))
    n_grid = data["n_grid"]
    cmap = plt.get_cmap("viridis")
    for i, scenario in enumerate(data["scenarios"]):
        n_data = data["results"][scenario]["n_data"]
        ns = [int(n) for n in n_grid]
        meas = [n_data[str(n)]["meas_brier"] for n in ns]
        ax.loglog(
            ns,
            meas,
            marker="o",
            color=cmap(i / max(1, len(data["scenarios"]) - 1)),
            label=(
                f"{scenario}  "
                f"(n_eff={data['results'][scenario]['n_eff_ratio']:.3f})"
            ),
        )

    ref_x = np.array([n_grid[0], n_grid[-1]], dtype=float)
    anchor = data["results"][data["scenarios"][0]]["n_data"][str(n_grid[0])]["meas_brier"]
    ref_y = anchor * (ref_x[0] / ref_x)
    ax.loglog(ref_x, ref_y, linestyle="--", color="grey", alpha=0.6, label="slope -1 (1/n)")

    ax.set_xlabel("n  (reports per cell)")
    ax.set_ylabel("Mean Brier score")
    ax.set_title("E4: Brier convergence across scenarios")
    ax.legend()
    ax.grid(alpha=0.3, which="both")
    fig.tight_layout()

    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=150)
    plt.close(fig)


def fig_pareto(results_path: str, out_path: str) -> None:
    """E5: log-log gap vs eps with predicted curve overlaid."""
    with open(results_path) as fh:
        data = json.load(fh)

    items = sorted(data["results"].items(), key=lambda kv: float(kv[0]))
    eps_list = [float(k) for k, _ in items]
    gaps = [v["gap"] for _, v in items]
    preds = [v["pred"] for _, v in items]

    fig, ax = plt.subplots(figsize=(7, 5))
    ax.loglog(eps_list, preds, linestyle="--", marker="s", color="grey",
              label="Predicted gap  2n / (eps^2 alpha_0^2)")
    ax.loglog(eps_list, gaps, marker="o", color="C0", label="Empirical gap")
    ax.set_xlabel("eps")
    ax.set_ylabel("Brier gap  (B_DP - B_ZK)")
    ax.set_title("E5: DP-ZK utility gap")
    ax.legend()
    ax.grid(alpha=0.3, which="both")
    fig.tight_layout()

    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=150)
    plt.close(fig)


def main() -> int:
    DEFAULT_FIGURES.mkdir(parents=True, exist_ok=True)
    fig_sybil(str(DEFAULT_RESULTS / "e3.json"), str(DEFAULT_FIGURES / "sybil.png"))
    fig_convergence(
        str(DEFAULT_RESULTS / "e4.json"), str(DEFAULT_FIGURES / "convergence.png")
    )
    fig_pareto(str(DEFAULT_RESULTS / "e5.json"), str(DEFAULT_FIGURES / "pareto.png"))
    print(f"Wrote 3 figures to {DEFAULT_FIGURES}/")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
