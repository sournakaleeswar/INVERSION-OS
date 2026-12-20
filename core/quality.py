from dataclasses import dataclass, asdict
from datetime import datetime, timezone
from typing import Any, Dict, Optional


@dataclass
class DataQualityMeta:
    source: str
    resolution: str
    fetched_at_utc: str
    age_minutes: float
    is_live: bool
    is_stale: bool
    missing_fields: list[str]
    notes: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def compute_age_minutes(timestamp_iso: Optional[str]) -> float:
    if not timestamp_iso:
        return 9999.0
    try:
        ts = timestamp_iso.replace("Z", "+00:00")
        dt = datetime.fromisoformat(ts)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        delta = datetime.now(timezone.utc) - dt
        return max(0.0, round(delta.total_seconds() / 60.0, 2))
    except ValueError:
        return 9999.0


def build_quality_meta(
    source: str,
    resolution: str,
    fetched_at_utc: str,
    missing_fields: list[str],
    is_live: bool = True,
    max_age_min: float = 60.0,
    notes: str = "",
) -> DataQualityMeta:
    age = compute_age_minutes(fetched_at_utc)
    return DataQualityMeta(
        source=source,
        resolution=resolution,
        fetched_at_utc=fetched_at_utc,
        age_minutes=age,
        is_live=is_live,
        is_stale=(age > max_age_min),
        missing_fields=missing_fields,
        notes=notes,
    )
