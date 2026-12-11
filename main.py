"""Antarmuka baris perintah untuk sistem alokasi sumber daya rumah sakit.

Penggunaan:
    python main.py                 # menu interaktif
    python main.py reset           # isi ulang data/app_data.json dari data awal
    python main.py --demo          # jalankan delapan skenario otomatis
    python main.py --data FILE ... # arahkan snapshot ke FILE
"""

from __future__ import annotations

import argparse
import tempfile
from pathlib import Path
from typing import Callable

from exceptions.custom_exceptions import HospitalError
from models.domain import Pasien
from models.services import HospitalService
from storage.persistence import PersistenceManager


def build_service(path: Path) -> HospitalService:
    """Membuat service dan memuat snapshot yang sudah ada bila valid."""
    service = HospitalService(PersistenceManager(path))
    if PersistenceManager(path).exists():
        try:
            service.load()
        except HospitalError as exc:
            print(f"Peringatan: data tidak dimuat ({exc.code}). Mulai dari kosong.")
    return service


def print_header(title: str) -> None:
    print(f"\n=== {title} ===")


def ask_text(prompt: str) -> str:
    value = input(prompt).strip()
    if not value:
        raise ValueError("Teks tidak boleh kosong.")
    return value


def ask_int(prompt: str) -> int:
    return int(ask_text(prompt))


def ask_float(prompt: str) -> float:
    return float(ask_text(prompt))


def print_patients(service: HospitalService) -> None:
    print_header("Daftar pasien")
    for patient in service.patients:
        flag = " [DARURAT]" if patient.is_emergency else ""
        print(
            f"- {patient.medical_id}: {patient.full_name}, {patient.age} tahun"
            f"{flag}, rekam medis {len(patient.medical_history)} entri"
        )
    if not service.patients:
        print("(belum ada pasien)")


def print_staff(service: HospitalService) -> None:
    print_header("Daftar staf")
    for staff in service.staff:
        allowance = staff.calculate_shift_allowance()
        print(
            f"- {staff.staff_id}: {staff.full_name} ({staff.role_title}), "
            f"tunjangan Rp {allowance:,.2f}"
        )
    if not service.staff:
        print("(belum ada staf)")


def print_wards(service: HospitalService) -> None:
    print_header("Kondisi bangsal")
    for row in service.ward_report():
        print(
            f"- {row['ward_code']} ({row['class']}): "
            f"{row['used']}/{row['capacity']} terpakai, "
            f"{row['available']} kosong, peralatan siap {row['equipment_ready']}"
        )
    if not service.wards:
        print("(belum ada bangsal)")


def print_billing(service: HospitalService) -> None:
    print_header("Laporan tagihan")
    for row in service.billing_report():
        print(
            f"- {row['patient_id']} {row['patient']}: {row['ward']}/{row['bed']} "
            f"({row['status']}), {row['days']} hari, total Rp {row['total']:,.2f}"
        )
    if not service.admissions:
        print("(belum ada admisi)")


def handle_seed(service: HospitalService) -> None:
    service.seed_demo_data()
    print(
        f"Data awal siap: {len(service.staff)} staf, {len(service.wards)} bangsal, "
        f"{len(service.patients)} pasien."
    )


def handle_add_patient(service: HospitalService) -> None:
    medical_id = ask_text("ID medis: ")
    full_name = ask_text("Nama lengkap: ")
    age = ask_int("Usia: ")
    weight_kg = ask_float("Berat badan (kg): ")
    height_m = ask_float("Tinggi badan (m): ")
    patient = Pasien(medical_id, full_name, age, weight_kg, height_m)
    service.add_patient(patient)
    print(f"Pasien {patient.medical_id} terdaftar.")


def handle_emergency(service: HospitalService) -> None:
    full_name = ask_text("Nama pasien: ")
    age = ask_int("Usia: ")
    triage = ask_int("Level triase (1-5): ")
    weight_kg = ask_float("Berat badan (kg): ")
    height_m = ask_float("Tinggi badan (m): ")
    patient = service.register_emergency_patient(
        full_name, age, triage, weight_kg, height_m
    )
    print(f"Pasien darurat {patient.medical_id} terdaftar (triase {triage}).")


