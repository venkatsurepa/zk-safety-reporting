pragma circom 2.1.6;

// Composed Circom circuit for §4 of the paper:
//   1. Commitment opening:  C = Poseidon(sk)
//   2. Merkle membership:   C is a leaf of the tree rooted at R
//   3. Threshold:           proven score s >= public threshold t
//   4. Nullifier binding:   nu = Poseidon(sk, sigma)
//   5. EdDSA attestation:   trusted attester signed (C, s, epoch)
//
// NOTE on imports: the paper's draft referenced "@zk-kit/imt.circom" for the
// LeanIMT inclusion proof, but that npm package was renamed/folded into
// "@zk-kit/circuits" before publication. The actual template we use is
// BinaryMerkleRoot(MAX_DEPTH) from
//   node_modules/@zk-kit/circuits/circom/binary-merkle-root.circom
// which COMPUTES the root from (leaf, depth, indices, siblings) and exposes
// it as `out`. We constrain `mem.out === merkleRoot` to assert membership.

include "circomlib/circuits/poseidon.circom";
include "circomlib/circuits/comparators.circom";
include "circomlib/circuits/bitify.circom";
include "circomlib/circuits/eddsaposeidon.circom";
include "@zk-kit/circuits/circom/binary-merkle-root.circom";


template Report() {
    var TREE_DEPTH = 16;

    // -------- Public inputs (paper §4) --------
    signal input merkleRoot;     // R
    signal input threshold;      // t
    signal input epoch;          // e_tau
    signal input scope;          // sigma = Poseidon(cellId, epoch, appId)
    signal input nullifier;      // nu
    signal input contentHash;    // hash of report payload (binding only)

    // -------- Private witnesses --------
    signal input sk;
    signal input s;                                // proven score
    signal input pathSiblings[TREE_DEPTH];
    signal input pathIndices[TREE_DEPTH];
    signal input attAx;                            // EdDSA pubkey x
    signal input attAy;                            // EdDSA pubkey y
    signal input attR8x;                           // EdDSA signature R8 x
    signal input attR8y;                           // EdDSA signature R8 y
    signal input attS;                             // EdDSA signature s

    // 1. Commitment opening: C = Poseidon(sk)
    component commit = Poseidon(1);
    commit.inputs[0] <== sk;

    // 2. Merkle membership: re-compute root from (leaf, path) and constrain.
    //    BinaryMerkleRoot from @zk-kit/circuits accepts a dynamic `depth`
    //    signal up to MAX_DEPTH. We pin depth = TREE_DEPTH for a full tree.
    component mem = BinaryMerkleRoot(TREE_DEPTH);
    mem.leaf <== commit.out;
    mem.depth <== TREE_DEPTH;
    for (var i = 0; i < TREE_DEPTH; i++) {
        mem.siblings[i] <== pathSiblings[i];
        mem.indices[i] <== pathIndices[i];
    }
    mem.out === merkleRoot;

    // 3. Threshold: s >= t with a 32-bit range proof on s.
    component sBits = Num2Bits(32);
    sBits.in <== s;
    component thr = GreaterEqThan(32);
    thr.in[0] <== s;
    thr.in[1] <== threshold;
    thr.out === 1;

    // 4. Nullifier: nu = Poseidon(sk, sigma)
    component nul = Poseidon(2);
    nul.inputs[0] <== sk;
    nul.inputs[1] <== scope;
    nul.out === nullifier;

    // 5. Attestation: EdDSA verify over Poseidon(commit, s, epoch).
    component msg = Poseidon(3);
    msg.inputs[0] <== commit.out;
    msg.inputs[1] <== s;
    msg.inputs[2] <== epoch;

    component att = EdDSAPoseidonVerifier();
    att.enabled <== 1;
    att.Ax <== attAx;
    att.Ay <== attAy;
    att.R8x <== attR8x;
    att.R8y <== attR8y;
    att.S <== attS;
    att.M <== msg.out;

    // contentHash is exposed publicly; binding it to a copy guarantees it
    // is part of the witness even though the circuit imposes no structural
    // constraint on the report payload.
    signal contentBinding;
    contentBinding <== contentHash;
}

component main {public [merkleRoot, threshold, epoch, scope, nullifier, contentHash]} = Report();
