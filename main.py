"""PruvaKalkan — CEO Facade orkestratörü ve komut satırı giriş noktası."""

from __future__ import annotations

import argparse
from collections.abc import Callable, Sequence
from pathlib import Path

from agents import (
    Agent,
    CISOAgent,
    ComplianceAgent,
    CustomerSuccessAgent,
    DataAnalystAgent,
    FleetLogisticsAgent,
)
from domain import SCENARIOS, Case, _CISO_AUDIT_KEY, create_scenario
from llm import LLMClient, build_clients
from logger import RunLogger

ROOT = Path(__file__).resolve().parent
LINE = "=" * 72
SUBLINE = "-" * 72


class PruvaKalkanCompany:
    """5 kurumsal ajanı tek akışta koordine eden CEO Facade / Orkestratör."""

    def __init__(
        self,
        analysis_client: LLMClient,
        ops_client: LLMClient,
    ) -> None:
        self._analysis_client = analysis_client
        self._ops_client = ops_client
        self._agents: tuple[Agent, ...] = (
            CISOAgent(analysis_client, _CISO_AUDIT_KEY),
            DataAnalystAgent(analysis_client),
            ComplianceAgent(analysis_client),
            FleetLogisticsAgent(ops_client),
            CustomerSuccessAgent(ops_client),
        )

    @property
    def agents(self) -> tuple[Agent, ...]:
        """Şirketin kurumsal ajan ekibini salt-okunur demet olarak döndürür."""
        return self._agents

    def handle_incident(
        self,
        case: Case,
        write: Callable[[str], object] = print,
    ) -> Case:
        """Olayı tüm ajanlardan çok biçimli olarak geçirir ve sonuç özetini yazar."""
        case.reports.clear()
        snapshot = case.vault.public_snapshot

        write(LINE)
        write("PRUVAKALKAN | DENİZCİLİK SİBER SAVUNMA VE OLAY MÜDAHALE MERKEZİ")
        write("Eğitim senaryosu. Seyir kararları kaptana aittir.")
        write("Şirket içi uyum adımları yasal bildirim veya süre belirlemez.")
        write(LINE)
        write(f"Olay No    : {snapshot['olay_no']}")
        write(f"Gemi / IMO : {snapshot['gemi']} ({snapshot['imo']})")
        write(f"Konum      : {snapshot['konum']}")
        ot_text = "Evet" if snapshot["ot_etkilendi"] else "Hayır"
        mask_text = "Maskelendi" if snapshot["gizli_veriler_maskelendi"] else "Açık"
        write(
            f"Şiddet/OT  : {snapshot['en_yuksek_siddet']} | "
            f"OT Etkilendi: {ot_text} | Gizli Veri: {mask_text}"
        )
        write(f"Sistemler  : {', '.join(snapshot['etkilenen_sistemler'])}")
        write(f"Analiz LLM : {self._analysis_client.label}")
        write(f"Operasyon  : {self._ops_client.label}")
        write(SUBLINE)
        write(f"Telemetri Kayıtları ({snapshot['olay_sayisi']}):")
        for event in snapshot["kayitlar"]:
            write(
                f"  - [{event['zaman']}] {event['sistem']} | "
                f"{event['siddet']} | {event['ozet']}"
            )
        write(LINE)

        total = len(self._agents)
        for index, agent in enumerate(self._agents, start=1):
            report = agent.act(case)
            write("")
            write(f"[{index}/{total}] {report['role']} — {report['area']}")
            write(f"  Model   : {report['model']}")
            write(f"  Karar   : {report['decision']}")
            write(f"  Ayrıntı : {report['detail']}")
            write(f"  Gerekçe : {report['rationale']}")

        write("")
        write(LINE)
        write("SONUÇ ÖZETİ")
        write(LINE)
        write(
            f"Olay / Gemi     : {snapshot['olay_no']} — "
            f"{snapshot['gemi']} ({snapshot['imo']})"
        )
        write(f"Risk Derecesi   : {case.risk_level}")
        write(f"İzolasyon       : {case.isolation_action}")
        write(f"Saldırı Vektörü : {case.attack_vector}")
        write("Şirket içi uyum adımları")
        for obligation in case.compliance_obligations:
            write(f"  * {obligation}")
        write(f"Filo Planı      : {case.fleet_plan}")
        write(f"Müşteri Mesajı  : {case.customer_notice}")
        write(LINE)
        return case


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "PruvaKalkan — Denizcilik Siber Savunma ve Olay Müdahale Merkezi CLI"
        )
    )
    parser.add_argument(
        "--senaryo",
        choices=SCENARIOS,
        default="kritik",
        help="Çalıştırılacak denizcilik siber olay senaryosu (varsayılan: kritik).",
    )
    parser.add_argument(
        "--demo",
        action="store_true",
        help="Çevrimdışı deterministik demo istemcisiyle çalıştır.",
    )
    return parser


def main(argv: Sequence[str] | None = None, root: Path = ROOT) -> int:
    """Komut satırı argümanlarını okur, günlük oluşturur ve simülasyonu çalıştırır."""
    parser = _build_parser()
    args = parser.parse_args(argv)
    base_dir = Path(root)
    mode = "demo" if args.demo else "canli"
    logger = RunLogger(base_dir / "logs", mode, args.senaryo)

    try:
        analysis_client, ops_client = build_clients(
            base_dir / ".env",
            demo=args.demo,
        )
        case = create_scenario(args.senaryo)
        company = PruvaKalkanCompany(analysis_client, ops_client)
        company.handle_incident(case, write=logger.write)
    except (OSError, ValueError, RuntimeError, PermissionError) as error:
        logger.write(f"HATA | {error}")
        return 1

    logger.write(f"Günlük: logs/{logger.path.name}")
    return 0


if __name__ == "__main__":
    # Windows pipes can inherit an ANSI code page that cannot encode Turkish.
    import sys
    if hasattr(sys.stdout, "reconfigure") and not sys.stdout.isatty():
        sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main())
