import json
from aws_infra.handlers.processor import lambda_handler
from core.corridor import build_corridor_matrix
from core.optimizer import recommend_review_window
from policy.audit import AuditChain

def run_demo():
    print("=== INVERSION-OS DEMO ===")
    with open("aws_infra/events/sample_event.json", encoding="utf-8") as f:
        ev = json.load(f)
    res = lambda_handler(ev)
    a = res["assessment"]
    t = a["terrain"]
    q = res["telemetry_meta"]["weather_quality"]
    print(f"Source  : {res['telemetry_meta']['source']}")
    print(f"Quality : age_min={q.get('age_minutes')} | status={q.get('status', 'ok')}")
    print(f"Terrain : {t['terrain_class']} ({t['depression_depth_m']}m DEM proxy)")
    print(f"Fog     : {a['fog']['level']} ({a['fog']['score']})")
    print(f"Frost   : {a['frost']['level']} ({a['frost']['score']})")
    print(f"CAPI    : {a['capi_index']} (heuristic) | Vent: {a['ventilation']['level']}")
    print(f"AQ      : PM2.5={a['air_quality']['pm2_5']} AQI={a['air_quality']['us_aqi']}")
    print(f"Overall : {a['composite_risk_score']} ({a['overall_level']})")
    print("Advisors (deterministic):")
    for x in res["advisories"]["advisories"]:
        print(f"  - {x['agent']}: {x['risk_level']}")
    opt = recommend_review_window(build_corridor_matrix(sample_limit=3, forecast_hours=12), 3)
    print(f"Window  : best={opt['best_start_hour_utc']} ({opt['best_window_score']})")
    pd = res["policy_decision"]
    print(f"Policy  : {pd['decision']} (engine={pd['engine']}) | integrity={res['audit_integrity']}")
    rep = lambda_handler(ev)
    print(f"Replay  : detected={rep['idempotent_replay']} (store={rep['idempotency_store']})")
    st = lambda_handler({**ev, "request_id": "stale-1", "data_age_minutes": 120})
    print(f"Stale   : {st['policy_decision']['decision']} (120m telemetry blocked)")
    ch = AuditChain()
    ch.append("ok", {"v": 1})
    ch.entries[0]["payload"]["v"] = 99
    tv = ch.verify()
    print(f"Tamper  : integrity={tv['integrity']} tamper_detected={str(tv['tamper_detected']).lower()}")

if __name__ == "__main__":
    run_demo()
