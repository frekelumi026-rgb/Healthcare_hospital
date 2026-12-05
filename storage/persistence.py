"""Service layer: mengoordinasikan seluruh interaksi antarobjek domain."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any

from exceptions.custom_exceptions import (
    AdmissionNotFoundError,
    CorruptDataError,
    DuplicateAdmissionError,
    HospitalError,
    InvalidValueError,
    PatientNotFoundError,
    StaffNotFoundError,
    WardNotFoundError,
)
from models.base import MedicalStaff, require_text
from models.domain import (
    Doctor,
    HospitalWard,
    Nurse,
    Patient,
    PatientAdmission,
)
from storage.persistence import PersistenceManager

SNAPSHOT_VERSION = 1
STAFF_REGISTRY: dict[str, type[MedicalStaff]] = {"Doctor": Doctor, "Nurse": Nurse}


class HospitalService:
    """Fasade alur bisnis: admisi, perawatan, pemindahan, dan persistensi."""

    def __init__(self, storage: PersistenceManager | None = None) -> None:
        self.__storage = storage or PersistenceManager()
        self.__staff: dict[str, MedicalStaff] = {}
        self.__patients: dict[str, Patient] = {}
        self.__wards: dict[str, HospitalWard] = {}
        self.__admissions: list[PatientAdmission] = []
        self.__audit: list[str] = []
        self.__dirty = False
