"""PruvaKalkan çekirdek alan (domain) modelleri ve uyumluluk kuralları.

Bu modül projedeki temel Nesne Yönelimli Programlama (OOP) kavramlarını
yalın biçimde uygular:
- Değişmez değer nesnesi (TelemetryEvent)
- Kapsülleme ve Koruma Vekili / Protection Proxy (IncidentVault)
- Soyutlama ve Çok Biçimlilik / Polymorphism (ComplianceRule ve alt sınıfları)
- Bileşim / Composition (ComplianceGate, Case)
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
import re

VALID_SYSTEMS = {"ECDIS", "AIS_GPS", "VSAT", "OT_ENGINE", "IT_OFFICE"}
OT_SYSTEMS = {"ECDIS", "AIS_GPS", "VSAT", "OT_ENGINE"}
SEVERITY_ORDER = {"LOW": 1, "MEDIUM": 2, "HIGH": 3, "CRITICAL": 4}

_IMO_PATTERN = re.compile(r"IMO-\d{7}")
# Şirket bu yetki nesnesini yalnızca kendi CISO ajanına verir.
_CISO_AUDIT_KEY = object()


def _require_non_empty(value: str, field_name: str) -> str:
    """Boş veya yalnızca boşluk içeren metinleri reddeder."""
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field_name} boş olamaz.")
    return value


@dataclass(frozen=True)
class TelemetryEvent:
    """Gemi sistemlerinden gelen değişmez tekil telemetri olayı."""

    timestamp: str
    system: str
    severity: str
    summary: str

    def __post_init__(self) -> None:
        _require_non_empty(self.timestamp, "Zaman damgası")
        _require_non_empty(self.system, "Sistem adı")
        _require_non_empty(self.severity, "Şiddet seviyesi")
        _require_non_empty(self.summary, "Olay özeti")

        if self.system not in VALID_SYSTEMS:
            raise ValueError(
                f"Geçersiz sistem adı: {self.system!r}. "
                f"Geçerli sistemler: {', '.join(sorted(VALID_SYSTEMS))}"
            )
        if self.severity not in SEVERITY_ORDER:
            raise ValueError(
                f"Geçersiz şiddet seviyesi: {self.severity!r}. "
                f"Geçerli seviyeler: {', '.join(SEVERITY_ORDER)}"
            )


class IncidentVault:
    """Olay verilerini kapsülleyen ve gizli alanları koruyan kasa (Protection Proxy).

    Hassas alanlar (SATCOM yönetici PIN'i ve mürettebat kişisel verileri)
    özel (__) niteliklerde tutulur; dışarıya asla ham biçimde verilmez.
    """

    def __init__(
        self,
        incident_id: str,
        vessel_name: str,
        imo_number: str,
        location: str,
        events: tuple[TelemetryEvent, ...],
        satcom_admin_pin: str,
        crew_pii: str,
    ) -> None:
        _require_non_empty(incident_id, "Olay numarası")
        _require_non_empty(vessel_name, "Gemi adı")
        _require_non_empty(location, "Konum")
        _require_non_empty(satcom_admin_pin, "SATCOM yönetici PIN'i")
        _require_non_empty(crew_pii, "Mürettebat kişisel verisi")

        if not isinstance(imo_number, str) or not _IMO_PATTERN.fullmatch(imo_number):
            raise ValueError(
                f"Geçersiz IMO numarası: {imo_number!r}. Beklenen biçim: 'IMO-1234567'."
            )
        if (
            not isinstance(events, tuple)
            or not events
            or not all(isinstance(event, TelemetryEvent) for event in events)
        ):
            raise ValueError("events alanı en az bir TelemetryEvent içeren tuple olmalıdır.")

        self.__incident_id = incident_id
        self.__vessel_name = vessel_name
        self.__imo_number = imo_number
        self.__location = location
        self.__events = events
        self.__satcom_admin_pin = satcom_admin_pin
        self.__crew_pii = crew_pii

    @property
    def incident_id(self) -> str:
        return self.__incident_id

    @property
    def vessel_name(self) -> str:
        return self.__vessel_name

    @property
    def imo_number(self) -> str:
        return self.__imo_number

    @property
    def location(self) -> str:
        return self.__location

    @property
    def events(self) -> tuple[TelemetryEvent, ...]:
        return self.__events

    @property
    def affected_systems(self) -> tuple[str, ...]:
        return tuple(sorted({event.system for event in self.__events}))

    @property
    def ot_affected(self) -> bool:
        return any(event.system in OT_SYSTEMS for event in self.__events)

    @property
    def max_severity(self) -> str:
        return max(
            (event.severity for event in self.__events),
            key=lambda level: SEVERITY_ORDER[level],
        )

    @property
    def public_snapshot(self) -> dict:
        """Gizli alanları içermeyen, ajana güvenle verilebilecek olay özeti."""
        return {
            "olay_no": self.__incident_id,
            "gemi": self.__vessel_name,
            "imo": self.__imo_number,
            "konum": self.__location,
            "en_yuksek_siddet": self.max_severity,
            "ot_etkilendi": self.ot_affected,
            "etkilenen_sistemler": list(self.affected_systems),
            "olay_sayisi": len(self.__events),
            "kayitlar": [
                {
                    "zaman": event.timestamp,
                    "sistem": event.system,
                    "siddet": event.severity,
                    "ozet": event.summary,
                }
                for event in self.__events
            ],
            "gizli_veriler_maskelendi": True,
        }

    def read_secret_audit(self, key: object) -> str:
        """Eğitim örneğinde yetkiyi nesne kimliğiyle kontrol eder."""
        if key is not _CISO_AUDIT_KEY:
            raise PermissionError("Kasa denetimi için CISO yetkisi gerekli.")
        if self.__satcom_admin_pin and self.__crew_pii:
            return "SATCOM ve mürettebat kayıtları mevcut ve maskeli."
        return "Eksik kayıt var. Mevcut alanlar maskeli."

    def __repr__(self) -> str:
        return (
            f"IncidentVault(incident_id={self.__incident_id!r}, "
            f"vessel_name={self.__vessel_name!r}, imo_number={self.__imo_number!r})"
        )


class ComplianceRule(ABC):
    """Eğitim senaryosundaki şirket içi inceleme koşulları."""

    @abstractmethod
    def check(self, vault: IncidentVault) -> tuple[bool, str]:
        """Kural tetiklendiyse (True, açıklama), aksi halde (False, '') döndürür."""


class IMOMaritimeCyberRule(ComplianceRule):
    """OT etkisi veya yüksek risk varsa denizcilik incelemesi açılır."""

    MESSAGE = (
        "OT etkilenirse veya risk yüksek ya da kritikse filo ekibi "
        "IMO rehberine göre riski değerlendirir."
    )

    def check(self, vault: IncidentVault) -> tuple[bool, str]:
        if vault.ot_affected or vault.max_severity in {"HIGH", "CRITICAL"}:
            return True, self.MESSAGE
        return False, ""


class KVKKDataProtectionRule(ComplianceRule):
    """VSAT veya ofis ağı etkilenirse kişisel veri riski incelenir."""

    MESSAGE = (
        "VSAT veya ofis ağı etkilenirse hukuk ekibi kişisel veri riskini "
        "KVKK açısından inceler."
    )

    def check(self, vault: IncidentVault) -> tuple[bool, str]:
        affected = vault.affected_systems
        if "VSAT" in affected or "IT_OFFICE" in affected:
            return True, self.MESSAGE
        return False, ""


class ComplianceGate:
    """Birden fazla uyumluluk kuralını çok biçimli (polymorphic) olarak çalıştırır."""

    DEFAULT_MESSAGE = "Güvenlik ekibi olayı şirket içi denetim kaydına ekler."

    def __init__(self, rules: tuple[ComplianceRule, ...]) -> None:
        if not isinstance(rules, tuple) or not all(
            isinstance(rule, ComplianceRule) for rule in rules
        ):
            raise ValueError("rules parametresi ComplianceRule nesnelerinden oluşan bir tuple olmalıdır.")
        self._rules = rules

    def evaluate(self, vault: IncidentVault) -> list[str]:
        obligations: list[str] = []
        for rule in self._rules:
            triggered, message = rule.check(vault)
            if triggered and message:
                obligations.append(message)
        if not obligations:
            return [self.DEFAULT_MESSAGE]
        return obligations


@dataclass
class Case:
    """Ajanların olay boyunca sırayla zenginleştirdiği ortak vaka nesnesi."""

    vault: IncidentVault
    risk_level: str = ""
    isolation_action: str = ""
    attack_vector: str = ""
    compliance_obligations: list[str] = field(default_factory=list)
    fleet_plan: str = ""
    customer_notice: str = ""
    reports: list[dict[str, str]] = field(default_factory=list)


SCENARIOS = ("kritik", "makine", "erisim", "dusuk")


def create_scenario(name: str = "kritik") -> Case:
    """Hazır denizcilik siber olay senaryolarından bir Case oluşturur."""
    if name == "kritik":
        vault = IncidentVault(
            incident_id="PRV-2026-001",
            vessel_name="MV Piri Reis I",
            imo_number="IMO-9876543",
            location="İstanbul Boğazı Kuzey Yaklaşımı",
            events=(
                TelemetryEvent(
                    timestamp="2026-12-14T02:14:00Z",
                    system="ECDIS",
                    severity="CRITICAL",
                    summary=(
                        "Elektronik harita (ECDIS) istasyonunda yetkisiz USB bağlantısı "
                        "ve seyir haritası dosyasına müdahale girişimi tespit edildi."
                    ),
                ),
                TelemetryEvent(
                    timestamp="2026-12-14T02:16:30Z",
                    system="AIS_GPS",
                    severity="HIGH",
                    summary=(
                        "AIS/GPS konum verisinde 2,4 deniz mili ani sapma "
                        "(GPS yanıltma / spoofing şüphesi) algılandı."
                    ),
                ),
                TelemetryEvent(
                    timestamp="2026-12-14T02:18:10Z",
                    system="VSAT",
                    severity="HIGH",
                    summary=(
                        "VSAT uydu terminali üzerinden tanınmayan harici sunucuya "
                        "şifreli çıkış trafiği belirlendi."
                    ),
                ),
            ),
            satcom_admin_pin="PIN-8841-PRU",
            crew_pii="Crew-A / DEMO-CREW-01",
        )
        return Case(vault=vault)

    if name == "dusuk":
        vault = IncidentVault(
            incident_id="PRV-2026-002",
            vessel_name="MV Marmara Yıldızı",
            imo_number="IMO-9451208",
            location="Tuzla Limanı Demir Sahası",
            events=(
                TelemetryEvent(
                    timestamp="2026-12-14T09:30:00Z",
                    system="IT_OFFICE",
                    severity="LOW",
                    summary=(
                        "Gemi ofis e-posta sisteminde sahte liman faturası içeren "
                        "oltalama (phishing) e-postası ağ geçidinde engellendi."
                    ),
                ),
            ),
            satcom_admin_pin="PIN-3302-MRM",
            crew_pii="Crew-B / DEMO-CREW-02",
        )
        return Case(vault=vault)

    if name == "makine":
        return Case(IncidentVault(
            incident_id="PRV-2026-003",
            vessel_name="MV Ufuk",
            imo_number="IMO-0000003",
            location="Marmara Denizi Batı Kesimi",
            events=(
                TelemetryEvent("2026-12-14T06:40:00Z", "OT_ENGINE", "MEDIUM",
                               "Makine izleme ekranında veri akışı kesildi."),
                TelemetryEvent("2026-12-14T06:41:20Z", "OT_ENGINE", "HIGH",
                               "Yedek ekran ile ana ekranın devir değerleri uyuşmuyor."),
            ),
            satcom_admin_pin="SIMULATION",
            crew_pii="SIMULATION",
        ))

    if name == "erisim":
        return Case(IncidentVault(
            incident_id="PRV-2026-004",
            vessel_name="MV Mercan",
            imo_number="IMO-0000004",
            location="Marmara Denizi Doğu Kesimi",
            events=(
                TelemetryEvent("2026-12-14T15:05:00Z", "IT_OFFICE", "LOW",
                               "Ofis ağında art arda başarısız oturum açma girişimleri kaydedildi."),
                TelemetryEvent("2026-12-14T15:08:00Z", "IT_OFFICE", "MEDIUM",
                               "Dosya arşivine olağan dışı erişim isteği reddedildi."),
            ),
            satcom_admin_pin="SIMULATION",
            crew_pii="SIMULATION",
        ))

    raise ValueError(f"Bilinmeyen senaryo adı: {name!r}. Geçerli senaryolar: {', '.join(SCENARIOS)}.")
