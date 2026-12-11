"""Paket model berorientasi objek.

Saat ini hanya ``MedicalStaff`` yang diekspor dari paket ini.
Kelas domain bahasa Indonesia ada di ``models/domain.py`` dan
service layer ada di ``models/services.py``.
"""

from models.base import MedicalStaff  # noqa: F401

__all__ = ["MedicalStaff"]
