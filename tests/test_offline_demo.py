"""The offline browser fixture must mirror the Python demo for every case."""

import json
import unittest

from domain import SCENARIOS
from llm import build_clients
from webapp import ENV, WEB, run_case


class OfflineDemoTests(unittest.TestCase):
    def test_browser_scenarios_match_demo(self):
        source = (WEB / "app.js").read_text(encoding="utf-8")
        cases, _ = json.JSONDecoder().raw_decode(source.split("const scenarios = ", 1)[1])
        self.assertEqual(set(cases), set(SCENARIOS))
        levels = {"critical": "KRİTİK", "high": "YÜKSEK", "medium": "ORTA", "low": "DÜŞÜK"}
        for name, case in cases.items():
            with self.subTest(scenario=name):
                demo = run_case(build_clients(ENV, demo=True), name, False)
                self.assertEqual(case["id"], demo["id"])
                self.assertEqual(case["vessel"], demo["vessel"])
                self.assertEqual(case["location"][0], demo["location"])
                self.assertEqual(levels[case["risk"]], demo["risk"])
                self.assertEqual(case["decisions"], [r["decision"] for r in demo["reports"]])
                self.assertEqual(len(case["events"]), len(demo["events"]))
                for event, record in zip(case["events"], demo["events"]):
                    self.assertEqual("2026-12-14T" + event[0] + "Z", record["time"])
                    self.assertEqual(event[1:3], [record["system"], record["severity"]])
                    self.assertTrue(event[3] and event[4])
