import hashlib
import json
import os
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


def _is_api_gateway_event(event: Dict[str, Any]) -> bool:
    return "httpMethod" in event or "requestContext" in event


def _extract_payload(event: Dict[str, Any]) -> Dict[str, Any]:
    body = event.get("body")
    if isinstance(body, str) and body.strip():
        parsed = json.loads(body)
        if not isinstance(parsed, dict):
            raise ValueError("JSON body must be an object")
        return parsed
    if isinstance(body, dict):
        return body
    return event


def _format_response(event: Dict[str, Any], payload: Dict[str, Any], status_code: int = 200) -> Dict[str, Any]:
    if _is_api_gateway_event(event):
        return {
            "statusCode": status_code,
            "headers": {"Content-Type": "application/json"},
            "body": json.dumps(payload),
        }
    return payload


def _event_key(payload: Dict[str, Any]) -> str:
    raw = json.dumps(
        {
            "lat": payload.get("lat"),
            "lon": payload.get("lon"),
            "action": payload.get("action", "publish_advisory"),
            "request_id": payload.get("request_id", "local-default"),
        },
        sort_keys=True,
    )
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]


def lambda_handler(event: Dict[str, Any], context: Any = None) -> Dict[str, Any]:
    """AWS Lambda Powertools handler supporting direct Lambda invoke and API Gateway proxy events."""
    try:
        payload = _extract_payload(event)
    except (json.JSONDecodeError, ValueError) as exc:
        logger.warning("Rejected invalid JSON body", extra={"error": str(exc)})
        return _format_response(event, {"statusCode": 400, "error": "Invalid JSON body"}, status_code=400)

    key = _event_key(payload)
    if key in _PROCESSED_KEYS:
        logger.info("Duplicate event skipped (idempotent)", extra={"idempotency_key": key})
        return _format_response(
            event,
            {"statusCode": 200, "idempotent_replay": True, "idempotency_key": key},
        )

    lat = float(payload.get("lat", 28.6139))
    lon = float(payload.get("lon", 77.2090))
    role = str(payload.get("principal_role", "operator"))
    action = str(payload.get("action", "publish_advisory"))
    corridor_id = str(payload.get("corridor_id", "delhi-agra"))
    human_approved = bool(payload.get("human_approved", False))
    override_age = payload.get("data_age_minutes")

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

    mode = "aws_lambda_powertools" if os.environ.get("AWS_LAMBDA_FUNCTION_NAME") else "local_powertools_handler"
    metrics.add_metric(name="CompositeRiskScore", unit=MetricUnit.Count, value=comp_score)
    logger.info(
        "Processed INVERSION-OS event",
        extra={"decision": policy_result["decision"], "engine": policy_result["engine"], "idempotency_key": key},
    )

    result = {
        "statusCode": 200,
        "idempotent_replay": False,
        "idempotency_key": key,
        "execution_mode": mode,
        "assessment": assessment,
        "advisories": advisories,
        "policy_decision": policy_result,
        "audit_hash": audit_entry["hash"],
        "audit_chain_valid": _AUDIT_CHAIN.verify()["valid"],
    }
    return _format_response(event, result)
