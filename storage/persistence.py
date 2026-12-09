"""Pembacaan dan penulisan data aplikasi ke berkas JSON."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from exceptions.custom_exceptions import (
    CorruptDataError,
    DataFileNotFoundError,
    PersistenceError,
    SerializationError,
)


class PersistenceManager:
    """Menangani I/O JSON saja; konversi objek dilakukan oleh service layer."""

    def __init__(self, path: str | Path | None = None) -> None:
        if path is None:
            self.__path = Path(__file__).resolve(
            ).parent.parent / "data" / "app_data.json"
        else:
            self.__path = Path(path)

    @property
    def path(self) -> Path:
        return self.__path

    def exists(self) -> bool:
        return self.__path.is_file()

    def load(self) -> dict[str, Any]:
        """Membaca snapshot JSON dan memvalidasi struktur dasarnya."""
        if not self.__path.is_file():
            raise DataFileNotFoundError(
                "Berkas data belum ada. Jalankan seed atau simpan data terlebih dahulu.",
                context={"path": str(self.__path)},
            )
        try:
            raw = self.__path.read_text(encoding="utf-8")
        except OSError as exc:
            raise PersistenceError(
                "Gagal membaca berkas data.",
                context={"path": str(self.__path), "reason": str(exc)},
            ) from exc
        try:
            payload: Any = json.loads(raw)
        except json.JSONDecodeError as exc:
            raise CorruptDataError(
                "Berkas data bukan JSON valid.",
                context={"path": str(self.__path), "line": exc.lineno},
            ) from exc
        if not isinstance(payload, dict) or "version" not in payload:
            raise CorruptDataError(
                "Struktur data tidak dikenali: kunci 'version' tidak ditemukan.",
                context={"path": str(self.__path)},
            )
        return payload

    def save(self, payload: dict[str, Any]) -> Path:
        """Menulis JSON secara atomik: tmp dulu, baru mengganti berkas utama."""
        self.__path.parent.mkdir(parents=True, exist_ok=True)
        temporary = self.__path.with_name(self.__path.name + ".tmp")
        try:
            temporary.write_text(
                json.dumps(payload, indent=2, ensure_ascii=False),
                encoding="utf-8",
            )
            temporary.replace(self.__path)
        except (OSError, TypeError, ValueError) as exc:
            raise SerializationError(
                "Gagal menyimpan data ke berkas JSON.",
                context={"path": str(self.__path), "reason": str(exc)},
            ) from exc
        return self.__path
