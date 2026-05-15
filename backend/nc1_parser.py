"""
backend/nc1_parser.py — NC1/DSTV Dosya Parser
===============================================
DSTV NC1 formatındaki profil kesim dosyalarını okur.
Referans dosya: E-378.nc1

Desteklenen yüzey kodları:
    v = gövde (web)
    o = üst flanş
    u = alt flanş
    h = arka yüzey

BO delik satırı formatı (DSTV standard):
    <yuzey>   <x>[ref_nokta]   <y>      <cap>   [opsiyonel ek alanlar]
    Separator / ref_nokta karakteri: o, s, u, l, w, O vb. herhangi bir harf olabilir.

Kullanım:
    from backend.nc1_parser import parse_nc1, parse_nc1_files, parse_nc1_folder

    veri = parse_nc1("E-378.nc1")
    # {"poz": "378", "cinsi": "IPE120", "uzunluk": 760, ...}
"""

import re
from pathlib import Path
from backend.log import log

# BO bloğu delik satırı — DSTV standardı:
#   "  v      25.00o     60.00      14.00"
#   "  o   10115.00s     55.00      30.00"   (separator = s)
#   "  u      25.00u     40.00      14.00"   (separator = u)
#   "  h     300.00o     70.00      18.00      0.00l     10.00  ..."
# Separator/referans noktası harfi herhangi bir alfabetik karakter olabilir.
_BO_SATIR_RE = re.compile(
    r"^\s*([vhouVHOU])\s+([\d.,]+)[a-zA-Z]\s+([\d.,]+)\s+([\d.,]+)"
)
# Referans noktası karakterini de yakalamak için ikinci regex
_BO_SATIR_REF_RE = re.compile(
    r"^\s*([vhouVHOU])\s+([\d.,]+)([a-zA-Z])\s+([\d.,]+)\s+([\d.,]+)"
)

_ENCODINGS = ("utf-8", "latin-1", "cp1254")


def _dosya_satirlari(filepath: str) -> list[str]:
    """Dosyayı encoding fallback ile okur ve satır listesi döner."""
    p = Path(filepath)
    if not p.exists():
        raise FileNotFoundError(f"NC1 dosyası bulunamadı: {filepath}")
    for enc in _ENCODINGS:
        try:
            return p.read_text(encoding=enc).splitlines()
        except UnicodeDecodeError:
            continue
    raise ValueError(f"Desteklenen encoding bulunamadı: {filepath}")


