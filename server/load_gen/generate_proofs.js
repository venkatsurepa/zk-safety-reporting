// generate_proofs.js — produce N valid Groth16 proofs offline for wrk2.
//
// Each output file is a self-contained POST body that the wrk2 script can
// replay against /verify:
//   {
//     "proof":         <snarkjs proof JSON>,
//     "public_inputs": [merkleRoot, threshold, epoch, scope, nullifier, contentHash],
//     "cell_id":       <int>,
//     "epoch":         <int>,
//     "category":      <int>
//   }
//
// Requires circuits/report.wasm and circuits/report_final.zkey (run the
// trusted-setup ceremony documented in circuits/README.md first).
//
// Usage:
//   N=1000 node generate_proofs.js
//   WASM=../../circuits/report.wasm \
//   ZKEY=../../circuits/report_final.zkey \
//     node generate_proofs.js

"use strict";

const fs = require("fs");
const path = require("path");
const crypto = require("crypto");

const snarkjs = require("snarkjs");
const { LeanIMT } = require("@zk-kit/lean-imt");
const circomlibjs = require("circomlibjs");

const TREE_DEPTH = 16;
const NUM_LEAVES = 1 << TREE_DEPTH; // 65536
const APP_ID = 1n;

async function main() {
    const N = parseInt(process.env.N || "1000", 10);
    const wasm = process.env.WASM || "../../circuits/report.wasm";
    const zkey = process.env.ZKEY || "../../circuits/report_final.zkey";
    const outDir = process.env.OUT_DIR || "./proofs";

    if (!fs.existsSync(wasm) || !fs.existsSync(zkey)) {
        console.error(
            "Missing wasm/zkey at:\n  " +
                wasm +
                "\n  " +
                zkey +
                "\nRun the circuits/ trusted setup first (see circuits/README.md)."
        );
        process.exit(1);
    }
    fs.mkdirSync(outDir, { recursive: true });

    const poseidon = await circomlibjs.buildPoseidon();
    const eddsa = await circomlibjs.buildEddsa();
    const F = poseidon.F;
    const toBig = (x) => BigInt(F.toString(x));
    const hash2 = (a, b) => toBig(poseidon([a, b]));

    // 1. Generate N (sk, commit) pairs.
    const sks = new Array(N);
    const commits = new Array(N);
    for (let i = 0; i < N; i++) {
        const sk = BigInt("0x" + crypto.randomBytes(31).toString("hex"));
        sks[i] = sk;
        commits[i] = toBig(poseidon([sk]));
    }

    // 2. Build a single 16-level tree with all N commits at indices 0..N-1.
    const leaves = new Array(NUM_LEAVES).fill(0n);
    for (let i = 0; i < N; i++) leaves[i] = commits[i];
    console.error(`building LeanIMT over ${NUM_LEAVES} leaves (this is slow)...`);
    const tree = new LeanIMT(hash2, leaves);
    const merkleRoot = tree.root;

    // 3. One trusted attester for all proofs.
    const attSkBytes = crypto.randomBytes(32);
    const attPub = eddsa.prv2pub(attSkBytes);
    const attAx = toBig(attPub[0]);
    const attAy = toBig(attPub[1]);

    const threshold = 50n;

    for (let i = 0; i < N; i++) {
        const proofObj = tree.generateProof(i);
        const pathSiblings = new Array(TREE_DEPTH).fill(0n);
        const pathIndices = new Array(TREE_DEPTH).fill(0n);
        for (let j = 0; j < proofObj.siblings.length; j++) {
            pathSiblings[j] = proofObj.siblings[j];
            pathIndices[j] = BigInt((proofObj.index >> j) & 1);
        }

        const cellId = BigInt(100000 + i);
        const epoch = 7n;
        const category = i % 10;
        const scope = toBig(poseidon([cellId, epoch, APP_ID]));

        const sk = sks[i];
        const commit = commits[i];
        const s = 50n + BigInt(i % 50); // valid score >= threshold, < 2^32
        const nullifier = toBig(poseidon([sk, scope]));

        const msg = poseidon([commit, s, epoch]);
        const sig = eddsa.signPoseidon(attSkBytes, msg);

        const input = {
            merkleRoot: merkleRoot.toString(),
            threshold: threshold.toString(),
            epoch: epoch.toString(),
            scope: scope.toString(),
            nullifier: nullifier.toString(),
            contentHash: toBig(poseidon([BigInt(i), 9876543210n])).toString(),
            sk: sk.toString(),
            s: s.toString(),
            pathSiblings: pathSiblings.map((x) => x.toString()),
            pathIndices: pathIndices.map((x) => x.toString()),
            attAx: attAx.toString(),
            attAy: attAy.toString(),
            attR8x: toBig(sig.R8[0]).toString(),
            attR8y: toBig(sig.R8[1]).toString(),
            attS: BigInt(sig.S).toString(),
        };

        const { proof, publicSignals } = await snarkjs.groth16.fullProve(
            input,
            wasm,
            zkey
        );

        const body = {
            proof: proof,
            public_inputs: publicSignals,
            cell_id: Number(cellId),
            epoch: Number(epoch),
            category: category,
        };

        const outPath = path.join(
            outDir,
            `proof_${String(i).padStart(4, "0")}.json`
        );
        fs.writeFileSync(outPath, JSON.stringify(body));
        if ((i + 1) % 50 === 0) {
            console.error(`  generated ${i + 1}/${N}`);
        }
    }

    console.error(`wrote ${N} proofs to ${outDir}/`);
    process.exit(0);
}

main().catch((e) => {
    console.error(e);
    process.exit(1);
});
