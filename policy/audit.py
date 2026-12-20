import hashlib
import json
from datetime import datetime, timezone
from typing import Any, Dict, List


def _canonical_json(payload: Dict[str, Any]) -> str:
    return json.dumps(payload, sort_keys=True, separators=(",", ":"))


class AuditChain:
    """Append-only canonical SHA-256 hash chain for tamper-evident decision logs."""

    def __init__(self) -> None:
        self.entries: List[Dict[str, Any]] = []

    def append(self, event_type: str, payload: Dict[str, Any]) -> Dict[str, Any]:
        prev_hash = self.entries[-1]["hash"] if self.entries else "0" * 64
        record = {
            "index": len(self.entries),
            "timestamp_utc": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
            "event_type": event_type,
            "payload": payload,
            "prev_hash": prev_hash,
        }
        digest = hashlib.sha256(_canonical_json(record).encode("utf-8")).hexdigest()
        record["hash"] = digest
        self.entries.append(record)
        return record

    def verify(self) -> Dict[str, Any]:
        expected_prev = "0" * 64
        for idx, entry in enumerate(self.entries):
            if entry.get("prev_hash") != expected_prev:
                return {
                    "valid": False,
                    "integrity": "TAMPERED",
                    "tamper_detected": True,
                    "broken_at_index": idx,
                    "reason": "prev_hash mismatch",
                }
            body = {k: v for k, v in entry.items() if k != "hash"}
            recomputed = hashlib.sha256(_canonical_json(body).encode("utf-8")).hexdigest()
            if entry.get("hash") != recomputed:
                return {
                    "valid": False,
                    "integrity": "TAMPERED",
                    "tamper_detected": True,
                    "broken_at_index": idx,
                    "reason": "hash mismatch",
                }
            expected_prev = entry["hash"]
        return {
            "valid": True,
            "integrity": "VALID",
            "tamper_detected": False,
            "length": len(self.entries),
            "broken_at_index": None,
        }
