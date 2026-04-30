"""FastAPI verifier for E2 throughput experiments.

Pipeline per /verify request:
  1. Groth16 verification via the rapidsnark CLI (subprocess; no Python bindings).
  2. Atomic nullifier check via Redis SETNX (replay protection).
  3. Posterior update via Postgres UPSERT.

Connection management:
  - 8 uvicorn workers x default Postgres max_connections=100 will exhaust pg
    if each worker opens > ~10 connections. We use psycopg's AsyncConnectionPool
    (min=4, max=16 per worker) and recommend running pgbouncer in front of pg
    in production. See server/README.md.
"""

from __future__ import annotations

import json
import os
import subprocess
import tempfile
from pathlib import Path

import redis.asyncio as redis
from fastapi import FastAPI, HTTPException
from psycopg_pool import AsyncConnectionPool
from pydantic import BaseModel


RAPIDSNARK_BIN = os.environ.get("RAPIDSNARK_BIN", "/opt/rapidsnark/build/prover")
VK_PATH = os.environ.get("VK_PATH", "/opt/verifier/verification_key.json")
REDIS_URL = os.environ.get("REDIS_URL", "redis://localhost:6379")
PG_DSN = os.environ.get(
    "PG_DSN", "postgresql://verifier:verifier@localhost/zk_safety"
)

NULLIFIER_TTL_SECONDS = 30 * 24 * 60 * 60  # 30 days

app = FastAPI()
redis_client = redis.from_url(REDIS_URL)
pg_pool = AsyncConnectionPool(PG_DSN, min_size=4, max_size=16, open=False)


@app.on_event("startup")
async def startup() -> None:
    await pg_pool.open()


@app.on_event("shutdown")
async def shutdown() -> None:
    await pg_pool.close()
    await redis_client.aclose()


class VerifyRequest(BaseModel):
    proof: dict          # snarkjs Groth16 proof JSON
    public_inputs: list  # [merkleRoot, threshold, epoch, scope, nullifier, contentHash]
    cell_id: int         # H3 cell ID (64-bit)
    epoch: int
    category: int        # 0..K-1


@app.post("/verify")
async def verify(req: VerifyRequest) -> dict:
    # 1. Groth16 verification via rapidsnark CLI.
    with tempfile.TemporaryDirectory() as td:
        proof_p = Path(td) / "proof.json"
        public_p = Path(td) / "public.json"
        proof_p.write_text(json.dumps(req.proof))
        public_p.write_text(json.dumps(req.public_inputs))

        result = subprocess.run(
            [RAPIDSNARK_BIN, "verify", VK_PATH, str(public_p), str(proof_p)],
            capture_output=True,
            timeout=5,
        )
        if result.returncode != 0:
            raise HTTPException(status_code=401, detail="invalid proof")

    nullifier = req.public_inputs[4]

    # 2. Atomic nullifier check (replay protection). SETNX returns truthy
    #    only when the key is newly set; if it already existed, this is a replay.
    set_ok = await redis_client.set(
        f"nul:{nullifier}", "1", nx=True, ex=NULLIFIER_TTL_SECONDS
    )
    if not set_ok:
        raise HTTPException(status_code=409, detail="nullifier already used (replay)")

    # 3. Posterior update: increment alpha[category] for (cell_id, epoch).
    async with pg_pool.connection() as conn:
        await conn.execute(
            """
            INSERT INTO posteriors (cell_id, epoch, category, alpha)
            VALUES (%s, %s, %s, 1.0)
            ON CONFLICT (cell_id, epoch, category)
            DO UPDATE SET alpha = posteriors.alpha + 1.0
            """,
            (req.cell_id, req.epoch, req.category),
        )

    return {"ok": True}
