from typing import Any, Dict


def run_urban_advisor(assessment: Dict[str, Any]) -> Dict[str, Any]:
    aq = assessment.get("air_quality", {})
    pm25 = aq.get("pm2_5")
    aqi = aq.get("us_aqi")
    vent = assessment.get("ventilation", {}).get("level", "UNKNOWN")

    if pm25 is None:
        level = "UNKNOWN"
        actions = ["Air quality telemetry unavailable — verify local monitoring station."]
    elif pm25 >= 100 or vent == "POOR":
        level = "HIGH"
        actions = [
            "Elevated particulate trapping risk (poor dispersion proxy).",
            "Suggest reviewing outdoor work schedules and sensitive-group advisories.",
        ]
    elif pm25 >= 55:
        level = "MODERATE"
        actions = ["Moderate PM2.5 loading; continue tracking hourly ventilation changes."]
    else:
        level = "LOW"
        actions = ["Lower PM2.5 screening level; maintain standard ambient monitoring."]

    return {
        "agent": "urban_advisor",
        "mode": "deterministic_rule_based",
        "risk_level": level,
        "rationale": f"PM2.5={pm25} ug/m3, US AQI={aqi}, ventilation={vent}.",
        "actions": actions,
    }
