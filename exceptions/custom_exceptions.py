"""Hierarki exception kustom untuk sistem alokasi sumber daya rumah sakit.

Tahap perbaikan: menambahkan exception yang diimpor ``models/domain.py``.
Implementasi 24 exception penuh tetap dijadwalkan pada Hari 8.
"""

from __future__ import annotations

from typing import Any

__all__ = [
    "HospitalError",
    "ValidationError",
    "InvalidVitalSignError",
    "InvalidTriageLevelError",
    "EmptyMedicalRecordError",
    "InvalidValueError",
    "ResourceError",
    "WardFullError",
    "BedOccupiedError",
    "EquipmentUnavailableError",
    "StateError",
    "AdmissionClosedError",
    "LockedRateError",
]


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


class InvalidVitalSignError(ValidationError):
    code = "INVALID_VITAL_SIGN"


class InvalidTriageLevelError(ValidationError):
    code = "INVALID_TRIAGE_LEVEL"


class EmptyMedicalRecordError(ValidationError):
    code = "EMPTY_MEDICAL_RECORD"


class InvalidValueError(ValidationError):
    code = "INVALID_VALUE"


class ResourceError(HospitalError):
    code = "RESOURCE_ERROR"


class WardFullError(ResourceError):
    code = "WARD_FULL"


class BedOccupiedError(ResourceError):
    code = "BED_OCCUPIED"


class EquipmentUnavailableError(ResourceError):
    code = "EQUIPMENT_UNAVAILABLE"


class StateError(HospitalError):
    code = "STATE_ERROR"


class AdmissionClosedError(StateError):
    code = "ADMISSION_CLOSED"


class LockedRateError(StateError):
    code = "RATE_LOCKED"
