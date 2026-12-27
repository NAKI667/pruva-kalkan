"""PruvaKalkanCompany uçtan uca akış, çift sağlayıcı ve CLI testleri."""

from __future__ import annotations

import contextlib
import io
from itertools import product
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from agents import (
    CISOAgent,
    ComplianceAgent,
    CustomerSuccessAgent,
    DataAnalystAgent,
    FleetLogisticsAgent,
)
from domain import IMOMaritimeCyberRule, KVKKDataProtectionRule, create_scenario
from llm import DemoClient, LLMClient
from main import PruvaKalkanCompany, main

RAW_SECRETS = (
    "PIN-8841-PRU",
    "PIN-3302-MRM",
    "DEMO-CREW-01",
    "DEMO-CREW-02",
    "Crew-A",
    "Crew-B",
)


class _RecordingLLMClient(LLMClient):
    """Çağrıları kaydeden ve geçerli karar döndüren test LLM istemcisi."""

    def __init__(
        self,
        model_name: str,
        provider_name: str,
        choices: tuple[int, ...] = (),
    ) -> None:
        super().__init__(model_name=model_name, provider_name=provider_name)
        self.calls: list[dict] = []
        self.choices = iter(choices)

    def respond(
        self,
        system_prompt: str,
        context: dict,
        options: dict[str, str],
    ) -> tuple[str, str]:
        self.calls.append(
            {
                "system_prompt": system_prompt,
                "context": context,
                "options": dict(options),
            }
        )
        choice = list(options)[next(self.choices, 0)]
        return choice, f"{self.label} tarafından seçildi."


