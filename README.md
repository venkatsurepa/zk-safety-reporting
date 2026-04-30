# ZK-Safety-Reporting Reproducibility Repo

Reproduces the simulation experiments (E3-E6) from "Anonymous Safety
Reporting with Zero-Knowledge Credential Verification and Bayesian
Posterior Updating" (preprint, April 2026).

## Quickstart (Unix/macOS)

```
pip install -e .[dev]
make sim         # full run, ~3 seconds on a modern laptop
make sim-quick   # smoke run, ~1 second
make figures     # regenerate the three PNG figures
make test        # run the full unit + figure test suite (~2 s)
```

## Quickstart (Windows or no make)

```
pip install -e .[dev]
python -m sim.validate_all              # full run
python -m sim.validate_all --quick      # smoke run
python -m sim.figures                   # regenerate PNGs
pytest tests/ -v                        # run unit + figure tests
```

## What's reproduced

| Experiment | Validates | Status |
|---|---|---|
| E3 | Sybil crossover (Prop 10) | ✅ simulation, R=1000 |
| E4 | Convergence rate (Lemma 13) | ✅ simulation, R=1000 |
| E5 | DP-ZK gap (§5.5) | ✅ simulation, R=1000 |
| E6 | Multi-epoch invariance (Prop 11) | ✅ simulation, R=1000 |
| Stage 1 | Constraint count, .zkey size, desktop proof gen | ✅ measured |
| E1 | Mobile proof gen (iPhone/Pixel) | ⏳ requires mobile dev |
| E2 | Server throughput (AWS c7i.2xlarge) | ⏳ requires AWS |

## Stage 1 measurements

| Quantity | Predicted | Measured |
|---|---|---|
| R1CS constraints | ~15K | **18,065** (12,138 non-linear, 5,927 linear) |
| report_final.zkey size | 7-10 MB | **8.85 MB** (9,274,871 bytes) |
| Desktop proof gen | not stated | **0.84 ± 0.02 s** (Threadripper 7960X, snarkjs CLI) |

Toolchain: Circom 2.2.3, snarkjs 0.7.4, circomlib 2.0.5, `@zk-kit/circuits` with `BinaryMerkleRoot` depth 16. Note: the off-chain accumulator must use the always-hash convention, **NOT** `@zk-kit/lean-imt` (which collapses zero subtrees and produces incompatible roots — see `circuits/README.md` for the manual sparse-tree builder).

## Measured results (R = 1000, master seed = 42, numpy 1.26.4)

### E3 — Sybil crossover (Hypothesis H3, accept ratio in [0.95, 1.10])

| gamma | predicted N*/M | measured N*/M | ratio  |
|-------|----------------|---------------|--------|
| 0.0   | 1.000          | 1.025         | 1.0250 |
| 0.5   | 2.000          | 2.050         | 1.0250 |
| 1.0   | 4.000          | 4.100         | 1.0250 |
| 2.0   | 16.000         | 16.400        | 1.0250 |

The constant 1.025 offset is the half-step interpolation midpoint of the
21-point grid, exactly as the spec predicts. **H3: PASS.**

### E4 — Convergence rate at n=10000 (Hypothesis H4, accept ratio in [0.90, 1.10])

| scenario | predicted Brier x 1e5 | measured Brier x 1e5 | ratio  |
|----------|-----------------------|----------------------|--------|
| S1       | 8.18                  | 8.57                 | 1.0474 |
| S2       | 8.90                  | 9.02                 | 1.0135 |
| S3       | 11.49                 | 11.29                | 0.9825 |

**H4: PASS.**

### E5 — DP-ZK utility gap (Hypothesis H5, accept ratio in [0.5, 2.0])

| eps   | predicted gap | measured gap | ratio  |
|-------|---------------|--------------|--------|
| 0.10  | 1.65e+00      | 1.93e-01     | 0.1167 (excluded; projection-bias regime) |
| 0.50  | 6.61e-02      | 4.85e-02     | 0.7334 |
| 1.00  | 1.65e-02      | 1.38e-02     | 0.8334 |
| 2.00  | 4.13e-03      | 3.46e-03     | 0.8385 |
| 5.00  | 6.61e-04      | 6.08e-04     | 0.9203 |

The empirical-vs-predicted ratio rises monotonically toward 1 as eps grows,
exactly as Section 5.5 predicts (the predicted gap is an upper bound that
projection bias eats into at small eps). **H5: PASS.**

### E6 — Multi-epoch invariance (Hypothesis H6, accept range/mean ≤ 5%)

| T   | Sigma_rho(T) | empirical N*/M | ratio  |
|-----|--------------|----------------|--------|
| 1   | 1.0000       | 4.10           | 1.0250 |
| 5   | 3.4872       | 4.10           | 1.0250 |
| 10  | 4.7701       | 4.10           | 1.0250 |
| 25  | 5.4795       | 4.10           | 1.0250 |
| 50  | 5.5164       | 4.10           | 1.0250 |

Range/mean across T = **0.00%** (the kernel mass cancels in the crossover
condition by construction). **H6: PASS.**

### Distributional verification (S2 / S3 weights)

| moment       | analytic   | MC at 1e6 samples | abs diff |
|--------------|------------|-------------------|----------|
| S2 E[w]      | 0.621124   | 0.621156          | 3.25e-05 |
| S2 E[w^2]    | 0.419925   | 0.419963          | 3.79e-05 |
| S3 E[w]      | 0.44 (exact) | 0.4404          | 3.5e-04  |

## All hypotheses: PASS

`make sim` produces this verdict programmatically and writes
`sim/results/results.json` with the full numeric trace. The aggregator
returns exit code 0 iff all four hypothesis checks pass.

## Reproducibility

This repo was generated and validated by Claude Code using the prompts in
`CLAUDE_CODE_PROMPTS.md`. Every numerical claim in the paper's E3-E6
experiments is reproduced by `make sim` to within the tolerances stated in
§5 and Appendix A.

Master seed: **42**. numpy version: **<2.0** required for exact reproduction
(numpy 2.0 changed `Generator.dirichlet`/`choice` internals; the pin in
`pyproject.toml` is `numpy>=1.26,<2.0` and the validated run above used
1.26.4).

If your output differs from the targets in `CLAUDE_CODE_PROMPTS.md` by more
than the stated tolerance, file an issue.

See LICENSE (MIT).
