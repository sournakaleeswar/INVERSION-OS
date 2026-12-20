from typing import Any, Dict, Optional


def estimate_dew_point_spread(temp_c: Optional[float], dew_point_c: Optional[float]) -> Optional[float]:
    if temp_c is None or dew_point_c is None:
        return None
    return round(float(temp_c) - float(dew_point_c), 2)


def classify_fog_screening(
    temp_c: Optional[float],
    dew_point_c: Optional[float],
    rh_pct: Optional[float],
    wind_kmh: Optional[float],
) -> Dict[str, Any]:
    """Rule-based radiation fog screening (not a certified visibility sensor)."""
    spread = estimate_dew_point_spread(temp_c, dew_point_c)
    if spread is None or rh_pct is None or wind_kmh is None:
        return {"score": None, "level": "UNKNOWN", "spread_c": spread}

    score = 0.0
    if spread <= 1.5:
        score += 50.0
    elif spread <= 3.0:
        score += 30.0
    elif spread <= 5.0:
        score += 12.0

    if rh_pct >= 92:
        score += 30.0
    elif rh_pct >= 80:
        score += 18.0

    if wind_kmh <= 6:
        score += 20.0
    elif wind_kmh <= 12:
        score += 10.0

    score = round(min(100.0, score), 1)
    if score >= 70:
        level = "HIGH"
    elif score >= 40:
        level = "MODERATE"
    else:
        level = "LOW"
    return {"score": score, "level": level, "spread_c": spread}


def classify_frost_exposure(temp_c: Optional[float], wind_kmh: Optional[float]) -> Dict[str, Any]:
    if temp_c is None:
        return {"score": None, "level": "UNKNOWN"}
    wind = 0.0 if wind_kmh is None else float(wind_kmh)
    score = 0.0
    if temp_c <= 0.0:
        score = 90.0
    elif temp_c <= 2.5:
        score = 70.0
    elif temp_c <= 5.0:
        score = 45.0
    elif temp_c <= 8.0:
        score = 20.0
    if wind <= 8.0 and temp_c <= 5.0:
        score += 10.0
    score = round(min(100.0, score), 1)
    level = "HIGH" if score >= 70 else ("MODERATE" if score >= 40 else "LOW")
    return {"score": score, "level": level}
