"""Yerel web API'si için çevrimdışı HTTP testleri."""

import json
import unittest
from http.client import HTTPConnection
from http.server import ThreadingHTTPServer
from threading import Thread
from unittest.mock import patch

from llm import DemoClient
from webapp import ENV, Handler


class WebTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        cls.origin = f"http://127.0.0.1:{cls.server.server_port}"
        cls.thread = Thread(target=cls.server.serve_forever, args=(0.025,))
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.thread.join()
        cls.server.server_close()

    def request(self, path="/api/run", body=None, headers=None):
        conn = HTTPConnection(*self.server.server_address, timeout=5)
        try:
            if body is None:
                conn.request("GET", path, headers=headers or {})
            else:
                if headers is None:
                    headers = {"Origin": self.origin, "Content-Type": "application/json"}
                conn.request("POST", path, body=body, headers=headers)
            response = conn.getresponse()
            self.assertEqual(response.getheader("Cache-Control"), "no-store")
            return response.status, json.loads(response.read())
        finally:
            conn.close()

    @patch("llm.load_env", side_effect=AssertionError("Demo yapılandırma okumamalı"))
    def test_demo(self, load):
        for body, risk in [('{"scenario":"kritik"}', "KRİTİK"),
                           ('{"scenario":"makine"}', "YÜKSEK"),
                           ('{"scenario":"erisim"}', "ORTA"),
                           ('{"scenario":"dusuk","live":false}', "DÜŞÜK")]:
            status, result = self.request(body=body)
            self.assertEqual(status, 200)
            self.assertEqual(set(result), {"id", "vessel", "location", "risk", "events", "reports", "mode"})
            self.assertEqual(result["risk"], risk)
            self.assertEqual(result["mode"], "demo")
            for secret in ("Crew-A", "Crew-B", "DEMO-CREW-01", "DEMO-CREW-02"):
                self.assertNotIn(secret, json.dumps(result))
            self.assertTrue(result["events"])
            for event in result["events"]:
                self.assertEqual(set(event), {"time", "system", "severity", "summary"})
            self.assertEqual(len(result["reports"]), 5)
            for report in result["reports"]:
                self.assertEqual(set(report), {"role", "decision", "detail", "rationale"})
        load.assert_not_called()

    @patch("webapp.build_clients")
    def test_invalid_input_never_calls_models(self, clients):
        for raw in ("[]", "null", "{}", "{", b"\xff", '{"scenario":"unknown"}',
                    '{"scenario":"kritik","live":1}', '{"scenario":"kritik","live":"false"}',
                    '{"scenario":"kritik","live":false,"live":true}',
                    '{"scenario":"kritik","prompt":"x"}'):
            self.assertEqual(self.request(body=raw)[0], 400)
        self.assertEqual(self.request(body="x" * 1025)[0], 413)
        for origin, host, mime, code in [
            (None, None, "application/json", 403),
            ("https://example.org", None, "application/json", 403),
            ("http://example.org", "example.org", "application/json", 403),
            (self.origin, None, "text/plain", 415),
        ]:
            headers = {"Content-Type": mime}
            if origin:
                headers["Origin"] = origin
            if host:
                headers["Host"] = host
            self.assertEqual(self.request(body='{"scenario":"kritik","live":true}', headers=headers)[0], code)
        self.assertEqual(self.request("/api/status", headers={"Host": "example.org"})[0], 403)
        clients.assert_not_called()

    @patch("webapp.build_clients")
    def test_configuration_and_live_mode(self, clients):
        payload = '{"scenario":"dusuk","live":true}'
        clients.side_effect = ValueError("PRIVATE_TEST")
        self.assertEqual(self.request("/api/status"), (200, {"liveAvailable": False}))
        code, error = self.request(body=payload)
        self.assertEqual(code, 503)
        self.assertEqual(set(error), {"error"})
        self.assertNotIn("PRIVATE_TEST", str(error))

        class FakeClient(DemoClient):
            def respond(self, system_prompt, context, options):
                return next(iter(options)), "PRIVATE_TEST"

        clients.side_effect = None
        clients.return_value = FakeClient("a"), FakeClient("b")
        self.assertEqual(self.request("/api/status"), (200, {"liveAvailable": True}))
        code, result = self.request(body=payload)
        self.assertEqual(code, 200)
        self.assertEqual(result["mode"], "live")
        self.assertNotIn("PRIVATE_TEST", str(result))
        clients.assert_called_with(ENV, demo=False)
        with patch.object(FakeClient, "respond", side_effect=RuntimeError("PRIVATE_TEST")):
            code, error = self.request(body=payload)
            self.assertEqual(code, 502)
            self.assertNotIn("PRIVATE_TEST", str(error))

    def test_no_arbitrary_files(self):
        for path in ("/.env", "/.git/config", "/../main.py", "/%2e%2e/.env", "/webapp.py"):
            self.assertEqual(self.request(path)[0], 404)
        self.assertEqual(self.request("/api/run")[0], 405)

    @patch("webapp.WEB")
    def test_static_routes(self, web):
        file = web.__truediv__.return_value
        file.is_symlink.return_value = False
        file.read_bytes.return_value = b"fixture"
        for path in ("/", "/index.html", "/app.js", "/style.css", "/compass.js",
                     "/compass.css", "/map.svg", "/ship.svg", "/ship-night.svg",
                     "/coast.svg", "/coast-night.svg", "/report.js", "/type.js",
                     "/sonar.js", "/voyage.js"):
            conn = HTTPConnection(*self.server.server_address, timeout=5)
            try:
                conn.request("GET", path)
                response = conn.getresponse()
                self.assertEqual(response.status, 200)
                self.assertEqual(response.read(), b"fixture")
                web.__truediv__.assert_called_with(path[1:] or "index.html")
            finally:
                conn.close()
