#!/bin/bash
# cloud-init for the verifier instance.
# Runs once on first boot. Builds rapidsnark and wrk2 from source so that
# prompt 15 can drive end-to-end load testing without further provisioning.
#
# Logs to /var/log/cloud-init-output-zk.log (separate from system cloud-init).
# Marks /var/lib/cloud/instance/zk-ready when finished — prompt 15 polls for it.

set -ex
exec > /var/log/cloud-init-output-zk.log 2>&1

apt-get update
apt-get install -y \
    build-essential cmake libgmp-dev libsodium-dev nasm git \
    python3-pip python3-venv \
    redis-tools postgresql-client jq curl

# ---- rapidsnark (iden3, the original C++ Groth16 prover/verifier) -----------
cd /opt
git clone https://github.com/iden3/rapidsnark.git
cd rapidsnark
git submodule init && git submodule update
./build_gmp.sh host
mkdir -p build_prover && cd build_prover
cmake .. -DTARGET_PLATFORM=host
make -j"$(nproc)"
echo "rapidsnark prover binary: $(ls /opt/rapidsnark/build_prover/src/prover* 2>/dev/null)"

# ---- wrk2 (giltene fork; apt's `wrk` lacks the -R rate flag we need) --------
cd /opt
git clone https://github.com/giltene/wrk2.git
cd wrk2 && make -j"$(nproc)"
cp wrk /usr/local/bin/wrk2
echo "wrk2 binary: $(which wrk2)"

# ---- ready marker for prompt 15's poll loop --------------------------------
touch /var/lib/cloud/instance/zk-ready
