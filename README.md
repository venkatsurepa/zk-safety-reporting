# ZK-Safety-Reporting Reproducibility Repo

Reproduces the simulation experiments (E3-E6) from "Anonymous Safety
Reporting with Zero-Knowledge Credential Verification and Bayesian
Posterior Updating" (preprint, April 2026).

## Quickstart (Unix/macOS)

```
pip install -e .[dev]
make sim         # full run, ~3 minutes
make sim-quick   # smoke run, ~10 seconds
make figures     # regenerate the three PNG figures
make test        # run the full unit + figure test suite
```

## Quickstart (Windows or no make)

```
pip install -e .[dev]
python -m sim.validate_all              # full run, ~3 minutes
python -m sim.validate_all --quick      # smoke run, ~10 seconds
python -m sim.figures                   # regenerate PNGs
pytest tests/ -v                        # run unit + figure tests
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
