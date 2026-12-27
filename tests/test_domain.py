"""PruvaKalkan çekirdek alan modelleri ve uyumluluk kuralları için birim testleri."""

from __future__ import annotations

from dataclasses import FrozenInstanceError
import json
import unittest

from domain import (
    Case,
    ComplianceGate,
    ComplianceRule,
    IMOMaritimeCyberRule,
    IncidentVault,
    KVKKDataProtectionRule,
    TelemetryEvent,
    _CISO_AUDIT_KEY,
    create_scenario,
)


def _make_event(
    timestamp: str = "2026-12-14T10:00:00Z",
    system: str = "OT_ENGINE",
    severity: str = "LOW",
    summary: str = "Makine dairesi sensöründe rutin kalibrasyon uyarısı.",
) -> TelemetryEvent:
    return TelemetryEvent(
        timestamp=timestamp,
        system=system,
        severity=severity,
        summary=summary,
    )


def _make_vault(
    events: tuple[TelemetryEvent, ...] | None = None,
    incident_id: str = "PRV-2026-999",
    vessel_name: str = "MV Test Gemisi",
    imo_number: str = "IMO-1234567",
    location: str = "Marmara Denizi",
    satcom_admin_pin: str = "PIN-9999-TST",
    crew_pii: str = "Crew-Test-1 / DEMO-CREW-TEST-01",
) -> IncidentVault:
    return IncidentVault(
        incident_id=incident_id,
        vessel_name=vessel_name,
        imo_number=imo_number,
        location=location,
        events=events if events is not None else (_make_event(),),
        satcom_admin_pin=satcom_admin_pin,
        crew_pii=crew_pii,
    )


class TestTelemetryEvent(unittest.TestCase):
    """TelemetryEvent değişmezlik ve doğrulama testleri."""

    def test_valid_event_and_immutability(self) -> None:
        event = _make_event(system="ECDIS", severity="CRITICAL")
        self.assertEqual(event.system, "ECDIS")
        self.assertEqual(event.severity, "CRITICAL")

        with self.assertRaises(FrozenInstanceError):
            event.summary = "Değiştirilmiş özet"  # type: ignore[misc]
        with self.assertRaises(FrozenInstanceError):
            event.severity = "LOW"  # type: ignore[misc]

    def test_empty_fields_raise_value_error(self) -> None:
        invalid_kwargs = [
            {"timestamp": ""},
            {"timestamp": "   "},
            {"system": ""},
            {"severity": "  "},
            {"summary": ""},
            {"summary": "\t\n"},
        ]
        for overrides in invalid_kwargs:
            with self.subTest(overrides=overrides):
                with self.assertRaises(ValueError):
                    _make_event(**overrides)

    def test_invalid_system_raises_value_error(self) -> None:
        for bad_system in ("RADAR", "ecdis", "BRIDGE_NET"):
            with self.subTest(system=bad_system):
                with self.assertRaises(ValueError):
                    _make_event(system=bad_system)

    def test_invalid_severity_raises_value_error(self) -> None:
        for bad_severity in ("EXTREME", "low", "INFO"):
            with self.subTest(severity=bad_severity):
                with self.assertRaises(ValueError):
                    _make_event(severity=bad_severity)


