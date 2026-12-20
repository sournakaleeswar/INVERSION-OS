from typing import Any, Dict


def run_highway_advisor(assessment: Dict[str, Any]) -> Dict[str, Any]:
    fog_level = assessment.get("fog", {}).get("level", "UNKNOWN")
    spread = assessment.get("fog", {}).get("spread_c")
    capi = assessment.get("capi_index")
    actions = []
    if fog_level == "HIGH":
        actions = [
            "Stage patrol advisory review for low-lying depressions along the corridor.",
            "Recommend operator check of live road visibility sensors before departure.",
        ]
    elif fog_level == "MODERATE":
        actions = [
            "Monitor dew-point spread trend over the next 3 hours.",
            "Flag depression segments for pre-dawn visual check.",
        ]
    elif fog_level == "LOW":
        actions = ["No elevated radiation-fog screening flag; keep standard monitoring active."]
    else:
        actions = ["Insufficient fog telemetry — defer to field verification."]

    return {
        "agent": "highway_advisor",
        "mode": "deterministic_rule_based",
        "risk_level": fog_level,
        "rationale": f"Fog screening={fog_level}, dew-point spread={spread} C, CAPI={capi}.",
        "actions": actions,
    }
