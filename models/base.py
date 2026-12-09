"""Kelas induk abstrak dan validator bersama untuk seluruh model domain."""

from __future__ import annotations

import math
from abc import ABC, abstractmethod
from typing import Any

from exceptions.custom_exceptions import (
    InvalidTriageLevelError,
    InvalidValueError,
    InvalidVitalSignError,
)


def require_text(value: str, field: str) -> str:
    """Memastikan nilai berupa teks tidak kosong."""
    if not isinstance(value, str) or not value.strip():
        raise InvalidValueError(
            f"{field} wajib berupa teks yang tidak kosong.",
            context={"field": field, "value": value},
        )
    return value.strip()


def require_int(value: int, field: str, minimum: int, maximum: int) -> int:
    """Memastikan nilai berupa bilangan bulat di dalam rentang tertutup."""
    if (
        isinstance(value, bool)
        or not isinstance(value, int)
        or not minimum <= value <= maximum
    ):
        raise InvalidValueError(
            f"{field} harus bilangan bulat antara {minimum} dan {maximum}.",
            context={"field": field, "value": value},
        )
    return value


def require_positive_float(value: float, field: str, maximum: float = 1_000_000_000.0) -> float:
    """Memastikan nilai berupa angka finit lebih besar dari nol."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise InvalidValueError(
            f"{field} harus berupa angka.",
            context={"field": field, "value": value},
        )
    number = float(value)
    if not math.isfinite(number) or not 0.0 < number <= maximum:
        raise InvalidValueError(
            f"{field} harus berupa angka finit lebih besar dari 0.",
            context={"field": field, "value": value},
        )
    return round(number, 2)


def require_nonnegative_float(value: float, field: str) -> float:
    """Memastikan nilai berupa angka finit tidak negatif."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise InvalidValueError(
            f"{field} harus berupa angka.",
            context={"field": field, "value": value},
        )
    number = float(value)
    if not math.isfinite(number) or number < 0.0:
        raise InvalidValueError(
            f"{field} tidak boleh negatif atau tak hingga.",
            context={"field": field, "value": value},
        )
    return round(number, 2)


def require_height_m(value: float, field: str = "height_m") -> float:
    """Memastikan tinggi badan dinyatakan dalam meter, bukan sentimeter.

    Input seperti ``170`` (cm) ditolak dengan petunjuk konversi ke ``1.70``
    meter agar tidak tersimpan sebagai data vital yang tidak wajar.
    """
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise InvalidVitalSignError(
            f"{field} harus berupa angka dalam meter.",
            context={"field": field, "value": value},
        )
    number = float(value)
    if not math.isfinite(number) or number <= 0:
        raise InvalidVitalSignError(
            f"{field} harus berupa angka finit lebih besar dari 0.",
            context={"field": field, "value": value},
        )
    if number > 3:
        raise InvalidVitalSignError(
            f"{field} tampaknya masih dalam sentimeter; gunakan meter "
            f"(misalnya 170 cm ditulis 1.70).",
            context={"field": field, "value": value,
                     "hint_m": round(number / 100, 2)},
        )
    if not 0.3 <= number <= 2.5:
        raise InvalidVitalSignError(
            f"{field} harus antara 0.3 dan 2.5 meter.",
            context={"field": field, "value": value},
        )
    return round(number, 2)


def require_triage_level(value: int, field: str = "triage_level") -> int:
    """Memastikan level triase berupa bilangan bulat 1 sampai 5."""
    if isinstance(value, bool) or not isinstance(value, int) or not 1 <= value <= 5:
        raise InvalidTriageLevelError(
            "Level triase harus bilangan bulat antara 1 (paling gawat) dan 5.",
            context={"field": field, "value": value},
        )
    return value


class MedicalStaff(ABC):
    """Kontrak abstrak untuk seluruh tenaga medis.

    Subkelas wajib meng-override ``calculate_shift_allowance`` dan
    ``role_title``. Validasi umum dan bonus masa kerja disediakan di sini
    agar tidak duplikat di setiap subkelas.
    """

    def __init__(
        self,
        staff_id: str,
        full_name: str,
        years_of_service: int,
        base_allowance: float,
    ) -> None:
        super().__init__()
        self.__staff_id = require_text(staff_id, "staff_id")
        self.__full_name = require_text(full_name, "full_name")
        self.years_of_service = years_of_service
        self.base_allowance = base_allowance

    @property
    def staff_id(self) -> str:
        return self.__staff_id

    @property
    def full_name(self) -> str:
        return self.__full_name

    @full_name.setter
    def full_name(self, value: str) -> None:
        self.__full_name = require_text(value, "full_name")

    @property
    def years_of_service(self) -> int:
        return self.__years_of_service

    @years_of_service.setter
    def years_of_service(self, value: int) -> None:
        self.__years_of_service = require_int(value, "years_of_service", 0, 60)

    @property
    def base_allowance(self) -> float:
        return self.__base_allowance

    @base_allowance.setter
    def base_allowance(self, value: float) -> None:
        self.__base_allowance = require_positive_float(value, "base_allowance")

    @property
    @abstractmethod
    def role_title(self) -> str:
        """Label peran yang ditampilkan pada laporan."""

    @abstractmethod
    def calculate_shift_allowance(self) -> float:
        """Menghitung tunjangan shift sesuai peran masing-masing."""

    def _loyalty_bonus(self) -> float:
        """Helper bersama: 2% dari tunjangan pokok per tahun masa kerja."""
        return round(self.__base_allowance * 0.02 * self.__years_of_service, 2)

    def to_dict(self) -> dict[str, Any]:
        """Serialize atribut umum tenaga medis."""
        return {
            "type": type(self).__name__,
            "staff_id": self.__staff_id,
            "full_name": self.__full_name,
            "years_of_service": self.__years_of_service,
            "base_allowance": self.__base_allowance,
        }

    def __repr__(self) -> str:
        return (
            f"{type(self).__name__}(staff_id={self.__staff_id!r}, "
            f"full_name={self.__full_name!r})"
        )
