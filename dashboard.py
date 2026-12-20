import json
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

from aws_infra.handlers.processor import lambda_handler
from core.corridor import DELHI_AGRA_CHECKPOINTS, build_corridor_matrix
from core.optimizer import recommend_review_window
from policy.audit import AuditChain

HOST, PORT = "127.0.0.1", 8000
HTML_PATH = Path(__file__).parent / "dashboard.html"
STATE = {"last_event": None}
DEMO_ROUTE = [DELHI_AGRA_CHECKPOINTS[i] for i in (0, 2, 4, 6, 9)]


def _send_json(handler, data, status=200):
    raw = json.dumps(data).encode("utf-8")
    handler.send_response(status)
    handler.send_header("Content-Type", "application/json; charset=utf-8")
    handler.send_header("Cache-Control", "no-store")
    handler.send_header("Content-Length", str(len(raw)))
    handler.end_headers()
    handler.wfile.write(raw)


class DashboardHandler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        return

    def do_GET(self):
        path = urlparse(self.path).path
        if path in ("/", "/index.html"):
            if not HTML_PATH.exists():
                return _send_json(self, {"error": "dashboard.html missing"}, 500)
            body = HTML_PATH.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        try:
            if path == "/api/live":
                ev = {
                    "request_id": f"dash-{uuid.uuid4().hex[:8]}",
                    "lat": 28.6139, "lon": 77.2090,
                    "principal_role": "operator",
                    "action": "publish_advisory",
                    "corridor_id": "delhi-agra",
                    "human_approved": False,
                }
                STATE["last_event"] = ev
                res = lambda_handler(ev)
                corridor = build_corridor_matrix(checkpoints=DEMO_ROUTE, forecast_hours=12, sample_limit=5)
                opt = recommend_review_window(corridor, window_hours=3)
                return _send_json(self, {"point": res, "corridor": corridor, "optimizer": opt})
            if path == "/api/replay":
                if not STATE["last_event"]:
                    return _send_json(self, {"error": "Run live scan first."}, 400)
                return _send_json(self, lambda_handler(STATE["last_event"]))
            if path == "/api/stale":
                base = STATE["last_event"] or {"lat": 28.6139, "lon": 77.2090}
                ev = {**base, "request_id": f"stale-{uuid.uuid4().hex[:8]}", "data_age_minutes": 120}
                return _send_json(self, lambda_handler(ev))
            if path == "/api/tamper":
                ch = AuditChain()
                ch.append("policy_decision", {"risk": "MODERATE", "decision": "PERMIT"})
                ch.entries[0]["payload"]["decision"] = "BYPASSED"
                return _send_json(self, ch.verify())
            return _send_json(self, {"error": "Not found"}, 404)
        except Exception as exc:
            return _send_json(self, {"error": f"Live request failed: {exc}"}, 502)


if __name__ == "__main__":
    print(f"INVERSION-OS Dashboard -> http://{HOST}:{PORT}")
    print("Open that link in Chrome. Press Ctrl+C to stop.")
    ThreadingHTTPServer((HOST, PORT), DashboardHandler).serve_forever()
