"""Çoklu LLM sağlayıcı katmanı (AGY CLI, Google AI Studio, GitHub Models, OpenAI-uyumlu ve Demo).

Tamamen Python standart kütüphanesi (urllib.request, json, abc, pathlib) kullanır.
Canlı modda hata alındığında asla sessizce DemoClient'a geri dönmez; anlaşılır
Türkçe hata üretir ve API anahtarlarını hiçbir hata mesajında göstermez.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
import urllib.error
import urllib.parse
import urllib.request

DEFAULT_GITHUB_MODELS_URL = "https://models.github.ai/inference/chat/completions"
_PLACEHOLDER_PREFIXES = ("buraya_", "your_", "ornek_", "example_")
_PLACEHOLDER_EXACT = {"changeme", "replace_me", "xxx"}


def load_env(path: Path) -> dict[str, str]:
    """'.env' dosyasını okur; mevcut sistem ortam değişkenleri (.env)'i ezer."""
    env_path = Path(path)
    values: dict[str, str] = {}

    if env_path.exists():
        content = env_path.read_text(encoding="utf-8")
        for line_no, raw_line in enumerate(content.splitlines(), start=1):
            line = raw_line.strip()
            if not line or line.startswith("#"):
                continue
            if "=" not in line:
                raise ValueError(
                    f".env dosyasında geçersiz satır ({line_no}): '=' ayracı bulunamadı."
                )
            key, value = line.split("=", 1)
            key = key.strip()
            value = value.strip()
            if not key:
                raise ValueError(f".env dosyasında boş anahtar adı ({line_no}).")
            if len(value) >= 2 and value[0] == value[-1] and value[0] in {"'", '"'}:
                value = value[1:-1]
            values[key] = value

    values.update(os.environ)
    return values


def _extract_json_object(raw: str) -> dict:
    """Ham model yanıtından JSON nesnesini çıkarır (markdown kod bloğunu temizler)."""
    if not isinstance(raw, str) or not raw.strip():
        raise ValueError("Model yanıtı boş.")

    text = raw.strip()
    if text.startswith("```"):
        lines = text.splitlines()
        if lines and lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        text = "\n".join(lines).strip()

    try:
        parsed = json.loads(text)
    except json.JSONDecodeError:
        start = text.find("{")
        end = text.rfind("}")
        if start == -1 or end == -1 or end <= start:
            raise ValueError("Model yanıtında geçerli bir JSON nesnesi bulunamadı.")
        parsed = json.loads(text[start : end + 1])

    if not isinstance(parsed, dict):
        raise ValueError("Model yanıtı bir JSON nesnesi (dict) olmalıdır.")
    return parsed


def _is_placeholder(value: str) -> bool:
    """Boş veya .env.example dosyasından değiştirilmeden bırakılmış değerleri tespit eder."""
    cleaned = value.strip()
    if not cleaned:
        return True
    lowered = cleaned.lower()
    if lowered in _PLACEHOLDER_EXACT:
        return True
    if lowered.startswith(_PLACEHOLDER_PREFIXES):
        return True
    if cleaned.startswith("<") and cleaned.endswith(">"):
        return True
    return False


def _sanitize(text: str, secret: str) -> str:
    """Hata metinlerinde gizli anahtarın görünmesini engeller."""
    cleaned = " ".join(text.split())
    if secret:
        cleaned = cleaned.replace(secret, "***")
    if len(cleaned) > 220:
        return f"{cleaned[:217]}..."
    return cleaned


def _validate_decision(data: dict, options: dict[str, str], label: str) -> tuple[str, str]:
    """Modelin döndürdüğü (secim, gerekce) çiftini sözleşmeye göre doğrular."""
    secim = data.get("secim")
    gerekce = data.get("gerekce")

    if not isinstance(secim, str) or secim not in options:
        expected = ", ".join(options)
        raise RuntimeError(
            f"{label} geçersiz seçim döndürdü. Beklenen seçenekler: {expected}."
        )
    if not isinstance(gerekce, str) or not gerekce.strip():
        raise RuntimeError(f"{label} boş veya geçersiz gerekçe döndürdü.")
    return secim, gerekce.strip()


