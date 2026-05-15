"""
CutOpt Pro — Test Lisansları Üreticisi
======================================

Geliştirme ve test için lisans dosyaları oluşturur.
Basic plan kaldırıldı — sadece TRIAL ve PROFESSIONAL.

Kullanım:
    python tools/create_test_licenses.py
"""

import sys
import json
from pathlib import Path
from datetime import datetime, timedelta

# keygen modülünü import et
sys.path.insert(0, str(Path(__file__).parent.parent))
from tools.keygen import sign_license, get_machine_id


BASE_DIR = Path(__file__).parent.parent


def create_professional_license(makine_id: str):
    """Sonsuz Professional lisans oluşturur (bu bilgisayar veya verilen ID)."""

    license_data = {
        "lisans_no": "COP-2026-DEV001",
        "musteri_adi": "Developer Test",
        "email": "dev@cutoptpro.local",
        "makine_id": makine_id,
        "son_kullanma": (datetime.now() + timedelta(days=36500)).strftime("%Y-%m-%d"),
        "plan": "professional",
        "ozellikler": {
            "max_proje": -1,
            "max_parca": -1,
            "excel_export": True,
            "pdf_export": True,
            "drive_sync": True,
            "batch_import": True,
            "drag_drop": True
        }
    }

    signature = sign_license(license_data)
    license_data["imza"] = signature

    output_path = BASE_DIR / "COP-2026-DEV001.lic"
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(license_data, f, indent=2, ensure_ascii=False)

    print(f"[TAMAM] Professional lisans olusturuldu: {output_path}")
    print(f"        Makine ID  : {makine_id}")
    print(f"        Gecerlilik : {license_data['son_kullanma']}  (Sonsuz)")
    print()


def create_trial_license(makine_id: str):
    """15 günlük Trial lisans oluşturur (test için)."""

    license_data = {
        "lisans_no": "COP-2026-TRIAL001",
        "musteri_adi": "Trial User",
        "email": "trial@cutoptpro.local",
        "makine_id": makine_id,
        "son_kullanma": (datetime.now() + timedelta(days=15)).strftime("%Y-%m-%d"),
        "plan": "trial",
        "ozellikler": {
            "max_proje": 5,
            "max_parca": 100,
            "excel_export": False,
            "pdf_export": False,
            "drive_sync": False,
            "batch_import": False,
            "drag_drop": False
        }
    }

    signature = sign_license(license_data)
    license_data["imza"] = signature

    output_path = BASE_DIR / "COP-2026-TRIAL001.lic"
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(license_data, f, indent=2, ensure_ascii=False)

    print(f"[TAMAM] Trial lisans olusturuldu: {output_path}")
    print(f"        Makine ID  : {makine_id}")
    print(f"        Gecerlilik : {license_data['son_kullanma']}  (15 gun)")
    print()


if __name__ == "__main__":
    print("=" * 60)
    print("  CutOpt Pro -- Test Lisanslari Uretici")
    print("  Planlar: TRIAL (15 gun) | PROFESSIONAL (Sonsuz)")
    print("=" * 60)
    print()

    # Makine ID
    bu_bilgisayar = get_machine_id()
    print(f"Bu bilgisayarin Makine ID'si: {bu_bilgisayar}")
    print()
    makine_id_input = input("Makine ID (bos=bu bilgisayar): ").strip()
    makine_id = makine_id_input if makine_id_input else bu_bilgisayar
    if not makine_id_input:
        print(f"   -> Bu bilgisayarin ID'si kullanilacak: {makine_id}")
    print()

    # Hangi lisanslar?
    print("Hangi lisanslar olusturulsun?")
    print("  1. Sadece PROFESSIONAL")
    print("  2. Sadece TRIAL")
    print("  3. Her ikisi")
    secim = input("Secim (1/2/3): ").strip()
    print()

    if secim == "1":
        create_professional_license(makine_id)
    elif secim == "2":
        create_trial_license(makine_id)
    else:
        create_professional_license(makine_id)
        create_trial_license(makine_id)

    print("Test lisanslari basariyla olusturuldu!")
    print()
