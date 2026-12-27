"""Çoklu LLM istemci katmanı (env yükleme, fabrika, HTTP sözleşmesi) testleri."""

from __future__ import annotations

import io
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch
import urllib.error

from llm import (
    DEFAULT_GITHUB_MODELS_URL,
    AgyClient,
    DemoClient,
    GeminiClient,
    OpenAICompatibleClient,
    _extract_json_object,
    build_clients,
    load_env,
)


class _FakeHTTPResponse:
    """urllib.request.urlopen dönüşü için context manager taklidi."""

    def __init__(self, payload: dict | str) -> None:
        raw = payload if isinstance(payload, str) else json.dumps(payload, ensure_ascii=False)
        self._data = raw.encode("utf-8")

    def read(self) -> bytes:
        return self._data

    def __enter__(self) -> _FakeHTTPResponse:
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        return None


def _http_error(url: str, code: int, body: str) -> urllib.error.HTTPError:
    return urllib.error.HTTPError(
        url=url,
        code=code,
        msg=f"HTTP {code}",
        hdrs={},  # type: ignore[arg-type]
        fp=io.BytesIO(body.encode("utf-8")),
    )


def _lowercase_headers(request) -> dict[str, str]:
    return {key.lower(): value for key, value in request.header_items()}


class TestLoadEnv(unittest.TestCase):
    """load_env ayrıştırma ve ortam değişkeni önceliği testleri."""

    def test_parses_comments_blank_lines_and_quotes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            env_file = Path(tmp) / ".env"
            env_file.write_text(
                "\n"
                "# Yorum satırı\n"
                "   # Girintili yorum\n"
                "PLAIN=deger\n"
                'DOUBLE_QUOTED="merhaba dunya"\n'
                "SINGLE_QUOTED='tek tirnak'\n"
                "WITH_EQUALS=a=b=c\n"
                "  SPACED_KEY  =  deger_2  \n",
                encoding="utf-8",
            )
            with patch.dict(os.environ, {}, clear=True):
                loaded = load_env(env_file)

        self.assertEqual(loaded["PLAIN"], "deger")
        self.assertEqual(loaded["DOUBLE_QUOTED"], "merhaba dunya")
        self.assertEqual(loaded["SINGLE_QUOTED"], "tek tirnak")
        self.assertEqual(loaded["WITH_EQUALS"], "a=b=c")
        self.assertEqual(loaded["SPACED_KEY"], "deger_2")

    def test_invalid_line_raises_value_error(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            bad_file = Path(tmp) / ".env"
            bad_file.write_text("GECERSIZ_SATIR_ESITTIR_YOK\n", encoding="utf-8")
            with patch.dict(os.environ, {}, clear=True):
                with self.assertRaises(ValueError):
                    load_env(bad_file)

            empty_key_file = Path(tmp) / ".env.empty"
            empty_key_file.write_text("=deger\n", encoding="utf-8")
            with patch.dict(os.environ, {}, clear=True):
                with self.assertRaises(ValueError):
                    load_env(empty_key_file)

    def test_os_environ_overrides_dotenv_values(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            env_file = Path(tmp) / ".env"
            env_file.write_text(
                "ANALYSIS_PROVIDER=gemini\n"
                "GEMINI_API_KEY=dosyadaki_anahtar\n",
                encoding="utf-8",
            )
            with patch.dict(
                os.environ,
                {"GEMINI_API_KEY": "ortamdan_gelen_anahtar", "EXTRA_VAR": "1"},
                clear=True,
            ):
                loaded = load_env(env_file)

        self.assertEqual(loaded["ANALYSIS_PROVIDER"], "gemini")
        self.assertEqual(loaded["GEMINI_API_KEY"], "ortamdan_gelen_anahtar")
        self.assertEqual(loaded["EXTRA_VAR"], "1")


class TestExtractJsonObject(unittest.TestCase):
    """_extract_json_object ayrıştırma testleri."""

    def test_plain_json_object(self) -> None:
        parsed = _extract_json_object('{"secim": "A", "gerekce": "Kısa gerekçe."}')
        self.assertEqual(parsed, {"secim": "A", "gerekce": "Kısa gerekçe."})

    def test_markdown_fenced_json_object(self) -> None:
        fenced = '```json\n{"secim": "B", "gerekce": "Uygun seçenek."}\n```'
        self.assertEqual(
            _extract_json_object(fenced),
            {"secim": "B", "gerekce": "Uygun seçenek."},
        )

        fenced_no_lang = '```\n{"secim": "C", "gerekce": "Tamam."}\n```'
        self.assertEqual(
            _extract_json_object(fenced_no_lang),
            {"secim": "C", "gerekce": "Tamam."},
        )

    def test_malformed_or_non_object_raises_value_error(self) -> None:
        for bad_text in ("", "   ", "düz metin", "{bozuk: json}", '["dizi", "nesne degil"]'):
            with self.subTest(raw=bad_text):
                with self.assertRaises(ValueError):
                    _extract_json_object(bad_text)


class TestBuildClients(unittest.TestCase):
    """build_clients fabrika ve yapılandırma doğrulama testleri."""

    def test_demo_mode_returns_two_demo_clients(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            analysis_client, ops_client = build_clients(Path(tmp) / "yok.env", demo=True)

        self.assertIsInstance(analysis_client, DemoClient)
        self.assertIsInstance(ops_client, DemoClient)
        self.assertNotEqual(analysis_client.model_name, ops_client.model_name)

    def test_example_selects_two_agy_models_without_keys(self) -> None:
        env_example = Path(__file__).resolve().parent.parent / ".env.example"
        with patch.dict(os.environ, {}, clear=True):
            analysis, ops = build_clients(env_example)
        self.assertIsInstance(analysis, AgyClient)
        self.assertIsInstance(ops, AgyClient)
        self.assertEqual(analysis.model_name, "gemini-4-neon-low")
        self.assertEqual(ops.model_name, "gemini-4-carbon-low")

    def test_rejects_missing_or_ambiguous_agy_models(self) -> None:
        env = {"ANALYSIS_PROVIDER": "agy", "OPS_PROVIDER": "agy",
               "ANALYSIS_MODEL": "gemini-4-neon-high"}
        for model in ("", "buraya_model", "--auto", "gemini-4-neon", "gemini-4-neon-medium"):
            with self.subTest(model=model), patch("llm.load_env", return_value={**env, "OPS_MODEL": model}):
                with self.assertRaises(ValueError):
                    build_clients(Path(".env"))

    def test_provider_alias_does_not_make_a_second_model(self) -> None:
        env = {
            "ANALYSIS_PROVIDER": "github", "ANALYSIS_MODEL": "openai/gpt-4o-mini",
            "OPS_PROVIDER": "openai_compat", "OPS_MODEL": "openai/gpt-4o-mini",
            "GITHUB_TOKEN": "ghp_test", "OPENAI_COMPAT_NAME": "Başka Ad",
            "OPENAI_COMPAT_URL": DEFAULT_GITHUB_MODELS_URL + "/",
        }
        with patch("llm.load_env", return_value=env), self.assertRaisesRegex(ValueError, "farklı"):
            build_clients(Path(".env"))

    def test_live_mode_rejects_placeholder_keys(self) -> None:
        with patch("llm.load_env", return_value={"GEMINI_API_KEY": "buraya_gemini_anahtari"}):
            with self.assertRaisesRegex(ValueError, "GEMINI_API_KEY"):
                build_clients(Path(".env"))
        with tempfile.TemporaryDirectory() as tmp:
            env_file = Path(tmp) / ".env"
            env_file.write_text(
                "ANALYSIS_PROVIDER=gemini\n"
                "ANALYSIS_MODEL=gemini-2.5-flash\n"
                "GEMINI_API_KEY=real-gemini-key-12345\n"
                "OPS_PROVIDER=github\n"
                "OPS_MODEL=openai/gpt-4o-mini\n"
                "GITHUB_TOKEN=buraya_github_token_girin\n",
                encoding="utf-8",
            )
            with patch.dict(os.environ, {}, clear=True):
                with self.assertRaises(ValueError):
                    build_clients(env_file, demo=False)

    def test_live_mode_rejects_identical_provider_model_pair(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            env_file = Path(tmp) / ".env"
            env_file.write_text(
                "ANALYSIS_PROVIDER=github\n"
                "ANALYSIS_MODEL=openai/gpt-4o-mini\n"
                "OPS_PROVIDER=github\n"
                "OPS_MODEL=openai/gpt-4o-mini\n"
                "GITHUB_TOKEN=ghp_valid_test_token_123\n",
                encoding="utf-8",
            )
            with patch.dict(os.environ, {}, clear=True):
                with self.assertRaises(ValueError) as ctx:
                    build_clients(env_file, demo=False)

        self.assertIn("farklı", str(ctx.exception).lower())

    def test_live_mode_accepts_gemini_and_github(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            env_file = Path(tmp) / ".env"
            env_file.write_text(
                "ANALYSIS_PROVIDER=gemini\n"
                "ANALYSIS_MODEL=gemini-2.5-flash\n"
                "GEMINI_API_KEY=AIzaSyTestKey123456\n"
                "OPS_PROVIDER=github\n"
                "OPS_MODEL=openai/gpt-4o-mini\n"
                "GITHUB_TOKEN=ghp_TestToken654321\n",
                encoding="utf-8",
            )
            with patch.dict(os.environ, {}, clear=True):
                analysis_client, ops_client = build_clients(env_file, demo=False)

        self.assertIsInstance(analysis_client, GeminiClient)
        self.assertEqual(analysis_client.model_name, "gemini-2.5-flash")
        self.assertEqual(analysis_client.provider_name, "Google AI Studio")

        self.assertIsInstance(ops_client, OpenAICompatibleClient)
        self.assertEqual(ops_client.model_name, "openai/gpt-4o-mini")
        self.assertEqual(ops_client.provider_name, "GitHub Models")
        self.assertEqual(ops_client.endpoint, DEFAULT_GITHUB_MODELS_URL)

    def test_live_mode_accepts_two_different_models_on_github(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            env_file = Path(tmp) / ".env"
            env_file.write_text(
                "ANALYSIS_PROVIDER=github\n"
                "ANALYSIS_MODEL=openai/gpt-4.1-mini\n"
                "OPS_PROVIDER=github\n"
                "OPS_MODEL=openai/gpt-4o-mini\n"
                "GITHUB_TOKEN=ghp_TestTokenDualModels\n",
                encoding="utf-8",
            )
            with patch.dict(os.environ, {}, clear=True):
                analysis_client, ops_client = build_clients(env_file, demo=False)

        self.assertIsInstance(analysis_client, OpenAICompatibleClient)
        self.assertIsInstance(ops_client, OpenAICompatibleClient)
        self.assertEqual(analysis_client.model_name, "openai/gpt-4.1-mini")
        self.assertEqual(ops_client.model_name, "openai/gpt-4o-mini")

    def test_live_mode_supports_openai_compat(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            env_file = Path(tmp) / ".env"
            env_file.write_text(
                "ANALYSIS_PROVIDER=gemini\n"
                "ANALYSIS_MODEL=gemini-2.5-flash\n"
                "GEMINI_API_KEY=AIzaSyTestKeyCompat\n"
                "OPS_PROVIDER=openai_compat\n"
                "OPS_MODEL=llama3.2\n"
                "OPENAI_COMPAT_NAME=Ollama\n"
                "OPENAI_COMPAT_URL=http://localhost:11434/v1/chat/completions\n"
                "OPENAI_COMPAT_API_KEY=\n",
                encoding="utf-8",
            )
            with patch.dict(os.environ, {}, clear=True):
                analysis_client, ops_client = build_clients(env_file, demo=False)

        self.assertIsInstance(analysis_client, GeminiClient)
        self.assertIsInstance(ops_client, OpenAICompatibleClient)
        self.assertEqual(ops_client.provider_name, "Ollama")
        self.assertEqual(ops_client.model_name, "llama3.2")
        self.assertEqual(ops_client.endpoint, "http://localhost:11434/v1/chat/completions")


class TestAgyClient(unittest.TestCase):
    OPTIONS = {"A": "Birinci seçenek", "B": "İkinci seçenek"}

    def setUp(self) -> None:
        self.client = AgyClient("gemini-4-neon-high", timeout=15)

    def test_isolated_print_with_explicit_model_on_every_call(self) -> None:
        directories = []

        def fake_run(command, **kwargs):
            cwd = Path(kwargs["cwd"])
            self.assertEqual(list(cwd.iterdir()), [])
            directories.append(cwd)
            self.assertNotIn("GITHUB_TOKEN", kwargs["env"])
            self.assertEqual(kwargs["timeout"], 15)
            self.assertEqual(kwargs["stdin"], subprocess.DEVNULL)
            self.assertTrue(kwargs["capture_output"])
            self.assertFalse(kwargs.get("shell"))
            self.assertEqual(command[0], "agy")
            self.assertEqual(command[command.index("--model") + 1], self.client.model_name)
            self.assertEqual(command[command.index("--mode") + 1], "plan")
            self.assertIn("--disable-slash-commands", command)
            self.assertIn("--sandbox", command)
            self.assertEqual(command[command.index("--output-format") + 1], "json")
            self.assertNotIn("--dangerously-skip-permissions", command)
            schema = json.loads(command[command.index("--json-schema") + 1])
            self.assertEqual(schema["properties"]["secim"]["enum"], ["A", "B"])
            prompt = command[command.index("--print") + 1]
            self.assertIn("Rol yönergesi", prompt)
            self.assertEqual(json.loads(prompt.splitlines()[-1]), {
                "olay_verisi": {"kod": 42}, "secenekler": self.OPTIONS,
            })
            return subprocess.CompletedProcess(command, 0, json.dumps({
                "status": "SUCCESS",
                "structured_output": {"secim": "B", "gerekce": " Uygun. "},
            }))

        with patch.dict(os.environ, {"GITHUB_TOKEN": "secret"}), patch("llm.subprocess.run", fake_run):
            for _ in range(2):
                result = self.client.respond("Rol yönergesi", {"kod": 42}, self.OPTIONS)
                self.assertEqual(result, ("B", "Uygun."))
                self.assertFalse(directories[-1].exists())
        self.assertNotEqual(*directories)

    def test_rejects_invalid_output_without_echoing_it(self) -> None:
        for output in (
            "", "secret", "[]", "{}", '{"secim":"A","gerekce":"Uygun."}',
            '{"status":"ERROR","structured_output":{"secim":"A","gerekce":"Uygun."}}',
            '{"status":"SUCCESS","structured_output":{"secim":"secret","gerekce":"Uygun."}}',
            '{"status":"SUCCESS","structured_output":{"secim":"A","gerekce":" "}}',
            '{"status":"SUCCESS","structured_output":{"secim":"A","gerekce":1}}',
            '{"status":"SUCCESS","structured_output":{"secim":"A","gerekce":"Uygun.","hata":"secret"}}',
        ):
            result = subprocess.CompletedProcess([], 0, output)
            with self.subTest(output=output), patch("llm.subprocess.run", return_value=result):
                with self.assertRaises(RuntimeError) as error:
                    self.client.respond("rol", {}, self.OPTIONS)
                self.assertNotIn("secret", str(error.exception))

    def test_cli_errors_are_safe_and_never_retry(self) -> None:
        cases = (
            (FileNotFoundError("secret"), "PATH"),
            (PermissionError("secret"), "İzin"),
            (subprocess.TimeoutExpired("secret", 15), "zaman aşımı"),
            (subprocess.CompletedProcess([], 7, "secret", "secret"), "çıkış kodu 7"),
        )
        for failure, message in cases:
            with self.subTest(message=message), patch("llm.subprocess.run", side_effect=[failure]) as run:
                with self.assertRaisesRegex(RuntimeError, message) as error:
                    self.client.respond("rol", {}, self.OPTIONS)
                self.assertNotIn("secret", str(error.exception))
                run.assert_called_once()
                self.assertFalse(Path(run.call_args.kwargs["cwd"]).exists())

    def test_empty_options_do_not_start_agy(self) -> None:
        with patch("llm.subprocess.run") as run, self.assertRaises(ValueError):
            self.client.respond("rol", {}, {})
        run.assert_not_called()


class TestGeminiClientHTTP(unittest.TestCase):
    """GeminiClient REST sözleşmesi ve hata güvenliği testleri."""

    SECRET = "AIzaSy_SUPER_SECRET_GEMINI_KEY_9911"
    OPTIONS = {"SEC_A": "Birinci seçenek", "SEC_B": "İkinci seçenek"}

    def setUp(self) -> None:
        self.client = GeminiClient(
            model_name="gemini-2.5-flash",
            api_key=self.SECRET,
            timeout=15,
        )

    def test_request_contract_and_successful_response(self) -> None:
        captured = {}

        def fake_urlopen(request, timeout=None):
            captured["request"] = request
            captured["timeout"] = timeout
            return _FakeHTTPResponse(
                {
                    "candidates": [
                        {
                            "content": {
                                "parts": [
                                    {
                                        "text": json.dumps(
                                            {
                                                "secim": "SEC_A",
                                                "gerekce": "OT güvenliği için acil önlem gerekli.",
                                            },
                                            ensure_ascii=False,
                                        )
                                    }
                                ]
                            }
                        }
                    ]
                }
            )

        context = {"olay_no": "PRV-2026-001", "ot_etkilendi": True}
        with patch("urllib.request.urlopen", side_effect=fake_urlopen):
            decision, rationale = self.client.respond(
                "CISO sistem yönergesi", context, self.OPTIONS
            )

        self.assertEqual(decision, "SEC_A")
        self.assertEqual(rationale, "OT güvenliği için acil önlem gerekli.")

        request = captured["request"]
        self.assertEqual(captured["timeout"], 15)
        self.assertEqual(request.get_method(), "POST")
        self.assertEqual(
            request.full_url,
            "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent",
        )
        headers = _lowercase_headers(request)
        self.assertEqual(headers["content-type"], "application/json")
        self.assertEqual(headers["x-goog-api-key"], self.SECRET)

        payload = json.loads(request.data.decode("utf-8"))
        self.assertEqual(
            payload["systemInstruction"],
            {"parts": [{"text": "CISO sistem yönergesi"}]},
        )
        self.assertEqual(payload["contents"][0]["role"], "user")
        user_content = json.loads(payload["contents"][0]["parts"][0]["text"])
        self.assertEqual(user_content, {"olay_verisi": context, "secenekler": self.OPTIONS})
        gen_cfg = payload["generationConfig"]
        self.assertEqual(gen_cfg["responseMimeType"], "application/json")
        self.assertEqual(gen_cfg["responseSchema"]["properties"]["secim"]["enum"], ["SEC_A", "SEC_B"])
        self.assertEqual(gen_cfg["responseSchema"]["required"], ["secim", "gerekce"])

    def test_invalid_choice_or_blank_rationale_raises_runtime_error(self) -> None:
        bad_decisions = [
            {"secim": "YOK_SECENEK", "gerekce": "Geçerli metin"},
            {"secim": "SEC_A", "gerekce": "   "},
            {"secim": "SEC_A", "gerekce": ""},
        ]
        for decision_obj in bad_decisions:
            with self.subTest(decision=decision_obj):
                fake_resp = _FakeHTTPResponse(
                    {
                        "candidates": [
                            {
                                "content": {
                                    "parts": [{"text": json.dumps(decision_obj, ensure_ascii=False)}]
                                }
                            }
                        ]
                    }
                )
                with patch("urllib.request.urlopen", return_value=fake_resp):
                    with self.assertRaises(RuntimeError):
                        self.client.respond("sistem", {"k": "v"}, self.OPTIONS)

    def test_http_and_network_errors_are_turkish_and_never_leak_secret(self) -> None:
        url = "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent"
        error_cases = [
            ("http_401", _http_error(url, 401, f"Invalid key {self.SECRET}"), "HTTP 401"),
            ("http_429", _http_error(url, 429, f"Quota exceeded for {self.SECRET}"), "HTTP 429"),
            ("http_500", _http_error(url, 500, f"Backend failed key={self.SECRET}"), "HTTP 500"),
            (
                "url_error",
                urllib.error.URLError(f"Connection refused for {self.SECRET}"),
                "bağlantı hatası",
            ),
            ("timeout_error", TimeoutError(f"timed out {self.SECRET}"), "zaman aşımına uğradı"),
        ]
        for name, exc, expected_fragment in error_cases:
            with self.subTest(case=name):
                try:
                    with patch("urllib.request.urlopen", side_effect=exc):
                        with self.assertRaises(RuntimeError) as ctx:
                            self.client.respond("sistem", {"k": "v"}, self.OPTIONS)
                finally:
                    if isinstance(exc, urllib.error.HTTPError):
                        exc.close()
                message = str(ctx.exception)
                self.assertIn(expected_fragment, message)
                self.assertNotIn(self.SECRET, message)


class TestOpenAICompatibleClientHTTP(unittest.TestCase):
    """OpenAICompatibleClient (GitHub Models) REST sözleşmesi ve hata testleri."""

    SECRET = "ghp_SUPER_SECRET_GITHUB_TOKEN_7722"
    OPTIONS = {"PLAN_1": "Birinci plan", "PLAN_2": "İkinci plan"}

    def setUp(self) -> None:
        self.client = OpenAICompatibleClient(
            model_name="openai/gpt-4o-mini",
            api_key=self.SECRET,
            endpoint=DEFAULT_GITHUB_MODELS_URL,
            provider_name="GitHub Models",
            timeout=20,
        )

    def test_request_contract_and_successful_response(self) -> None:
        captured = {}

        def fake_urlopen(request, timeout=None):
            captured["request"] = request
            captured["timeout"] = timeout
            return _FakeHTTPResponse(
                {
                    "choices": [
                        {
                            "message": {
                                "content": '```json\n{"secim": "PLAN_2", "gerekce": "Seyir emniyeti korunur."}\n```'
                            }
                        }
                    ]
                }
            )

        context = {"olay_no": "PRV-2026-002", "ot_etkilendi": False}
        with patch("urllib.request.urlopen", side_effect=fake_urlopen):
            decision, rationale = self.client.respond(
                "Filo sistem yönergesi", context, self.OPTIONS
            )

        self.assertEqual(decision, "PLAN_2")
        self.assertEqual(rationale, "Seyir emniyeti korunur.")

        request = captured["request"]
        self.assertEqual(captured["timeout"], 20)
        self.assertEqual(request.get_method(), "POST")
        self.assertEqual(request.full_url, DEFAULT_GITHUB_MODELS_URL)

        headers = _lowercase_headers(request)
        self.assertEqual(headers["content-type"], "application/json")
        self.assertEqual(headers["authorization"], f"Bearer {self.SECRET}")

        payload = json.loads(request.data.decode("utf-8"))
        self.assertEqual(payload["model"], "openai/gpt-4o-mini")
        self.assertEqual(payload["response_format"], {"type": "json_object"})
        self.assertEqual(payload["messages"][0], {"role": "system", "content": "Filo sistem yönergesi"})
        self.assertEqual(payload["messages"][1]["role"], "user")
        user_content = json.loads(payload["messages"][1]["content"])
        self.assertEqual(user_content, {"olay_verisi": context, "secenekler": self.OPTIONS})

    def test_invalid_choice_or_blank_rationale_raises_runtime_error(self) -> None:
        bad_decisions = [
            {"secim": "GECERSIZ", "gerekce": "Açıklama"},
            {"secim": "PLAN_1", "gerekce": ""},
            {"secim": "PLAN_1", "gerekce": "   "},
        ]
        for decision_obj in bad_decisions:
            with self.subTest(decision=decision_obj):
                fake_resp = _FakeHTTPResponse(
                    {
                        "choices": [
                            {"message": {"content": json.dumps(decision_obj, ensure_ascii=False)}}
                        ]
                    }
                )
                with patch("urllib.request.urlopen", return_value=fake_resp):
                    with self.assertRaises(RuntimeError):
                        self.client.respond("sistem", {"k": "v"}, self.OPTIONS)

    def test_http_and_network_errors_are_turkish_and_never_leak_secret(self) -> None:
        error_cases = [
            (
                "http_401",
                _http_error(DEFAULT_GITHUB_MODELS_URL, 401, f"Bad token {self.SECRET}"),
                "HTTP 401",
            ),
            (
                "http_429",
                _http_error(DEFAULT_GITHUB_MODELS_URL, 429, f"Rate limit {self.SECRET}"),
                "HTTP 429",
            ),
            (
                "http_500",
                _http_error(DEFAULT_GITHUB_MODELS_URL, 500, f"Server error {self.SECRET}"),
                "HTTP 500",
            ),
            (
                "url_error",
                urllib.error.URLError(f"DNS lookup failed token={self.SECRET}"),
                "bağlantı hatası",
            ),
            (
                "url_error_timeout",
                urllib.error.URLError(TimeoutError(f"timeout {self.SECRET}")),
                "zaman aşımına uğradı",
            ),
            (
                "timeout_error",
                TimeoutError(f"direct timeout {self.SECRET}"),
                "zaman aşımına uğradı",
            ),
        ]
        for name, exc, expected_fragment in error_cases:
            with self.subTest(case=name):
                try:
                    with patch("urllib.request.urlopen", side_effect=exc):
                        with self.assertRaises(RuntimeError) as ctx:
                            self.client.respond("sistem", {"k": "v"}, self.OPTIONS)
                finally:
                    if isinstance(exc, urllib.error.HTTPError):
                        exc.close()
                message = str(ctx.exception)
                self.assertIn(expected_fragment, message)
                self.assertNotIn(self.SECRET, message)

    def test_empty_api_key_omits_authorization_header(self) -> None:
        local_client = OpenAICompatibleClient(
            model_name="llama3.2",
            api_key="",
            endpoint="http://localhost:11434/v1/chat/completions",
            provider_name="Ollama",
        )
        captured = {}

        def fake_urlopen(request, timeout=None):
            captured["request"] = request
            return _FakeHTTPResponse(
                {
                    "choices": [
                        {
                            "message": {
                                "content": json.dumps(
                                    {"secim": "PLAN_1", "gerekce": "Yerel model kararı."},
                                    ensure_ascii=False,
                                )
                            }
                        }
                    ]
                }
            )

        with patch("urllib.request.urlopen", side_effect=fake_urlopen):
            decision, _ = local_client.respond("sistem", {"k": "v"}, self.OPTIONS)

        self.assertEqual(decision, "PLAN_1")
        headers = _lowercase_headers(captured["request"])
        self.assertNotIn("authorization", headers)


if __name__ == "__main__":
    unittest.main()
