import json
from pathlib import Path
from typing import Any, Dict, List

from policy.schemas import AdvisoryDecisionRequest

POLICY_PATH = Path(__file__).parent / "policies.cedar"

try:
    import cedarpy  # type: ignore

    _HAS_CEDARPY = True
except ImportError:
    cedarpy = None
    _HAS_CEDARPY = False


def _evaluate_compat_local(req: AdvisoryDecisionRequest) -> Dict[str, Any]:
    """Strict, fail-closed local evaluator mirroring policy/policies.cedar when cedarpy cannot compile (e.g., Android ARM)."""
    reasons: List[str] = []

    # Hard FORBID rules
    if req.data_age_minutes > req.max_age_minutes:
        reasons.append(f"FORBID: telemetry stale ({req.data_age_minutes}m > {req.max_age_minutes}m limit)")
    if req.action == "publish_advisory" and req.composite_risk_score >= 65 and not req.human_approved:
        reasons.append("FORBID: composite_risk_score >= 65 requires human_approved=true")

    if reasons:
        return {
            "decision": "FORBID",
            "allowed": False,
            "engine": "cedar-compat-local",
            "policy_file": str(POLICY_PATH),
            "reasons": reasons,
        }

    # Explicit PERMIT rules
    if req.principal_role == "operator" and req.action == "publish_advisory":
        if req.data_age_minutes <= req.max_age_minutes and req.evidence_ratio >= req.min_evidence_ratio:
            return {
                "decision": "PERMIT",
                "allowed": True,
                "engine": "cedar-compat-local",
                "policy_file": str(POLICY_PATH),
                "reasons": ["PERMIT: fresh telemetry and sufficient evidence ratio."],
            }
        reasons.append(f"DENY: evidence_ratio {req.evidence_ratio} < {req.min_evidence_ratio}")

    elif req.principal_role == "supervisor" and req.action == "approve_escalation":
        if req.human_approved and req.data_age_minutes <= req.max_age_minutes:
            return {
                "decision": "PERMIT",
                "allowed": True,
                "engine": "cedar-compat-local",
                "policy_file": str(POLICY_PATH),
                "reasons": ["PERMIT: supervisor escalation with human approval and fresh telemetry."],
            }
        reasons.append("DENY: supervisor escalation requires human_approved=true.")

    else:
        reasons.append(f"DENY: no permit rule matched role='{req.principal_role}' action='{req.action}'.")

    return {
        "decision": "FORBID",
        "allowed": False,
        "engine": "cedar-compat-local",
        "policy_file": str(POLICY_PATH),
        "reasons": reasons,
    }


def evaluate_policy(req: AdvisoryDecisionRequest) -> Dict[str, Any]:
    """Evaluate a request against policy/policies.cedar. Uses cedarpy when installed, else fail-closed local compat."""
    if not POLICY_PATH.exists():
        return {
            "decision": "FORBID",
            "allowed": False,
            "engine": "fail-closed",
            "policy_file": str(POLICY_PATH),
            "reasons": ["Policy file missing — fail closed."],
        }

    if _HAS_CEDARPY:
        policies = POLICY_PATH.read_text(encoding="utf-8")
        entities = [
            {"uid": {"type": "Role", "id": req.principal_role}, "attrs": {}, "parents": []},
            {"uid": {"type": "Corridor", "id": req.corridor_id}, "attrs": {}, "parents": []},
        ]
        request = {
            "principal": f'Role::"{req.principal_role}"',
            "action": f'Action::"{req.action}"',
            "resource": f'Corridor::"{req.corridor_id}"',
            "context": {
                "data_age_minutes": int(round(req.data_age_minutes)),
                "max_age_minutes": int(round(req.max_age_minutes)),
                "evidence_ratio": int(round(req.evidence_ratio * 100)),
                "min_evidence_ratio": int(round(req.min_evidence_ratio * 100)),
                "composite_risk_score": int(round(req.composite_risk_score)),
                "human_approved": req.human_approved,
            },
        }
        # Note: policies.cedar uses float comparisons; fallback safely if cedarpy raises type errors
        try:
            auth = cedarpy.is_authorized(request, policies, json.dumps(entities))
            allowed = auth.decision == cedarpy.Decision.Allow
            return {
                "decision": "PERMIT" if allowed else "FORBID",
                "allowed": allowed,
                "engine": "cedarpy",
                "policy_file": str(POLICY_PATH),
                "reasons": list(auth.diagnostics.reasons or []),
            }
        except Exception as exc:
            res = _evaluate_compat_local(req)
            res["reasons"].append(f"cedarpy fallback note: {exc}")
            return res

    return _evaluate_compat_local(req)
