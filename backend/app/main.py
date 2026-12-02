"""FastAPI service: score single transactions and stream a live scored feed."""
from __future__ import annotations

import asyncio
import json
import os
from functools import lru_cache
from pathlib import Path

import joblib
import pandas as pd
from fastapi import FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from . import model, sample
from .metrics import Metrics

ROOT = Path(__file__).resolve().parents[1]
DATA_PATH = Path(os.getenv("TRANSACTIONS_CSV", ROOT / "data" / "sample_transactions.csv"))
MODEL_PATH = Path(os.getenv("MODEL_PATH", ROOT / "models" / "fraud.joblib"))

app = FastAPI(title="Real-Time Fraud Scoring")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])
metrics = Metrics()


@lru_cache
def scorer() -> model.Scorer:
    if not MODEL_PATH.exists():
        if not DATA_PATH.exists():
            sample.make_sample(DATA_PATH)
        model.train(DATA_PATH, MODEL_PATH)
    return model.Scorer(joblib.load(MODEL_PATH))


@lru_cache
def replay_pool() -> list[dict]:
    """Transactions to replay in the simulated stream, with extra fraud so the demo shows flags."""
    df = pd.read_csv(DATA_PATH)
    pool = pd.concat([df[df.Class == 0].sample(min(950, (df.Class == 0).sum()), random_state=1),
                      df[df.Class == 1].sample(min(50, (df.Class == 1).sum()), random_state=1)])
    return pool.sample(frac=1, random_state=2).to_dict("records")


class Transaction(BaseModel):
    Amount: float = Field(ge=0)
    features: dict[str, float] = Field(default_factory=dict, description="V1..V28; missing values count as 0")


@app.get("/api/model")
def model_info():
    return {**scorer().report, "is_sample": DATA_PATH.name == "sample_transactions.csv"}


@app.post("/api/score")
def score(tx: Transaction):
    result = scorer().score({**tx.features, "Amount": tx.Amount})
    metrics.record(result)
    return result


@app.get("/api/metrics")
def get_metrics():
    return metrics.snapshot()


@app.get("/api/stream")
async def stream(rate: float = Query(5, gt=0, le=200, description="transactions per second"),
                 limit: int | None = Query(None, ge=1, description="stop after this many events")):
    """Server-sent events: replayed transactions, each scored as it 'arrives'."""
    s, pool = scorer(), replay_pool()

    async def events():
        n = 0
        while limit is None or n < limit:
            tx = pool[n % len(pool)]
            result = s.score(tx)
            metrics.record(result)
            payload = {"id": n + 1, "amount": tx["Amount"], "actual_fraud": bool(tx["Class"]), **result}
            yield f"data: {json.dumps(payload)}\n\n"
            n += 1
            await asyncio.sleep(1 / rate)

    return StreamingResponse(events(), media_type="text/event-stream", headers={"Cache-Control": "no-cache"})
