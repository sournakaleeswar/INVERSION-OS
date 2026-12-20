import os
from typing import Any, Dict, List, Optional, Tuple
import requests

from core.quality import build_quality_meta, utc_now_iso

ELEVATION_URL = "https://api.open-meteo.com/v1/elevation"
WEATHER_URL = "https://api.open-meteo.com/v1/forecast"
AIR_QUALITY_URL = "https://air-quality-api.open-meteo.com/v1/air-quality"

DEFAULT_TIMEOUT = float(os.getenv("OPEN_METEO_TIMEOUT_SEC", "10"))
MAX_AGE_MIN = float(os.getenv("MAX_TELEMETRY_AGE_MIN", "60"))


def _safe_get(url: str, params: Dict[str, Any], timeout: float = DEFAULT_TIMEOUT) -> Tuple[Optional[Dict[str, Any]], Optional[str]]:
    try:
        resp = requests.get(url, params=params, timeout=timeout)
        resp.raise_for_status()
        return resp.json(), None
    except requests.RequestException as exc:
        return None, str(exc)


def fetch_elevation_grid(lat: float, lon: float, step_deg: float = 0.02, size: int = 5) -> Dict[str, Any]:
    """Fetch a size x size elevation grid (default 5x5) from Open-Meteo Copernicus 90m DEM."""
    half = size // 2
    lats: List[float] = []
    lons: List[float] = []
    for r in range(-half, half + 1):
        for c in range(-half, half + 1):
            lats.append(round(lat + r * step_deg, 5))
            lons.append(round(lon + c * step_deg, 5))

    data, err = _safe_get(
        ELEVATION_URL,
        {"latitude": ",".join(map(str, lats)), "longitude": ",".join(map(str, lons))},
    )
    fetched = utc_now_iso()
    if data and isinstance(data.get("elevation"), list) and len(data["elevation"]) == size * size:
        flat = [float(x) for x in data["elevation"]]
        grid = [flat[i * size : (i + 1) * size] for i in range(size)]
        meta = build_quality_meta(
            source="Open-Meteo Elevation (Copernicus DEM GLO-90)",
            resolution="90 m",
            fetched_at_utc=fetched,
            missing_fields=[],
            is_live=True,
            max_age_min=MAX_AGE_MIN,
        )
        return {"grid": grid, "lats": lats, "lons": lons, "quality": meta.to_dict(), "error": None}

    meta = build_quality_meta(
        source="Open-Meteo Elevation (unavailable)",
        resolution="unknown",
        fetched_at_utc=fetched,
        missing_fields=["elevation_grid"],
        is_live=False,
        max_age_min=MAX_AGE_MIN,
        notes=err or "Invalid elevation response",
    )
    return {"grid": None, "lats": lats, "lons": lons, "quality": meta.to_dict(), "error": err or "Invalid elevation response"}


def fetch_weather(lat: float, lon: float, forecast_hours: int = 24) -> Dict[str, Any]:
    """Fetch current and hourly weather forecast from Open-Meteo."""
    params = {
        "latitude": lat,
        "longitude": lon,
        "current": "temperature_2m,relative_humidity_2m,dew_point_2m,wind_speed_10m,cloud_cover",
        "hourly": "temperature_2m,relative_humidity_2m,dew_point_2m,wind_speed_10m,visibility,cloud_cover",
        "forecast_days": 2,
        "timezone": "UTC",
    }
    data, err = _safe_get(WEATHER_URL, params)
    fetched = utc_now_iso()
    if data and "current" in data and "hourly" in data:
        missing = []
        current = data["current"]
        for key in ("temperature_2m", "relative_humidity_2m", "dew_point_2m", "wind_speed_10m"):
            if current.get(key) is None:
                missing.append(key)
        hourly = {k: (v[:forecast_hours] if isinstance(v, list) else v) for k, v in data["hourly"].items()}
        meta = build_quality_meta(
            source="Open-Meteo Weather Forecast API",
            resolution="~11 km",
            fetched_at_utc=fetched,
            missing_fields=missing,
            is_live=True,
            max_age_min=MAX_AGE_MIN,
        )
        return {"current": current, "hourly": hourly, "quality": meta.to_dict(), "error": None}

    meta = build_quality_meta(
        source="Open-Meteo Weather Forecast API (unavailable)",
        resolution="unknown",
        fetched_at_utc=fetched,
        missing_fields=["temperature_2m", "relative_humidity_2m", "dew_point_2m", "wind_speed_10m"],
        is_live=False,
        max_age_min=MAX_AGE_MIN,
        notes=err or "Weather request failed",
    )
    return {"current": {}, "hourly": {}, "quality": meta.to_dict(), "error": err or "Weather request failed"}


def fetch_air_quality(lat: float, lon: float, forecast_hours: int = 24) -> Dict[str, Any]:
    """Fetch current and hourly PM2.5 / PM10 / US AQI from Open-Meteo Air Quality API."""
    params = {
        "latitude": lat,
        "longitude": lon,
        "current": "pm2_5,pm10,us_aqi",
        "hourly": "pm2_5,pm10,us_aqi",
        "forecast_days": 2,
        "timezone": "UTC",
    }
    data, err = _safe_get(AIR_QUALITY_URL, params)
    fetched = utc_now_iso()
    if data and "current" in data:
        current = data["current"]
        missing = [k for k in ("pm2_5", "pm10", "us_aqi") if current.get(k) is None]
        hourly_raw = data.get("hourly", {})
        hourly = {k: (v[:forecast_hours] if isinstance(v, list) else v) for k, v in hourly_raw.items()}
        meta = build_quality_meta(
            source="Open-Meteo Air Quality API (CAMS)",
            resolution="~11 km",
            fetched_at_utc=fetched,
            missing_fields=missing,
            is_live=True,
            max_age_min=MAX_AGE_MIN,
        )
        return {"current": current, "hourly": hourly, "quality": meta.to_dict(), "error": None}

    meta = build_quality_meta(
        source="Open-Meteo Air Quality API (unavailable)",
        resolution="unknown",
        fetched_at_utc=fetched,
        missing_fields=["pm2_5", "pm10", "us_aqi"],
        is_live=False,
        max_age_min=MAX_AGE_MIN,
        notes=err or "Air quality request failed",
    )
    return {"current": {}, "hourly": {}, "quality": meta.to_dict(), "error": err or "Air quality request failed"}
