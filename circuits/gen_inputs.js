// gen_inputs.js — generate test_inputs.json for report.circom.
//
// Builds a 16-level LeanIMT with the prover's commitment at index 0 (other
// leaves = 0), signs the attestation message with a fresh EdDSA key, and
// emits all public + private signals in the order report.circom expects.
//
// Usage:  node gen_inputs.js   (writes ./test_inputs.json next to this script)

"use strict";

const fs = require("fs");
const path = require("path");
const circomlibjs = require("circomlibjs");

const TREE_DEPTH = 16;

async function main() {
    const poseidon = await circomlibjs.buildPoseidon();
    const eddsa = await circomlibjs.buildEddsa();
    const F = poseidon.F;
    const toBig = (x) => BigInt(F.toString(x));

    // Hash function: Poseidon(2) over BigInt -> BigInt, matching the circuit.
    const hash2 = (a, b) => toBig(poseidon([a, b]));

    // 1. Random sk and commitment C = Poseidon(sk).
    const skBytes = require("crypto").randomBytes(31); // < field size
    const sk = BigInt("0x" + skBytes.toString("hex"));
    const commit = toBig(poseidon([sk]));

    // 2. Membership path for the single leaf at index 0.
    //
    //    The circuit (BinaryMerkleRoot from @zk-kit/circuits) ALWAYS hashes
    //    both children at every level. The natural off-chain pair is
    //    @zk-kit/lean-imt, but its "lean" optimization collapses any
    //    all-zero right subtree upward (root == leaf when all other leaves
    //    are 0) which contradicts BinaryMerkleRoot's always-hash convention.
    //
    //    Instead, we precompute the zero-subtree hashes
    //        zh[0] = 0
    //        zh[i] = Poseidon(zh[i-1], zh[i-1])   for i >= 1
    //    and use zh[0..TREE_DEPTH-1] as the path siblings for leaf 0.
    //    All path indices are 0 (leaf 0 is always a left child).
    const zh = new Array(TREE_DEPTH).fill(0n);
    for (let i = 1; i < TREE_DEPTH; i++) zh[i] = hash2(zh[i - 1], zh[i - 1]);

    const pathSiblings = zh.slice(0, TREE_DEPTH);
    const pathIndices = new Array(TREE_DEPTH).fill(0n);

    // Recompute the merkle root by walking up the path; this is exactly
    // what BinaryMerkleRoot will recompute inside the circuit.
    let merkleRoot = commit;
    for (let i = 0; i < TREE_DEPTH; i++) {
        merkleRoot = hash2(merkleRoot, pathSiblings[i]);
    }

    // 3. Threshold (public) — example values; replace with paper's per-cell t.
    const threshold = 50n;
    const s = 75n; // proven score, must be >= threshold and < 2^32

    // 4. Scope and nullifier.
    const cellId = 12345n;
    const epoch = 7n;
    const appId = 1n;
    const scope = toBig(poseidon([cellId, epoch, appId]));
    const nullifier = toBig(poseidon([sk, scope]));

    // 5. EdDSA attestation over Poseidon(commit, s, epoch).
    const attSkBytes = require("crypto").randomBytes(32);
    const attPub = eddsa.prv2pub(attSkBytes);
    const msg = poseidon([commit, s, epoch]);
    const sig = eddsa.signPoseidon(attSkBytes, msg);

    const attAx = toBig(attPub[0]);
    const attAy = toBig(attPub[1]);
    const attR8x = toBig(sig.R8[0]);
    const attR8y = toBig(sig.R8[1]);
    const attS = BigInt(sig.S);

    // 6. Content hash binds the report payload.
    const contentHash = toBig(
        poseidon([1234567890n, 9876543210n]) // placeholder content
    );

    const inputs = {
        // Public
        merkleRoot: merkleRoot.toString(),
        threshold: threshold.toString(),
        epoch: epoch.toString(),
        scope: scope.toString(),
        nullifier: nullifier.toString(),
        contentHash: contentHash.toString(),
        // Private
        sk: sk.toString(),
        s: s.toString(),
        pathSiblings: pathSiblings.map((x) => x.toString()),
        pathIndices: pathIndices.map((x) => x.toString()),
        attAx: attAx.toString(),
        attAy: attAy.toString(),
        attR8x: attR8x.toString(),
        attR8y: attR8y.toString(),
        attS: attS.toString(),
    };

    const outPath = path.join(__dirname, "test_inputs.json");
    fs.writeFileSync(outPath, JSON.stringify(inputs, null, 2));
    console.error(`wrote ${outPath}`);
}

main().catch((e) => {
    console.error(e);
    process.exit(1);
});