def _post_json(
    url: str,
    headers: dict[str, str],
    payload: dict,
    timeout: int,
    label: str,
    secret: str,
) -> dict:
    """JSON POST isteği gönderir ve tüm ağ/HTTP/JSON hatalarını temiz Türkçe hataya çevirir."""
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    request = urllib.request.Request(url=url, data=body, headers=headers, method="POST")

    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            raw_text = response.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as exc:
        detail = ""
        try:
            detail = _sanitize(exc.read().decode("utf-8", errors="replace"), secret)
        except Exception:
            detail = ""

        if exc.code in {401, 403}:
            hint = "API anahtarını veya erişim yetkisini kontrol edin."
        elif exc.code == 429:
            hint = "Ücretsiz kota veya istek sınırı aşıldı; kısa süre sonra tekrar deneyin."
        elif exc.code == 404:
            hint = "Model adı veya uç nokta (endpoint) adresini kontrol edin."
        else:
            hint = "Sağlayıcı sunucusu isteği işleyemedi."

        suffix = f" Detay: {detail}" if detail else ""
        raise RuntimeError(f"{label} HTTP {exc.code} hatası: {hint}{suffix}") from None
    except TimeoutError:
        raise RuntimeError(
            f"{label} zaman aşımına uğradı ({timeout} saniye içinde yanıt alınamadı)."
        ) from None
    except urllib.error.URLError as exc:
        if isinstance(exc.reason, TimeoutError):
            raise RuntimeError(
                f"{label} zaman aşımına uğradı ({timeout} saniye içinde yanıt alınamadı)."
            ) from None
        reason = _sanitize(str(exc.reason), secret)
        raise RuntimeError(f"{label} bağlantı hatası: {reason}") from None

    try:
        parsed = json.loads(raw_text)
    except json.JSONDecodeError:
        raise RuntimeError(f"{label} geçersiz JSON yanıtı döndürdü.") from None

    if not isinstance(parsed, dict):
        raise RuntimeError(f"{label} beklenen JSON nesnesi biçiminde yanıt vermedi.")
    return parsed


class LLMClient(ABC):
    """Tüm dil modeli istemcileri için ortak soyut temel sınıf."""

    provider_name: str
    model_name: str

    def __init__(self, model_name: str, provider_name: str) -> None:
        if not isinstance(model_name, str) or not model_name.strip():
            raise ValueError("Model adı boş olamaz.")
        if not isinstance(provider_name, str) or not provider_name.strip():
            raise ValueError("Sağlayıcı adı boş olamaz.")
        self.model_name = model_name.strip()
        self.provider_name = provider_name.strip()

    @property
    def label(self) -> str:
        return f"{self.provider_name} / {self.model_name}"

    @abstractmethod
    def respond(
        self,
        system_prompt: str,
        context: dict,
        options: dict[str, str],
    ) -> tuple[str, str]:
        """Verilen bağlam ve seçeneklerden (secim, gerekce) kararını döndürür."""


