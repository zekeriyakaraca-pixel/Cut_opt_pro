import json
import os
import shutil

try:
    from eurocodepy import SteelIProfiles
except ImportError:
    print("eurocodepy yuklu degil, once pip install eurocodepy yapin.")
    exit(1)

# UPN standard boyutlari (h, b, tw, tf) mm cinsinden
UPN_PROFILES = {
    "UPN40":  {"h": 40,  "b": 20, "tw": 5.0, "tf": 5.5},
    "UPN50":  {"h": 50,  "b": 25, "tw": 5.0, "tf": 6.0},
    "UPN65":  {"h": 65,  "b": 42, "tw": 5.5, "tf": 7.5},
    "UPN80":  {"h": 80,  "b": 45, "tw": 6.0, "tf": 8.0},
    "UPN100": {"h": 100, "b": 50, "tw": 6.0, "tf": 8.5},
    "UPN120": {"h": 120, "b": 55, "tw": 7.0, "tf": 9.0},
    "UPN140": {"h": 140, "b": 60, "tw": 7.0, "tf": 10.0},
    "UPN160": {"h": 160, "b": 65, "tw": 7.5, "tf": 10.5},
    "UPN180": {"h": 180, "b": 70, "tw": 8.0, "tf": 11.0},
    "UPN200": {"h": 200, "b": 75, "tw": 8.5, "tf": 11.5},
    "UPN220": {"h": 220, "b": 80, "tw": 9.0, "tf": 12.5},
    "UPN240": {"h": 240, "b": 85, "tw": 9.5, "tf": 13.0},
    "UPN260": {"h": 260, "b": 90, "tw": 10.0,"tf": 14.0},
    "UPN280": {"h": 280, "b": 95, "tw": 10.0,"tf": 15.0},
    "UPN300": {"h": 300, "b": 100,"tw": 10.0,"tf": 16.0},
    "UPN320": {"h": 320, "b": 100,"tw": 14.0,"tf": 17.5},
    "UPN350": {"h": 350, "b": 100,"tw": 14.0,"tf": 16.0},
    "UPN380": {"h": 380, "b": 102,"tw": 13.5,"tf": 16.0},
    "UPN400": {"h": 400, "b": 110,"tw": 14.0,"tf": 18.0},
}

DB_PATH = "profil_database.json"
BACKUP_PATH = "profil_database.json.bak2"

if os.path.exists(DB_PATH):
    shutil.copy2(DB_PATH, BACKUP_PATH)
    print(f"Yedek alindi: {BACKUP_PATH}")

with open(DB_PATH, "r", encoding="utf-8") as f:
    data = json.load(f)

euro_db = {p["Section"].upper(): p for p in SteelIProfiles}

guncellenen = 0

for p in data.get("profiller", []):
    kod = str(p["kod"]).upper().strip()
    
    # Eger zaten varsa dokunma (belki onceden guncellenmistir)
    #if "h" in p and "tw" in p:
    #    continue
        
    if kod in euro_db:
        # eurocodepy cm cinsinden veriyor, 10 ile carpip mm yapiyoruz
        p["h"] = round(euro_db[kod]["h"] * 10, 1)
        p["b"] = round(euro_db[kod]["b"] * 10, 1)
        p["tw"] = round(euro_db[kod]["tw"] * 10, 1)
        p["tf"] = round(euro_db[kod]["tf"] * 10, 1)
        guncellenen += 1
    elif kod in UPN_PROFILES:
        p.update(UPN_PROFILES[kod])
        guncellenen += 1

with open(DB_PATH, "w", encoding="utf-8") as f:
    json.dump(data, f, ensure_ascii=False, indent=2)

print(f"Toplam {guncellenen} adet profil olculeri (h, b, tw, tf) guncellendi/eklendi.")