def handle_admit(service: HospitalService) -> None:
    patient_id = ask_text("ID pasien: ")
    doctor_id = ask_text("ID dokter: ")
    ward_code = ask_text("Kode bangsal: ")
    daily_rate = ask_float("Tarif harian: ")
    bed_code = input("Kode tempat tidur (kosong = otomatis): ").strip() or None
    admission = service.admit_patient(
        patient_id, doctor_id, ward_code, daily_rate, bed_code=bed_code
    )
    print(
        f"Admisi berhasil: {admission.patient.medical_id} -> "
        f"{admission.ward.ward_code}/{admission.bed_code}"
    )


def handle_transfer(service: HospitalService) -> None:
    patient_id = ask_text("ID pasien: ")
    target_ward = ask_text("Kode bangsal tujuan: ")
    bed_code = input("Kode tempat tidur (kosong = otomatis): ").strip() or None
    admission = service.transfer_patient(patient_id, target_ward, bed_code)
    print(f"Pindah berhasil: {admission.ward.ward_code}/{admission.bed_code}")


def handle_discharge(service: HospitalService) -> None:
    patient_id = ask_text("ID pasien: ")
    note = input("Catatan pulang (kosong = tanpa catatan): ").strip() or None
    staff_id = input("ID staf pencatat (kosong = dokter yang merawat): ").strip() or None
    admission = service.discharge_patient(
        patient_id, note=note, staff_id=staff_id
    )
    total = admission.billing_breakdown()["total"]
    print(f"Pasien {admission.patient.medical_id} pulang. Total Rp {total:,.2f}")


def handle_medical_record(service: HospitalService) -> None:
    patient_id = ask_text("ID pasien: ")
    staff_id = ask_text("ID staf: ")
    note = ask_text("Catatan rekam medis: ")
    service.add_medical_record(patient_id, note, staff_id)
    print(f"Rekam medis {patient_id} ditambahkan.")


def handle_save(service: HospitalService) -> None:
    path = service.save()
    print(f"Data tersimpan di {path}")


def handle_load(service: HospitalService) -> None:
    service.load()
    print(f"Data dimuat: {len(service.patients)} pasien, {len(service.admissions)} admisi.")


def handle_audit(service: HospitalService) -> None:
    print_header("Audit log (10 terakhir)")
    entries = service.audit_log
    for entry in entries[-10:]:
        print(entry)
    if not entries:
        print("(belum ada aktivitas)")


