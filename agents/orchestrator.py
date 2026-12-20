from typing import Any, Dict

from agents.agri_agent import run_agri_advisor
from agents.evidence_validator import validate_evidence
from agents.highway_agent import run_highway_advisor
from agents.urban_agent import run_urban_advisor


def run_all_advisors(assessment: Dict[str, Any]) -> Dict[str, Any]:
    """Run all three deterministic domain advisors with evidence validation."""
    evidence = validate_evidence(assessment)
    return {
        "orchestrator_mode": "deterministic_default",
        "evidence": evidence,
        "advisories": [
            run_highway_advisor(assessment),
            run_agri_advisor(assessment),
            run_urban_advisor(assessment),
        ],
    }
