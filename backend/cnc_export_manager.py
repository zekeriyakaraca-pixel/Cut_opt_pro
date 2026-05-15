import os
from backend.config import load_profil_db


class CNCExportManager:
    """
    Akyapak 3ADM CNC makinesi icin kesim ve delik verilerini
    takim PRG (*1.PRG, *2.PRG, *3.PRG, *4.PRG) dosyalarina donusturur.

    settings sozlugu:
        start_prefix  : int    – dosya on eki (ornek: 188)
        start_id      : int    – is numarasi (ornek: 9911)
        safe_z        : float  – guvenli Z yuksekligi mm (ornek: 20)
        return_z      : float  – geri donus Z mm (ornek: 350)
        breakthrough  : float  – geçis payi mm, tool_lib z yok ise kullanilir
        initial_waste : float  – ilk fire kesim boyu mm (varsayilan 50)
        c_pos_offset  : float  – PRG4 c_pos_mach baslangic ofseti (varsayilan 1963.5)
        tool_lib      : dict   – cap:str -> {t, s, f[, z]}
                          t: takim no  s: devir  f: ilerleme  z: delik derinligi mm
    """

    def __init__(self, app_data, settings):
        self.app_data = app_data
        self.settings = settings
        self.profil_db = self._load_profil_dict()

    def _load_profil_dict(self):
        db = load_profil_db()
        return {p["kod"].strip().upper(): p for p in db}

    def _get_tool_info(self, yuzey: str, cap: float) -> dict:
        """
        Bir delik için takım bilgisini öncelik sırasıyla döndürür:
          1. Per-sistem tool_lib (drilling_systems config)
          2. Global tool_lib (geriye dönük uyumluluk)
          3. Sabit varsayılan
        """
        cap_key = str(float(cap))
        drill_sys = self.settings.get("drilling_systems", {})
        for sys_id in sorted(drill_sys.keys()):
            sys_cfg = drill_sys[sys_id]
            if yuzey in sys_cfg.get("surfaces", []):
                info = sys_cfg.get("tool_lib", {}).get(cap_key)
                if info:
                    return info
                break
        info = self.settings.get("tool_lib", {}).get(cap_key)
        if info:
            return info
        return {"t": 1, "s": 1550, "f": 450}

    # ------------------------------------------------------------------ #
    #  Genel export giris noktasi                                          #
    # ------------------------------------------------------------------ #

    def export_item(self, output_dir, mode, cinsi, item_data):
        profil_info = self._get_profil_info(cinsi)
        if not profil_info:
            return False, f"Bilinmeyen profil: {cinsi}. Lütfen boyutlarını girin."

        prefix = self.settings.get("start_prefix", 188)
        job_id = self.settings.get("start_id", 9911)

        if mode == "parca":
            stok_boyu = item_data.get("uzunluk", 1000.0)
            delikler_abs = sorted(
                [
                    {
                        "x_abs": d.get("x", 0),
                        "y":     d.get("y", 0),
                        "cap":   d.get("cap", 14),
                        "yuzey": d.get("yuzey", "v"),
                    }
                    for d in item_data.get("delikler", [])
                ],
                key=lambda d: d["x_abs"],
            )
            hole_groups = [delikler_abs]  # tek parca -> tek grup

            self._write_prg2(output_dir, prefix, job_id, cinsi, stok_boyu, hole_groups, profil_info)
            self._write_prg3(output_dir, prefix, job_id, cinsi, stok_boyu, 1)
            self._write_prg4(
                output_dir, prefix, job_id, cinsi, stok_boyu,
                [{"uzunluk": stok_boyu, "fire_payi": 0}], profil_info,
            )
            return True, f"{cinsi} (Parça) için delik programı başarıyla üretildi."

        elif mode == "cubuk":
            parcalar = self.app_data.get("parcalar", [])
            parca_dict = {str(p.get("poz")).strip(): p for p in parcalar}
            self._generate_stick_files(output_dir, prefix, job_id, cinsi, profil_info, item_data, parca_dict)
            return True, f"{cinsi} (Çubuk) için kesim ve delik programları başarıyla üretildi."

        return False, "Geçersiz export modu."

    # ------------------------------------------------------------------ #
    #  Profil bilgisi                                                       #
    # ------------------------------------------------------------------ #

    def _get_profil_info(self, cinsi):
        c_upper = str(cinsi).strip().upper()
        if c_upper in self.profil_db:
            p = self.profil_db[c_upper]
            tip_kod = 3
            if "U" in c_upper:
                tip_kod = 4
            elif "L" in c_upper:
                tip_kod = 5
            return {
                "h":    p.get("h",    0),
                "b":    p.get("b",    0),
                "tw":   p.get("tw",   0),
                "tf":   p.get("tf",   0),
                "tip":  tip_kod,
                "kg_m": p.get("kg_m", 0),
            }
        return None

    # ------------------------------------------------------------------ #
    #  Cubuk (tam bar) dosyalarini olustur                                 #
    # ------------------------------------------------------------------ #

    def _generate_stick_files(self, out_dir, prefix, job_id, cinsi, p_info, cubuk, parca_dict):
        stok_boyu    = cubuk.get("stok_boyu", 12000)
        kesimler     = sorted(cubuk.get("kesimler", []), key=lambda k: k.get("offset", 0))
        initial_waste = self.settings.get("initial_waste", 50)

        # PRG1: testere A-ekseni pozisyonlari
        # A[0]   = initial_waste
        # A[1]   = uzunluk_0 - initial_waste   (ilk parca ozeli)
        # A[i≥2] = A[i-1] + uzunluk_i + fire_i
        abs_kesimler = [initial_waste]
        current_a = 0
        for i, k in enumerate(kesimler):
            uz = k.get("uzunluk", 0)
            fp = k.get("fire_payi", 3.0)
            if i == 0:
                current_a = uz - initial_waste
            else:
                current_a += uz + fp
            abs_kesimler.append(current_a)

        # PRG2/3: parca basina delik gruplari
        hole_groups = []
        pos_start = 0.0
        for k in kesimler:
            poz = str(k.get("poz", "")).strip()
            uz  = k.get("uzunluk", 0)
            fp  = k.get("fire_payi", 3.0)
            group = []
            if poz in parca_dict:
                for d in parca_dict[poz].get("delikler", []):
                    group.append({
                        "x_abs": pos_start + d.get("x", 0),
                        "y":     d.get("y", 0),
                        "cap":   d.get("cap", 14),
                        "yuzey": d.get("yuzey", "v"),
                    })
            group.sort(key=lambda d: d["x_abs"])
            hole_groups.append(group)
            pos_start += uz + fp

        self._write_prg1(out_dir, prefix, job_id, cinsi, stok_boyu, abs_kesimler, p_info)
        self._write_prg2(out_dir, prefix, job_id, cinsi, stok_boyu, hole_groups, p_info)
        self._write_prg3(out_dir, prefix, job_id, cinsi, stok_boyu, len(kesimler))
        self._write_prg4(out_dir, prefix, job_id, cinsi, stok_boyu, kesimler, p_info)

    # ------------------------------------------------------------------ #
    #  PRG1 — Testere (Saw)                                               #
    # ------------------------------------------------------------------ #

    def _write_prg1(self, out_dir, prefix, job_id, cinsi, stok_boyu, abs_kesimler, p_info):
        """
        N ve L sayaclari birbirinden bagimsizdir.
        A[0]: ilk N ciftinde M23 (M20 yok); sonraki ciftlerde M20+M23.
        Kapanis: iki N satiri, M92+G90 blogu arasinda.
        """
        f_path = os.path.join(out_dir, f"{prefix}1.PRG")
        with open(f_path, "w", encoding="utf-8") as f:
            f.write(f"O{prefix}1({job_id}-{cinsi}-{int(stok_boyu)})\n")
            f.write("G90G53G0Z0\nG90G53G0X0Y0\nG54 G49 G80\nM96 P9031\n\n")
            f.write("N1 !2!3L1\nM90\n")
            f.write("N2 !2!3L2\n")
            f.write(f"#600={p_info['tip']}\n")
            f.write(f"#601={int(p_info['h'])}\n")
            f.write(f"#602={int(p_info['b'])}\n")
            f.write(f"#603={p_info['tw']:g}\n")
            f.write(f"#604={p_info['tf']:g}\n")
            f.write("#605=1\n")
            f.write(f"#606={int(stok_boyu)}\n")
            f.write("M85\nM80\nM81\n")
            f.write("N3 !2!3L3\nN4 !2!3L4\nM86\nM91\nN5 !2!3L5\n\n")

            n = 6
            l = 6
            for i, a_val in enumerate(abs_kesimler):
                f.write(f"N{n} !2!3L{l}\n"); n += 1; l += 1
                if i == 0:
                    f.write(f"N{n} M23\n")
                else:
                    f.write(f"N{n} M20\nM23\n")
                f.write(f"M100 G09 G01 A{int(a_val)} F15000\nM22\nM21\nM101\n")
                n += 1
                f.write(f"N{n} !2!3L{l}\n\n"); n += 1; l += 1

            # Kapanis: N (M92 oncesi) + M92 + G90 blogu + M20 + N (M30 oncesi)
            f.write(f"N{n} !2!3L{l}\n"); n += 1; l += 1
            f.write("M92\nG90G53G0Z0\nG90G53G0X0Y0\nG49\nM20\n")
            f.write(f"N{n} !2!3L{l}\nM30\n%\n")

    # ------------------------------------------------------------------ #
    #  PRG2 — Delgi Sistem 2                                              #
    # ------------------------------------------------------------------ #

    def _write_prg2(self, out_dir, prefix, job_id, cinsi, stok_boyu, hole_groups, p_info):
        """
        hole_groups: List[List[dict]] — her parca icin bir ic liste.
        N sayaci: tum satirlar (delik + etiket).
        L sayaci: sadece etiket satirlari.
        Her parca grubu oncesi bir ayirici cift, kapanis ayri iki N satiri.
        """
        f_path = os.path.join(out_dir, f"{prefix}2.PRG")

        safe_z      = int(self.settings.get("safe_z", 20))
        ret_z       = int(self.settings.get("return_z", 350))
        breakthrough = self.settings.get("breakthrough", 5.0)

        # M83T icin ilk kullanilan takim numarasi
        all_holes = [d for g in hole_groups for d in g]
        first_t = 1
        if all_holes:
            fh = all_holes[0]
            first_t = self._get_tool_info(fh.get("yuzey", "v"), fh.get("cap", 14)).get("t", 1)

        with open(f_path, "w", encoding="utf-8") as f:
            f.write(f"O{prefix}2({job_id}-{cinsi}-{int(stok_boyu)})\n")
            f.write("G90G53G0Z0\nG90G53G0X0Y0\nG54 G49 G80\nM96 P9032\n\n")
            f.write("N1 !1!3L1\nM90\n")
            f.write("N2 !1!3L2\nN3 !1!3L3\nM82\nN4 !1!3L4\nM86\nN5 !1!3L5\n")
            f.write(f"M83T{first_t}\n\n")

            n = 6
            l = 6

            # Ilk ayirici cift (parca 1'den once)
            f.write(f"N{n} !1!3L{l}\n"); n += 1; l += 1
            f.write(f"N{n} !1!3L{l}\n\n"); n += 1; l += 1

            for grp_idx, group in enumerate(hole_groups):
                for hole_idx, d in enumerate(group):
                    cap   = d.get("cap", 14)
                    yuzey = d.get("yuzey", "v")
                    t_info = self._get_tool_info(yuzey, cap)
                    t_no  = t_info["t"]
                    t_s   = t_info["s"]
                    t_f   = t_info["f"]
                    x     = int(d.get("x_abs", 0))
                    y     = int(d.get("y", 0))

                    # Z derinligi: once tool_lib'den bak
                    if "z" in t_info:
                        z_depth = t_info["z"]
                    elif yuzey in ("o", "u"):
                        z_depth = -(p_info["tf"] + breakthrough)
                    else:
                        z_depth = -(p_info["tw"] + breakthrough)

                    f.write(f"N{n} M6T{t_no}\n"); n += 1
                    f.write(f"S2={t_s}\n")
                    f.write(f"G00 X{x} Y{y}\n")
                    f.write(f"G00 G43 H{t_no} Z{safe_z}\n")
                    f.write("M3 M7\nG00 Z10\n")
                    f.write(f"M102 G01 Z{z_depth:.1f} F{t_f}\n")
                    f.write(f"G00 Z{safe_z}\n")

                    is_last_hole = (hole_idx == len(group) - 1)
                    next_cap = group[hole_idx + 1].get("cap", 14) if not is_last_hole else -1

                    if is_last_hole or cap != next_cap:
                        f.write(f"G00 Z{ret_z}\nM9\nM5\n\n")
                    else:
                        f.write("M9\n\n")

                # Son grup degilse: sonraki parca icin ayirici cift
                if grp_idx < len(hole_groups) - 1:
                    f.write(f"N{n} !1!3L{l}\n"); n += 1; l += 1
                    f.write(f"N{n} !1!3L{l}\n\n"); n += 1; l += 1

            # Kapanis: N + G90 blogu + N + M30
            f.write(f"N{n} !1!3L{l}\n"); n += 1; l += 1
            f.write("G90G53G0Z0\nG90G53G0X0Y0\nG49\n")
            f.write(f"N{n} !1!3L{l}\nM30\n%\n")

    # ------------------------------------------------------------------ #
    #  PRG3 — Delgi Sistem 3 (etiket tabanli, delik operasyonu yok)       #
    # ------------------------------------------------------------------ #

    def _write_prg3(self, out_dir, prefix, job_id, cinsi, stok_boyu, parca_sayisi):
        """
        Her parca icin iki etiket satiri (N/L ayri sayaclar).
        Referans: 8 parca -> N1-N25 (5+2+16+2).
        """
        f_path = os.path.join(out_dir, f"{prefix}3.PRG")
        with open(f_path, "w", encoding="utf-8") as f:
            f.write(f"O{prefix}3({job_id}-{cinsi}-{int(stok_boyu)})\n")
            f.write("G90G53G0Z0\nG90G53G0X0Y0\nG54 G49 G80\nM96 P9033\n\n")
            f.write("N1 !1!2L1\nM90\n")
            f.write("N2 !1!2L2\nN3 !1!2L3\nN4 !1!2L4\nM86\nN5 !1!2L5\n\n")

            n = 6
            l = 6

            # Ilk ayirici cift
            f.write(f"N{n} !1!2L{l}\n"); n += 1; l += 1
            f.write(f"N{n} !1!2L{l}\n\n"); n += 1; l += 1

            # Her parca icin bir cift etiket satiri
            for _ in range(parca_sayisi):
                f.write(f"N{n} !1!2L{l}\n"); n += 1; l += 1
                f.write(f"N{n} !1!2L{l}\n\n"); n += 1; l += 1

            # Kapanis: N + G90 blogu + N + M30
            f.write(f"N{n} !1!2L{l}\n"); n += 1; l += 1
            f.write("G90G53G0Z0\nG90G53G0X0Y0\nG49\n")
            f.write(f"N{n} !1!2L{l}\nM30\n%\n")

    # ------------------------------------------------------------------ #
    #  PRG4 — KES formati (malzeme takip)                                 #
    # ------------------------------------------------------------------ #

    def _write_prg4(self, out_dir, prefix, job_id, cinsi, stok_boyu, kesimler, p_info):
        """
        Duzeltilen formuller:
          kalan_boy  = stok_boyu - sum(uz+fire)   (her kesimde birlikte cikarilir)
          c_pos_mach = c_pos_offset + cumsum(uz+fire)
          kalan_agirlik = kalan_boy / 1000 * kg_m  (bagimli, ayri tutulmaz)
        """
        f_path = os.path.join(out_dir, f"{prefix}4.PRG")
        kg_m        = p_info["kg_m"]
        c_pos_offset = self.settings.get("c_pos_offset", 1963.5)

        with open(f_path, "w", encoding="utf-8") as f:
            f.write(f"# {prefix}4\n\n")
            f.write(
                f"PROFIL({p_info['tip']}, {p_info['h']:g}, {p_info['b']:g}, "
                f"{p_info['tw']:g}, {p_info['tf']:g})\n\n"
            )

            kalan_boy = float(stok_boyu)
            c_pos     = 0.0

            for i, k in enumerate(kesimler):
                uzunluk   = k.get("uzunluk", 0)
                fire_payi = k.get("fire_payi", 3.0)

                kalan_boy    -= uzunluk + fire_payi
                p_agirlik     = (uzunluk    / 1000.0) * kg_m
                kalan_agirlik = (kalan_boy  / 1000.0) * kg_m
                c_pos        += uzunluk + fire_payi
                c_pos_mach    = c_pos_offset + c_pos

                f.write(
                    f"N{i+1} KES({int(uzunluk)},{int(uzunluk)},"
                    f"{int(kalan_boy)},{int(kalan_boy)},"
                    f"{p_agirlik:.3f},{kalan_agirlik:.3f},"
                    f"0,{c_pos_mach:.1f})\n\n"
                )

            f.write("SON\n")
