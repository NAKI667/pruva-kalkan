"""PruvaKalkan'ın yalnızca yerel tarayıcıya açık web arayüzü."""

from __future__ import annotations

import argparse
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from domain import SCENARIOS, create_scenario
from llm import LLMClient, build_clients
from main import ROOT, PruvaKalkanCompany

WEB = ROOT / "web"
ENV = ROOT / ".env"
ASSETS = {
    "index.html": "text/html; charset=utf-8",
    "style.css": "text/css; charset=utf-8",
    "compass.css": "text/css; charset=utf-8",
    "app.js": "text/javascript; charset=utf-8",
    "type.js": "text/javascript; charset=utf-8",
    "report.js": "text/javascript; charset=utf-8",
    "sonar.js": "text/javascript; charset=utf-8",
    "voyage.js": "text/javascript; charset=utf-8",
    "compass.js": "text/javascript; charset=utf-8",
    "map.svg": "image/svg+xml",
    "ship.svg": "image/svg+xml",
    "ship-night.svg": "image/svg+xml",
    "coast.svg": "image/svg+xml",
    "coast-night.svg": "image/svg+xml",
}


class WebClient(LLMClient):
    """Tarayıcıya serbest model metni yerine seçilen eylemin açıklamasını ilet."""

    def __init__(self, client: LLMClient) -> None:
        super().__init__("web", "PruvaKalkan")
        self.client = client

    def respond(self, system_prompt, context, options):
        decision, _ = self.client.respond(system_prompt, context, options)
        return decision, options[decision]


def run_case(clients, scenario: str, live: bool) -> dict:
    company = PruvaKalkanCompany(*(WebClient(client) for client in clients))
    case = company.handle_incident(create_scenario(scenario), write=lambda _: None)
    vault = case.vault
    return {
        "id": vault.incident_id,
        "vessel": vault.vessel_name,
        "location": vault.location,
        "risk": case.risk_level,
        "events": [
            {"time": e.timestamp, "system": e.system, "severity": e.severity, "summary": e.summary}
            for e in vault.events
        ],
        "reports": [
            {key: report[key] for key in ("role", "decision", "detail", "rationale")}
            for report in case.reports
        ],
        "mode": "live" if live else "demo",
    }


def unique_object(pairs):
    data = dict(pairs)
    if len(data) != len(pairs):
        raise ValueError("Yinelenen alan")
    return data


class Handler(BaseHTTPRequestHandler):
    timeout = 10

    def log_message(self, *args):
        # İstek yollarını ve sorgu dizelerini kaydetme.
        pass

    def _send(self, status, mime, body):
        self.send_response(status)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Cross-Origin-Resource-Policy", "same-origin")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; "
            "object-src 'none'; base-uri 'none'; frame-ancestors 'none'",
        )
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def _json(self, status, data):
        self._send(status, "application/json; charset=utf-8", json.dumps(data).encode())

    def send_error(self, code, message=None, explain=None):
        self._error(code, "İstek işlenemedi.")

    def _error(self, code, message):
        self._json(code, {"error": message})

    def _local(self):
        port = self.server.server_port
        hosts = self.headers.get_all("Host", [])
        origins = self.headers.get_all("Origin", [])
        if len(hosts) != 1 or hosts[0] not in (f"127.0.0.1:{port}", f"localhost:{port}"):
            return False
        if self.command == "POST" or origins:
            return origins == [f"http://{hosts[0]}"]
        return True

    def do_GET(self):
        if not self._local():
            return self._error(403, "Yalnızca yerel erişime izin verilir.")
        path = self.path.partition("?")[0]
        if path == "/api/status":
            try:
                build_clients(ENV, demo=False)  # Yalnızca yapılandırma, model çağrısı yok.
            except (ValueError, OSError, RuntimeError):
                return self._json(200, {"liveAvailable": False})
            return self._json(200, {"liveAvailable": True})
        if path == "/api/run":
            return self._error(405, "POST kullanın.")
        if not path.startswith("/"):
            return self._error(404, "Adres bulunamadı.")
        name = "index.html" if path == "/" else path[1:]
        if name not in ASSETS:
            return self._error(404, "Dosya bulunamadı.")
        try:
            asset = WEB / name
            if asset.is_symlink():
                return self._error(404, "Dosya bulunamadı.")
            body = asset.read_bytes()
        except OSError:
            return self._error(404, "Dosya bulunamadı.")
        self._send(200, ASSETS[name], body)

    def do_POST(self):
        if not self._local():
            return self._error(403, "Yalnızca aynı yerel kaynaktan istek gönderin.")
        if self.path != "/api/run":
            if self.path == "/api/status":
                return self._error(405, "GET kullanın.")
            return self._error(404, "Adres bulunamadı.")
        if (len(self.headers.get_all("Content-Type", [])) != 1
                or self.headers.get_content_type() != "application/json"):
            return self._error(415, "JSON gönderin.")
        sizes = self.headers.get_all("Content-Length", [])
        if "Transfer-Encoding" in self.headers or len(sizes) != 1 or not sizes[0].isdecimal():
            return self._error(400, "İstek uzunluğu geçersiz.")
        if len(sizes[0]) > 4 or int(sizes[0]) > 1024:
            return self._error(413, "İstek çok büyük.")
        try:
            size = int(sizes[0])
            raw = self.rfile.read(size)
            if len(raw) != size:
                raise ValueError
            data = json.loads(raw.decode("utf-8"), object_pairs_hook=unique_object)
        except (ValueError, OSError, RecursionError):
            return self._error(400, "JSON okunamadı.")
        if (not isinstance(data, dict) or data.keys() - {"scenario", "live"}
                or data.get("scenario") not in SCENARIOS
                or not isinstance(data.get("live", False), bool)):
            return self._error(400, "Senaryo veya çalışma modu geçersiz.")
        live = data.get("live", False)
        try:
            clients = build_clients(ENV, demo=not live)
        except (OSError, ValueError, RuntimeError):
            return self._error(503, "Model yapılandırması hazır değil.")
        try:
            result = run_case(clients, data["scenario"], live)
        except Exception:
            # Sağlayıcı hata metni gizli yapılandırma içerebilir.
            return self._error(502 if live else 500, "Senaryo tamamlanamadı.")
        self._json(200, result)


class LocalServer(ThreadingHTTPServer):
    # Several offline assets may be requested simultaneously by each tab.
    request_queue_size = 64


def main():
    parser = argparse.ArgumentParser(description="PruvaKalkan local web server")
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()
    with LocalServer(("127.0.0.1", args.port), Handler) as server:
        print(f"PruvaKalkan http://127.0.0.1:{server.server_port}/", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
