"""PruvaKalkan kurumsal ajan sınıfları (Soyutlama, Kalıtım ve Çok Biçimlilik)."""

from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path

from domain import (
    Case,
    ComplianceGate,
    IMOMaritimeCyberRule,
    KVKKDataProtectionRule,
)
from llm import LLMClient

PROMPTS_DIR = Path(__file__).resolve().parent / "prompts"

RISK_LABELS = {
    "CRITICAL": "KRİTİK",
    "HIGH": "YÜKSEK",
    "MEDIUM": "ORTA",
    "LOW": "DÜŞÜK",
}


class Agent(ABC):
    """Tüm kurumsal ajanların ortak soyut taban sınıfı."""

    role: str = ""
    area: str = ""
    prompt_file: str = ""

    def __init__(self, client: LLMClient) -> None:
        self.client = client
        self.system_prompt = (PROMPTS_DIR / self.prompt_file).read_text(
            encoding="utf-8"
        ).strip()

    @abstractmethod
    def act(self, case: Case) -> dict[str, str]:
        """Olay dosyasını rol yetkisine göre işler ve özet raporu döndürür."""

    def _decide(self, context: dict, options: dict[str, str]) -> tuple[str, str]:
        """Bağlı LLM istemcisinden seçenek kodu ve kısa Türkçe gerekçe alır."""
        return self.client.respond(self.system_prompt, context, options)

    def _record(
        self,
        case: Case,
        decision: str,
        detail: str,
        rationale: str,
    ) -> dict[str, str]:
        """Ajan kararını olay raporlarına ekler ve kaydı döndürür."""
        entry = {
            "role": self.role,
            "area": self.area,
            "model": self.client.label,
            "decision": decision,
            "detail": detail,
            "rationale": rationale,
        }
        case.reports.append(entry)
        return entry


class CISOAgent(Agent):
    """1. Alan: Üst Yönetim ve Strateji — Risk derecesi ve ilk izolasyon kararı."""

    role = "CISO (Bilgi Güvenliği Direktörü)"
    area = "Üst Yönetim ve Strateji"
    prompt_file = "ciso.txt"

    def __init__(self, client: LLMClient, audit_key: object) -> None:
        super().__init__(client)
        self.__audit_key = audit_key

    def act(self, case: Case) -> dict[str, str]:
        audit = case.vault.read_secret_audit(self.__audit_key)
        case.risk_level = RISK_LABELS[case.vault.max_severity]

        if case.vault.ot_affected:
            options = {
                "ACIL_OT_IZOLASYONU": "OT ve ofis ağları ayrılır. VSAT bağlantısı kısıtlanır.",
                "KISMI_AG_SEGMENTASYONU": "Şüpheli bağlantılar kısıtlanır. OT trafiği izlenir.",
            }
        else:
            options = {
                "STANDART_IT_KARANTINA": "Ofis cihazı inceleme için ağdan ayrılır.",
                "GENISLETILMIS_IZLEME": "Ofis ağı ve e-posta kayıtları yakından izlenir.",
            }

        context = {
            "risk_derecesi": case.risk_level,
            "etkilenen_sistemler": list(case.vault.affected_systems),
            "kasa_denetimi": audit,
        }
        decision, rationale = self._decide(context, options)
        case.isolation_action = options[decision]
        if audit in rationale:
            rationale = "Kasa denetimine ait gerekçe paylaşılmadı."
        detail = f"Risk: {case.risk_level} | {case.isolation_action}"
        return self._record(case, decision, detail, rationale)


class DataAnalystAgent(Agent):
    """2. Alan: Bilişim, Veri ve Ürün — Telemetri analizi."""

    role = "Veri Analisti"
    area = "Bilişim, Veri ve Ürün"
    prompt_file = "data_analyst.txt"

    def act(self, case: Case) -> dict[str, str]:
        systems = case.vault.affected_systems
        if case.vault.ot_affected:
            source = "OT ve uydu ağlarında" if "VSAT" in systems else "OT ağında"
            case.attack_vector = f"{source} saldırı şüphesi ({', '.join(systems)})."
            options = {
                "CAPRAZ_OT_KORELASYON": "Kayıtlar zaman sırasına göre karşılaştırılır.",
                "TEKIL_LOG_ARSIVLEME": "Kayıtlar ayrı ayrı korumaya alınıp incelenir.",
            }
        else:
            case.attack_vector = "Ofis ağında şüpheli etkinlik var. OT etkisi gözlenmedi."
            options = {
                "OFIS_LOG_DOGRULAMA": "Ofis kayıtları benzer girişimler için taranır.",
                "PERIYODIK_OZET_KAYIT": "Girişim haftalık güvenlik raporunda izlenir.",
            }

        context = {
            "kayitlar": case.vault.public_snapshot["kayitlar"],
            "tespit_edilen_vektor": case.attack_vector,
        }
        decision, rationale = self._decide(context, options)
        detail = f"{case.attack_vector} | Analiz planı: {options[decision]}"
        return self._record(case, decision, detail, rationale)