class AgyClient(LLMClient):
    """AGY CLI ile her kararı ayrı ve boş bir çalışma dizininde alır."""

    def __init__(self, model_name: str, timeout: int = 120) -> None:
        super().__init__(model_name=model_name, provider_name="AGY CLI")
        if _is_placeholder(self.model_name) or not re.fullmatch(
            r"[a-zA-Z0-9][a-zA-Z0-9._-]*", self.model_name
        ):
            raise ValueError("AGY için 'agy models' listesinden bir model kimliği girin.")
        self.timeout = timeout

    def respond(
        self,
        system_prompt: str,
        context: dict,
        options: dict[str, str],
    ) -> tuple[str, str]:
        if not options:
            raise ValueError("Seçenek sözlüğü boş olamaz.")

        payload = json.dumps({"olay_verisi": context, "secenekler": options}, ensure_ascii=False)
        prompt = (
            "Araç kullanma, dosya okuma veya yazma. Yalnızca verilen veriyi değerlendir.\n"
            f"{system_prompt}\n{payload}"
        )
        schema = {
            "type": "object",
            "properties": {
                "secim": {"type": "string", "enum": list(options)},
                "gerekce": {"type": "string"},
            },
            "required": ["secim", "gerekce"],
            "additionalProperties": False,
        }
        command = [
            "agy", "--model", self.model_name, "--mode", "plan", "--sandbox",
            "--disable-slash-commands", "--print-timeout", f"{self.timeout}s",
            "--output-format", "json", "--json-schema", json.dumps(schema),
            "--print", prompt,
        ]
        # Yerel AGY oturumu için gereken yolları koru, diğer sağlayıcıların anahtarlarını aktarma.
        paths = (
            "HOME", "PATH", "USER", "TMPDIR", "USERPROFILE", "APPDATA", "LOCALAPPDATA",
            "SYSTEMROOT", "TEMP", "TMP", "XDG_CONFIG_HOME", "XDG_DATA_HOME", "XDG_CACHE_HOME",
        )
        env = {key: os.environ[key] for key in paths if key in os.environ}
        try:
            with tempfile.TemporaryDirectory() as cwd:
                result = subprocess.run(
                    command, cwd=cwd, env=env, stdin=subprocess.DEVNULL, capture_output=True,
                    encoding="utf-8", timeout=self.timeout,
                )
        except FileNotFoundError:
            raise RuntimeError(
                "AGY CLI bulunamadı. 'agy' kurulumunu ve PATH'i kontrol edin."
            ) from None
        except subprocess.TimeoutExpired:
            raise RuntimeError(f"{self.label} zaman aşımına uğradı ({self.timeout} sn).") from None
        except UnicodeDecodeError:
            raise RuntimeError(f"{self.label} geçersiz UTF-8 çıktısı döndürdü.") from None
        except OSError:
            raise RuntimeError(f"{self.label} çalıştırılamadı. İzinleri kontrol edin.") from None

        if result.returncode:
            # Ham çıktı, istemi veya oturum bilgilerini içerebilir.
            raise RuntimeError(
                f"{self.label} başarısız oldu (çıkış kodu {result.returncode}). "
                "AGY oturumunu, model erişimini ve kotayı kontrol edin."
            )
        try:
            envelope = json.loads(result.stdout)
        except ValueError:
            raise RuntimeError(f"{self.label} geçersiz JSON döndürdü.") from None
        if not isinstance(envelope, dict) or envelope.get("status") != "SUCCESS":
            raise RuntimeError(f"{self.label} için başarılı yanıt alınamadı.")
        decision = envelope.get("structured_output")
        if not isinstance(decision, dict) or set(decision) != {"secim", "gerekce"}:
            raise RuntimeError(f"{self.label} beklenen karar nesnesini döndürmedi.")
        return _validate_decision(decision, options, self.label)


