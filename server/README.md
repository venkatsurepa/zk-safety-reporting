# Server (E2): Verifier + Load Generator

**Status:** stub. Reproducing E2 (server-side verification throughput)
requires AWS hardware (recommended: c7i.2xlarge with AVX-512), rapidsnark,
Redis, and Postgres. Nothing in this directory runs locally without those
dependencies.

Three corrections vs. common ZK-server tutorials baked into the code:

1. **rapidsnark has no Python bindings.** `main.py` calls it as a subprocess
   via `subprocess.run`, not via `import rapidsnark`.
2. **`psycopg` (v3) — not `psycopg2`.** The package name is literally
   `psycopg` and the connection-pool extra is `psycopg[pool]`.
3. **8 uvicorn workers without pooling will exhaust Postgres `max_connections=100`.**
   We use `psycopg_pool.AsyncConnectionPool` (min=4, max=16 per worker,
   ~160 conns total) and recommend pgbouncer in front of pg in production.

## What's in here

| Path                                  | Purpose                                                 |
| ------------------------------------- | ------------------------------------------------------- |
| `verifier/main.py`                    | FastAPI `/verify` endpoint: rapidsnark + Redis + pg.    |
| `verifier/sql/schema.sql`             | `posteriors` table + index.                             |
| `verifier/pyproject.toml`             | Pinned deps: fastapi, uvicorn, redis, psycopg, pydantic.|
| `load_gen/generate_proofs.js`         | Offline batch proof generator (snarkjs).                |
| `load_gen/wrk2_script.lua`            | wrk2 driver that replays proof bodies POST `/verify`.   |

## AWS deployment

1. Launch **c7i.2xlarge** (8 vCPU, AVX-512) with Ubuntu 24.04 LTS.

2. Install **rapidsnark** (C++ Groth16 prover/verifier):

    ```bash
    sudo apt update && sudo apt install -y build-essential cmake libgmp-dev nasm
    git clone https://github.com/iden3/rapidsnark /opt/rapidsnark
    cd /opt/rapidsnark
    git submodule init && git submodule update
    ./build_gmp.sh host
    mkdir -p build_prover && cd build_prover
    cmake .. -DTARGET_PLATFORM=host
    make -j$(nproc)
    # Verifier binary lands at /opt/rapidsnark/build_prover/src/prover
    ```

3. Install **Redis, Postgres, pgbouncer**:

    ```bash
    sudo apt install -y redis-server postgresql pgbouncer
    ```

4. Set up Postgres:

    ```bash
    sudo -u postgres psql -c "CREATE USER verifier WITH PASSWORD 'verifier';"
    sudo -u postgres psql -c "CREATE DATABASE zk_safety OWNER verifier;"
    psql -U verifier -d zk_safety -f verifier/sql/schema.sql
    ```

5. Configure **pgbouncer** to pool 100 client connections to ~16 server
   connections. Edit `/etc/pgbouncer/pgbouncer.ini`:

    ```
    [databases]
    zk_safety = host=127.0.0.1 port=5432 dbname=zk_safety

    [pgbouncer]
    pool_mode = transaction
    max_client_conn = 200
    default_pool_size = 16
    ```

   Then point `PG_DSN` at pgbouncer (port 6432) instead of pg (5432).

6. Copy `circuits/verification_key.json` from the trusted-setup output to
   `/opt/verifier/verification_key.json`.

7. Start the **verifier**:

    ```bash
    cd verifier
    pip install -e .
    export RAPIDSNARK_BIN=/opt/rapidsnark/build_prover/src/prover
    export VK_PATH=/opt/verifier/verification_key.json
    export PG_DSN="postgresql://verifier:verifier@localhost:6432/zk_safety"
    uvicorn main:app --host 0.0.0.0 --workers 8
    ```

8. Generate proofs **once**, on a machine with Node and the circuits/ build:

    ```bash
    cd load_gen
    npm install snarkjs @zk-kit/lean-imt circomlibjs
    N=1000 \
    WASM=../../circuits/report.wasm \
    ZKEY=../../circuits/report_final.zkey \
        node generate_proofs.js
    # rsync ./proofs/ to the load-gen host
    ```

9. Run the load test from a separate **t3.large** in the same VPC:

    ```bash
    sudo apt install -y wrk2
    PROOFS_DIR=./proofs wrk2 -t8 -c200 -d300s -R1000 \
        -s wrk2_script.lua http://verifier-host:8000/
    ```

## Expected results (per paper)

| Metric                                   | Expected range                |
| ---------------------------------------- | ----------------------------- |
| Y1 — verify-only single core             | 500 – 1500 verifications/sec  |
| Y2 — end-to-end (verify + redis + pg)    | saturated by Postgres write   |
| Y3 — Postgres bottleneck (writes/sec)    | 5,000 – 15,000 / instance     |

If Y2 is far below Y1 × 8, suspect connection-pool exhaustion or pgbouncer
misconfiguration before suspecting rapidsnark.
