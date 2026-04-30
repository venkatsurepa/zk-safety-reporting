# ZK-Safety-Reporting Reproducibility Repo

Reproduces the simulation experiments (E3-E6) from "Anonymous Safety
Reporting with Zero-Knowledge Credential Verification and Bayesian
Posterior Updating" (preprint, April 2026).

## Quickstart (Unix/macOS)

```
pip install -e .[dev]
make sim         # ~3 minutes
```

## Quickstart (Windows or no make)

```
pip install -e .[dev]
python -m sim.validate_all
```

## What's reproduced

| Experiment | Validates | Status |
|---|---|---|
| E3 | Sybil crossover (Prop 10) | ✅ |
| E4 | Convergence rate (Lemma 13) | ✅ |
| E5 | DP-ZK gap (§5.5) | ✅ |
| E6 | Multi-epoch invariance (Prop 11) | ✅ |
| E1 | Mobile proof gen | ⏳ requires hardware |
| E2 | Server throughput | ⏳ requires AWS |

See LICENSE (MIT).
