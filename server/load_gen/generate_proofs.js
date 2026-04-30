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
const circomlibjs = require("circomlibjs");

const TREE_DEPTH = 16;
const APP_ID = 1n;

/**
 * Sparse binary Merkle tree (always-hash convention) matching @zk-kit/circuits'
 * BinaryMerkleRoot. We do NOT use @zk-kit/lean-imt here: its lean optimization
 * collapses all-zero subtrees upward, so the off-chain root no longer matches
 * what BinaryMerkleRoot recomputes on-chain (witness fails at mem.out === merkleRoot).
 *
 * Layout: leaves at indices 0..N-1 are real commits; the remaining
 * 2^TREE_DEPTH - N leaves are implicitly 0. Internal nodes whose entire
 * subtree is zero are filled with precomputed zero-subtree hashes
 *     zh[0] = 0
 *     zh[k] = Poseidon(zh[k-1], zh[k-1])   for k >= 1
 */
function buildSparseTree(leaves, depth, hash2) {
    const zh = [0n];
    for (let k = 1; k <= depth; k++) zh.push(hash2(zh[k - 1], zh[k - 1]));

    const layers = [leaves.slice()];
    for (let k = 0; k < depth; k++) {
        const cur = layers[k];
        const next = [];
        for (let i = 0; i < cur.length; i += 2) {
            const left = cur[i];
            const right = i + 1 < cur.length ? cur[i + 1] : zh[k];
            next.push(hash2(left, right));
        }
        if (next.length === 0) next.push(zh[k + 1]);
        layers.push(next);
    }

    const root = layers[depth][0];

    function getPath(idx) {
        const siblings = new Array(depth).fill(0n);
        const indices = new Array(depth).fill(0n);
        let pos = idx;
        for (let k = 0; k < depth; k++) {
            const sibPos = pos ^ 1;
            siblings[k] = sibPos < layers[k].length ? layers[k][sibPos] : zh[k];
            indices[k] = BigInt(pos & 1);
            pos = pos >> 1;
        }
        return { siblings, indices };
    }

    return { root, getPath };
}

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

    // 2. Build a single 16-level sparse Merkle tree with N commits at indices 0..N-1.
    console.error(`building sparse tree over ${N} non-zero leaves (depth ${TREE_DEPTH})...`);
    const tree = buildSparseTree(commits, TREE_DEPTH, hash2);
    const merkleRoot = tree.root;

    // 3. One trusted attester for all proofs.
    const attSkBytes = crypto.randomBytes(32);
    const attPub = eddsa.prv2pub(attSkBytes);
    const attAx = toBig(attPub[0]);
    const attAy = toBig(attPub[1]);

    const threshold = 50n;

    for (let i = 0; i < N; i++) {
        const { siblings: pathSiblings, indices: pathIndices } = tree.getPath(i);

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
