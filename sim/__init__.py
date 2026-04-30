"""Simulation experiments E3-E6 for the ZK Safety Reporting paper.

Submodules:
    common         Shared RNG, scoring, and I/O helpers.
    e3_sybil       E3: Sybil crossover N*/M (validates Proposition 10).
    e4_convergence E4: Convergence-rate Brier scores (validates Lemma 13).
    e5_dp_zk       E5: DP-ZK gap across epsilon (validates Section 5.5).
    e6_multi_epoch E6: Multi-epoch invariance of N*/M (validates Proposition 11).
    validate_all   Top-level driver that runs E3-E6 and writes results.json.
    figures        Plotting helpers for paper figures.
"""

__version__ = "0.1.0"
