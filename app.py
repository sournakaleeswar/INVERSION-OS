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
    print(f"Terrain : {t['terrain_class']} ({t['depression_depth_m']}m)")
    print(f"Fog     : {a['fog']['level']} ({a['fog']['score']})")
    print(f"Frost   : {a['frost']['level']} ({a['frost']['score']})")
    print(f"CAPI    : {a['capi_index']} | Vent: {a['ventilation']['level']}")
    print(f"AQ      : PM2.5={a['air_quality']['pm2_5']} AQI={a['air_quality']['us_aqi']}")
    print(f"Overall : {a['composite_risk_score']} ({a['overall_level']})")
    print("Advisors:")
    for x in res["advisories"]["advisories"]:
        print(f"  - {x['agent']}: {x['risk_level']}")
    opt = recommend_review_window(build_corridor_matrix(sample_limit=3, forecast_hours=12), 3)
    print(f"Window  : best={opt['best_start_hour_utc']} ({opt['best_window_score']})")
    pd = res["policy_decision"]
    print(f"Policy  : {pd['decision']} ({pd['engine']}) chain={res['audit_chain_valid']}")
    print(f"Replay  : {lambda_handler(ev)['idempotent_replay']}")
    st = lambda_handler({**ev, "request_id": "stale-1", "data_age_minutes": 120})
    print(f"Stale   : {st['policy_decision']['decision']}")
    ch = AuditChain()
    ch.append("ok", {"v": 1})
    ch.entries[0]["payload"]["v"] = 99
    print(f"Tamper  : valid={ch.verify()['valid']}")

if __name__ == "__main__":
    run_demo()
