This is a reproducibility repo for the paper "Anonymous Safety Reporting
with Zero-Knowledge Credential Verification and Bayesian Posterior Updating"
(April 2026 preprint).

STATUS:
- sim/  — E3-E6 simulation experiments. COMPLETE and validated.
- circuits/ — E1 mobile proof generation. STUB; needs Circom + iPhone/Pixel.
- server/ — E2 server verification throughput. STUB; needs AWS c7i.2xlarge.

Reproduction: `make sim` runs all four simulations at R=1000 (~3 min on
a typical laptop). Output: sim/results/results.json.

Determinism: master seed is 42. Each experiment derives per-cell seeds
from this master per the formulas in each module's docstring. Reproducing
the paper's exact numbers requires numpy<2.0.

When making changes: run `make test && make sim-quick` before committing.
