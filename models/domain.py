"""Kelas konkret domain: staf, peralatan, bangsal, pasien, dan admisi."""

from __future__ import annotations

from datetime import datetime
from typing import Any
from uuid import uuid4

from exceptions.custom_exceptions import (
    AdmissionClosedError,
    BedOccupiedError,
    EmptyMedicalRecordError,
    EquipmentUnavailableError,
    InvalidTriageLevelError,
    InvalidValueError,
    InvalidVitalSignError,
    LockedRateError,
    WardFullError,
)
from models.base import (
    MedicalStaff,
    require_int,
    require_nonnegative_float,
    require_positive_float,
    require_text,
)


class Dokter(MedicalStaff):
    """Dokter dengan tunjangan berdasarkan spesialisasi dan status on-call."""

    CRITICAL_SPECIALTIES = frozenset({"Cardiology", "ICU", "Emergency"})

    def __init__(
        self,
        staff_id: str,
        full_name: str,
        years_of_service: int,
        base_allowance: float,
        specialization: str,
        on_call: bool = False,
    ) -> None:
        super().__init__(staff_id, full_name, years_of_service, base_allowance)
        self.specialization = specialization
        self.on_call = on_call

    @property
    def role_title(self) -> str:
        return "Dokter"

    @property
    def specialization(self) -> str:
        return self.__specialization

    @specialization.setter
    def specialization(self, value: str) -> None:
        self.__specialization = require_text(value, "specialization")

    @property
    def on_call(self) -> bool:
        return self.__on_call

    @on_call.setter
    def on_call(self, value: bool) -> None:
        if not isinstance(value, bool):
            raise InvalidValueError(
                "on_call harus berupa nilai boolean.",
                context={"field": "on_call", "value": value},
            )
        self.__on_call = value

    def calculate_shift_allowance(self) -> float:
        multiplier = 1.4 if self.__specialization in self.CRITICAL_SPECIALTIES else 1.1
        allowance = self.base_allowance * multiplier + self._loyalty_bonus()
        if self.__on_call:
            allowance += 150_000.0
        return round(allowance, 2)

    def to_dict(self) -> dict[str, Any]:
        payload = super().to_dict()
        payload.update(
            {"specialization": self.__specialization, "on_call": self.__on_call}
        )
        return payload

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Dokter":
        return cls(
            staff_id=data["staff_id"],
            full_name=data["full_name"],
            years_of_service=data["years_of_service"],
            base_allowance=data["base_allowance"],
            specialization=data["specialization"],
            on_call=data["on_call"],
        )


class Perawat(MedicalStaff):
    """Perawat dengan tunjangan berdasarkan jenis shift dan sertifikasi."""

    SHIFT_FACTORS = {"pagi": 1.0, "siang": 1.1, "malam": 1.25}

    def __init__(
        self,
        staff_id: str,
        full_name: str,
        years_of_service: int,
        base_allowance: float,
        shift: str,
        certification_level: int = 1,
    ) -> None:
        super().__init__(staff_id, full_name, years_of_service, base_allowance)
        self.certification_level = certification_level
        self.shift = shift

    @property
    def role_title(self) -> str:
        return "Perawat"

    @property
    def shift(self) -> str:
        return self.__shift

    @shift.setter
    def shift(self, value: str) -> None:
        normalized = require_text(value, "shift").lower()
        if normalized not in self.SHIFT_FACTORS:
            raise InvalidValueError(
                "Shift harus salah satu dari: pagi, siang, malam.",
                context={"field": "shift", "value": value},
            )
        self.__shift = normalized

    @property
    def certification_level(self) -> int:
        return self.__certification_level

    @certification_level.setter
    def certification_level(self, value: int) -> None:
        self.__certification_level = require_int(value, "certification_level", 1, 4)

    def calculate_shift_allowance(self) -> float:
        allowance = (
            self.base_allowance * self.SHIFT_FACTORS[self.__shift]
            + self._loyalty_bonus()
            + self.__certification_level * 25_000.0
        )
        return round(allowance, 2)

    def to_dict(self) -> dict[str, Any]:
        payload = super().to_dict()
        payload.update(
            {
                "shift": self.__shift,
                "certification_level": self.__certification_level,
            }
        )
        return payload

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Perawat":
        return cls(
            staff_id=data["staff_id"],
            full_name=data["full_name"],
            years_of_service=data["years_of_service"],
            base_allowance=data["base_allowance"],
            shift=data["shift"],
            certification_level=data["certification_level"],
        )