class GeminiClient(LLMClient):
    """Google AI Studio (Gemini REST API) istemcisi."""

    def __init__(self, model_name: str, api_key: str, timeout: int = 60) -> None:
        super().__init__(model_name=model_name, provider_name="Google AI Studio")
        if not isinstance(api_key, str) or not api_key.strip():
            raise ValueError("Gemini API anahtarı boş olamaz.")
        self.__api_key = api_key.strip()
        self.timeout = timeout

    def respond(
        self,
        system_prompt: str,
        context: dict,
        options: dict[str, str],
    ) -> tuple[str, str]:
        if not options:
            raise ValueError("Seçenek sözlüğü boş olamaz.")

        url = (
            "https://generativelanguage.googleapis.com/v1beta/models/"
            f"{self.model_name}:generateContent"
        )
        headers = {
            "Content-Type": "application/json",
            "x-goog-api-key": self.__api_key,
        }
        user_payload = json.dumps(
            {"olay_verisi": context, "secenekler": options},
            ensure_ascii=False,
        )
        payload = {
            "systemInstruction": {"parts": [{"text": system_prompt}]},
            "contents": [{"role": "user", "parts": [{"text": user_payload}]}],
            "generationConfig": {
                "temperature": 0.2,
                "responseMimeType": "application/json",
                "responseSchema": {
                    "type": "OBJECT",
                    "properties": {
                        "secim": {"type": "STRING", "enum": list(options)},
                        "gerekce": {"type": "STRING"},
                    },
                    "required": ["secim", "gerekce"],
                },
            },
        }

        response_data = _post_json(
            url=url,
            headers=headers,
            payload=payload,
            timeout=self.timeout,
            label=self.label,
            secret=self.__api_key,
        )

        try:
            text = response_data["candidates"][0]["content"]["parts"][0]["text"]
        except (KeyError, IndexError, TypeError):
            raise RuntimeError(
                f"{self.label} yanıtında beklenen metin içeriği bulunamadı."
            ) from None

        try:
            decision_data = _extract_json_object(text)
        except ValueError as exc:
            raise RuntimeError(f"{self.label} JSON çözümleme hatası: {exc}") from None

        return _validate_decision(decision_data, options, self.label)


