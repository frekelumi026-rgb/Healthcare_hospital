"""Paket model berorientasi objek.

Tahap Hari 2: hanya ``MedicalStaff`` yang tersedia. Ekspor ``Doctor``,
``Nurse``, ``MedicalEquipment``, ``HospitalWard``, ``Patient``, dan
``PatientAdmission`` akan ditambahkan bersamaan dengan file
``models/domain.py`` pada Hari 3–5.
"""

from models.base import MedicalStaff  # noqa: F401

__all__ = ["MedicalStaff"]
