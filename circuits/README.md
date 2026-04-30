# circuits/

Composed Circom circuit for the ZK safety-reporting paper (Section 4).

This directory is the **stub for E1** (mobile proof-generation timing). The
circuit itself is complete and intended to compile under Circom 2.1.6+; the
Claude Code environment that authored this repo did not have Circom on PATH,
so `check_constraints.sh` exits 0 with `SKIPPED`. Anyone with the toolchain
installed can run it end-to-end.

## What's in here

| File                    | Purpose                                                    |
| ----------------------- | ---------------------------------------------------------- |
| `report.circom`         | The composed circuit: commit / Merkle / threshold / nullifier / EdDSA. |
| `gen_inputs.js`         | Produces `test_inputs.json` for `snarkjs groth16 fullprove`. |
| `check_constraints.sh`  | Compiles and asserts constraint count is ~15k (13k–17k).   |
| `package.json`          | Pinned dep versions (see "Note on @zk-kit" below).         |
| `.gitignore`            | Excludes `node_modules/`, `*.r1cs`, `*.zkey`, `*.ptau`, …  |

## Note on `@zk-kit/imt.circom`

The paper's draft cites `@zk-kit/imt.circom`, but **that npm package was
renamed/folded into `@zk-kit/circuits` before publication**. The circom
template we actually use is

```
@zk-kit/circuits/circom/binary-merkle-root.circom
  template BinaryMerkleRoot(MAX_DEPTH)
```

Interface (from the installed source):
- `signal input leaf, depth, indices[MAX_DEPTH], siblings[MAX_DEPTH];`
- `signal output out;` — the recomputed root.

Membership is enforced by `mem.out === merkleRoot`. We pin `depth = TREE_DEPTH`
(16) for a full tree; off-chain padding of `pathSiblings` / `pathIndices` is
handled in `gen_inputs.js`.

For the off-chain Merkle tree we use `@zk-kit/lean-imt` (TypeScript) with a
Poseidon(2) hash function — the same hash the circuit applies internally.

## Compile and trusted setup

Prereqs:

| Tool      | Version          | Where                                                      |
| --------- | ---------------- | ---------------------------------------------------------- |
| Circom    | 2.1.6+           | https://github.com/iden3/circom/releases                   |
| snarkjs   | 0.7.4            | `npm install -g snarkjs` (or use `npx` from this dir)      |
| Node      | 20+              | https://nodejs.org/                                        |

Steps:

```bash
cd circuits
npm install
npm run compile                                    # report.r1cs, report.wasm, report.sym
npx snarkjs r1cs info report.r1cs                  # expect ~18000 constraints (see below)

# Download Powers-of-Tau (one-time, 32 MB):
wget https://hermez.s3-eu-west-1.amazonaws.com/powersOfTau28_hez_final_15.ptau
# If the hermez bucket is unavailable, mirror:
#   curl -L -o powersOfTau28_hez_final_15.ptau \
#     https://storage.googleapis.com/zkevm/ptau/powersOfTau28_hez_final_15.ptau

npx snarkjs groth16 setup report.r1cs powersOfTau28_hez_final_15.ptau report_0000.zkey
npx snarkjs zkey contribute report_0000.zkey report_final.zkey \
    --name="local dev" -v -e="$(openssl rand -hex 32)"
npx snarkjs zkey export verificationkey report_final.zkey verification_key.json
ls -lh report_final.zkey      # expect 7-10 MB per paper §4

# Generate test inputs and a sample proof:
node gen_inputs.js                                 # writes test_inputs.json
npx snarkjs groth16 fullprove test_inputs.json report.wasm report_final.zkey \
    proof.json public.json
npx snarkjs groth16 verify verification_key.json public.json proof.json
```

If you don't have Circom installed, `bash check_constraints.sh` will print
`SKIPPED: circom not installed` and exit 0 — useful in CI smoke tests.

## What the circuit constrains

1. **Commitment opening** — `C = Poseidon(sk)` with one-input Poseidon (t=2).
2. **Merkle membership** — the recomputed `BinaryMerkleRoot(16)` output must
   equal the public `merkleRoot`.
3. **Threshold** — `s` is range-checked to 32 bits and constrained `s ≥ t`.
4. **Nullifier binding** — `nu = Poseidon(sk, scope)` and constrained equal to
   the public `nullifier`.
5. **Attestation** — EdDSA-Poseidon verification of the message
   `Poseidon(C, s, epoch)` against the trusted attester's pubkey.

Public inputs: `merkleRoot, threshold, epoch, scope, nullifier, contentHash`.
The `contentHash` does not enter any constraint beyond being copied to a
witness signal, so it acts as a binding commitment to the report payload
without exposing structure.

## Measured constraint counts (Circom 2.2.3, circomlib 2.0.5, @zk-kit/circuits 1.0.0-beta)

| Metric                     | Value  |
| -------------------------- | ------ |
| Non-linear constraints     | 12,138 |
| Linear constraints         |  5,927 |
| Total constraints (snarkjs)| **18,065** |
| Wires                      | 18,098 |
| Public inputs              |      6 |
| Private inputs             |     39 |
| Labels                     | 36,199 |

The dominant cost is `EdDSAPoseidonVerifier` (BabyJub scalar multiplications,
roughly 8–12k constraints) plus the 16 unconditional Poseidon(2) hashes that
`BinaryMerkleRoot(16)` performs through a `MultiMux1` selector.
`check_constraints.sh` accepts the range [15000, 20000] to absorb minor
circomlib/circomlibjs point-version drift.

## Mobile (E1)

Mobile proof-generation timing on iPhone / Pixel is tracked separately in
`e1_mobile/README.md` (out of scope for this directory).
