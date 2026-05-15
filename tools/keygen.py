"""
CutOpt Pro — Lisans Anahtar Üreticisi
======================================

RSA key pair üretimi ve .lic dosyası oluşturma aracı.

UYARI: Bu dosya SADECE GELİŞTİRİCİ tarafından kullanılır!
         private_key.pem asla dağıtılmamalıdır.

Kullanım:
    1. RSA Key Pair Üretimi (ilk kurulum):
       python tools/keygen.py --gen-keys

    2. Lisans Dosyası Üretimi:
       python tools/keygen.py --create-license

    3. Makine ID Öğrenme (müşteri bilgisayarından):
       python tools/keygen.py --show-machine-id

Gereksinim:
    pip install cryptography
"""

import os
import sys
import json
import hashlib
import platform
import subprocess
from datetime import datetime, timedelta
from pathlib import Path

# Base dizin
BASE_DIR = Path(__file__).parent.parent.absolute()
KEYS_DIR = BASE_DIR / "keys"
KEYS_DIR.mkdir(exist_ok=True)

PRIVATE_KEY_PATH = KEYS_DIR / "private_key.pem"
PUBLIC_KEY_PATH = KEYS_DIR / "public_key.pem"


# ─────────────────────────────────────────────
#  MAKİNE KİMLİĞİ (LicenseManager ile aynı)
# ─────────────────────────────────────────────
def get_machine_id() -> str:
    """
    Kararlı donanım bazlı makine kimliği üretir.
    Windows: Anakart seri numarası + CPU
    Linux/Mac: Hostname + CPU (fallback)
    """
    hw_id = ""
    try:
        if platform.system() == "Windows":
            # 1. Anakart Seri No (En güvenilir)
            try:
                hw_id = subprocess.check_output(
                    'wmic baseboard get serialnumber',
                    shell=True,
                    stderr=subprocess.DEVNULL
                ).decode(errors='ignore').split('\n')[1].strip()
            except Exception:
                hw_id = ""

            # 2. Disk Seri No — anakart OEM/boş ise (license_manager ile aynı mantık)
            if not hw_id or hw_id.lower() in ("to be filled by o.e.m.", "none", "0"):
                try:
                    hw_id = subprocess.check_output(
                        'wmic logicaldisk where deviceid="C:" get volumeserialnumber',
                        shell=True,
                        stderr=subprocess.DEVNULL
                    ).decode(errors='ignore').split('\n')[1].strip()
                except Exception:
                    pass
        else:
            # Linux/Mac: dmidecode veya hostname fallback
            try:
                hw_id = subprocess.check_output(
                    'cat /sys/class/dmi/id/board_serial',
                    shell=True,
                    stderr=subprocess.DEVNULL
                ).decode().strip()
            except Exception:
                hw_id = platform.node()
    except Exception:
        hw_id = platform.node()

    # CPU bilgisi ekle
    cpu_info = platform.processor() or "unknown_cpu"
    raw = f"{hw_id}{cpu_info}"

    # SHA256 hash'in ilk 16 karakteri
    return hashlib.sha256(raw.encode()).hexdigest()[:16]


# ─────────────────────────────────────────────
#  RSA KEY PAIR ÜRET
# ─────────────────────────────────────────────
def generate_rsa_keys():
    """RSA 2048-bit key pair üretir ve PEM formatında kaydeder."""
    try:
        from cryptography.hazmat.primitives.asymmetric import rsa
        from cryptography.hazmat.primitives import serialization
        from cryptography.hazmat.backends import default_backend
    except ImportError:
        print("[HATA] 'cryptography' paketi yuklu degil!")
        print("   Kurulum: pip install cryptography")
        sys.exit(1)

    print("[*] RSA Key Pair Uretiliyor (2048-bit)...")

    # Private Key
    private_key = rsa.generate_private_key(
        public_exponent=65537,
        key_size=2048,
        backend=default_backend()
    )

    # Private Key → PEM
    private_pem = private_key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption()
    )

    # Public Key → PEM
    public_key = private_key.public_key()
    public_pem = public_key.public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo
    )

    # Kaydet
    with open(PRIVATE_KEY_PATH, "wb") as f:
        f.write(private_pem)

    with open(PUBLIC_KEY_PATH, "wb") as f:
        f.write(public_pem)

    print(f"[OK] Private Key: {PRIVATE_KEY_PATH}")
    print(f"[OK] Public Key:  {PUBLIC_KEY_PATH}")
    print()
    print("[!] UYARI: private_key.pem dosyasini GUVENLI bir yerde saklayin!")
    print("   Bu anahtar asla musteriye veya uygulamaya gomulmemelidir.")


# ─────────────────────────────────────────────
#  LİSANS İMZALA
# ─────────────────────────────────────────────
def sign_license(data: dict) -> str:
    """Lisans verisini private key ile imzalar, base64 döner."""
    try:
        from cryptography.hazmat.primitives import hashes, serialization
        from cryptography.hazmat.primitives.asymmetric import padding
        from cryptography.hazmat.backends import default_backend
        import base64
    except ImportError:
        print("[HATA] 'cryptography' paketi yuklu degil!")
        sys.exit(1)

    if not PRIVATE_KEY_PATH.exists():
        print(f"[HATA] Private key bulunamadi: {PRIVATE_KEY_PATH}")
        print("   Once 'python tools/keygen.py --gen-keys' calistirin.")
        sys.exit(1)

    # Private key yükle
    with open(PRIVATE_KEY_PATH, "rb") as f:
        private_key = serialization.load_pem_private_key(
            f.read(),
            password=None,
            backend=default_backend()
        )

    # JSON canonical form (sıralı)
    message = json.dumps(data, sort_keys=True, ensure_ascii=False).encode('utf-8')

    # RSA imza
    signature = private_key.sign(
        message,
        padding.PSS(
            mgf=padding.MGF1(hashes.SHA256()),
            salt_length=padding.PSS.MAX_LENGTH
        ),
        hashes.SHA256()
    )

    return base64.b64encode(signature).decode('ascii')


