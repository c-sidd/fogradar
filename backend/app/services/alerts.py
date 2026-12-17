"""Per-observer notification cooldown. Current conditions always remain in snapshots."""

import secrets


class AlertService:
    def __init__(self, cooldown_s: float):
        self.cooldown_s = cooldown_s
        self.sent: dict[tuple[str, str], float] = {}

    def events(self, snapshot: dict, now: float) -> list[dict]:
        self.sent = {
            key: stamp for key, stamp in self.sent.items() if now - stamp < self.cooldown_s
        }
        result = []
        if snapshot["awareness_status"] != "available":
            return result
        for peer in snapshot["vehicles"]:
            for hazard in peer.get("hazards", []):
                key = peer["id"], hazard["kind"]
                if key not in self.sent:
                    self.sent[key] = now
                    result.append(
                        {
                            "type": "hazard.alert",
                            "alert_id": secrets.token_hex(8),
                            "timestamp": now,
                            "environment": snapshot["environment"],
                            "vehicle_id": peer["id"],
                            **hazard,
                        }
                    )
        return result