class TestIncidentVault(unittest.TestCase):
    """IncidentVault kapsülleme, Protection Proxy ve doğrulama testleri."""

    def test_private_fields_are_not_directly_exposed(self) -> None:
        vault = _make_vault()
        self.assertFalse(hasattr(vault, "satcom_admin_pin"))
        self.assertFalse(hasattr(vault, "crew_pii"))

        with self.assertRaises(AttributeError):
            _ = vault.satcom_admin_pin  # type: ignore[attr-defined]
        with self.assertRaises(AttributeError):
            _ = vault.crew_pii  # type: ignore[attr-defined]
        with self.assertRaises(AttributeError):
            vault.vessel_name = "Başka Gemi"  # type: ignore[misc]

        vault_repr = repr(vault)
        self.assertNotIn("PIN-9999-TST", vault_repr)
        self.assertNotIn("DEMO-CREW-TEST-01", vault_repr)
        self.assertNotIn("Crew-Test-1", vault_repr)

    def test_public_snapshot_masks_secrets(self) -> None:
        vault = _make_vault(
            satcom_admin_pin="PIN-4455-XYZ",
            crew_pii="Crew-Test-2 / DEMO-CREW-TEST-02",
        )
        snapshot = vault.public_snapshot
        serialized = json.dumps(snapshot, ensure_ascii=False)

        self.assertTrue(snapshot["gizli_veriler_maskelendi"])
        self.assertNotIn("satcom_admin_pin", snapshot)
        self.assertNotIn("crew_pii", snapshot)
        self.assertNotIn("PIN-4455-XYZ", serialized)
        self.assertNotIn("DEMO-CREW-TEST-02", serialized)
        self.assertNotIn("Crew-Test-2", serialized)
        self.assertEqual(snapshot["olay_no"], "PRV-2026-999")
        self.assertEqual(snapshot["olay_sayisi"], 1)

    def test_read_secret_audit_allows_only_ciso_and_never_returns_raw_secrets(self) -> None:
        vault = _make_vault(
            satcom_admin_pin="PIN-7788-ABC",
            crew_pii="Crew-Test-3 / DEMO-CREW-TEST-03",
        )
        audit = vault.read_secret_audit(_CISO_AUDIT_KEY)

        self.assertIsInstance(audit, str)
        self.assertTrue(audit.strip())
        self.assertIn("maskeli", audit)
        self.assertNotIn("PIN-7788-ABC", audit)
        self.assertNotIn("DEMO-CREW-TEST-03", audit)
        self.assertNotIn("Crew-Test-3", audit)

        for unauthorized_role in (
            "CISO",
            "DataAnalyst",
            "Compliance",
            "FleetLogistics",
            "CSM",
            "ciso",
            "",
            None,
            object(),
        ):
            with self.subTest(role=unauthorized_role):
                with self.assertRaises(PermissionError):
                    vault.read_secret_audit(unauthorized_role)

    def test_false_claim_of_authority_is_rejected(self) -> None:
        class Impostor:
            role = "CISO"

            def __eq__(self, other: object) -> bool:
                return True

        with self.assertRaises(PermissionError):
            _make_vault().read_secret_audit(Impostor())

    def test_invalid_imo_format_raises_value_error(self) -> None:
        for bad_imo in ("9876543", "IMO-123456", "IMO-12345678", "IMO-ABCDEFG", ""):
            with self.subTest(imo=bad_imo):
                with self.assertRaises(ValueError):
                    _make_vault(imo_number=bad_imo)

    def test_empty_or_invalid_events_raise_value_error(self) -> None:
        with self.assertRaises(ValueError):
            _make_vault(events=())
        with self.assertRaises(ValueError):
            _make_vault(events=[_make_event()])  # type: ignore[arg-type]
        with self.assertRaises(ValueError):
            _make_vault(events=("gecersiz",))  # type: ignore[arg-type]

    def test_empty_required_vault_strings_raise_value_error(self) -> None:
        for field_name in (
            "incident_id",
            "vessel_name",
            "location",
            "satcom_admin_pin",
            "crew_pii",
        ):
            with self.subTest(field=field_name):
                with self.assertRaises(ValueError):
                    _make_vault(**{field_name: "   "})


class _NeverTriggeredRule(ComplianceRule):
    """Test amaçlı hiç tetiklenmeyen özel uyumluluk kuralı."""

    def check(self, vault: IncidentVault) -> tuple[bool, str]:
        return False, ""


