from typing import Any, Dict, Optional

from core.atmosphere import classify_fog_screening, classify_frost_exposure
from core.terrain import analyze_terrain_grid


def compute_capi_index(
    basin_score: Optional[float],
    wind_kmh: Optional[float],
    cloud_cover_pct: Optional[float],
) -> Optional[float]:
    """Cold Air Pooling Index (CAPI) screening proxy (0-100)."""
    if basin_score is None or wind_kmh is None:
        return None
    cloud = 50.0 if cloud_cover_pct is None else float(cloud_cover_pct)
    calm_factor = max(0.0, min(1.0, (18.0 - float(wind_kmh)) / 18.0))
    clear_sky_factor = max(0.0, min(1.0, (100.0 - cloud) / 100.0))
    capi = (0.45 * float(basin_score)) + (35.0 * calm_factor) + (20.0 * clear_sky_factor)
    return round(max(0.0, min(100.0, capi)), 1)


def compute_ventilation_proxy(wind_kmh: Optional[float], cloud_cover_pct: Optional[float]) -> Dict[str, Any]:
    if wind_kmh is None:
        return {"score": None, "level": "UNKNOWN"}
    cloud = 50.0 if cloud_cover_pct is None else float(cloud_cover_pct)
    # Higher wind and moderate cloud cover improve vertical/horizontal dispersion proxy
    score = max(0.0, min(100.0, float(wind_kmh) * 4.5 + (cloud * 0.15)))
    score = round(score, 1)
    level = "GOOD" if score >= 60 else ("POOR" if score < 30 else "LIMITED")
    return {"score": score, "level": level}


def assess_location_risk(
    grid: Optional[list],
    weather_current: Dict[str, Any],
    air_current: Dict[str, Any],
) -> Dict[str, Any]:
    terrain = analyze_terrain_grid(grid)
    temp_c = weather_current.get("temperature_2m")
    dew_c = weather_current.get("dew_point_2m")
    rh_pct = weather_current.get("relative_humidity_2m")
    wind_kmh = weather_current.get("wind_speed_10m")
    cloud_pct = weather_current.get("cloud_cover")
    pm25 = air_current.get("pm2_5")
    pm10 = air_current.get("pm10")
    aqi = air_current.get("us_aqi")

    fog = classify_fog_screening(temp_c, dew_c, rh_pct, wind_kmh)
    frost = classify_frost_exposure(temp_c, wind_kmh)
    capi = compute_capi_index(terrain.get("basin_score"), wind_kmh, cloud_pct)
    vent = compute_ventilation_proxy(wind_kmh, cloud_pct)

    available_scores = [s for s in (fog["score"], frost["score"], capi) if s is not None]
    if pm25 is not None:
        pm_score = round(min(100.0, (float(pm25) / 150.0) * 100.0), 1)
        available_scores.append(pm_score)
    else:
        pm_score = None

    composite = round(sum(available_scores) / len(available_scores), 1) if available_scores else None
    if composite is None:
        overall_level = "UNKNOWN"
    elif composite >= 65:
        overall_level = "HIGH"
    elif composite >= 35:
        overall_level = "MODERATE"
    else:
        overall_level = "LOW"

    return {
        "terrain": terrain,
        "fog": fog,
        "frost": frost,
        "capi_index": capi,
        "ventilation": vent,
        "air_quality": {"pm2_5": pm25, "pm10": pm10, "us_aqi": aqi, "pm_score": pm_score},
        "composite_risk_score": composite,
        "overall_level": overall_level,
        "disclaimer": "Screening proxy only — not a certified aviation/highway visibility or regulatory alert.",
    }