class ComplianceAgent(Agent):
    """3. Alan: Finans, Hukuk ve İnsan Kaynakları — Şirket içi uyum incelemesi."""

    role = "Uyum (Compliance) Uzmanı"
    area = "Finans, Hukuk ve İnsan Kaynakları"
    prompt_file = "compliance.txt"

    def __init__(
        self,
        client: LLMClient,
        gate: ComplianceGate | None = None,
    ) -> None:
        super().__init__(client)
        self.gate = gate or ComplianceGate(
            (IMOMaritimeCyberRule(), KVKKDataProtectionRule())
        )

    def act(self, case: Case) -> dict[str, str]:
        steps = self.gate.evaluate(case.vault)
        case.compliance_obligations = steps

        # Model iş bölümünü seçer. Hiçbir seçenek inceleme adımlarını atlayamaz.
        if len(steps) > 1:
            methods = {
                "ORTAK_INCELEME": "Ekipler bulguları ortak toplantıda değerlendirir.",
                "PARALEL_INCELEME": "Ekipler ayrı çalışır, uyum uzmanı sonuçları birleştirir.",
            }
        else:
            methods = {
                "IC_INCELEME_KAYDI": "Sorumlu ekip sonucu olay dosyasına ekler.",
                "IKINCI_GOZ_KONTROLU": "İkinci bir uzman da kaydı kontrol eder.",
            }

        context = {"risk_derecesi": case.risk_level, "uyum_adimlari": steps}
        decision, rationale = self._decide(context, methods)
        detail = f"{methods[decision]} {' '.join(steps)}"
        return self._record(case, decision, detail, rationale)


class FleetLogisticsAgent(Agent):
    """4. Alan: Operasyon, Üretim, Lojistik ve Sektörel — Filo planlaması."""

    role = "Lojistik ve Filo Yöneticisi"
    area = "Operasyon, Üretim, Lojistik ve Sektörel"
    prompt_file = "fleet_logistics.txt"

    def act(self, case: Case) -> dict[str, str]:
        if case.vault.ot_affected:
            options = {
                "KAPTANLA_PROGRAM_INCELEMESI": (
                    "Filo ekibi sefer programını kaptanla değerlendiriyor."
                ),
                "ALTERNATIF_TAKVIM": "Filo ekibi olası gecikmeye karşı yeni takvim hazırlıyor.",
            }
        else:
            options = {
                "PLANLI_OFIS_BAKIMI": "Ofis bakımı mevcut sefer takvimine göre planlanıyor.",
                "KALKIS_SAATI_INCELEMESI": "Filo ekibi incelemenin kalkış saatine etkisini araştırıyor.",
            }

        context = {
            "risk_derecesi": case.risk_level,
            "izolasyon_karari": case.isolation_action,
        }
        decision, rationale = self._decide(context, options)
        case.fleet_plan = options[decision]
        return self._record(case, decision, case.fleet_plan, rationale)


class CustomerSuccessAgent(Agent):
    """5. Alan: Satış, Pazarlama ve Müşteri İlişkileri — Müşteri iletişimi."""

    role = "Müşteri Başarı Uzmanı (CSM)"
    area = "Satış, Pazarlama ve Müşteri İlişkileri"
    prompt_file = "customer_success.txt"

    def act(self, case: Case) -> dict[str, str]:
        if case.vault.ot_affected:
            options = {
                "ACIL_BRIFING": "Gemideki uyarıları inceliyoruz. Sizi arayacağız.",
                "ACIL_YAZILI_OZET": "Gemideki uyarıları inceliyoruz. Size yazılı bilgi vereceğiz.",
            }
        else:
            options = {
                "KISA_BILGI": "Ofis ağındaki uyarıyı inceliyoruz.",
                "RAPORLU_BILGI": "Ofis ağındaki uyarıyı inceliyoruz. Sonucu raporumuza ekleyeceğiz.",
            }

        context = {"risk_derecesi": case.risk_level, "filo_plani": case.fleet_plan}
        decision, rationale = self._decide(context, options)
        case.customer_notice = f"{options[decision]} {case.fleet_plan}"
        return self._record(case, decision, case.customer_notice, rationale)