class TestComplianceGate(unittest.TestCase):
    """IMOMaritimeCyberRule, KVKKDataProtectionRule ve ComplianceGate testleri."""

    def setUp(self) -> None:
        self.gate = ComplianceGate((IMOMaritimeCyberRule(), KVKKDataProtectionRule()))

    def test_kritik_scenario_triggers_both_imo_and_kvkk(self) -> None:
        case = create_scenario("kritik")
        obligations = self.gate.evaluate(case.vault)

        self.assertEqual(len(obligations), 2)
        self.assertIn(IMOMaritimeCyberRule.MESSAGE, obligations)
        self.assertIn(KVKKDataProtectionRule.MESSAGE, obligations)

    def test_dusuk_scenario_triggers_kvkk_only_not_imo(self) -> None:
        case = create_scenario("dusuk")
        obligations = self.gate.evaluate(case.vault)

        self.assertEqual(obligations, [KVKKDataProtectionRule.MESSAGE])
        self.assertFalse(any("IMO" in item for item in obligations))

    def test_ot_only_low_case_triggers_imo_only_not_kvkk(self) -> None:
        vault = _make_vault(
            events=(
                _make_event(
                    system="OT_ENGINE",
                    severity="LOW",
                    summary="Makine kontrol ağı geçidinde düşük öncelikli bağlantı uyarısı.",
                ),
            )
        )
        obligations = self.gate.evaluate(vault)

        self.assertTrue(vault.ot_affected)
        self.assertEqual(obligations, [IMOMaritimeCyberRule.MESSAGE])
        self.assertFalse(any("KVKK" in item for item in obligations))

    def test_no_triggered_rules_returns_default_message(self) -> None:
        dusuk_vault = create_scenario("dusuk").vault
        imo_only_gate = ComplianceGate((IMOMaritimeCyberRule(),))
        self.assertEqual(
            imo_only_gate.evaluate(dusuk_vault),
            [ComplianceGate.DEFAULT_MESSAGE],
        )

        ot_only_vault = _make_vault(events=(_make_event(system="OT_ENGINE", severity="LOW"),))
        kvkk_only_gate = ComplianceGate((KVKKDataProtectionRule(),))
        self.assertEqual(
            kvkk_only_gate.evaluate(ot_only_vault),
            [ComplianceGate.DEFAULT_MESSAGE],
        )

        passive_gate = ComplianceGate((_NeverTriggeredRule(),))
        self.assertEqual(
            passive_gate.evaluate(ot_only_vault),
            [ComplianceGate.DEFAULT_MESSAGE],
        )

    def test_high_severity_it_office_also_triggers_imo_and_kvkk(self) -> None:
        vault = _make_vault(
            events=(
                _make_event(
                    system="IT_OFFICE",
                    severity="HIGH",
                    summary="Ofis dosya sunucusunda yetkisiz erişim denemesi.",
                ),
            )
        )
        obligations = self.gate.evaluate(vault)
        self.assertFalse(vault.ot_affected)
        self.assertEqual(len(obligations), 2)
        self.assertIn(IMOMaritimeCyberRule.MESSAGE, obligations)
        self.assertIn(KVKKDataProtectionRule.MESSAGE, obligations)

    def test_gate_rejects_invalid_rules_container(self) -> None:
        with self.assertRaises(ValueError):
            ComplianceGate([IMOMaritimeCyberRule()])  # type: ignore[arg-type]
        with self.assertRaises(ValueError):
            ComplianceGate(("not_a_rule",))  # type: ignore[arg-type]


class TestCreateScenario(unittest.TestCase):
    """Hazır senaryo üretici fabrika fonksiyonu testleri."""

    def test_create_kritik_scenario(self) -> None:
        case = create_scenario("kritik")
        self.assertIsInstance(case, Case)
        self.assertEqual(case.vault.incident_id, "PRV-2026-001")
        self.assertEqual(case.vault.vessel_name, "MV Piri Reis I")
        self.assertEqual(case.vault.imo_number, "IMO-9876543")
        self.assertEqual(case.vault.max_severity, "CRITICAL")
        self.assertTrue(case.vault.ot_affected)
        self.assertEqual(case.vault.affected_systems, ("AIS_GPS", "ECDIS", "VSAT"))
        self.assertEqual(len(case.vault.events), 3)

    def test_create_dusuk_scenario(self) -> None:
        case = create_scenario("dusuk")
        self.assertIsInstance(case, Case)
        self.assertEqual(case.vault.incident_id, "PRV-2026-002")
        self.assertEqual(case.vault.vessel_name, "MV Marmara Yıldızı")
        self.assertEqual(case.vault.imo_number, "IMO-9451208")
        self.assertEqual(case.vault.max_severity, "LOW")
        self.assertFalse(case.vault.ot_affected)
        self.assertEqual(case.vault.affected_systems, ("IT_OFFICE",))
        self.assertEqual(len(case.vault.events), 1)

    def test_unknown_scenario_raises_value_error(self) -> None:
        for bad_name in ("orta", "bilinmeyen", ""):
            with self.subTest(name=bad_name):
                with self.assertRaises(ValueError):
                    create_scenario(bad_name)


if __name__ == "__main__":
    unittest.main()
