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
| 9 | Service layer dasar (`HospitalService`) | Anggota 3 | Selesai |
| 10 | Exception handling & rollback bed di service layer | Anggota 2 | Selesai |
| 11 | Validasi & edge cases (tinggi cm, vital sign, triase, duplikat) | Anggota 1 (ketua) | Selesai |
| 12 | Refactoring & PEP 8 seluruh file `.py` | Anggota 4 & ketua | Selesai |
| 13 | Integrasi `main.py` (menu interaktif & `--demo`) | Anggota 4 & ketua | Selesai |
| 14 | Testing, submission & presentasi — **tag `v1.0`** | Semua | Selesai |

Nama kelas domain menggunakan bahasa Indonesia sesuai instruksi tim.
`models/domain.py` menyediakan `to_dict()` / `from_dict()` untuk semua kelas,
`register_emergency_patient()`, `calculate_bmi()`, dan `bmi_category()`.

Paket `exceptions` mengekspor 24 exception melalui `__all__`. `HospitalError`
menjadi akar hierarki dengan cabang `ValidationError`, `ResourceError`,
`StateError`, `NotFoundError`, dan `PersistenceError`.

Validator bersama di `models/base.py` mencakup `require_height_m()` dan
`require_triage_level()`: tinggi dalam sentimeter ditolak dengan petunjuk
konversi ke meter, dan triase harus bilangan bulat 1–5.

## Struktur direktori

```
Healthcare_hospital/
├── models/
│   ├── __init__.py        # saat ini hanya mengekspor MedicalStaff
│   ├── base.py            # MedicalStaff(ABC) + validator bersama
│   ├── domain.py          # Dokter, Perawat, PeralatanMedis,
│   │                      # BangsalRumahSakit, Pasien, AdmisiPasien
│   └── services.py        # HospitalService: alur bisnis & validasi
├── exceptions/
│   ├── __init__.py        # ekspor __all__ (24 nama exception)
│   └── custom_exceptions.py   # hierarki 24 exception lengkap
├── storage/
│   ├── __init__.py        # ekspor PersistenceManager
│   └── persistence.py     # JSON + pathlib, atomic write
├── data/
│   └── app_data.json      # snapshot, diisi saat simpan
├── tests/
│   └── test_smoke.py      # 10 pengujian regresi (unittest)
└── main.py                # CLI: menu interaktif, reset, --demo
```

## Cara menjalankan

```bash
python3 -m compileall -q models exceptions storage main.py tests
python3 -m unittest discover -s tests -v
python3 - <<'PY'
import exceptions
assert len(exceptions.__all__) == 24
from models.base import MedicalStaff
from models.domain import (
    Dokter, Perawat, PeralatanMedis, BangsalRumahSakit, Pasien, AdmisiPasien,
)
from models.services import HospitalService
from storage.persistence import PersistenceManager
pm = PersistenceManager("/tmp/opencode/app_data_test.json")
pm.save({"version": 2, "items": []})
assert pm.load()["version"] == 2
print("semua modul berhasil diimpor")
PY
```

Perintah CLI:

```bash
python3 main.py reset           # isi ulang data/app_data.json dari data awal
python3 main.py --demo          # delapan skenario otomatis (berkas sementara)
python3 main.py                 # menu interaktif
```

`--demo` memakai berkas sementara agar tidak menimpa `data/app_data.json`.
Gunakan `--data FILE` bila ingin mengarahkan snapshot ke lokasi tertentu.

## Rilis

- `v1-milestone1`: milestone Hari 7 (file storage & persistence).
- `v1.0`: rilis final Hari 14. Setelah checkout, semua anggota menjalankan
  `git pull main` sebelum latihan demo dan presentasi.

## Alur git tim

1. Anggota membuat branch fitur, push, lalu membuka pull request.
2. `main` dilindungi: wajib PR dan satu approval ketua sebelum merge.
3. Ketua me-review, me-merge, lalu membuat tag pada milestone.