class TestPruvaKalkanCompanyEndToEnd(unittest.TestCase):
    """DemoClient ile kritik ve düşük senaryoların uçtan uca testleri."""

    def _run_demo_scenario(self, scenario_name: str):
        company = PruvaKalkanCompany(
            DemoClient("kural-analiz"),
            DemoClient("kural-operasyon"),
        )
        case = create_scenario(scenario_name)
        output_lines: list[str] = []
        result = company.handle_incident(case, write=output_lines.append)
        return result, "\n".join(output_lines)

    def test_kritik_and_dusuk_produce_distinct_complete_results_without_secret_leaks(self) -> None:
        kritik_case, kritik_out = self._run_demo_scenario("kritik")
        dusuk_case, dusuk_out = self._run_demo_scenario("dusuk")

        for case, output in ((kritik_case, kritik_out), (dusuk_case, dusuk_out)):
            self.assertEqual(len(case.reports), 5)
            self.assertEqual(len({report["role"] for report in case.reports}), 5)
            self.assertEqual(len({report["area"] for report in case.reports}), 5)
            for report in case.reports:
                for key in ("role", "area", "model", "decision", "detail", "rationale"):
                    self.assertTrue(report[key].strip(), f"Boş rapor alanı: {key}")

            self.assertTrue(case.risk_level)
            self.assertTrue(case.isolation_action)
            self.assertTrue(case.attack_vector)
            self.assertTrue(case.compliance_obligations)
            self.assertTrue(case.fleet_plan)
            self.assertTrue(case.customer_notice)

            reports_blob = json.dumps(case.reports, ensure_ascii=False)
            case_blob = " ".join(
                [
                    case.risk_level,
                    case.isolation_action,
                    case.attack_vector,
                    " ".join(case.compliance_obligations),
                    case.fleet_plan,
                    case.customer_notice,
                ]
            )
            for secret in RAW_SECRETS:
                self.assertNotIn(secret, output)
                self.assertNotIn(secret, reports_blob)
                self.assertNotIn(secret, case_blob)

        self.assertEqual(kritik_case.risk_level, "KRİTİK")
        self.assertEqual(dusuk_case.risk_level, "DÜŞÜK")
        self.assertEqual(len(kritik_case.compliance_obligations), 2)
        self.assertEqual(len(dusuk_case.compliance_obligations), 1)

        kritik_decisions = [report["decision"] for report in kritik_case.reports]
        dusuk_decisions = [report["decision"] for report in dusuk_case.reports]
        self.assertNotEqual(kritik_decisions, dusuk_decisions)
        for k_dec, d_dec in zip(kritik_decisions, dusuk_decisions):
            self.assertNotEqual(k_dec, d_dec)

    def test_all_choices_keep_review_steps_and_selected_fleet_plan(self) -> None:
        for scenario in ("kritik", "dusuk"):
            expected_steps = [KVKKDataProtectionRule.MESSAGE]
            if scenario == "kritik":
                expected_steps.insert(0, IMOMaritimeCyberRule.MESSAGE)

            for choices in product((0, 1), repeat=5):
                with self.subTest(scenario=scenario, choices=choices):
                    client = _RecordingLLMClient("test", "yerel", choices)
                    case = create_scenario(scenario)
                    lines: list[str] = []
                    PruvaKalkanCompany(client, client).handle_incident(case, lines.append)

                    self.assertEqual(len(client.calls), 5)
                    for call, report, index in zip(client.calls, case.reports, choices):
                        self.assertEqual(len(call["options"]), 2)
                        code = list(call["options"])[index]
                        self.assertEqual(report["decision"], code)
                        self.assertIn(call["options"][code], report["detail"])

                    self.assertEqual(case.compliance_obligations, expected_steps)
                    for step in expected_steps:
                        self.assertIn(step, case.reports[2]["detail"])
                    plans = list(client.calls[3]["options"].values())
                    self.assertEqual(case.fleet_plan, plans[choices[3]])
                    self.assertIn(case.fleet_plan, case.customer_notice)
                    self.assertNotIn(plans[1 - choices[3]], case.customer_notice)
                    self.assertEqual(case.customer_notice, case.reports[4]["detail"])

                    output = "\n".join(lines)
                    self.assertIn("Eğitim senaryosu", output)
                    self.assertIn("Şirket içi uyum", output)
                    for claim in ("72 saat", "bildirimi gerekir", "demirleme", "manuel seyir"):
                        self.assertNotIn(claim, output.lower())

    def test_unauthorized_ciso_cannot_call_model(self) -> None:
        client = _RecordingLLMClient("test", "yerel")
        with self.assertRaises(PermissionError):
            CISOAgent(client, "CISO").act(create_scenario())
        self.assertEqual(client.calls, [])

    def test_echoed_audit_is_not_added_to_reports(self) -> None:
        class EchoClient(DemoClient):
            def respond(self, system_prompt, context, options):
                return next(iter(options)), f"Denetim sonucu: {context['kasa_denetimi']}"

        client = EchoClient("test")
        ciso = PruvaKalkanCompany(client, client).agents[0]
        case = create_scenario()
        report = ciso.act(case)
        self.assertTrue(report["rationale"])
        self.assertNotIn("Denetim sonucu", report["rationale"])
        self.assertNotIn("maskeli", json.dumps(case.reports, ensure_ascii=False))

    def test_dual_provider_routing_distinct_prompts_and_zero_secret_in_llm_context(self) -> None:
        analysis_client = _RecordingLLMClient("gemini-2.5-flash", "Google AI Studio")
        ops_client = _RecordingLLMClient("openai/gpt-4o-mini", "GitHub Models")
        company = PruvaKalkanCompany(analysis_client, ops_client)

        self.assertEqual(
            [type(agent) for agent in company.agents],
            [
                CISOAgent,
                DataAnalystAgent,
                ComplianceAgent,
                FleetLogisticsAgent,
                CustomerSuccessAgent,
            ],
        )
        for agent in company.agents[:3]:
            self.assertIs(agent.client, analysis_client)
        for agent in company.agents[3:]:
            self.assertIs(agent.client, ops_client)

        for scenario_name in ("kritik", "dusuk"):
            with self.subTest(scenario=scenario_name):
                analysis_client.calls.clear()
                ops_client.calls.clear()
                case = create_scenario(scenario_name)
                lines: list[str] = []
                company.handle_incident(case, write=lines.append)

                self.assertEqual(len(analysis_client.calls), 3)
                self.assertEqual(len(ops_client.calls), 2)
                self.assertEqual(
                    [report["model"] for report in case.reports],
                    [
                        analysis_client.label,
                        analysis_client.label,
                        analysis_client.label,
                        ops_client.label,
                        ops_client.label,
                    ],
                )

                all_calls = analysis_client.calls + ops_client.calls
                prompts = [call["system_prompt"] for call in all_calls]
                self.assertTrue(all(prompt.strip() for prompt in prompts))
                self.assertEqual(len(set(prompts)), 5)

                fields = [
                    {"risk_derecesi", "etkilenen_sistemler", "kasa_denetimi"},
                    {"kayitlar", "tespit_edilen_vektor"},
                    {"risk_derecesi", "uyum_adimlari"},
                    {"risk_derecesi", "izolasyon_karari"},
                    {"risk_derecesi", "filo_plani"},
                ]
                self.assertEqual([set(call["context"]) for call in all_calls], fields)
                audit = all_calls[0]["context"]["kasa_denetimi"]
                self.assertIn("maskeli", audit)
                self.assertNotIn(audit, json.dumps(all_calls[1:], ensure_ascii=False))
                self.assertNotIn(audit, json.dumps(case.reports, ensure_ascii=False))
                self.assertNotIn(audit, "\n".join(lines))
                self.assertEqual(all_calls[4]["context"]["filo_plani"], case.fleet_plan)

                for call in all_calls:
                    serialized_context = json.dumps(call["context"], ensure_ascii=False)
                    for identifier in (
                        case.vault.incident_id,
                        case.vault.vessel_name,
                        case.vault.imo_number,
                        case.vault.location,
                    ):
                        self.assertNotIn(identifier, serialized_context)
                    for secret in RAW_SECRETS:
                        self.assertNotIn(secret, serialized_context)


