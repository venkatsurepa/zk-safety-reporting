#!/bin/bash
set -e

if ! command -v circom &> /dev/null; then
    echo "SKIPPED: circom not installed. Install Circom 2.1.6+ from"
    echo "         https://github.com/iden3/circom/releases"
    exit 0
fi

circom report.circom --r1cs --wasm --sym \
    -l node_modules \
    -l node_modules/circomlib/circuits

# snarkjs prefixes its info lines with ANSI color codes plus "[INFO] snarkJS:",
# so the constraint count is the LAST whitespace-separated field on the line,
# not field 4. Use $NF.
CONSTRAINTS=$(npx snarkjs r1cs info report.r1cs 2>&1 \
    | grep -E "# of Constraints:" \
    | awk '{print $NF}')

if ! [[ "$CONSTRAINTS" =~ ^[0-9]+$ ]]; then
    echo "FAIL: could not parse constraint count from snarkjs output (got '$CONSTRAINTS')"
    exit 1
fi
echo "Constraints: $CONSTRAINTS"

# Acceptance bracket: measured 18065 with BinaryMerkleRoot(16) + EdDSAPoseidon
# + 32-bit threshold + nullifier. The original spec estimate (~15000) was low
# because EdDSAPoseidonVerifier alone is ~8-12k constraints. Allow ~10% drift
# either side for circomlib/circomlibjs point-version updates.
if [ "$CONSTRAINTS" -lt 15000 ] || [ "$CONSTRAINTS" -gt 20000 ]; then
    echo "FAIL: expected ~18000 constraints (range 15000-20000)"
    exit 1
fi
echo "PASS: constraint count in expected range"
