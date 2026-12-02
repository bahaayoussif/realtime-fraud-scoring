"""Synthetic transactions in the ULB column layout (the real V columns are anonymised PCA components)."""
from pathlib import Path

import numpy as np
import pandas as pd


def make_sample(path: Path, rows: int = 20_000, fraud_rate: float = 0.01, seed: int = 0) -> None:
    rng = np.random.default_rng(seed)
    is_fraud = rng.random(rows) < fraud_rate
    V = rng.normal(0, 1, (rows, 28))
    shift = np.zeros(28)
    shift[[0, 2, 3, 9, 11, 13, 16]] = [-2.5, -3.0, 2.2, -2.8, 2.4, -3.2, -2.6]  # a few components separate fraud
    V[is_fraud] += shift + rng.normal(0, 1.2, (int(is_fraud.sum()), 28))
    amount = np.where(is_fraud, rng.lognormal(4.2, 1.4, rows), rng.lognormal(3.2, 1.2, rows)).round(2)
    df = pd.DataFrame(V.round(5), columns=[f"V{i}" for i in range(1, 29)])
    df.insert(0, "Time", np.sort(rng.uniform(0, 172_800, rows)).round())
    df["Amount"], df["Class"] = amount, is_fraud.astype(int)
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(path, index=False)