class TestCLI(unittest.TestCase):
    """Komut satırı arayüzü (main) testleri."""

    def test_demo_kritik_exits_zero_creates_log_and_makes_no_http_calls(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            stdout = io.StringIO()
            with patch("urllib.request.urlopen") as mock_urlopen:
                with contextlib.redirect_stdout(stdout):
                    exit_code = main(["--demo", "--senaryo", "kritik"], root=root)

            self.assertEqual(exit_code, 0)
            mock_urlopen.assert_not_called()

            log_files = list((root / "logs").glob("demo_kritik_*.log"))
            self.assertEqual(len(log_files), 1)
            log_text = log_files[0].read_text(encoding="utf-8")
            self.assertIn("SONUÇ ÖZETİ", log_text)
            self.assertIn("MV Piri Reis I", log_text)
            for secret in RAW_SECRETS:
                self.assertNotIn(secret, log_text)

    def test_demo_dusuk_exits_zero_and_creates_log(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            stdout = io.StringIO()
            with patch("urllib.request.urlopen") as mock_urlopen:
                with contextlib.redirect_stdout(stdout):
                    exit_code = main(["--demo", "--senaryo", "dusuk"], root=root)

            self.assertEqual(exit_code, 0)
            mock_urlopen.assert_not_called()

            log_files = list((root / "logs").glob("demo_dusuk_*.log"))
            self.assertEqual(len(log_files), 1)
            log_text = log_files[0].read_text(encoding="utf-8")
            self.assertIn("SONUÇ ÖZETİ", log_text)
            self.assertIn("MV Marmara Yıldızı", log_text)
            for secret in RAW_SECRETS:
                self.assertNotIn(secret, log_text)

    def test_live_mode_without_keys_exits_one_and_does_not_fallback_to_demo(self) -> None:
        scenarios = [
            ("missing_env", None),
            (
                "placeholder_env",
                "ANALYSIS_PROVIDER=gemini\n"
                "ANALYSIS_MODEL=gemini-2.5-flash\n"
                "GEMINI_API_KEY=buraya_gemini_api_anahtari_girin\n"
                "OPS_PROVIDER=github\n"
                "OPS_MODEL=openai/gpt-4o-mini\n"
                "GITHUB_TOKEN=buraya_github_token_girin\n",
            ),
        ]
        for label, env_content in scenarios:
            with self.subTest(case=label):
                with tempfile.TemporaryDirectory() as tmp:
                    root = Path(tmp)
                    if env_content is not None:
                        (root / ".env").write_text(env_content, encoding="utf-8")
                    stdout = io.StringIO()
                    with patch.dict(os.environ, {}, clear=True):
                        with patch("urllib.request.urlopen") as mock_urlopen:
                            with contextlib.redirect_stdout(stdout):
                                exit_code = main(["--senaryo", "kritik"], root=root)

                    self.assertEqual(exit_code, 1)
                    mock_urlopen.assert_not_called()

                    log_files = list((root / "logs").glob("canli_kritik_*.log"))
                    self.assertEqual(len(log_files), 1)
                    log_text = log_files[0].read_text(encoding="utf-8")
                    self.assertIn("HATA |", log_text)
                    self.assertNotIn("SONUÇ ÖZETİ", log_text)


if __name__ == "__main__":
    unittest.main()