def parse_nc1(filepath: str) -> dict:
    """
    Tek bir NC1 dosyasını parse eder.

    Satır stratejisi (0-tabanlı index, E-378.nc1 referans):
        0  → "ST" doğrulaması
        3  → poz (proje poz numarası)
        6  → kalite (S275JR, S235JR, S355JR, ...)
        7  → adet (tam sayı)
        8  → cinsi (IPE120, HEA200, ...)
        9  → DSTV profil tip kodu (I, U, L, T, ...)
        10 → uzunluk (mm, float → int)
        11 → profil yüksekliği (mm)
        12 → flanş genişliği (mm)
        13 → flanş kalınlığı (mm)
        14 → gövde kalınlığı (mm)
        15 → köşe yarıçapı (mm)
        16 → kg/m

    Dönen dict:
        {
            "poz": "378",
            "cinsi": "IPE120",
            "uzunluk": 760,
            "adet": 2,
            "kalite": "S275JR",
            "aciklama": "NC1: 378.nc1",
            "delikler": [
                {"yuzey": "v", "x": 25.0, "y": 60.0, "cap": 14.0}, ...
            ],
            "profil_detay": {
                "tip": "I", "yukseklik": 120.0,
                "flans_genislik": 64.0, "flans_kalinlik": 6.3,
                "web_kalinlik": 4.4, "kose_r": 7.0, "kg_m": 10.4
            }
        }
    """
    satirlar = _dosya_satirlari(filepath)
    dosya_adi = Path(filepath).name

    # Boş satırları ve yorum satırlarını (**) atla
    data_lines = [s.strip() for s in satirlar if s.strip() and not s.strip().startswith("**")]

    # Dosya başlangıç doğrulaması
    if not data_lines or data_lines[0] != "ST":
        raise ValueError(f"Geçersiz NC1 dosyası (ST satırı bulunamadı): {dosya_adi}")

    def _satir_deger(idx: int, varsayilan: str = "") -> str:
        if idx < len(data_lines):
            return data_lines[idx]
        return varsayilan

    # Header alanları
    poz     = _satir_deger(4)
    kalite  = _satir_deger(5)
    adet    = _satir_deger(6)
    cinsi   = _satir_deger(7)
    tip     = _satir_deger(8)

    def _extract_float(s: str) -> float:
        m = re.search(r"[-+]?\d+[.,]?\d*", s)
        if m:
            return float(m.group(0).replace(',', '.'))
        return 0.0

    uzunluk = int(_extract_float(_satir_deger(9, "0")))

    # Sınır kontrolleri
    if uzunluk <= 0 or uzunluk > 100_000:
        raise ValueError(f"NC1: geçersiz uzunluk={uzunluk} mm ({dosya_adi})")

    try:
        _adet_check = int(adet) if adet else 1
        if _adet_check <= 0 or _adet_check > 10_000:
            raise ValueError(f"NC1: geçersiz adet={_adet_check} ({dosya_adi})")
    except (ValueError, TypeError):
        pass  # adet_int dönüşümü aşağıda tekrar yapılır

    # Profil detayları (opsiyonel)
    def _float_satir(idx: int) -> float:
        return _extract_float(_satir_deger(idx, "0"))

    profil_detay: dict = {}
    if cinsi:
        profil_detay = {
            "tip":           tip,
            "yukseklik":     _float_satir(10),
            "flans_genislik": _float_satir(11),
            "flans_kalinlik": _float_satir(12),
            "web_kalinlik":  _float_satir(13),
            "kose_r":        _float_satir(14),
            "kg_m":          _float_satir(15),
        }

    # Adet dönüşümü
    try:
        adet_int = int(adet)
    except ValueError:
        adet_int = 1

    # BO (delik) bloğu ayrıştırma
    # DSTV standardında birden fazla BO bloğu olabilir; her biri ayrı yüzeye ait.
    # BO bloğu EN ile biter; BO satırı içindeki veriler:
    #   <yuzey>   <x><ref_nokta>   <y>      <cap>   [opsiyonel ek alanlar]
    # ref_nokta (separator) herhangi bir harftir: o, s, u, l, w, O vb.
    delikler: list[dict] = []
    bo_aktif = False
    for satir in satirlar:
        s = satir.strip()
        if s == "BO":
            bo_aktif = True
            continue
        # BO bloğunu sonlandıran komut satırları
        if s in ("EN", "AK", "ST") or s.startswith(("AK ", "AK\t", "ST ")):
            if s == "EN":
                bo_aktif = False
            elif bo_aktif:
                # AK/ST gibi başka blok başlarsa BO biter ama dosya bitmedi
                bo_aktif = False
            continue
        if bo_aktif and s:
            m = _BO_SATIR_REF_RE.match(satir)
            if m:
                delikler.append({
                    "yuzey":     m.group(1).lower(),
                    "x":         round(float(m.group(2).replace(',', '.')), 2),
                    "ref_nokta": m.group(3).lower(),
                    "y":         round(float(m.group(4).replace(',', '.')), 2),
                    "cap":       round(float(m.group(5).replace(',', '.')), 2),
                })
            else:
                log.debug(f"NC1 BO satırı eşleşmedi [{dosya_adi}]: {repr(s)}")

    log.debug(f"NC1 parse: {dosya_adi} → poz={poz}, cinsi={cinsi}, "
              f"uzunluk={uzunluk}, adet={adet_int}, delik={len(delikler)}")

    # Açıklama: delikli ise "Delikli" yaz, değilse boş bırak
    aciklama = "Delikli" if delikler else ""

    return {
        "poz":         poz,
        "cinsi":       cinsi,
        "uzunluk":     uzunluk,
        "adet":        adet_int,
        "kalite":      kalite,
        "aciklama":    aciklama,
        "delikler":    delikler,
        "profil_detay": profil_detay,
    }


def parse_nc1_files(file_list: list[str]) -> tuple[list[dict], list[str]]:
    """
    Verilen dosya yollarını parse eder.

    Returns:
        (parcalar_listesi, hata_listesi)
    """
    parcalar: list[dict] = []
    hatalar:  list[str]  = []
    for dosya in file_list:
        try:
            parcalar.append(parse_nc1(dosya))
        except Exception as e:
            hatalar.append(f"{Path(dosya).name}: {e}")
            log.warning(f"NC1 parse hatası [{dosya}]: {e}")
    return parcalar, hatalar


def parse_nc1_folder(folder_path: str) -> tuple[list[dict], list[str]]:
    """
    Bir klasördeki tüm .nc1 dosyalarını parse eder.

    Returns:
        (parcalar_listesi, hata_listesi)
    """
    klasor = Path(folder_path)
    if not klasor.is_dir():
        return [], [f"Klasör bulunamadı: {folder_path}"]
    # Büyük/küçük harf farkından doğan tekrarlı eşleşmeleri önlemek için set kullan
    bulunan = {p.resolve(): p for p in klasor.glob("*") if p.suffix.lower() == ".nc1"}
    return parse_nc1_files([str(p) for p in sorted(bulunan.values())])
