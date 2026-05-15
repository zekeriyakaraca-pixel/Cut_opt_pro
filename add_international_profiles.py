import json
import os

DB_PATH = "profil_database.json"

def main():
    if not os.path.exists(DB_PATH):
        print(f"Error: {DB_PATH} not found.")
        return

    with open(DB_PATH, "r", encoding="utf-8") as f:
        data = json.load(f)

    existing_codes = {p["kod"] for p in data.get("profiller", [])}
    new_profiles = []

    def add_profile(kod, tanim, kg_m, tip):
        if kod not in existing_codes:
            new_profiles.append({
                "kod": kod,
                "tanim": tanim,
                "kg_m": round(kg_m, 2),
                "tip": tip
            })
            existing_codes.add(kod)

    # 1. American Standards (AISC)
    # W-Shapes (Wide Flange)
    # Format: W[depth]x[weight in lb/ft]
    # 1 lb/ft = 1.4881639 kg/m
    LB_FT_TO_KG_M = 1.4881639

    # Common AISC W-Shapes (Depth x Weight in lb/ft)
    w_shapes = [
        (4, [13]),
        (5, [16, 19]),
        (6, [8.5, 9, 12, 15, 16, 20, 25]),
        (8, [10, 13, 15, 18, 21, 24, 28, 31, 35, 40, 48, 58, 67]),
        (10, [12, 15, 17, 19, 22, 26, 30, 33, 39, 45, 49, 54, 60, 68, 77, 88, 100, 112]),
        (12, [14, 16, 19, 22, 26, 30, 35, 40, 45, 50, 53, 58, 65, 72, 79, 87, 96, 106, 120, 136, 152, 170, 190, 210, 230, 252, 279, 305, 336]),
        (14, [22, 26, 30, 34, 38, 43, 48, 53, 61, 68, 74, 82, 90, 99, 109, 120, 132, 145, 159, 176, 193, 211, 233, 257, 283, 311, 342, 370, 398, 426, 455, 500, 550, 605, 665, 730]),
        (16, [26, 31, 36, 40, 45, 50, 57, 67, 77, 89, 100]),
        (18, [35, 40, 46, 50, 55, 60, 65, 71, 76, 86, 97, 106, 119, 130, 143, 158, 175, 192, 211, 234, 258, 283, 311]),
        (21, [44, 48, 50, 57, 62, 68, 73, 83, 93, 101, 111, 122, 132, 147, 166, 182, 201, 223, 248, 275]),
        (24, [55, 62, 68, 76, 84, 94, 103, 104, 117, 131, 146, 162, 176, 192, 207, 229, 250, 279, 306, 335, 370]),
        (27, [84, 94, 102, 114, 129, 146, 161, 178, 194, 217, 236, 258, 281, 307, 336, 368]),
        (30, [90, 99, 108, 116, 124, 132, 148, 173, 191, 211, 235, 261, 292, 326, 357, 391]),
        (33, [118, 130, 141, 152, 169, 201, 221, 241, 263, 291, 318, 354, 386]),
        (36, [135, 150, 160, 170, 182, 194, 210, 231, 232, 245, 262, 282, 302, 330, 361, 395, 441, 487, 529, 652, 748, 853, 925]),
        (40, [149, 167, 183, 199, 211, 215, 235, 249, 264, 277, 278, 297, 324, 362, 372, 397, 431, 503, 593]),
        (44, [230, 262, 290, 335])
    ]

    for depth, weights in w_shapes:
        for w in weights:
            kod = f"W{depth}X{w}"
            tanim = f"W {depth}x{w}"
            kg_m = w * LB_FT_TO_KG_M
            add_profile(kod, tanim, kg_m, "W (AISC)")

    # AISC S-Shapes (Standard Beams)
    s_shapes = [
        (3, [5.7, 7.5]),
        (4, [7.7, 9.5]),
        (5, [10, 14.75]),
        (6, [12.5, 17.25]),
        (8, [18.4, 23]),
        (10, [25.4, 35]),
        (12, [31.8, 35, 40.8, 50]),
        (15, [42.9, 50]),
        (18, [54.7, 70]),
        (20, [66, 75, 86, 96]),
        (24, [80, 90, 100, 106, 121])
    ]
    for depth, weights in s_shapes:
        for w in weights:
            kod = f"S{depth}X{w}".replace(".", "_")
            tanim = f"S {depth}x{w}"
            kg_m = w * LB_FT_TO_KG_M
            add_profile(kod, tanim, kg_m, "S (AISC)")

    # AISC C-Shapes (Channels)
    c_shapes = [
        (3, [4.1, 5, 6]),
        (4, [5.4, 7.25]),
        (5, [6.7, 9]),
        (6, [8.2, 10.5, 13]),
        (7, [9.8, 12.25, 14.75]),
        (8, [11.5, 13.75, 18.75]),
        (9, [13.4, 15, 20]),
        (10, [15.3, 20, 25, 30]),
        (12, [20.7, 25, 30]),
        (15, [33.9, 40, 50])
    ]
    for depth, weights in c_shapes:
        for w in weights:
            kod = f"C{depth}X{w}".replace(".", "_")
            tanim = f"C {depth}x{w}"
            kg_m = w * LB_FT_TO_KG_M
            add_profile(kod, tanim, kg_m, "C (AISC)")

    # AISC HP-Shapes (Bearing Piles)
    hp_shapes = [
        (8, [36]),
        (10, [42, 57]),
        (12, [53, 63, 74, 84]),
        (14, [73, 89, 102, 117])
    ]
    for depth, weights in hp_shapes:
        for w in weights:
            kod = f"HP{depth}X{w}"
            tanim = f"HP {depth}x{w}"
            kg_m = w * LB_FT_TO_KG_M
            add_profile(kod, tanim, kg_m, "HP (AISC)")

    # 2. British Standards (BS)
    # The last number in the designation is exactly the mass in kg/m.
    # Universal Beams (UB)
    ub_shapes = [
        ("127x76", [13]),
        ("152x89", [16]),
        ("178x102", [19]),
        ("203x102", [23]),
        ("203x133", [25, 30]),
        ("254x102", [22, 25, 28]),
        ("254x146", [31, 37, 43]),
        ("305x102", [25, 28, 33]),
        ("305x127", [37, 42, 48]),
        ("305x165", [40, 46, 54]),
        ("356x127", [33, 39]),
        ("356x171", [45, 51, 57, 67]),
        ("406x140", [39, 46]),
        ("406x178", [54, 60, 67, 74]),
        ("457x152", [52, 60, 67, 74, 82]),
        ("457x191", [67, 74, 82, 89, 98]),
        ("533x210", [82, 92, 101, 109, 122]),
        ("610x229", [101, 113, 125, 140]),
        ("610x305", [149, 179, 238]),
        ("686x254", [125, 140, 152, 170]),
        ("762x267", [147, 173, 197]),
        ("838x292", [176, 194, 226]),
        ("914x305", [201, 224, 253, 289]),
        ("914x419", [343, 388])
    ]
    for size, weights in ub_shapes:
        for w in weights:
            kod = f"UB{size}X{w}"
            tanim = f"UB {size}x{w}"
            kg_m = w
            add_profile(kod, tanim, kg_m, "UB (BS)")

    # Universal Columns (UC)
    uc_shapes = [
        ("152x152", [23, 30, 37]),
        ("203x203", [46, 52, 60, 71, 86]),
        ("254x254", [73, 89, 107, 132, 167]),
        ("305x305", [97, 118, 137, 158, 198, 240, 283]),
        ("356x368", [129, 153, 177, 202])
    ]
    for size, weights in uc_shapes:
        for w in weights:
            kod = f"UC{size}X{w}"
            tanim = f"UC {size}x{w}"
            kg_m = w
            add_profile(kod, tanim, kg_m, "UC (BS)")

    # Parallel Flange Channels (PFC)
    pfc_shapes = [
        ("100x50", [10]),
        ("125x65", [15]),
        ("150x75", [18]),
        ("150x90", [24]),
        ("180x75", [20]),
        ("180x90", [26]),
        ("200x75", [23]),
        ("200x90", [30]),
        ("230x75", [26]),
        ("230x90", [32]),
        ("260x75", [28]),
        ("260x90", [35]),
        ("300x90", [41]),
        ("300x100", [46]),
        ("380x100", [54]),
        ("430x100", [64])
    ]
    for size, weights in pfc_shapes:
        for w in weights:
            kod = f"PFC{size}X{w}"
            tanim = f"PFC {size}x{w}"
            kg_m = w
            add_profile(kod, tanim, kg_m, "PFC (BS)")

    # 3. Japanese Standards (JIS)
    # JIS H-Beams
    # Format: H[Depth]x[Width]x[WebThickness]x[FlangeThickness] -> weight in kg/m varies. We'll map a few common ones.
    jis_h_shapes = [
        ("100x50x5x7", 9.3),
        ("100x100x6x8", 17.2),
        ("125x60x6x8", 13.2),
        ("125x125x6.5x9", 23.8),
        ("150x75x5x7", 14.0),
        ("150x150x7x10", 31.5),
        ("175x90x5x8", 18.1),
        ("175x175x7.5x11", 40.2),
        ("200x100x5.5x8", 21.3),
        ("200x200x8x12", 49.9),
        ("250x125x6x9", 29.6),
        ("250x250x9x14", 72.4),
        ("300x150x6.5x9", 36.7),
        ("300x300x10x15", 94.0),
        ("350x175x7x11", 49.6),
        ("350x350x12x19", 137.0),
        ("400x200x8x13", 66.0),
        ("400x400x13x21", 172.0),
        ("450x200x9x14", 76.0),
        ("500x200x10x16", 89.6),
        ("588x300x12x20", 151.0),
        ("600x200x11x17", 106.0),
        ("700x300x13x24", 185.0),
        ("800x300x14x26", 210.0),
        ("900x300x16x28", 243.0)
    ]
    for dims, w in jis_h_shapes:
        kod = f"JIS_H{dims}"
        tanim = f"JIS H {dims}"
        kg_m = w
        add_profile(kod, tanim, kg_m, "H (JIS)")

    if not new_profiles:
        print("Bütün profiller zaten mevcut.")
        return

    data["profiller"].extend(new_profiles)

    # Backup the original
    import shutil
    shutil.copy(DB_PATH, DB_PATH + ".bak")

    with open(DB_PATH, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

    print(f"Toplam {len(new_profiles)} yeni Uluslararası (AISC, BS, JIS) profil veritabanına eklendi!")

if __name__ == '__main__':
    main()
