from dataclasses import dataclass, asdict
from typing import Any, Dict


@dataclass
class AdvisoryDecisionRequest:
    principal_role: str
    action: str
    corridor_id: str
    data_age_minutes: float
    evidence_ratio: float
    composite_risk_score: float
    human_approved: bool = False
    max_age_minutes: float = 60.0
    min_evidence_ratio: float = 0.8

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)
