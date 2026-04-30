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

CONSTRAINTS=$(npx snarkjs r1cs info report.r1cs | grep "# of Constraints" | awk '{print $4}')
echo "Constraints: $CONSTRAINTS"

if [ "$CONSTRAINTS" -lt 13000 ] || [ "$CONSTRAINTS" -gt 17000 ]; then
    echo "FAIL: expected ~15000 constraints (range 13000-17000)"
    exit 1
fi
echo "PASS: constraint count in expected range"
