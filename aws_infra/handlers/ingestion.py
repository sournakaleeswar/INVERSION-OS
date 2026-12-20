from typing import Any, Dict

from aws_infra.powertools_config import logger
from core.data_client import fetch_air_quality, fetch_elevation_grid, fetch_weather


def ingest_point_telemetry(lat: float, lon: float) -> Dict[str, Any]:
    """Fetch live Open-Meteo Elevation, Weather, and Air Quality for a coordinate."""
    logger.info("Ingesting telemetry", extra={"lat": lat, "lon": lon})
    elev = fetch_elevation_grid(lat, lon)
    weather = fetch_weather(lat, lon)
    air = fetch_air_quality(lat, lon)
    return {"lat": lat, "lon": lon, "elevation": elev, "weather": weather, "air_quality": air}
