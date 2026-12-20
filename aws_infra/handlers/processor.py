import hashlib
import json
from typing import Any, Dict, Set

from aws_lambda_powertools.metrics import MetricUnit
from aws_infra.handlers.ingestion import ingest_point_telemetry
from aws_infra.powertools_config import logger, metrics
from agents.orchestrator import run_all_advisors
from core.physics import assess_location_risk
from policy.audit import AuditChain
from policy.cedar_gate import evaluate_policy
from policy.schemas import AdvisoryDecisionRequest

_PROCESSED_KEYS: Set[str] = set()
_AUDIT_CHAIN = AuditChain()


def _event_key(event: Dict[str, Any]) -> str:
    raw = json.dumps(
        {
            "lat": event.get("lat"),
            "lon": event.get("lon"),
            "action": event.get("action", "publish_advisory"),
            "request_id": event.get("request_id", "local-default"),
        },
        sort_keys=True,
    )
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]


def lambda_handler(event: Dict[str, Any], context: Any = None) -> Dict[str, Any]:
    """AWS Lambda Powertools handler (runnable locally on Termux or in AWS Lambda)."""
    key = _event_key(event)
    if key in _PROCESSED_KEYS:
        logger.info("Duplicate event skipped (idempotent)", extra={"idempotency_key": key})
        return {"statusCode": 200, "idempotent_replay": True, "idempotency_key": key}

    lat = float(event.get("lat", 28.6139))
    lon = float(event.get("lon", 77.2090))
    role = str(event.get("principal_role", "operator"))
    action = str(event.get("action", "publish_advisory"))
    corridor_id = str(event.get("corridor_id", "delhi-agra"))
    human_approved = bool(event.get("human_approved", False))
    override_age = event.get("data_age_minutes")

    telemetry = ingest_point_telemetry(lat, lon)
    assessment = assess_location_risk(
        telemetry["elevation"]["grid"],
        telemetry["weather"]["current"],
        telemetry["air_quality"]["current"],
    )
    advisories = run_all_advisors(assessment)

    age_min = float(override_age) if override_age is not None else float(
        telemetry["weather"]["quality"]["age_minutes"]
    )
    evidence_ratio = float(advisories["evidence"]["evidence_ratio"])
    comp_score = float(assessment["composite_risk_score"] or 0.0)

    req = AdvisoryDecisionRequest(
        principal_role=role,
        action=action,
        corridor_id=corridor_id,
        data_age_minutes=age_min,
        evidence_ratio=evidence_ratio,
        composite_risk_score=comp_score,
        human_approved=human_approved,
    )
    policy_result = evaluate_policy(req)
    audit_entry = _AUDIT_CHAIN.append(
        "policy_decision",
        {"idempotency_key": key, "request": req.to_dict(), "decision": policy_result},
    )
    _PROCESSED_KEYS.add(key)

    metrics.add_metric(name="CompositeRiskScore", unit=MetricUnit.Count, value=comp_score)
    logger.info(
        "Processed INVERSION-OS event",
        extra={"decision": policy_result["decision"], "engine": policy_result["engine"], "idempotency_key": key},
    )

    return {
        "statusCode": 200,
        "idempotent_replay": False,
        "idempotency_key": key,
        "execution_mode": "local_powertools_handler",
        "assessment": assessment,
        "advisories": advisories,
        "policy_decision": policy_result,
        "audit_hash": audit_entry["hash"],
        "audit_chain_valid": _AUDIT_CHAIN.verify()["valid"],
    }
