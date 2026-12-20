from typing import Any, Dict, List


def validate_evidence(assessment: Dict[str, Any]) -> Dict[str, Any]:
    """Verify required telemetry fields exist before issuing advisories (no invented claims)."""
    required_paths = {
        "terrain.available": assessment.get("terrain", {}).get("available"),
        "fog.level": assessment.get("fog", {}).get("level"),
        "frost.level": assessment.get("frost", {}).get("level"),
        "ventilation.level": assessment.get("ventilation", {}).get("level"),
        "air_quality.pm2_5": assessment.get("air_quality", {}).get("pm2_5"),
    }
    missing: List[str] = [
        k for k, v in required_paths.items() if v is None or v == "UNKNOWN" or v is False
    ]
    return {
        "valid": len(missing) == 0,
        "missing_evidence": missing,
        "evidence_ratio": round((len(required_paths) - len(missing)) / len(required_paths), 2),
    }