# ─────────────────────────────────────────────
#  LİSANS DOSYASI OLUŞTUR
# ─────────────────────────────────────────────
def create_license():
    """Interaktif olarak lisans dosyasi olusturur."""
    print("=" * 60)
    print("  CutOpt Pro -- Lisans Dosyasi Uretici")
    print("  Planlar: TRIAL (15 gun) | PROFESSIONAL (Sonsuz)")
    print("=" * 60)
    print()

    # Musteri Bilgileri
    lisans_no = input("Lisans No (orn. COP-2026-00001): ").strip()
    musteri_adi = input("Musteri Adi: ").strip()
    email = input("E-posta: ").strip()

    # Makine ID
    print()
    print("Makine ID:")
    print("  Musteri programi actiktan sonra sol alttaki durum cubugunda")
    print("  'Makine ID: xxxxxxxxxxxxxxxx' seklinde gorunur.")
    print("  Bos birakirsaniz -> BU bilgisayarin ID'si kullanilir (test icin)")
    makine_id_input = input("Makine ID (bos=bu bilgisayar): ").strip()

    if makine_id_input:
        makine_id = makine_id_input
    else:
        makine_id = get_machine_id()
        print(f"   -> Mevcut makine ID: {makine_id}")

    # Plan
    print()
    print("Plan secenekleri:")
    print("  1. TRIAL       — 15 gun, max 5 proje / 100 parca, kisitli")
    print("  2. PROFESSIONAL — Sonsuz, sinirsiz proje/parca, tum ozellikler")
    plan_secim = input("Plan (1/2): ").strip()
    plan_map = {"1": "trial", "2": "professional"}
    plan = plan_map.get(plan_secim, "professional")

    # Sure
    print()
    if plan == "trial":
        sure_gun = 15
        print(f"   -> Trial suresi: {sure_gun} gun (sabit)")
    else:
        # Professional = sonsuz (100 yil)
        sure_gun = 36500
        print(f"   -> Professional: Sonsuz lisans ({sure_gun} gun / ~100 yil)")

    son_kullanma = (datetime.now() + timedelta(days=sure_gun)).strftime("%Y-%m-%d")

    # Ozellikler (plan bazli)
    if plan == "trial":
        ozellikler = {
            "max_proje": 5,
            "max_parca": 100,
            "excel_export": False,
            "pdf_export": False,
            "drive_sync": False,
            "batch_import": False,
            "drag_drop": False
        }
    else:  # professional
        ozellikler = {
            "max_proje": -1,
            "max_parca": -1,
            "excel_export": True,
            "pdf_export": True,
            "drive_sync": True,
            "batch_import": True,
            "drag_drop": True
        }

    # Lisans verisi
    license_data = {
        "lisans_no": lisans_no,
        "musteri_adi": musteri_adi,
        "email": email,
        "makine_id": makine_id,
        "son_kullanma": son_kullanma,
        "plan": plan,
        "ozellikler": ozellikler
    }

    # Imza
    signature = sign_license(license_data)
    license_data["imza"] = signature

    # Dosya adi
    safe_name = lisans_no.replace("/", "-").replace("\\", "-")
    output_path = BASE_DIR / f"{safe_name}.lic"

    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(license_data, f, indent=2, ensure_ascii=False)

    print()
    print("[TAMAM] Lisans dosyasi olusturuldu!")
    print(f"   {output_path}")
    print()
    print("--- Lisans Ozeti ---")
    print(f"  Musteri    : {musteri_adi}")
    print(f"  E-posta    : {email}")
    print(f"  Plan       : {plan.upper()}")
    print(f"  Makine ID  : {makine_id}")
    print(f"  Gecerlilik : {son_kullanma}{'  (Sonsuz)' if plan == 'professional' else ''}")
    print(f"  Ozellikler : {json.dumps(ozellikler, indent=14, ensure_ascii=False)}")
    print()
    print("Bu .lic dosyasini musteriye e-posta ile gonderin.")
    print("Musteri programda 'Lisans Yukle' ile yukler.")
    print()


# ─────────────────────────────────────────────
#  MAKİNE ID GÖSTER
# ─────────────────────────────────────────────
def show_machine_id():
    """Bu bilgisayarin makine ID'sini gosterir."""
    mid = get_machine_id()
    print("=" * 60)
    print("  Bu Bilgisayarin Makine Kimligi")
    print("=" * 60)
    print()
    print(f"  Makine ID: {mid}")
    print()
    print("Bu ID'yi lisans dosyasi olusturuken kullanin.")
    print()


# ─────────────────────────────────────────────
#  MAIN
# ─────────────────────────────────────────────
def main():
    import argparse

    parser = argparse.ArgumentParser(
        description="CutOpt Pro — Lisans Anahtar Üreticisi"
    )
    parser.add_argument(
        "--gen-keys",
        action="store_true",
        help="RSA key pair üret (ilk kurulum)"
    )
    parser.add_argument(
        "--create-license",
        action="store_true",
        help="Yeni lisans dosyası oluştur"
    )
    parser.add_argument(
        "--show-machine-id",
        action="store_true",
        help="Bu bilgisayarın makine ID'sini göster"
    )

    args = parser.parse_args()

    if args.gen_keys:
        generate_rsa_keys()
    elif args.create_license:
        create_license()
    elif args.show_machine_id:
        show_machine_id()
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
