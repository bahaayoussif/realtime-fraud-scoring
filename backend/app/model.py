"""Fraud model for the ULB credit-card layout: Time, V1..V28, Amount, Class.

Logistic regression is used on purpose: it scores a transaction in well under a
millisecond, which matters more here than the last point of accuracy.
"""
from __future__ import annotations

import time
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, precision_score, recall_score, roc_auc_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

V_COLUMNS = [f"V{i}" for i in range(1, 29)]
FEATURES = V_COLUMNS + ["Amount"]


def to_row(tx: dict) -> np.ndarray:
    """Feature vector for one transaction. Amount is log-scaled; missing V values count as 0."""
    row = [float(tx.get(c, 0.0)) for c in V_COLUMNS]
    row.append(np.log1p(max(float(tx.get("Amount", 0.0)), 0.0)))
    return np.array(row, dtype=np.float64).reshape(1, -1)


def _matrix(df: pd.DataFrame) -> np.ndarray:
    X = df[V_COLUMNS].to_numpy(dtype=np.float64)
    return np.hstack([X, np.log1p(df[["Amount"]].clip(lower=0).to_numpy(dtype=np.float64))])


def train(csv_path: Path, model_path: Path, threshold: float = 0.9) -> dict:
    df = pd.read_csv(csv_path)
    X, y = _matrix(df), df["Class"].to_numpy()
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.25, stratify=y, random_state=0)
    pipe = make_pipeline(StandardScaler(), LogisticRegression(class_weight="balanced", max_iter=1000))
    pipe.fit(X_train, y_train)
    prob = pipe.predict_proba(X_test)[:, 1]
    flagged = prob >= threshold
    report = {
        "rows": int(len(df)), "fraud_rate": float(y.mean()),
        "roc_auc": float(roc_auc_score(y_test, prob)), "pr_auc": float(average_precision_score(y_test, prob)),
        "threshold": threshold,
        "precision": float(precision_score(y_test, flagged, zero_division=0)),
        "recall": float(recall_score(y_test, flagged, zero_division=0)),
    }
    model_path.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump({"pipeline": pipe, "report": report}, model_path)
    return report


class Scorer:
    def __init__(self, bundle: dict):
        self.pipeline = bundle["pipeline"]
        self.report = bundle["report"]
        self.threshold = bundle["report"]["threshold"]

    def score(self, tx: dict) -> dict:
        start = time.perf_counter()
        prob = float(self.pipeline.predict_proba(to_row(tx))[0, 1])
        return {"probability": prob, "flagged": prob >= self.threshold,
                "latency_ms": (time.perf_counter() - start) * 1000}
