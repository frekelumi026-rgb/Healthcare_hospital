"""Service layer: mengoordinasikan seluruh interaksi antarobjek domain."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any

from exceptions.custom_exceptions import (
    AdmissionNotFoundError,
    CorruptDataError,
    HospitalError,
    InvalidValueError,
    PatientNotFoundError,
    StaffNotFoundError,
    WardNotFoundError,
)
from models.base import MedicalStaff, require_text
from models.domain import (
    AdmisiPasien,
    BangsalRumahSakit,
    Dokter,
    Pasien,
    Perawat,
)
from storage.persistence import PersistenceManager

SNAPSHOT_VERSION = 1
STAFF_REGISTRY: dict[str, type[MedicalStaff]] = {
    "Dokter": Dokter,
    "Perawat": Perawat,
}


class HospitalService:
    """Fasade alur bisnis: admisi, perawatan, pemindahan, dan persistensi."""

    def __init__(self, storage: PersistenceManager | None = None) -> None:
        self.__storage = storage or PersistenceManager()
        self.__staff: dict[str, MedicalStaff] = {}
        self.__patients: dict[str, Pasien] = {}
        self.__wards: dict[str, BangsalRumahSakit] = {}
        self.__admissions: list[AdmisiPasien] = []
        self.__audit: list[str] = []
        self.__dirty = False

    @property
    def storage_path(self) -> Path:
        return self.__storage.path

    @property
    def staff(self) -> tuple[MedicalStaff, ...]:
        return tuple(self.__staff.values())

    @property
    def patients(self) -> tuple[Pasien, ...]:
        return tuple(self.__patients.values())

    @property
    def wards(self) -> tuple[BangsalRumahSakit, ...]:
        return tuple(self.__wards.values())

    @property
    def admissions(self) -> tuple[AdmisiPasien, ...]:
        return tuple(self.__admissions)

    @property
    def is_dirty(self) -> bool:
        return self.__dirty

    def _require_staff(self, staff_id: str) -> MedicalStaff:
        try:
            return self.__staff[require_text(staff_id, "staff_id")]
        except KeyError as exc:
            raise StaffNotFoundError(
                "Data staf tidak ditemukan.", context={"staff_id": staff_id}
            ) from exc

    def _require_doctor(self, staff_id: str) -> Dokter:
        staff = self._require_staff(staff_id)
        if not isinstance(staff, Dokter):
            raise InvalidValueError(
                "Staf yang dipilih bukan dokter.", context={"staff_id": staff_id}
            )
        return staff

    def _require_patient(self, patient_id: str) -> Pasien:
        try:
            return self.__patients[require_text(patient_id, "patient_id")]
        except KeyError as exc:
            raise PatientNotFoundError(
                "Data pasien tidak ditemukan.", context={"patient_id": patient_id}
            ) from exc

    def _require_ward(self, ward_code: str) -> BangsalRumahSakit:
        try:
            return self.__wards[require_text(ward_code, "ward_code")]
        except KeyError as exc:
            raise WardNotFoundError(
                "Data bangsal tidak ditemukan.", context={"ward_code": ward_code}
            ) from exc

    def _require_active_admission(self, patient_id: str) -> AdmisiPasien:
        for admission in self.__admissions:
            if admission.patient.medical_id == patient_id and admission.is_active:
                return admission
        raise AdmissionNotFoundError(
            "Pasien tidak memiliki admisi aktif.", context={"patient_id": patient_id}
        )

    def seed_demo_data(self) -> None:
        """Mengisi data awal agar aplikasi bisa langsung didemonstrasikan."""
        self.__staff.clear()
        self.__patients.clear()
        self.__wards.clear()
        self.__admissions.clear()
        self.__audit.clear()

        for staff in (
            Dokter("DR-001", "dr. Ani Prasetyo", 8, 450_000.0, "Cardiology", True),
            Dokter("DR-002", "dr. Budi Santoso", 4, 380_000.0, "General"),
            Perawat("NS-001", "Sari Handayani", 5, 220_000.0, "malam", 2),
            Perawat("NS-002", "Rina Kartika", 2, 200_000.0, "pagi", 1),
        ):
            self.__staff[staff.staff_id] = staff

        for ward in (
            BangsalRumahSakit("ICU-1", "ICU", 4),
            BangsalRumahSakit("RW-1", "Kelas 1", 3),
            BangsalRumahSakit("RW-2", "Kelas 2", 3),
        ):
            self.__wards[ward.ward_code] = ward

        for patient in (
            Pasien("P-001", "Andi Wijaya", 45, 72.0, 1.72),
            Pasien("P-002", "Dewi Lestari", 30, 58.0, 1.65),
            Pasien("P-003", "Rizky Pratama", 26, 80.0, 1.80),
            Pasien.register_emergency_patient(
                "Sinta Nurhaliza", 52, 2, 65.0, 1.60
            ),
        ):
            self.__patients[patient.medical_id] = patient

        self.__patients["P-001"].add_medical_record(
            "Tekanan darah 120/80; keluhan nyeri dada ringan.", staff_id="DR-001"
        )
        self.__patients["P-002"].add_medical_record(
            "Alergi penisilin tercatat pada anamnesa.", staff_id="NS-002"
        )

        self.__dirty = True
        self._log("SEED", "data awal 4 staf, 3 bangsal, 4 pasien dibuat")

    def add_patient(self, patient: Pasien) -> None:
        if not isinstance(patient, Pasien):
            raise InvalidValueError("Argumen patient harus berupa Pasien.")
        self.__patients[patient.medical_id] = patient
        self.__dirty = True
        self._log("TAMBAH-PASIEN", patient.medical_id)

    def add_ward(self, ward: BangsalRumahSakit) -> None:
        if not isinstance(ward, BangsalRumahSakit):
            raise InvalidValueError("Argumen ward harus berupa BangsalRumahSakit.")
        self.__wards[ward.ward_code] = ward
        self.__dirty = True
        self._log("TAMBAH-BANGSAL", ward.ward_code)

    def add_medical_record(self, patient_id: str, note: str, staff_id: str) -> None:
        patient = self._require_patient(patient_id)
        self._require_staff(staff_id)
        patient.add_medical_record(note, staff_id=staff_id)
        self.__dirty = True
        self._log("REKAM-MEDIS", patient_id)

    def active_admissions(self) -> tuple[AdmisiPasien, ...]:
        return tuple(item for item in self.__admissions if item.is_active)

    def ward_report(self) -> list[dict[str, Any]]:
        report: list[dict[str, Any]] = []
        for ward in self.__wards.values():
            used = len(ward.occupied_beds)
            report.append(
                {
                    "ward_code": ward.ward_code,
                    "class": ward.ward_class,
                    "capacity": ward.capacity,
                    "used": used,
                    "available": ward.capacity - used,
                    "equipment_ready": sum(
                        1 for item in ward.equipment if item.is_operational
                    ),
                }
            )
        return report

    def billing_report(self) -> list[dict[str, Any]]:
        report: list[dict[str, Any]] = []
        for admission in self.__admissions:
            bill = admission.billing_breakdown()
            report.append(
                {
                    "patient_id": admission.patient.medical_id,
                    "patient": admission.patient.full_name,
                    "ward": admission.ward.ward_code,
                    "bed": admission.bed_code,
                    "status": "aktif" if admission.is_active else "pulang",
                    **bill,
                }
            )
        return report

    def to_snapshot(self) -> dict[str, Any]:
        return {
            "version": SNAPSHOT_VERSION,
            "saved_at": datetime.now().isoformat(timespec="seconds"),
            "staff": [item.to_dict() for item in self.__staff.values()],
            "patients": [item.to_dict() for item in self.__patients.values()],
            "wards": [ward.to_dict() for ward in self.__wards.values()],
            "admissions": [item.to_dict() for item in self.__admissions],
            "audit": list(self.__audit),
        }

    def save(self) -> Path:
        try:
            path = self.__storage.save(self.to_snapshot())
        except HospitalError as exc:
            self._log("SIMPAN-GAGAL", str(exc))
            raise
        else:
            self.__dirty = False
            self._log("SIMPAN-BERHASIL", str(path))
            return path

    def load(self) -> None:
        try:
            snapshot = self.__storage.load()
            self._apply_snapshot(snapshot)
        except HospitalError as exc:
            self._log("MUAT-GAGAL", str(exc))
            raise
        else:
            self.__dirty = False
            self._log("MUAT-BERHASIL", str(self.__storage.path))

    def _apply_snapshot(self, snapshot: dict[str, Any]) -> None:
        if snapshot.get("version") != SNAPSHOT_VERSION:
            raise CorruptDataError(
                "Versi snapshot tidak kompatibel.",
                context={"expected": SNAPSHOT_VERSION, "found": snapshot.get("version")},
            )
        try:
            staff: dict[str, MedicalStaff] = {}
            for record in snapshot["staff"]:
                kind = record["type"]
                if kind not in STAFF_REGISTRY:
                    raise CorruptDataError(
                        "Jenis staf tidak dikenali.", context={"type": kind}
                    )
                item = STAFF_REGISTRY[kind].from_dict(record)
                staff[item.staff_id] = item

            patients: dict[str, Pasien] = {}
            for record in snapshot["patients"]:
                patient = Pasien.from_dict(record)
                patients[patient.medical_id] = patient

            wards: dict[str, BangsalRumahSakit] = {}
            for record in snapshot["wards"]:
                ward = BangsalRumahSakit.from_dict(record)
                wards[ward.ward_code] = ward

            admissions: list[AdmisiPasien] = []
            for record in snapshot["admissions"]:
                doctor = staff[record["doctor_id"]]
                if not isinstance(doctor, Dokter):
                    raise CorruptDataError(
                        "Dokter pada admisi bukan instance Dokter.",
                        context={"doctor_id": record["doctor_id"]},
                    )
                admissions.append(
                    AdmisiPasien.from_dict(
                        record,
                        patient=patients[record["patient_id"]],
                        doctor=doctor,
                        ward=wards[record["ward_code"]],
                    )
                )
        except (KeyError, TypeError, ValueError) as exc:
            raise CorruptDataError(
                "Ada data wajib yang hilang atau bertipe salah.",
                context={"reason": str(exc)},
            ) from exc

        self.__staff = staff
        self.__patients = patients
        self.__wards = wards
        self.__admissions = admissions
        self.__audit = list(snapshot.get("audit", []))
        