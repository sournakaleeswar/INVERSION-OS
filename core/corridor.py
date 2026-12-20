from typing import Any, Dict, List

from core.atmosphere import classify_fog_screening, classify_frost_exposure
from core.data_client import fetch_air_quality, fetch_weather

# Representative checkpoints along the Delhi–Agra Yamuna Expressway corridor
DELHI_AGRA_CHECKPOINTS: List[Dict[str, Any]] = [
    {"id": "cp_01", "name": "Delhi (Noida Link)", "km": 0, "lat": 28.5700, "lon": 77.3200},
    {"id": "cp_02", "name": "Greater Noida", "km": 22, "lat": 28.4744, "lon": 77.5040},
    {"id": "cp_03", "name": "Dankaur", "km": 42, "lat": 28.3480, "lon": 77.5540},
    {"id": "cp_04", "name": "Jewar", "km": 68, "lat": 28.1280, "lon": 77.5550},
    {"id": "cp_05", "name": "Tappal", "km": 92, "lat": 28.0370, "lon": 77.6740},
    {"id": "cp_06", "name": "Bajna", "km": 115, "lat": 27.8820, "lon": 77.6690},
    {"id": "cp_07", "name": "Mathura Toll", "km": 138, "lat": 27.5800, "lon": 77.7200},
    {"id": "cp_08", "name": "Vrindavan Exit", "km": 152, "lat": 27.5700, "lon": 77.7000},
    {"id": "cp_09", "name": "Baldeo", "km": 170, "lat": 27.4050, "lon": 77.8190},
    {"id": "cp_10", "name": "Agra (Kuberpur)", "km": 195, "lat": 27.2050, "lon": 78.0800},
]


def _hourly_hazard_score(
    temp_c: Any,
    dew_c: Any,
    rh_pct: Any,
    wind_kmh: Any,
    pm25: Any,
    missing_penalty: float = 15.0,
) -> Dict[str, Any]:
    fog = classify_fog_screening(temp_c, dew_c, rh_pct, wind_kmh)
    frost = classify_frost_exposure(temp_c, wind_kmh)
    components = [s for s in (fog["score"], frost["score"]) if s is not None]
    if pm25 is not None:
        components.append(min(100.0, (float(pm25) / 150.0) * 100.0))

    if not components:
        return {"score": None, "level": "UNKNOWN", "penalty_applied": True}

    base = sum(components) / len(components)
    # Apply explicit penalty when partial telemetry is missing
    has_missing = len(components) < 3
    score = round(min(100.0, base + (missing_penalty if has_missing else 0.0)), 1)
    level = "HIGH" if score >= 65 else ("MODERATE" if score >= 35 else "LOW")
    return {"score": score, "level": level, "penalty_applied": has_missing}


def build_corridor_matrix(
    checkpoints: List[Dict[str, Any]] | None = None,
    forecast_hours: int = 24,
    sample_limit: int = 5,
) -> Dict[str, Any]:
    """Fetch hourly risk matrix (checkpoint x hour) along the corridor."""
    selected = (checkpoints or DELHI_AGRA_CHECKPOINTS)[:sample_limit]
    matrix: List[Dict[str, Any]] = []
    time_axis: List[str] = []

    for cp in selected:
        w = fetch_weather(cp["lat"], cp["lon"], forecast_hours=forecast_hours)
        a = fetch_air_quality(cp["lat"], cp["lon"], forecast_hours=forecast_hours)
        w_h = w.get("hourly", {})
        a_h = a.get("hourly", {})
        if not time_axis and w_h.get("time"):
            time_axis = w_h["time"][:forecast_hours]

        hours_scores: List[Dict[str, Any]] = []
        for idx in range(forecast_hours):
            t_val = w_h.get("temperature_2m", [None] * forecast_hours)[idx] if idx < len(w_h.get("temperature_2m", [])) else None
            d_val = w_h.get("dew_point_2m", [None] * forecast_hours)[idx] if idx < len(w_h.get("dew_point_2m", [])) else None
            rh_val = w_h.get("relative_humidity_2m", [None] * forecast_hours)[idx] if idx < len(w_h.get("relative_humidity_2m", [])) else None
            ws_val = w_h.get("wind_speed_10m", [None] * forecast_hours)[idx] if idx < len(w_h.get("wind_speed_10m", [])) else None
            pm_val = a_h.get("pm2_5", [None] * forecast_hours)[idx] if idx < len(a_h.get("pm2_5", [])) else None
            hours_scores.append(_hourly_hazard_score(t_val, d_val, rh_val, ws_val, pm_val))

        matrix.append({
            "id": cp["id"],
            "name": cp["name"],
            "km": cp["km"],
            "lat": cp["lat"],
            "lon": cp["lon"],
            "weather_quality": w["quality"],
            "air_quality": a["quality"],
            "hourly_risk": hours_scores,
        })

    return {
        "corridor": "Delhi–Agra (Yamuna Expressway)",
        "forecast_hours": forecast_hours,
        "times_utc": time_axis,
        "checkpoints": matrix,
    }
