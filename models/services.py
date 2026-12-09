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
from models.base import (
    MedicalStaff,
    require_height_m,
    require_text,
    require_triage_level,
)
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
    def audit_log(self) -> tuple[str, ...]:
        return tuple(self.__audit)

    @property
    def is_dirty(self) -> bool:
        return self.__dirty

    def _log(self, action: str, detail: str) -> None:
        timestamp = datetime.now().isoformat(timespec="seconds")
        self.__audit.append(f"[{timestamp}] {action}: {detail}")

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
            Dokter("DR-001", "dr. Ani Prasetyo", 8,
                   450_000.0, "Cardiology", True),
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
        if patient.medical_id in self.__patients:
            raise InvalidValueError(
                "Pasien dengan ID tersebut sudah terdaftar.",
                context={"medical_id": patient.medical_id},
            )
        self.__patients[patient.medical_id] = patient
        self.__dirty = True
        self._log("TAMBAH-PASIEN", patient.medical_id)

    def add_ward(self, ward: BangsalRumahSakit) -> None:
        if not isinstance(ward, BangsalRumahSakit):
            raise InvalidValueError(
                "Argumen ward harus berupa BangsalRumahSakit.")
        if ward.ward_code in self.__wards:
            raise InvalidValueError(
                "Bangsal dengan kode tersebut sudah terdaftar.",
                context={"ward_code": ward.ward_code},
            )
        self.__wards[ward.ward_code] = ward
        self.__dirty = True
        self._log("TAMBAH-BANGSAL", ward.ward_code)

    def register_emergency_patient(
        self,
        full_name: str,
        age: int,
        triage_level: int,
        weight_kg: float,
        height_m: float,
    ) -> Pasien:
        """Mendaftarkan pasien gawat darurat dengan validasi triase terpusat."""
        require_triage_level(triage_level)
        require_height_m(height_m, "height_m")
        patient = Pasien.register_emergency_patient(
            full_name, age, triage_level, weight_kg, height_m
        )
        self.add_patient(patient)
        self._log("REG-EMERGENSI",
                  f"{patient.medical_id}, triase={triage_level}")
        return patient

    def validate_vital_signs(
        self, weight_kg: float, height_m: float
    ) -> dict[str, float | str]:
        """Mengembalikan BMI dan kategorinya setelah memeriksa batas vital."""
        bmi = Pasien.calculate_bmi(weight_kg, height_m)
        return {"bmi": bmi, "category": Pasien.bmi_category(bmi)}

    def add_medical_record(self, patient_id: str, note: str, staff_id: str) -> None:
        patient = self._require_patient(patient_id)
        self._require_staff(staff_id)
        patient.add_medical_record(note, staff_id=staff_id)
        self.__dirty = True
        self._log("REKAM-MEDIS", patient_id)

    def admit_patient(
        self,
        patient_id: str,
        doctor_id: str,
        ward_code: str,
        daily_rate: float,
        bed_code: str | None = None,
    ) -> AdmisiPasien:
        """Mendaftarkan pasien ke bangsal dengan rollback bed otomatis jika gagal."""
        allocated_ward: BangsalRumahSakit | None = None
        allocated_bed: str | None = None
        admission: AdmisiPasien | None = None

        try:
            patient = self._require_patient(patient_id)
            doctor = self._require_doctor(doctor_id)
            ward = self._require_ward(ward_code)

            if any(
                item.patient.medical_id == patient.medical_id and item.is_active
                for item in self.__admissions
            ):
                raise DuplicateAdmissionError(
                    "Pasien masih memiliki admisi aktif.",
                    context={"patient_id": patient.medical_id},
                )

            ward.assert_equipment_ready()
            chosen_bed = (
                ward.first_available_bed()
                if bed_code is None
                else require_text(bed_code, "bed_code")
            )
            ward.allocate_bed(chosen_bed, patient.medical_id)
            allocated_ward = ward
            allocated_bed = chosen_bed

            admission = AdmisiPasien(
                patient, doctor, ward, chosen_bed, daily_rate
            )
            self.__admissions.append(admission)
        except HospitalError as exc:
            if allocated_ward is not None and allocated_bed is not None:
                allocated_ward.release_bed(allocated_bed)
            self._log(
                "ADMISI-GAGAL",
                f"patient={patient_id}, ward={ward_code}, error={exc}",
            )
            raise
        else:
            self.__dirty = True
            self._log(
                "ADMISI-BERHASIL",
                f"patient={patient.medical_id}, ward={ward.ward_code}, "
                f"bed={allocated_bed}, doctor={doctor.staff_id}",
            )
            return admission
        finally:
            self._log(
                "ADMISI-SELESAI",
                f"transaksi admisi ditutup untuk patient={patient_id}",
            )

    def discharge_patient(
        self,
        patient_id: str,
        note: str | None = None,
        staff_id: str | None = None,
    ) -> AdmisiPasien:
        """Memulangkan pasien aktif dan melepas tempat tidur yang digunakan."""
        admission: AdmisiPasien | None = None

        try:
            patient = self._require_patient(patient_id)
            admission = self._require_active_admission(patient.medical_id)

            if note is not None:
                author_id = (
                    staff_id if staff_id is not None else admission.doctor.staff_id
                )
                self._require_staff(author_id)
                patient.add_medical_record(note, staff_id=author_id)

            admission.discharge()
        except HospitalError as exc:
            self._log(
                "PULANG-GAGAL",
                f"patient={patient_id}, error={exc}",
            )
            raise
        else:
            self.__dirty = True
            self._log(
                "PULANG-BERHASIL",
                f"patient={patient.medical_id}, ward={admission.ward.ward_code}, "
                f"bed={admission.bed_code}",
            )
            return admission
        finally:
            self._log(
                "PULANG-SELESAI",
                f"transaksi pemulangan ditutup untuk patient={patient_id}",
            )

    def transfer_patient(
        self,
        patient_id: str,
        target_ward_code: str,
        target_bed_code: str | None = None,
    ) -> AdmisiPasien:
        """Memindahkan pasien ke bangsal lain dengan rollback bed jika gagal."""
        admission: AdmisiPasien | None = None
        previous_ward: BangsalRumahSakit | None = None
        previous_bed: str | None = None
        target_ward: BangsalRumahSakit | None = None
        chosen_bed: str | None = None
        patient_medical_id: str | None = None

        try:
            patient = self._require_patient(patient_id)
            patient_medical_id = patient.medical_id
            admission = self._require_active_admission(patient.medical_id)
            target_ward = self._require_ward(target_ward_code)

            previous_ward = admission.ward
            previous_bed = admission.bed_code
            chosen_bed = (
                target_ward.first_available_bed()
                if target_bed_code is None
                else require_text(target_bed_code, "target_bed_code")
            )

            admission.transfer_to(target_ward, chosen_bed)
        except HospitalError as exc:
            if (
                target_ward is not None
                and chosen_bed is not None
                and patient_medical_id is not None
                and target_ward.occupied_beds.get(chosen_bed) == patient_medical_id
                and (admission is None or admission.ward.ward_code != target_ward.ward_code)
            ):
                target_ward.release_bed(chosen_bed)

            if (
                previous_ward is not None
                and previous_bed is not None
                and patient_medical_id is not None
                and previous_ward.is_bed_available(previous_bed)
            ):
                previous_ward.allocate_bed(previous_bed, patient_medical_id)

            self._log(
                "TRANSFER-GAGAL",
                f"patient={patient_id}, target_ward={target_ward_code}, error={exc}",
            )
            raise
        else:
            self.__dirty = True
            self._log(
                "TRANSFER-BERHASIL",
                f"patient={patient.medical_id}, "
                f"from={previous_ward.ward_code}/{previous_bed}, "
                f"to={target_ward.ward_code}/{chosen_bed}",
            )
            return admission
        finally:
            self._log(
                "TRANSFER-SELESAI",
                f"transaksi pemindahan ditutup untuk patient={patient_id}",
            )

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
                context={"expected": SNAPSHOT_VERSION,
                         "found": snapshot.get("version")},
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
