# Healthcare & Hospital Resource Allocation System

Capstone Project CSP2171 — Pemrograman Berorientasi Objek, Universitas Sam Ratulangi.
Opsi C: manajemen rawat inap, alokasi dokter/pasien, dan penjadwalan kamar perawatan.

## Tahapan pengerjaan

Repo ini dibangun bertahap mengikuti roadmap tim:

| Hari | Target | Penanggung | Status |
|---|---|---|---|
| 1 | Inisiasi repo, `.gitignore`, struktur folder, README | Ketua / semua | Selesai |
| 2 | `models/base.py` (`MedicalStaff`, validator) & `models/__init__.py` | Anggota 1 | Selesai |
| 3 | `Dokter`, `Perawat` (inheritance & overriding) | Anggota 2 | Selesai |
| 4 | `PeralatanMedis`, `BangsalRumahSakit`, `AdmisiPasien` | Anggota 2 & 3 | Selesai |
| 5 | Enkapsulasi & `@property` di `models/domain.py` | Anggota 2 & 3 | Selesai |
| 6 | `@classmethod` / `@staticmethod` di `models/domain.py` | Anggota 2 | Selesai |
| 7 | File Storage & Data Persistence — **tag `v1-milestone1`** | Anggota 4 | Selesai |
| 8 | Exception lengkap (24 kelas) & ekspor `exceptions/__init__.py` | Anggota 2 & 3 | Selesai |
| 9–11 | Service layer, validasi & edge cases | Anggota 1 & 3 | Belum |
| 12–14 | Refactoring, integrasi `main.py`, testing & presentasi | Semua | Belum |

Nama kelas domain menggunakan bahasa Indonesia sesuai instruksi tim.
`models/domain.py` menyediakan `to_dict()` / `from_dict()` untuk semua kelas,
`register_emergency_patient()`, `calculate_bmi()`, dan `bmi_category()`.

Paket `exceptions` mengekspor 24 exception melalui `__all__`. `HospitalError`
menjadi akar hierarki dengan cabang `ValidationError`, `ResourceError`,
`StateError`, `NotFoundError`, dan `PersistenceError`.

## Struktur direktori

```
Healthcare_hospital/
├── models/
│   ├── __init__.py        # saat ini hanya mengekspor MedicalStaff
│   ├── base.py            # MedicalStaff(ABC) + validator bersama
│   └── domain.py          # Dokter, Perawat, PeralatanMedis,
│                          # BangsalRumahSakit, Pasien, AdmisiPasien
├── exceptions/
│   ├── __init__.py        # ekspor __all__ (24 nama exception)
│   └── custom_exceptions.py   # hierarki 24 exception lengkap
├── storage/
│   ├── __init__.py        # ekspor PersistenceManager
│   └── persistence.py     # JSON + pathlib, atomic write
├── data/
│   └── app_data.json      # snapshot, diisi saat simpan
└── main.py                # kerangka; diisi Hari 13
```

## Cara menjalankan

```bash
python3 -m compileall -q models exceptions storage
python3 - <<'PY'
import exceptions
assert len(exceptions.__all__) == 24
from models.base import MedicalStaff
from models.domain import (
    Dokter, Perawat, PeralatanMedis, BangsalRumahSakit, Pasien, AdmisiPasien,
)
from storage.persistence import PersistenceManager
pm = PersistenceManager("/tmp/opencode/app_data_test.json")
pm.save({"version": 2, "items": []})
assert pm.load()["version"] == 2
print("semua modul berhasil diimpor")
PY
```

Menu interaktif dan skenario `--demo` masuk pada tahap integrasi `main.py` (Hari 13).

## Alur git tim

1. Anggota membuat branch fitur, push, lalu membuka pull request.
2. `main` dilindungi: wajib PR dan satu approval ketua sebelum merge.
3. Ketua me-review, me-merge, lalu membuat tag pada milestone.