class OpenAICompatibleClient(LLMClient):
    """GitHub Models, OpenRouter, Groq veya Ollama gibi OpenAI-uyumlu REST istemcisi."""

    def __init__(
        self,
        model_name: str,
        api_key: str,
        endpoint: str,
        provider_name: str = "GitHub Models",
        timeout: int = 60,
    ) -> None:
        super().__init__(model_name=model_name, provider_name=provider_name)
        if not isinstance(endpoint, str) or not endpoint.strip():
            raise ValueError("Uç nokta (endpoint) adresi boş olamaz.")
        self.__api_key = (api_key or "").strip()
        self.endpoint = endpoint.strip()
        self.timeout = timeout

    def respond(
        self,
        system_prompt: str,
        context: dict,
        options: dict[str, str],
    ) -> tuple[str, str]:
        if not options:
            raise ValueError("Seçenek sözlüğü boş olamaz.")

        headers = {"Content-Type": "application/json"}
        if self.__api_key:
            headers["Authorization"] = f"Bearer {self.__api_key}"

        user_payload = json.dumps(
            {"olay_verisi": context, "secenekler": options},
            ensure_ascii=False,
        )
        payload = {
            "model": self.model_name,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_payload},
            ],
            "temperature": 0.2,
            "response_format": {"type": "json_object"},
        }

        response_data = _post_json(
            url=self.endpoint,
            headers=headers,
            payload=payload,
            timeout=self.timeout,
            label=self.label,
            secret=self.__api_key,
        )

        try:
            content = response_data["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError):
            raise RuntimeError(
                f"{self.label} yanıtında beklenen mesaj içeriği bulunamadı."
            ) from None

        try:
            decision_data = _extract_json_object(content)
        except ValueError as exc:
            raise RuntimeError(f"{self.label} JSON çözümleme hatası: {exc}") from None

        return _validate_decision(decision_data, options, self.label)


class DemoClient(LLMClient):
    """Çevrimdışı ve deterministik test/sunum istemcisi (--demo modu için)."""

    def __init__(self, model_name: str) -> None:
        super().__init__(model_name=model_name, provider_name="Demo (Çevrimdışı)")

    def respond(
        self,
        system_prompt: str,
        context: dict,
        options: dict[str, str],
    ) -> tuple[str, str]:
        if not options:
            raise ValueError("Seçenek sözlüğü boş olamaz.")
        first = next(iter(options))
        return first, options[first]


def _make_client(provider: str, model: str, env: dict[str, str]) -> LLMClient:
    """Sağlayıcı adına göre ilgili LLMClient alt sınıfını üretir (Factory)."""
    if provider == "agy":
        return AgyClient(model_name=model)

    if provider == "gemini":
        api_key = env.get("GEMINI_API_KEY", "").strip()
        if _is_placeholder(api_key):
            raise ValueError(
                "GEMINI_API_KEY tanımlı değil veya örnek değer değiştirilmemiş. "
                "Google AI Studio'dan ücretsiz anahtar alıp .env dosyasına ekleyin."
            )
        return GeminiClient(model_name=model, api_key=api_key)

    if provider == "github":
        token = env.get("GITHUB_TOKEN", "").strip()
        if _is_placeholder(token):
            raise ValueError(
                "GITHUB_TOKEN tanımlı değil veya örnek değer değiştirilmemiş. "
                "GitHub Models için 'models:read' yetkili token oluşturup .env dosyasına ekleyin."
            )
        endpoint = (
            env.get("GITHUB_MODELS_URL", DEFAULT_GITHUB_MODELS_URL).strip()
            or DEFAULT_GITHUB_MODELS_URL
        )
        return OpenAICompatibleClient(
            model_name=model,
            api_key=token,
            endpoint=endpoint,
            provider_name="GitHub Models",
        )

    if provider == "openai_compat":
        endpoint = env.get("OPENAI_COMPAT_URL", "").strip()
        if _is_placeholder(endpoint):
            raise ValueError(
                "OPENAI_COMPAT_URL tanımlı değil. OpenAI-uyumlu API adresini .env dosyasına ekleyin."
            )
        api_key = env.get("OPENAI_COMPAT_API_KEY", "").strip()
        if api_key and _is_placeholder(api_key):
            raise ValueError(
                "OPENAI_COMPAT_API_KEY örnek değer olarak bırakılmış; "
                "geçerli bir anahtar girin veya gerekmiyorsa boş bırakın."
            )
        provider_name = env.get("OPENAI_COMPAT_NAME", "OpenAI-Uyumlu").strip() or "OpenAI-Uyumlu"
        return OpenAICompatibleClient(
            model_name=model,
            api_key=api_key,
            endpoint=endpoint,
            provider_name=provider_name,
        )

    raise ValueError(
        f"Desteklenmeyen sağlayıcı: {provider!r}. "
        "Geçerli değerler: 'agy', 'gemini', 'github', 'openai_compat'."
    )


def _model_identity(client: LLMClient) -> tuple[str, str]:
    """Görünen sağlayıcı adı ve düşünme düzeyi yeni bir model oluşturmaz."""
    source = client.provider_name
    if isinstance(client, OpenAICompatibleClient):
        url = urllib.parse.urlsplit(client.endpoint)
        source = f"{url.scheme}://{url.netloc.lower()}{url.path.rstrip('/')}"
    model = re.sub(r"-(none|low|medium|high|xhigh|max)$", "", client.model_name.lower())
    return source, model


def build_clients(env_path: Path, demo: bool = False) -> tuple[LLMClient, LLMClient]:
    """Analiz ve operasyon ajanları için iki ayrı LLM istemcisi oluşturur."""
    if demo:
        return DemoClient("kural-analiz"), DemoClient("kural-operasyon")

    env = load_env(env_path)
    analysis_provider = env.get("ANALYSIS_PROVIDER", "gemini").strip().lower() or "gemini"
    analysis_model = env.get("ANALYSIS_MODEL", "").strip()
    ops_provider = env.get("OPS_PROVIDER", "github").strip().lower() or "github"
    ops_model = env.get("OPS_MODEL", "").strip()

    if analysis_provider != "agy" and not analysis_model:
        analysis_model = "gemini-2.5-flash"
    if ops_provider != "agy" and not ops_model:
        ops_model = "openai/gpt-4o-mini"

    analysis_client = _make_client(analysis_provider, analysis_model, env)
    ops_client = _make_client(ops_provider, ops_model, env)
    if _model_identity(analysis_client) == _model_identity(ops_client):
        raise ValueError("En az iki farklı model veya sağlayıcı seçilmelidir.")
    return analysis_client, ops_client
