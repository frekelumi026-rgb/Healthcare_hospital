"""Hierarki exception kustom untuk sistem alokasi sumber daya rumah sakit.

Stub minimal untuk tahap Hari 2: hanya kelas yang dibutuhkan ``models/base.py``.
Implementasi lengkap 24 exception dijadwalkan pada Hari 8.
"""

from __future__ import annotations

from typing import Any

__all__ = ["HospitalError", "ValidationError", "InvalidValueError"]


class HospitalError(Exception):
    """Akar hirarki error aplikasi."""

    code: str = "HOSPITAL_ERROR"

    def __init__(self, message: str, *, context: dict[str, Any] | None = None) -> None:
        super().__init__(message)
        self.message = message
        self.context: dict[str, Any] = dict(context or {})

    def __str__(self) -> str:
        detail = ", ".join(f"{key}={value!r}" for key, value in sorted(self.context.items()))
        suffix = f" ({detail})" if detail else ""
        return f"[{self.code}] {self.message}{suffix}"

    def to_dict(self) -> dict[str, Any]:
        """Mengubah error menjadi bentuk serializable untuk log."""
        return {
            "code": self.code,
            "message": self.message,
            "context": dict(self.context),
        }


class ValidationError(HospitalError):
    code = "VALIDATION_ERROR"


class InvalidValueError(ValidationError):
    code = "INVALID_VALUE"
