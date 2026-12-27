"""Çalıştırma günlüklerini hem ekrana hem de tarih damgalı .log dosyasına yazan modül."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path


class RunLogger:
    """Her çalıştırma için benzersiz bir günlük dosyası oluşturan yardımcı sınıf."""

    def __init__(self, folder: Path, mode: str, scenario: str) -> None:
        self.folder = Path(folder)
        self.folder.mkdir(parents=True, exist_ok=True)

        stamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        self.path = self.folder / f"{mode}_{scenario}_{stamp}.log"
        self.path.touch(exist_ok=False)

        self.write(
            f"=== PruvaKalkan Çalıştırma Günlüğü | Mod: {mode} | "
            f"Senaryo: {scenario} | Zaman: {stamp} ==="
        )

    def write(self, message: str) -> None:
        """Satırı UTF-8 olarak günlük dosyasına ekler ve ekrana yazdırır."""
        with self.path.open("a", encoding="utf-8") as handle:
            handle.write(f"{message}\n")
        print(message, flush=True)
