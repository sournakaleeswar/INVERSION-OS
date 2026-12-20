from agents.agri_agent import run_agri_advisor
from agents.evidence_validator import validate_evidence
from agents.highway_agent import run_highway_advisor
from agents.orchestrator import run_all_advisors
from agents.urban_agent import run_urban_advisor
from core.atmosphere import classify_fog_screening, classify_frost_exposure, estimate_dew_point_spread
from core.corridor import _hourly_hazard_score
from core.optimizer import recommend_review_window
from core.physics import assess_location_risk, compute_capi_index, compute_ventilation_proxy
from core.quality import build_quality_meta, compute_age_minutes
from core.terrain import analyze_terrain_grid
from policy.audit import AuditChain
from policy.cedar_gate import evaluate_policy
from policy.schemas import AdvisoryDecisionRequest

def test_quality_age_invalid():
    assert compute_age_minutes("bad") == 9999.0

def test_quality_age_none():
    assert compute_age_minutes(None) == 9999.0

def test_quality_stale():
    m = build_quality_meta("t", "1km", "2020-01-01T00:00:00+00:00", [], max_age_min=60)
    assert m.is_stale is True

def test_terrain_none():
    assert analyze_terrain_grid(None)["available"] is False

def test_terrain_basin():
    g = [[220.0]*5 for _ in range(5)]
    g[2][2] = 205.0
    assert analyze_terrain_grid(g)["terrain_class"] == "STRONG_BASIN_PROXY"

def test_terrain_flat():
    assert analyze_terrain_grid([[200.0]*5 for _ in range(5)])["terrain_class"] == "FLAT_PLAIN_PROXY"

def test_terrain_ridge():
    g = [[200.0]*5 for _ in range(5)]
    g[2][2] = 215.0
    assert analyze_terrain_grid(g)["terrain_class"] == "ELEVATED_RIDGE_PROXY"

def test_dew_spread():
    assert estimate_dew_point_spread(10.0, 8.5) == 1.5
    assert estimate_dew_point_spread(None, 8.5) is None

def test_fog_high():
    assert classify_fog_screening(5.0, 4.0, 95, 3.0)["level"] == "HIGH"

def test_fog_low():
    assert classify_fog_screening(18.0, 6.0, 45, 18.0)["level"] == "LOW"

def test_fog_missing():
    assert classify_fog_screening(None, 4.0, 90, 2.0)["level"] == "UNKNOWN"

def test_frost_levels():
    assert classify_frost_exposure(-1.0, 4.0)["level"] == "HIGH"
    assert classify_frost_exposure(15.0, 12.0)["level"] == "LOW"

def test_capi_and_vent():
    v = compute_capi_index(80.0, 2.0, 0.0)
    assert v is not None and 0.0 <= v <= 100.0
    assert compute_ventilation_proxy(1.0, 10.0)["level"] == "POOR"
    assert compute_ventilation_proxy(20.0, 50.0)["level"] == "GOOD"

def test_assess_high():
    g = [[210.0]*5 for _ in range(5)]
    g[2][2] = 200.0
    w = {"temperature_2m": 4.0, "dew_point_2m": 3.0, "relative_humidity_2m": 94, "wind_speed_10m": 2.0, "cloud_cover": 10}
    a = {"pm2_5": 140.0, "pm10": 180.0, "us_aqi": 195}
    assert assess_location_risk(g, w, a)["overall_level"] == "HIGH"

def test_corridor_missing_penalty():
    assert _hourly_hazard_score(10.0, 9.0, 90, 4.0, None)["penalty_applied"] is True

def test_optimizer_best():
    d = {"forecast_hours": 4, "times_utc": ["T0", "T1", "T2", "T3"],
         "checkpoints": [{"hourly_risk": [{"score": 80.0}, {"score": 70.0}, {"score": 20.0}, {"score": 15.0}]}]}
    o = recommend_review_window(d, 2)
    assert o["best_start_hour_utc"] == "T2" and o["human_review_required"] is True

def test_optimizer_empty():
    assert recommend_review_window({})["status"] == "INSUFFICIENT_DATA"

def test_evidence_missing():
    ev = validate_evidence({"terrain": {"available": False}, "fog": {"level": "UNKNOWN"}})
    assert ev["valid"] is False and ev["evidence_ratio"] < 1.0

def test_advisors_all():
    s = {"terrain": {"available": True, "terrain_class": "FLAT_PLAIN_PROXY"},
         "fog": {"level": "HIGH", "spread_c": 1.0}, "frost": {"level": "MODERATE"},
         "ventilation": {"level": "POOR"}, "capi_index": 70.0,
         "air_quality": {"pm2_5": 120.0, "us_aqi": 185}}
    out = run_all_advisors(s)
    assert out["evidence"]["valid"] is True and len(out["advisories"]) == 3
    assert run_highway_advisor(s)["risk_level"] == "HIGH"
    assert run_agri_advisor(s)["risk_level"] == "MODERATE"
    assert run_urban_advisor(s)["risk_level"] == "HIGH"

