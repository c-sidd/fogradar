"""Low-cardinality, payload-free CloudWatch Embedded Metric Format output."""

import json
import time
from collections import Counter
from pathlib import Path


class Monitoring:
    def __init__(self, service: str):
        self.service = service
        self.counts = Counter()
        self.processing_sum_ms = 0.0
        self.processing_max_ms = 0.0

    def increment(self, name: str):
        if name not in {
            "TelemetryAccepted",
            "ClientMessagesRejected",
            "Disconnects",
            "AlertsSent",
            "RedisFailures",
        }:
            raise ValueError("Unknown metric")
        self.counts[name] += 1

    def telemetry(self, elapsed_s: float):
        self.increment("TelemetryAccepted")
        elapsed_ms = max(0, elapsed_s * 1000)
        self.processing_sum_ms += elapsed_ms
        self.processing_max_ms = max(self.processing_max_ms, elapsed_ms)

    def event(self, active: int, ready: bool) -> dict:
        values = {
            name: self.counts[name]
            for name in (
                "TelemetryAccepted",
                "ClientMessagesRejected",
                "Disconnects",
                "AlertsSent",
                "RedisFailures",
            )
        }
        values.update(
            ActiveConnections=active,
            BackendReady=int(ready),
            TelemetryProcessingMs=self.processing_sum_ms / max(1, self.counts["TelemetryAccepted"]),
            TelemetryProcessingMaxMs=self.processing_max_ms,
        )
        return {
            "_aws": {
                "Timestamp": int(time.time() * 1000),
                "CloudWatchMetrics": [
                    {
                        "Namespace": "FogRadar",
                        "Dimensions": [["Service"]],
                        "Metrics": [
                            {
                                "Name": name,
                                "Unit": "Milliseconds" if name.endswith("Ms") else "Count",
                            }
                            for name in values
                        ],
                    }
                ],
            },
            "Service": self.service,
            **values,
        }

    def flush(self, path: str, active: int, ready: bool):
        # One writer in the single-process backend. Rotation is handled on the host.
        with Path(path).open("a", encoding="utf-8") as stream:
            stream.write(json.dumps(self.event(active, ready), allow_nan=False) + "\n")
        self.counts.clear()
        self.processing_sum_ms = self.processing_max_ms = 0.0
