"""Rolling service metrics: throughput, flag rate and latency percentiles."""
from __future__ import annotations

from collections import deque

import numpy as np


class Metrics:
    def __init__(self, window: int = 5000):
        self.latencies: deque[float] = deque(maxlen=window)
        self.scored = 0
        self.flagged = 0

    def record(self, result: dict) -> None:
        self.scored += 1
        self.flagged += int(result["flagged"])
        self.latencies.append(result["latency_ms"])

    def snapshot(self) -> dict:
        lat = np.array(self.latencies) if self.latencies else np.array([0.0])
        return {
            "scored": self.scored, "flagged": self.flagged,
            "flag_rate": self.flagged / self.scored if self.scored else 0.0,
            "latency_ms_p50": float(np.percentile(lat, 50)), "latency_ms_p95": float(np.percentile(lat, 95)),
            "latency_ms_max": float(lat.max()),
        }
