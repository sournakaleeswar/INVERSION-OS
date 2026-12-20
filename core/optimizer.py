from typing import Any, Dict, List


def recommend_review_window(corridor_data: Dict[str, Any], window_hours: int = 3) -> Dict[str, Any]:
    """Compare rolling departure windows. Outputs a comparative screening window for human review."""
    checkpoints = corridor_data.get("checkpoints", [])
    times = corridor_data.get("times_utc", [])
    n_hours = corridor_data.get("forecast_hours", 0)
    if not checkpoints or n_hours == 0:
        return {
            "status": "INSUFFICIENT_DATA",
            "best_start_hour_utc": None,
            "best_window_score": None,
            "worst_window_score": None,
            "human_review_required": True,
            "note": "No corridor forecast data available.",
        }

    hourly_avg: List[float] = []
    hourly_missing_count: List[int] = []
    for h in range(n_hours):
        vals = []
        missing = 0
        for cp in checkpoints:
            cell = cp["hourly_risk"][h]
            if cell["score"] is None:
                missing += 1
            else:
                vals.append(cell["score"])
        # Assign heavy penalty (85.0) if all checkpoints lack data for that hour
        avg = (sum(vals) / len(vals)) if vals else 85.0
        hourly_avg.append(round(avg + (missing * 5.0), 1))
        hourly_missing_count.append(missing)

    windows = []
    span = max(1, min(window_hours, n_hours))
    for start in range(0, n_hours - span + 1):
        seg = hourly_avg[start : start + span]
        score = round(sum(seg) / len(seg), 1)
        windows.append({
            "start_index": start,
            "start_time_utc": times[start] if start < len(times) else f"H+{start}",
            "mean_risk_score": score,
            "missing_cells": sum(hourly_missing_count[start : start + span]),
        })

    best = min(windows, key=lambda x: x["mean_risk_score"])
    worst = max(windows, key=lambda x: x["mean_risk_score"])
    return {
        "status": "COMPARATIVE_SCREENING_READY",
        "best_start_hour_utc": best["start_time_utc"],
        "best_window_score": best["mean_risk_score"],
        "worst_start_hour_utc": worst["start_time_utc"],
        "worst_window_score": worst["mean_risk_score"],
        "windows": windows,
        "human_review_required": True,
        "note": "Human review required — comparative screening proxy only, not an automatic safe-speed or clearance directive.",
    }
