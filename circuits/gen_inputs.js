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
const { LeanIMT } = require("@zk-kit/lean-imt");
const circomlibjs = require("circomlibjs");

const TREE_DEPTH = 16;
const NUM_LEAVES = 1 << TREE_DEPTH; // 65536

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

    // 2. Build a 16-level LeanIMT with commit at index 0, zeros elsewhere.
    const leaves = new Array(NUM_LEAVES).fill(0n);
    leaves[0] = commit;
    const tree = new LeanIMT(hash2, leaves);
    const proof = tree.generateProof(0);
    const merkleRoot = proof.root;

    // LeanIMT proof.siblings has length = tree.depth (variable).
    // BinaryMerkleRoot(MAX_DEPTH) expects fixed-length arrays; pad with 0.
    const pathSiblings = new Array(TREE_DEPTH).fill(0n);
    const pathIndices = new Array(TREE_DEPTH).fill(0n);
    for (let i = 0; i < proof.siblings.length; i++) {
        pathSiblings[i] = proof.siblings[i];
        pathIndices[i] = BigInt((proof.index >> i) & 1);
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
