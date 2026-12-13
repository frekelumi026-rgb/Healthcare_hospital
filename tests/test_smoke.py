"""Pengujian regresi untuk validasi, service layer, dan antarmuka CLI."""

from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))  # noqa: E402

from exceptions.custom_exceptions import (  # noqa: E402
    DuplicateAdmissionError,
    EquipmentUnavailableError,
    InvalidTriageLevelError,
    InvalidValueError,
    InvalidVitalSignError,
)
from models.base import require_triage_level  # noqa: E402
from models.domain import BangsalRumahSakit, Pasien  # noqa: E402
from models.services import HospitalService  # noqa: E402
from storage.persistence import PersistenceManager  # noqa: E402


class ValidationTest(unittest.TestCase):
    def test_tinggi_sentimeter_ditolak(self) -> None:
        with self.assertRaises(InvalidVitalSignError) as caught:
            Pasien("X-1", "Uji Tinggi", 30, 70, 170)
        self.assertEqual(caught.exception.code, "INVALID_VITAL_SIGN")
        self.assertEqual(caught.exception.context["hint_m"], 1.7)

    def test_bmi_dengan_tinggi_sentimeter_ditolak(self) -> None:
        with self.assertRaises(InvalidVitalSignError):
            Pasien.calculate_bmi(70, 170)
        with self.assertRaises(InvalidVitalSignError):
            Pasien.calculate_bmi(600, 1.70)

    def test_triase_harus_bilangan_bulat_1_sampai_5(self) -> None:
        for invalid in (0, 6, True, "2"):
            with self.subTest(triase=invalid):
                with self.assertRaises(InvalidTriageLevelError):
                    require_triage_level(invalid)


class ServiceTest(unittest.TestCase):
    def setUp(self) -> None:
        self._folder = tempfile.TemporaryDirectory()
        self.path = Path(self._folder.name) / "app_data.json"
        self.service = HospitalService(PersistenceManager(self.path))
        self.service.seed_demo_data()

    def tearDown(self) -> None:
        self._folder.cleanup()

    def test_duplikat_pasien_dan_bangsal_ditolak(self) -> None:
        with self.assertRaises(InvalidValueError):
            self.service.add_patient(Pasien("P-001", "Duplikat", 30, 70, 1.70))
        with self.assertRaises(InvalidValueError):
            self.service.add_ward(BangsalRumahSakit("RW-1", "Kelas 1", 3))
        self.assertEqual(len(self.service.patients), 4)
        self.assertEqual(len(self.service.wards), 3)

    def test_registrasi_pasien_darurat(self) -> None:
        patient = self.service.register_emergency_patient(
            "Uji Darurat", 40, 1, 70, 1.70
        )
        self.assertTrue(patient.is_emergency)
        self.assertIn(patient, self.service.patients)
        with self.assertRaises(InvalidTriageLevelError):
            self.service.register_emergency_patient("Salah", 40, 6, 70, 1.70)
        with self.assertRaises(InvalidVitalSignError):
            self.service.register_emergency_patient("Salah", 40, 2, 70, 170)

    def test_vital_signs_menghasilkan_bmi(self) -> None:
        result = self.service.validate_vital_signs(70, 1.70)
        self.assertEqual(result["bmi"], 24.22)
        self.assertEqual(result["category"], "Normal")

    def test_duplikat_admisi_tidak_mengubah_tempat_tidur(self) -> None:
        self.service.admit_patient("P-001", "DR-001", "RW-1", 500_000.0)
        ward = next(w for w in self.service.wards if w.ward_code == "RW-1")
        before = dict(ward.occupied_beds)
        with self.assertRaises(DuplicateAdmissionError):
            self.service.admit_patient("P-001", "DR-002", "RW-2", 400_000.0)
        self.assertEqual(ward.occupied_beds, before)

    def test_transfer_gagal_memulihkan_tempat_tidur(self) -> None:
        self.service.admit_patient("P-001", "DR-001", "RW-1", 500_000.0)
        source = next(w for w in self.service.wards if w.ward_code == "RW-1")
        target = next(w for w in self.service.wards if w.ward_code == "RW-2")
        target.set_all_equipment_maintenance()
        with self.assertRaises(EquipmentUnavailableError):
            self.service.transfer_patient("P-001", "RW-2")
        self.assertIn("P-001", source.occupied_beds.values())
        self.assertEqual(target.occupied_beds, {})

    def test_pulang_dan_round_trip_snapshot(self) -> None:
        self.service.admit_patient("P-001", "DR-001", "RW-1", 500_000.0)
        discharged = self.service.discharge_patient(
            "P-001", note="Selesai", staff_id="DR-001"
        )
        self.assertFalse(discharged.is_active)
        self.assertGreater(discharged.billing_breakdown()["total"], 0)

        self.service.save()
        restored = HospitalService(PersistenceManager(self.path))
        restored.load()
        self.assertEqual(len(restored.patients), len(self.service.patients))
        self.assertEqual(len(restored.admissions), len(self.service.admissions))


class CliTest(unittest.TestCase):
    def test_mode_demo_selesai_tanpa_error(self) -> None:
        result = subprocess.run(
            [sys.executable, str(ROOT / "main.py"), "--demo"],
            cwd=ROOT,
            capture_output=True,
            text=True,
            timeout=30,
            check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("DUPLICATE_ADMISSION", result.stdout)
        self.assertIn("8. Audit log", result.stdout)


if __name__ == "__main__":
    unittest.main()