def test_cedar_permit_fresh():
    r = AdvisoryDecisionRequest("operator", "publish_advisory", "delhi-agra", 10.0, 1.0, 40.0, False)
    assert evaluate_policy(r)["decision"] == "PERMIT"

def test_cedar_forbid_stale():
    r = AdvisoryDecisionRequest("operator", "publish_advisory", "delhi-agra", 120.0, 1.0, 40.0, False)
    assert evaluate_policy(r)["decision"] == "FORBID"

def test_cedar_forbid_high_unapproved():
    r = AdvisoryDecisionRequest("operator", "publish_advisory", "delhi-agra", 5.0, 1.0, 75.0, False)
    assert evaluate_policy(r)["decision"] == "FORBID"

def test_audit_tamper():
    c = AuditChain()
    c.append("d", {"ok": True})
    assert c.verify()["valid"] is True
    c.entries[0]["payload"]["ok"] = False
    assert c.verify()["valid"] is False


def test_lambda_handler_idempotency_and_audit(monkeypatch):
    from aws_infra.handlers import processor

    monkeypatch.setattr(
        processor,
        "ingest_point_telemetry",
        lambda lat, lon: {
            "elevation": {"grid": [[200.0] * 5 for _ in range(5)]},
            "weather": {"current": {}, "quality": {"age_minutes": 5.0}},
            "air_quality": {"current": {}},
        },
    )
    monkeypatch.setattr(processor, "assess_location_risk", lambda g, w, a: {"composite_risk_score": 42.0})
    monkeypatch.setattr(processor, "run_all_advisors", lambda a: {"evidence": {"evidence_ratio": 1.0}, "advisories": []})

    ev = {"lat": 28.6139, "lon": 77.209, "request_id": "test-idem-unique-1"}
    first = processor.lambda_handler(ev)
    second = processor.lambda_handler(ev)

    assert first["statusCode"] == 200
    assert first["idempotent_replay"] is False
    assert first["policy_decision"]["decision"] == "PERMIT"
    assert first["audit_chain_valid"] is True
    assert second["idempotent_replay"] is True


def test_lambda_handler_api_gateway_proxy(monkeypatch):
    import json
    from aws_infra.handlers import processor

    monkeypatch.setattr(
        processor,
        "ingest_point_telemetry",
        lambda lat, lon: {
            "elevation": {"grid": [[200.0] * 5 for _ in range(5)]},
            "weather": {"current": {}, "quality": {"age_minutes": 10.0}},
            "air_quality": {"current": {}},
        },
    )
    monkeypatch.setattr(processor, "assess_location_risk", lambda g, w, a: {"composite_risk_score": 40.0})
    monkeypatch.setattr(processor, "run_all_advisors", lambda a: {"evidence": {"evidence_ratio": 1.0}, "advisories": []})

    apigw_event = {
        "httpMethod": "POST",
        "body": json.dumps({"lat": 28.6139, "lon": 77.209, "request_id": "test-apigw-unique-1"}),
    }
    resp = processor.lambda_handler(apigw_event)
    parsed = json.loads(resp["body"])

    assert resp["statusCode"] == 200
    assert resp["headers"]["Content-Type"] == "application/json"
    assert parsed["policy_decision"]["decision"] == "PERMIT"


def test_lambda_handler_invalid_json_body():
    from aws_infra.handlers import processor

    resp = processor.lambda_handler({"httpMethod": "POST", "body": "{bad-json"})
    assert resp["statusCode"] == 400


def test_lambda_handler_base64_and_integrity(monkeypatch):
    import base64
    import json
    from aws_infra.handlers import processor

    monkeypatch.setattr(
        processor,
        "ingest_point_telemetry",
        lambda lat, lon: {
            "elevation": {"grid": [[200.0] * 5 for _ in range(5)]},
            "weather": {"current": {}, "quality": {"age_minutes": 8.0}},
            "air_quality": {"current": {}},
        },
    )
    monkeypatch.setattr(processor, "assess_location_risk", lambda g, w, a: {"composite_risk_score": 38.0})
    monkeypatch.setattr(processor, "run_all_advisors", lambda a: {"evidence": {"evidence_ratio": 1.0}, "advisories": []})

    raw = json.dumps({"lat": 28.6139, "lon": 77.209, "request_id": "test-b64-unique-1"}).encode("utf-8")
    resp = processor.lambda_handler({
        "httpMethod": "POST",
        "isBase64Encoded": True,
        "body": base64.b64encode(raw).decode("utf-8"),
    })
    body = json.loads(resp["body"])
    assert resp["statusCode"] == 200
    assert body["audit_integrity"] == "VALID"
    assert body["idempotency_store"] == "in_memory_process"


def test_lambda_handler_invalid_coordinates():
    from aws_infra.handlers import processor

    resp = processor.lambda_handler({"httpMethod": "POST", "body": '{"lat": 999, "lon": 77.2}'})
    assert resp["statusCode"] == 400
