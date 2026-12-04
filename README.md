# Healthcare & Hospital Resource Allocation System

Capstone Project CSP2171 — Pemrograman Berorientasi Objek, Universitas Sam Ratulangi.
Opsi C: manajemen rawat inap, alokasi dokter/pasien, dan penjadwalan kamar perawatan.

## Tahapan pengerjaan

Repo ini dibangun bertahap mengikuti roadmap tim:

| Hari | Target | Penanggung | Status |
|---|---|---|---|
| 1 | Inisiasi repo, `.gitignore`, struktur folder, README | Ketua / semua | Selesai |
| 2 | `models/base.py` (`MedicalStaff`, validator) & `models/__init__.py` | Anggota 1 | Selesai |
| 3 | `Doctor`, `Nurse` (inheritance & overriding) | Anggota 2 | Belum |
| 4 | `MedicalEquipment`, `HospitalWard`, `PatientAdmission` | Anggota 2 & 3 | Belum |
| 5–7 | Enkapsulasi, `@classmethod`/`@staticmethod`, persistence | Anggota 2–4 | Belum |
| 8–11 | Exception, service layer, validasi & edge cases | Anggota 1 & 3 | Belum |
| 12–14 | Refactoring, integrasi, testing & presentasi | Semua | Belum |

## Struktur direktori

```
Healthcare_hospital/
├── models/
│   ├── __init__.py        # ekspor model yang sudah tersedia
│   └── base.py            # MedicalStaff(ABC) + validator bersama
├── exceptions/
│   ├── __init__.py
│   └── custom_exceptions.py
├── storage/
│   ├── __init__.py
│   └── persistence.py
├── data/
│   └── app_data.json
└── main.py
```

File yang belum menjadi bagian tahap berjalan masih berupa kerangka kosong.

## Cara menjalankan

```bash
python3 -m compileall -q models exceptions
python3 -c "from models.base import MedicalStaff; print(MedicalStaff)"
```

Sementara ini yang bisa dijalankan adalah verifikasi struktur dan import dasar.
Menu interaktif dan skenario demo masuk pada tahap `main.py` (Hari 13).
