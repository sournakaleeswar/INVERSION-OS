from typing import Any, Dict


def run_agri_advisor(assessment: Dict[str, Any]) -> Dict[str, Any]:
    frost_level = assessment.get("frost", {}).get("level", "UNKNOWN")
    terrain_cls = assessment.get("terrain", {}).get("terrain_class", "UNKNOWN")
    if frost_level == "HIGH":
        actions = [
            "Prepare frost-protection review for sensitive crops in basin plots.",
            "Verify on-ground minimum temperature before overnight irrigation.",
        ]
    elif frost_level == "MODERATE":
        actions = ["Schedule early-morning canopy temperature check in lower depressions."]
    elif frost_level == "LOW":
        actions = ["Low frost exposure proxy; routine winter crop monitoring suffices."]
    else:
        actions = ["Missing temperature telemetry — cannot assess frost exposure."]

    return {
        "agent": "agri_advisor",
        "mode": "deterministic_rule_based",
        "risk_level": frost_level,
        "rationale": f"Frost screening={frost_level}, terrain class={terrain_cls}.",
        "actions": actions,
    }