class PeralatanMedis:
    """Komponen internal bangsal; dibuat di dalam BangsalRumahSakit (composition)."""

    def __init__(
        self,
        equipment_id: str,
        name: str,
        is_operational: bool = True,
        usage_fee: float = 0.0,
    ) -> None:
        self.__equipment_id = require_text(equipment_id, "equipment_id")
        self.name = name
        self.is_operational = is_operational
        self.usage_fee = usage_fee

    @property
    def equipment_id(self) -> str:
        return self.__equipment_id

    @property
    def name(self) -> str:
        return self.__name

    @name.setter
    def name(self, value: str) -> None:
        self.__name = require_text(value, "name")

    @property
    def is_operational(self) -> bool:
        return self.__is_operational

    @is_operational.setter
    def is_operational(self, value: bool) -> None:
        if not isinstance(value, bool):
            raise InvalidValueError(
                "is_operational harus berupa nilai boolean.",
                context={"field": "is_operational", "value": value},
            )
        self.__is_operational = value

    @property
    def usage_fee(self) -> float:
        return self.__usage_fee

    @usage_fee.setter
    def usage_fee(self, value: float) -> None:
        self.__usage_fee = require_nonnegative_float(value, "usage_fee")

    def mark_maintenance(self) -> None:
        self.is_operational = False

    def mark_operational(self) -> None:
        self.is_operational = True

    def to_dict(self) -> dict[str, Any]:
        return {
            "equipment_id": self.__equipment_id,
            "name": self.__name,
            "is_operational": self.__is_operational,
            "usage_fee": self.__usage_fee,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "PeralatanMedis":
        return cls(
            equipment_id=data["equipment_id"],
            name=data["name"],
            is_operational=data["is_operational"],
            usage_fee=data["usage_fee"],
        )

    def __repr__(self) -> str:
        return f"PeralatanMedis({self.__equipment_id!r}, {self.__name!r})"


class BangsalRumahSakit:
    """Bangsal rawat inap.

    Composition: objek PeralatanMedis dibuat di dalam konstruktor dan
    tidak pernah diterima sebagai argumen dari luar.
    """

    DEFAULT_EQUIPMENT = (
        ("Monitor Vital Sign", 25_000.0),
        ("Infusion Pump", 15_000.0),
        ("Oksigen Portabel", 20_000.0),
    )

    def __init__(self, ward_code: str, ward_class: str, capacity: int) -> None:
        self.__ward_code = require_text(ward_code, "ward_code")
        self.__ward_class = require_text(ward_class, "ward_class")
        self.__capacity = require_int(capacity, "capacity", 1, 200)
        self.__equipment: list[PeralatanMedis] = self._build_default_equipment()
        self.__beds: dict[str, str | None] = {
            f"{self.__ward_code}-{index:02d}": None
            for index in range(1, self.__capacity + 1)
        }

    @property
    def ward_code(self) -> str:
        return self.__ward_code

    @property
    def ward_class(self) -> str:
        return self.__ward_class

    @property
    def capacity(self) -> int:
        return self.__capacity

    @property
    def bed_codes(self) -> tuple[str, ...]:
        return tuple(self.__beds)

    @property
    def available_beds(self) -> tuple[str, ...]:
        return tuple(code for code, occupant in self.__beds.items() if occupant is None)

    @property
    def occupied_beds(self) -> dict[str, str]:
        return {code: occupant for code, occupant in self.__beds.items() if occupant}

    @property
    def equipment(self) -> tuple[PeralatanMedis, ...]:
        """Defensive copy: tuple tidak bisa dimutasi dari luar."""
        return tuple(self.__equipment)

    def _build_default_equipment(self) -> list[PeralatanMedis]:
        return [
            PeralatanMedis(
                equipment_id=f"{self.__ward_code}-EQ{index}",
                name=name,
                usage_fee=fee,
            )
            for index, (name, fee) in enumerate(self.DEFAULT_EQUIPMENT, start=1)
        ]

    def add_equipment(self, name: str, usage_fee: float) -> PeralatanMedis:
        """Menambah peralatan: instance tetap dibuat di dalam kelas ini."""
        equipment = PeralatanMedis(
            equipment_id=f"{self.__ward_code}-EQ{len(self.__equipment) + 1}",
            name=name,
            usage_fee=usage_fee,
        )
        self.__equipment.append(equipment)
        return equipment

    def is_bed_available(self, bed_code: str) -> bool:
        return bed_code in self.__beds and self.__beds[bed_code] is None

    def first_available_bed(self) -> str:
        if not self.available_beds:
            raise WardFullError(
                "Bangsal tidak memiliki tempat tidur kosong.",
                context={"ward_code": self.__ward_code, "capacity": self.__capacity},
            )
        return self.available_beds[0]

    def allocate_bed(self, bed_code: str, patient_id: str) -> None:
        if bed_code not in self.__beds:
            raise InvalidValueError(
                "Kode tempat tidur tidak dikenali di bangsal ini.",
                context={"ward_code": self.__ward_code, "bed_code": bed_code},
            )
        if not self.is_bed_available(bed_code):
            raise BedOccupiedError(
                "Tempat tidur sudah digunakan pasien lain.",
                context={"ward_code": self.__ward_code, "bed_code": bed_code},
            )
        self.__beds[bed_code] = require_text(patient_id, "patient_id")

    def release_bed(self, bed_code: str) -> None:
        if bed_code not in self.__beds:
            raise InvalidValueError(
                "Kode tempat tidur tidak dikenali di bangsal ini.",
                context={"ward_code": self.__ward_code, "bed_code": bed_code},
            )
        self.__beds[bed_code] = None

    def assert_equipment_ready(self) -> None:
        if not any(item.is_operational for item in self.__equipment):
            raise EquipmentUnavailableError(
                "Tidak ada peralatan operasional di bangsal ini.",
                context={"ward_code": self.__ward_code},
            )

    def set_all_equipment_maintenance(self) -> None:
        for item in self.__equipment:
            item.mark_maintenance()

    def restore_all_equipment(self) -> None:
        for item in self.__equipment:
            item.mark_operational()

    def operational_equipment_fee(self) -> float:
        return round(
            sum(item.usage_fee for item in self.__equipment if item.is_operational), 2
        )

    def _restore_equipment(self, records: list[dict[str, Any]]) -> None:
        """Rehidrasi peralatan tetap dibuat di dalam objek bangsal."""
        self.__equipment = [PeralatanMedis.from_dict(record) for record in records]

    def _restore_beds(self, occupants: dict[str, Any]) -> None:
        for bed_code, patient_id in occupants.items():
            if bed_code in self.__beds and patient_id:
                self.__beds[bed_code] = str(patient_id)

    def to_dict(self) -> dict[str, Any]:
        return {
            "ward_code": self.__ward_code,
            "ward_class": self.__ward_class,
            "capacity": self.__capacity,
            "occupied_beds": dict(self.occupied_beds),
            "equipment": [item.to_dict() for item in self.__equipment],
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "BangsalRumahSakit":
        # Konstruktor mempertahankan composition, lalu data lama ditimpa internal.
        ward = cls(
            ward_code=data["ward_code"],
            ward_class=data["ward_class"],
            capacity=data["capacity"],
        )
        ward._restore_equipment(data["equipment"])
        ward._restore_beds(data["occupied_beds"])
        return ward

    def __repr__(self) -> str:
        return f"BangsalRumahSakit({self.__ward_code!r}, {self.__ward_class!r})"


class Pasien:
    """Pasien dengan rekam medis private yang bersifat append-only."""

    def __init__(
        self,
        medical_id: str,
        full_name: str,
        age: int,
        weight_kg: float = 70.0,
        height_m: float = 1.70,
    ) -> None:
        self.__medical_id = require_text(medical_id, "medical_id")
        self.full_name = full_name
        self.age = age
        self.weight_kg = weight_kg
        self.height_m = height_m
        self.__medical_history: list[str] = []
        self.__is_emergency = False

    @property
    def medical_id(self) -> str:
        return self.__medical_id

    @property
    def full_name(self) -> str:
        return self.__full_name

    @full_name.setter
    def full_name(self, value: str) -> None:
        self.__full_name = require_text(value, "full_name")

    @property
    def age(self) -> int:
        return self.__age

    @age.setter
    def age(self, value: int) -> None:
        self.__age = require_int(value, "age", 0, 120)

    @property
    def weight_kg(self) -> float:
        return self.__weight_kg

    @weight_kg.setter
    def weight_kg(self, value: float) -> None:
        self.__weight_kg = require_positive_float(value, "weight_kg", 500.0)

    @property
    def height_m(self) -> float:
        return self.__height_m

    @height_m.setter
    def height_m(self, value: float) -> None:
        self.__height_m = require_positive_float(value, "height_m", 2.5)

    @property
    def medical_history(self) -> tuple[str, ...]:
        """Getter mengembalikan salinan, bukan list asli."""
        return tuple(self.__medical_history)

    @property
    def is_emergency(self) -> bool:
        return self.__is_emergency

    def add_medical_record(self, note: str, *, staff_id: str) -> None:
        """Rekam medis hanya bisa ditambah, tidak bisa ditimpa (setter terkunci)."""
        clean = require_text(note, "note")
        author = require_text(staff_id, "staff_id")
        self.__medical_history.append(f"[{author}] {clean}")

    @staticmethod
    def calculate_bmi(weight_kg: float, height_m: float) -> float:
        """Fungsi utilitas medis: BMI = berat (kg) / tinggi (m)^2."""
        if (
            isinstance(weight_kg, bool)
            or not isinstance(weight_kg, (int, float))
            or not isinstance(height_m, (int, float))
            or isinstance(height_m, bool)
            or not 0 < float(weight_kg) <= 500
            or not 0.3 <= float(height_m) <= 2.5
        ):
            raise InvalidVitalSignError(
                "Berat badan (0-500 kg) atau tinggi badan (0.3-2.5 m) tidak wajar.",
                context={"weight_kg": weight_kg, "height_m": height_m},
            )
        return round(float(weight_kg) / (float(height_m) ** 2), 2)

    @staticmethod
    def bmi_category(bmi: float) -> str:
        if bmi < 18.5:
            return "Kurus"
        if bmi < 25:
            return "Normal"
        if bmi < 30:
            return "Kelebihan berat"
        return "Obesitas"

    @classmethod
    def register_emergency_patient(
        cls,
        full_name: str,
        age: int,
        triage_level: int,
        weight_kg: float,
        height_m: float,
    ) -> "Pasien":
        """Alternative constructor untuk pasien gawat darurat."""
        if isinstance(triage_level, bool) or not isinstance(triage_level, int):
            raise InvalidTriageLevelError(
                "Level triase harus bilangan bulat 1-5.",
                context={"triage_level": triage_level},
            )
        if not 1 <= triage_level <= 5:
            raise InvalidTriageLevelError(
                "Level triase harus antara 1 (paling gawat) dan 5.",
                context={"triage_level": triage_level},
            )
        medical_id = f"EMG-{datetime.now():%Y%m%d}-{uuid4().hex[:4].upper()}"
        patient = cls(medical_id, full_name, age, weight_kg, height_m)
        patient.__is_emergency = True
        bmi = cls.calculate_bmi(weight_kg, height_m)
        patient.add_medical_record(
            f"Pasien emergensi, triase level {triage_level}, BMI {bmi:.2f} "
            f"({cls.bmi_category(bmi)}).",
            staff_id="SYSTEM",
        )
        return patient

    def to_dict(self) -> dict[str, Any]:
        return {
            "medical_id": self.__medical_id,
            "full_name": self.__full_name,
            "age": self.__age,
            "weight_kg": self.__weight_kg,
            "height_m": self.__height_m,
            "medical_history": list(self.__medical_history),
            "is_emergency": self.__is_emergency,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Pasien":
        patient = cls(
            medical_id=data["medical_id"],
            full_name=data["full_name"],
            age=data["age"],
            weight_kg=data["weight_kg"],
            height_m=data["height_m"],
        )
        patient.__medical_history = list(data["medical_history"])
        patient.__is_emergency = bool(data["is_emergency"])
        return patient

    def __repr__(self) -> str:
        return f"Pasien({self.__medical_id!r}, {self.__full_name!r})"


class AdmisiPasien:
    """Hubungan agregasi antara Pasien, Dokter, dan BangsalRumahSakit.

    Objek-objek tersebut dibuat di luar admisi dan dilewatkan sebagai
    argumen konstruktor; admisi tidak mengambil alih siklus hidupnya.
    """

    def __init__(
        self,
        patient: Pasien,
        doctor: Dokter,
        ward: BangsalRumahSakit,
        bed_code: str,
        daily_rate: float,
    ) -> None:
        if not isinstance(patient, Pasien):
            raise InvalidValueError("Argumen patient harus berupa Pasien.")
        if not isinstance(doctor, Dokter):
            raise InvalidValueError("Argumen doctor harus berupa Dokter.")
        if not isinstance(ward, BangsalRumahSakit):
            raise InvalidValueError("Argumen ward harus berupa BangsalRumahSakit.")
        self.__patient = patient
        self.__doctor = doctor
        self.__ward = ward
        self.__bed_code = require_text(bed_code, "bed_code")
        self.__discharged_at: datetime | None = None
        self.__daily_rate = 0.0
        self.daily_rate = daily_rate
        self.__admitted_at = datetime.now()

    @property
    def patient(self) -> Pasien:
        return self.__patient

    @property
    def doctor(self) -> Dokter:
        return self.__doctor

    @property
    def ward(self) -> BangsalRumahSakit:
        return self.__ward

    @property
    def bed_code(self) -> str:
        return self.__bed_code

    @property
    def daily_rate(self) -> float:
        return self.__daily_rate

    @daily_rate.setter
    def daily_rate(self, value: float) -> None:
        if self.__discharged_at is not None:
            raise LockedRateError(
                "Tarif tidak dapat diubah setelah pasien pulang.",
                context={"bed_code": self.__bed_code},
            )
        self.__daily_rate = require_positive_float(value, "daily_rate")

    @property
    def admitted_at(self) -> datetime:
        return self.__admitted_at

    @property
    def discharged_at(self) -> datetime | None:
        return self.__discharged_at

    @property
    def is_active(self) -> bool:
        return self.__discharged_at is None

    def stay_days(self) -> int:
        """Durasi rawat dalam hari, minimal satu hari."""
        end = self.__discharged_at or datetime.now()
        seconds = (end - self.__admitted_at).total_seconds()
        return max(1, int(-(-seconds // 86_400)))

    def billing_breakdown(self) -> dict[str, float | int]:
        days = self.stay_days()
        room_cost = round(self.__daily_rate * days, 2)
        equipment_cost = self.__ward.operational_equipment_fee()
        doctor_cost = self.__doctor.calculate_shift_allowance()
        return {
            "days": days,
            "room_cost": room_cost,
            "equipment_cost": equipment_cost,
            "doctor_cost": doctor_cost,
            "total": round(room_cost + equipment_cost + doctor_cost, 2),
        }

    def transfer_to(self, ward: BangsalRumahSakit, bed_code: str) -> None:
        """Memindahkan pasien ke bangsal lain sambil menjaga konsistensi bed."""
        if not isinstance(ward, BangsalRumahSakit):
            raise InvalidValueError("Argumen ward harus berupa BangsalRumahSakit.")
        if ward.ward_code == self.__ward.ward_code:
            raise InvalidValueError(
                "Bangsal tujuan harus berbeda dari bangsal saat ini.",
                context={"ward_code": ward.ward_code},
            )
        if not ward.is_bed_available(bed_code):
            raise BedOccupiedError(
                "Tempat tidur tujuan tidak tersedia.",
                context={"ward_code": ward.ward_code, "bed_code": bed_code},
            )
        ward.assert_equipment_ready()
        self.__ward.release_bed(self.__bed_code)
        ward.allocate_bed(bed_code, self.__patient.medical_id)
        self.__ward = ward
        self.__bed_code = bed_code

    def discharge(self) -> None:
        if self.__discharged_at is not None:
            raise AdmissionClosedError(
                "Pasien sudah pulang; admisi tidak bisa ditutup dua kali.",
                context={"medical_id": self.__patient.medical_id},
            )
        self.__ward.release_bed(self.__bed_code)
        self.__discharged_at = datetime.now()

    def to_dict(self) -> dict[str, Any]:
        return {
            "patient_id": self.__patient.medical_id,
            "doctor_id": self.__doctor.staff_id,
            "ward_code": self.__ward.ward_code,
            "bed_code": self.__bed_code,
            "daily_rate": self.__daily_rate,
            "admitted_at": self.__admitted_at.isoformat(),
            "discharged_at": (
                self.__discharged_at.isoformat() if self.__discharged_at else None
            ),
        }

    @classmethod
    def from_dict(
        cls,
        data: dict[str, Any],
        *,
        patient: Pasien,
        doctor: Dokter,
        ward: BangsalRumahSakit,
    ) -> "AdmisiPasien":
        admission = cls(patient, doctor, ward, data["bed_code"], data["daily_rate"])
        admission.__admitted_at = datetime.fromisoformat(data["admitted_at"])
        if data["discharged_at"]:
            admission.__discharged_at = datetime.fromisoformat(data["discharged_at"])
        return admission

    def __repr__(self) -> str:
        return (
            f"AdmisiPasien({self.__patient.medical_id} -> "
            f"{self.__ward.ward_code}/{self.__bed_code})"
        )