def interactive(service: HospitalService) -> None:
    actions: dict[str, tuple[str, Callable[[HospitalService], None]]] = {
        "1": ("Isi data awal", handle_seed),
        "2": ("Lihat daftar pasien", print_patients),
        "3": ("Daftarkan pasien baru", handle_add_patient),
        "4": ("Daftarkan pasien darurat", handle_emergency),
        "5": ("Lihat staf", print_staff),
        "6": ("Lihat kondisi bangsal", print_wards),
        "7": ("Admisi pasien", handle_admit),
        "8": ("Pindahkan pasien", handle_transfer),
        "9": ("Pulangkan pasien", handle_discharge),
        "10": ("Tambah rekam medis", handle_medical_record),
        "11": ("Laporan tagihan", print_billing),
        "12": ("Simpan data", handle_save),
        "13": ("Muat data", handle_load),
        "14": ("Lihat audit log", handle_audit),
    }

    while True:
        print_header("Menu utama")
        for key in sorted(actions, key=int):
            print(f"{key}. {actions[key][0]}")
        print("0. Keluar")
        try:
            choice = input("Pilih menu: ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if choice == "0":
            print("Sampai jumpa.")
            break
        selected = actions.get(choice)
        if selected is None:
            print("Pilihan tidak dikenali.")
            continue
        try:
            selected[1](service)
        except (EOFError, KeyboardInterrupt):
            print("\nInput dibatalkan, kembali ke menu.")
        except HospitalError as exc:
            print(f"ERROR [{exc.code}] {exc.message}")
        except ValueError as exc:
            print(f"Input tidak valid: {exc}")


def demo_step(label: str, action: Callable[[], object]) -> None:
    """Menjalankan satu skenario demo dan menampilkan hasil atau errornya."""
    try:
        result = action()
    except HospitalError as exc:
        print(f"{label}: DITOLAK [{exc.code}] {exc.message}")
    else:
        if result is None:
            print(f"{label}: BERHASIL")
        else:
            print(f"{label}: BERHASIL {result}")


def run_demo(storage: PersistenceManager) -> None:
    """Delapan skenario integrasi dari seed hingga save/load."""
    service = HospitalService(storage)
    print_header("Demo integrasi Hari 13")
    service.seed_demo_data()
    print(
        f"1. Seed: {len(service.staff)} staf, {len(service.wards)} bangsal, "
        f"{len(service.patients)} pasien"
    )
    print_patients(service)
    print_wards(service)

    admission = service.admit_patient("P-001", "DR-001", "RW-1", 500_000.0)
    print(
        f"2. Admisi: {admission.patient.medical_id} -> "
        f"{admission.ward.ward_code}/{admission.bed_code}"
    )
    demo_step(
        "3. Duplikat admisi",
        lambda: service.admit_patient("P-001", "DR-002", "RW-2", 400_000.0),
    )

    source = next(ward for ward in service.wards if ward.ward_code == "RW-1")
    target = next(ward for ward in service.wards if ward.ward_code == "RW-2")
    target.set_all_equipment_maintenance()
    demo_step(
        "4. Transfer tanpa peralatan",
        lambda: service.transfer_patient("P-001", "RW-2"),
    )
    print(f"   Bed asal setelah gagal: {source.occupied_beds}")

    target.restore_all_equipment()
    moved = service.transfer_patient("P-001", "RW-2")
    print(f"5. Transfer berhasil: {moved.ward.ward_code}/{moved.bed_code}")

    discharged = service.discharge_patient(
        "P-001", note="Demo selesai", staff_id="DR-001"
    )
    total = discharged.billing_breakdown()["total"]
    print(f"6. Pulang: {discharged.patient.medical_id}, total Rp {total:,.2f}")

    saved = service.save()
    restored = HospitalService(PersistenceManager(saved))
    restored.load()
    print(
        f"7. Simpan/muat: {len(restored.patients)} pasien, "
        f"{len(restored.admissions)} admisi"
    )
    print(f"8. Audit log: {len(service.audit_log)} entri")


def reset_data(path: Path) -> None:
    """Menulis snapshot data awal ke lokasi yang dipilih."""
    service = HospitalService(PersistenceManager(path))
    service.seed_demo_data()
    print(f"Data awal ditulis ke {service.save()}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Sistem alokasi sumber daya rumah sakit (mode CLI)."
    )
    parser.add_argument(
        "command", nargs="?", choices=["reset"], help="reset: isi ulang data awal"
    )
    parser.add_argument(
        "--demo", action="store_true", help="jalankan delapan skenario otomatis"
    )
    parser.add_argument(
        "--data", type=Path, help="lokasi berkas snapshot JSON"
    )
    args = parser.parse_args(argv)

    if args.demo and args.command == "reset":
        parser.error("pilih salah satu: reset atau --demo")

    path = args.data or PersistenceManager().path
    if args.command == "reset":
        reset_data(path)
    elif args.demo:
        if args.data is None:
            with tempfile.TemporaryDirectory(prefix="healthcare-demo-") as folder:
                run_demo(PersistenceManager(Path(folder) / "app_data.json"))
        else:
            run_demo(PersistenceManager(path))
    else:
        interactive(build_service(path))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
