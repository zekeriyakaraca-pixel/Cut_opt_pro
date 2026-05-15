"""
CutOpt Pro — Lisans Yöneticisi (GUI)
=====================================
Geliştirici aracı — DAĞITILMAZ.

Gereksinim:
    pip install cryptography
"""

import os
import sys
import json
import hashlib
import platform
import subprocess
import threading
from datetime import datetime, timedelta
from pathlib import Path
import tkinter as tk
from tkinter import ttk, messagebox, filedialog

# ─── Dizinler ────────────────────────────────────────────────────────────────
BASE_DIR        = Path(__file__).parent.parent.absolute()
KEYS_DIR        = BASE_DIR / "keys"
KEYS_DIR.mkdir(exist_ok=True)
PRIVATE_KEY_PATH = KEYS_DIR / "private_key.pem"
PUBLIC_KEY_PATH  = KEYS_DIR / "public_key.pem"

# ─── Renkler / Tema ──────────────────────────────────────────────────────────
BG       = "#1e1e2e"
SURFACE  = "#2a2a3d"
PANEL    = "#313145"
ACCENT   = "#7c6af7"
ACCENT2  = "#5a4de0"
SUCCESS  = "#50fa7b"
WARNING  = "#f1fa8c"
ERROR    = "#ff5555"
FG       = "#cdd6f4"
FG_DIM   = "#6e6e8c"
BORDER   = "#44446a"
RADIUS   = 6

# ─── Yardımcı: makine kimliği ─────────────────────────────────────────────────
def get_machine_id() -> str:
    hw_id = ""
    try:
        if platform.system() == "Windows":
            try:
                hw_id = subprocess.check_output(
                    'wmic baseboard get serialnumber',
                    shell=True, stderr=subprocess.DEVNULL
                ).decode(errors='ignore').split('\n')[1].strip()
            except Exception:
                hw_id = ""
            if not hw_id or hw_id.lower() in ("to be filled by o.e.m.", "none", "0"):
                try:
                    hw_id = subprocess.check_output(
                        'wmic logicaldisk where deviceid="C:" get volumeserialnumber',
                        shell=True, stderr=subprocess.DEVNULL
                    ).decode(errors='ignore').split('\n')[1].strip()
                except Exception:
                    pass
        else:
            try:
                hw_id = subprocess.check_output(
                    'cat /sys/class/dmi/id/board_serial',
                    shell=True, stderr=subprocess.DEVNULL
                ).decode().strip()
            except Exception:
                hw_id = platform.node()
    except Exception:
        hw_id = platform.node()

    cpu_info = platform.processor() or "unknown_cpu"
    raw = f"{hw_id}{cpu_info}"
    return hashlib.sha256(raw.encode()).hexdigest()[:16]


# ─── Yardımcı: RSA key üret ──────────────────────────────────────────────────
def generate_rsa_keys(log):
    try:
        from cryptography.hazmat.primitives.asymmetric import rsa
        from cryptography.hazmat.primitives import serialization
        from cryptography.hazmat.backends import default_backend
    except ImportError:
        log("HATA: 'cryptography' paketi yüklü değil!\n  pip install cryptography", ERROR)
        return False

    log("RSA 2048-bit anahtar çifti üretiliyor…")
    private_key = rsa.generate_private_key(
        public_exponent=65537, key_size=2048, backend=default_backend()
    )
    private_pem = private_key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption()
    )
    public_key = private_key.public_key()
    public_pem = public_key.public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo
    )
    PRIVATE_KEY_PATH.write_bytes(private_pem)
    PUBLIC_KEY_PATH.write_bytes(public_pem)
    log(f"Private Key → {PRIVATE_KEY_PATH}", SUCCESS)
    log(f"Public Key  → {PUBLIC_KEY_PATH}", SUCCESS)
    log("UYARI: private_key.pem'i güvenli yerde saklayın!", WARNING)
    return True


# ─── Yardımcı: imzala ────────────────────────────────────────────────────────
def sign_license(data: dict) -> str:
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import padding
    from cryptography.hazmat.backends import default_backend
    import base64

    with open(PRIVATE_KEY_PATH, "rb") as f:
        private_key = serialization.load_pem_private_key(
            f.read(), password=None, backend=default_backend()
        )
    message = json.dumps(data, sort_keys=True, ensure_ascii=False).encode('utf-8')
    signature = private_key.sign(
        message,
        padding.PSS(
            mgf=padding.MGF1(hashes.SHA256()),
            salt_length=padding.PSS.MAX_LENGTH
        ),
        hashes.SHA256()
    )
    return base64.b64encode(signature).decode('ascii')


# ═══════════════════════════════════════════════════════════════════════════════
#  Widget yardımcıları
# ═══════════════════════════════════════════════════════════════════════════════
def styled_entry(parent, textvariable=None, width=40, **kw):
    e = tk.Entry(parent, textvariable=textvariable, width=width,
                 bg=PANEL, fg=FG, insertbackground=FG,
                 relief="flat", bd=0, highlightthickness=1,
                 highlightbackground=BORDER, highlightcolor=ACCENT,
                 font=("Consolas", 10), **kw)
    return e


def styled_btn(parent, text, command, color=ACCENT, fg=FG, **kw):
    def on_enter(e): btn.config(bg=ACCENT2)
    def on_leave(e): btn.config(bg=color)
    btn = tk.Button(parent, text=text, command=command,
                    bg=color, fg=fg, activebackground=ACCENT2,
                    activeforeground=fg, relief="flat", bd=0,
                    padx=14, pady=6, cursor="hand2",
                    font=("Segoe UI", 9, "bold"), **kw)
    btn.bind("<Enter>", on_enter)
    btn.bind("<Leave>", on_leave)
    return btn


def section_label(parent, text):
    frm = tk.Frame(parent, bg=BG)
    tk.Label(frm, text=text, bg=BG, fg=ACCENT,
             font=("Segoe UI", 9, "bold")).pack(side="left")
    tk.Frame(frm, bg=BORDER, height=1).pack(side="left", fill="x", expand=True, padx=(8, 0), pady=6)
    return frm


def field_row(parent, label, var, placeholder="", readonly=False):
    row = tk.Frame(parent, bg=BG)
    tk.Label(row, text=label, bg=BG, fg=FG_DIM,
             font=("Segoe UI", 9), width=18, anchor="w").pack(side="left")
    state = "readonly" if readonly else "normal"
    e = styled_entry(row, textvariable=var, width=36)
    if readonly:
        e.config(state="readonly", readonlybackground=PANEL)
    e.pack(side="left", ipady=4)
    return row, e


# ═══════════════════════════════════════════════════════════════════════════════
#  Log widget
# ═══════════════════════════════════════════════════════════════════════════════
class LogBox(tk.Frame):
    def __init__(self, parent, **kw):
        super().__init__(parent, bg=BG, **kw)
        self.text = tk.Text(self, bg=SURFACE, fg=FG, relief="flat", bd=0,
                            font=("Consolas", 9), state="disabled",
                            highlightthickness=1, highlightbackground=BORDER,
                            wrap="word", height=10)
        sb = ttk.Scrollbar(self, command=self.text.yview)
        self.text.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        self.text.pack(fill="both", expand=True)
        self.text.tag_config("ok",      foreground=SUCCESS)
        self.text.tag_config("warn",    foreground=WARNING)
        self.text.tag_config("err",     foreground=ERROR)
        self.text.tag_config("default", foreground=FG)

    def append(self, msg, color=None):
        tag = {SUCCESS: "ok", WARNING: "warn", ERROR: "err"}.get(color, "default")
        self.text.configure(state="normal")
        ts = datetime.now().strftime("%H:%M:%S")
        self.text.insert("end", f"[{ts}] {msg}\n", tag)
        self.text.see("end")
        self.text.configure(state="disabled")

    def clear(self):
        self.text.configure(state="normal")
        self.text.delete("1.0", "end")
        self.text.configure(state="disabled")


# ═══════════════════════════════════════════════════════════════════════════════
#  Sekme 1: Lisans Oluştur
# ═══════════════════════════════════════════════════════════════════════════════
class LicenseTab(tk.Frame):
    def __init__(self, parent):
        super().__init__(parent, bg=BG)
        self._build()

    def _build(self):
        pad = dict(padx=20, pady=4)

        # ── Müşteri Bilgileri ──────────────────────────────────────────────
        section_label(self, "  Müşteri Bilgileri").pack(fill="x", padx=20, pady=(16, 4))

        self.v_no    = tk.StringVar(value="COP-2026-00001")
        self.v_name  = tk.StringVar()
        self.v_email = tk.StringVar()

        for lbl, var in [("Lisans No", self.v_no),
                         ("Müşteri Adı", self.v_name),
                         ("E-posta", self.v_email)]:
            row, _ = field_row(self, lbl, var)
            row.pack(fill="x", **pad)

        # ── Makine ID ─────────────────────────────────────────────────────
        section_label(self, "  Makine Kimliği").pack(fill="x", padx=20, pady=(12, 4))

        mid_row = tk.Frame(self, bg=BG)
        mid_row.pack(fill="x", **pad)
        tk.Label(mid_row, text="Makine ID", bg=BG, fg=FG_DIM,
                 font=("Segoe UI", 9), width=18, anchor="w").pack(side="left")
        self.v_mid = tk.StringVar()
        mid_entry = styled_entry(mid_row, textvariable=self.v_mid, width=24)
        mid_entry.pack(side="left", ipady=4)
        styled_btn(mid_row, "Bu PC", self._use_this_pc,
                   color=SURFACE).pack(side="left", padx=(8, 0))

        tk.Label(self, text="Boş bırakırsanız 'Bu PC' otomatik kullanılır.",
                 bg=BG, fg=FG_DIM, font=("Segoe UI", 8)).pack(anchor="w", padx=20+18+6)

        # ── Plan ──────────────────────────────────────────────────────────
        section_label(self, "  Plan").pack(fill="x", padx=20, pady=(12, 4))

        plan_row = tk.Frame(self, bg=BG)
        plan_row.pack(fill="x", **pad)
        self.v_plan = tk.StringVar(value="professional")

        for val, label, desc in [
            ("trial",        "TRIAL",        "15 gün · max 5 proje / 100 parça · kısıtlı özellikler"),
            ("professional", "PROFESSIONAL", "Sonsuz · Sınırsız · Tüm özellikler"),
        ]:
            frm = tk.Frame(plan_row, bg=BG)
            frm.pack(side="left", padx=(0, 16))
            rb = tk.Radiobutton(frm, variable=self.v_plan, value=val,
                                text=label, bg=BG, fg=FG,
                                selectcolor=SURFACE, activebackground=BG,
                                activeforeground=FG, font=("Segoe UI", 9, "bold"),
                                cursor="hand2")
            rb.pack(anchor="w")
            tk.Label(frm, text=desc, bg=BG, fg=FG_DIM,
                     font=("Segoe UI", 8)).pack(anchor="w", padx=20)

        # ── Çıktı Dizini ──────────────────────────────────────────────────
        section_label(self, "  Kayıt Konumu").pack(fill="x", padx=20, pady=(12, 4))
        out_row = tk.Frame(self, bg=BG)
        out_row.pack(fill="x", **pad)
        tk.Label(out_row, text="Klasör", bg=BG, fg=FG_DIM,
                 font=("Segoe UI", 9), width=18, anchor="w").pack(side="left")
        self.v_outdir = tk.StringVar(value=str(BASE_DIR))
        styled_entry(out_row, textvariable=self.v_outdir, width=28).pack(side="left", ipady=4)
        styled_btn(out_row, "…", self._pick_dir,
                   color=SURFACE).pack(side="left", padx=(8, 0))

        # ── Üret Butonu ───────────────────────────────────────────────────
        btn_row = tk.Frame(self, bg=BG)
        btn_row.pack(fill="x", padx=20, pady=(18, 8))
        styled_btn(btn_row, "  Lisans Dosyası Oluştur  ",
                   self._create, color=ACCENT).pack(side="right")

        # ── Log ───────────────────────────────────────────────────────────
        section_label(self, "  Çıktı").pack(fill="x", padx=20, pady=(4, 4))
        self.log = LogBox(self)
        self.log.pack(fill="both", expand=True, padx=20, pady=(0, 16))

    # ── callbacks ─────────────────────────────────────────────────────────
    def _use_this_pc(self):
        mid = get_machine_id()
        self.v_mid.set(mid)
        self.log.append(f"Bu PC makine ID'si alındı: {mid}", SUCCESS)

    def _pick_dir(self):
        d = filedialog.askdirectory(initialdir=self.v_outdir.get())
        if d:
            self.v_outdir.set(d)

    def _create(self):
        try:
            from cryptography.hazmat.primitives.asymmetric import rsa  # noqa: F401
        except ImportError:
            self.log.append("HATA: 'cryptography' paketi yüklü değil! (pip install cryptography)", ERROR)
            return

        if not PRIVATE_KEY_PATH.exists():
            self.log.append("HATA: Private key bulunamadı. Önce 'RSA Anahtarlar' sekmesinden anahtar üretin.", ERROR)
            return

        lisans_no   = self.v_no.get().strip()
        musteri_adi = self.v_name.get().strip()
        email       = self.v_email.get().strip()
        makine_id   = self.v_mid.get().strip() or get_machine_id()
        plan        = self.v_plan.get()
        outdir      = Path(self.v_outdir.get())

        if not lisans_no or not musteri_adi or not email:
            self.log.append("HATA: Lisans No, Müşteri Adı ve E-posta zorunludur.", ERROR)
            return

        self.log.clear()
        self.log.append("Lisans oluşturuluyor…")

        sure_gun = 15 if plan == "trial" else 36500
        son_kullanma = (datetime.now() + timedelta(days=sure_gun)).strftime("%Y-%m-%d")

        if plan == "trial":
            ozellikler = dict(max_proje=5, max_parca=100,
                              excel_export=False, pdf_export=False,
                              drive_sync=False, batch_import=False, drag_drop=False)
        else:
            ozellikler = dict(max_proje=-1, max_parca=-1,
                              excel_export=True, pdf_export=True,
                              drive_sync=True, batch_import=True, drag_drop=True)

        license_data = dict(lisans_no=lisans_no, musteri_adi=musteri_adi,
                            email=email, makine_id=makine_id,
                            son_kullanma=son_kullanma, plan=plan,
                            ozellikler=ozellikler)
        try:
            signature = sign_license(license_data)
        except Exception as ex:
            self.log.append(f"HATA: İmzalama başarısız — {ex}", ERROR)
            return

        license_data["imza"] = signature
        safe_name = lisans_no.replace("/", "-").replace("\\", "-")
        output_path = outdir / f"{safe_name}.lic"
        output_path.write_text(
            json.dumps(license_data, indent=2, ensure_ascii=False), encoding="utf-8"
        )

        self.log.append(f"Dosya kaydedildi → {output_path}", SUCCESS)
        self.log.append(f"Müşteri   : {musteri_adi} <{email}>")
        self.log.append(f"Plan      : {plan.upper()}  ·  Geçerlilik: {son_kullanma}")
        self.log.append(f"Makine ID : {makine_id}")
        self.log.append("Bu .lic dosyasını müşteriye e-posta ile gönderin.", WARNING)


# ═══════════════════════════════════════════════════════════════════════════════
#  Sekme 2: RSA Anahtarlar
# ═══════════════════════════════════════════════════════════════════════════════
class KeysTab(tk.Frame):
    def __init__(self, parent):
        super().__init__(parent, bg=BG)
        self._build()

    def _build(self):
        section_label(self, "  RSA Anahtar Çifti").pack(fill="x", padx=20, pady=(16, 8))

        info = (
            "İlk kurulumda bir kez RSA 2048-bit anahtar çifti üretmeniz gerekir.\n\n"
            "  • private_key.pem  →  Yalnızca bu araçta kalır, müşteriye verilmez.\n"
            "  • public_key.pem   →  Uygulama kaynak kodu içine gömülür.\n\n"
            "Anahtarları kaybederseniz daha önce üretilmiş lisanslar geçersiz olur!"
        )
        tk.Label(self, text=info, bg=BG, fg=FG_DIM,
                 font=("Segoe UI", 9), justify="left",
                 wraplength=480).pack(padx=28, anchor="w")

        # Durum kartı
        self.status_frm = tk.Frame(self, bg=SURFACE, bd=0, highlightthickness=1,
                                   highlightbackground=BORDER)
        self.status_frm.pack(fill="x", padx=20, pady=(16, 0))
        self.lbl_priv = tk.Label(self.status_frm, text="", bg=SURFACE,
                                 font=("Consolas", 9), anchor="w")
        self.lbl_priv.pack(fill="x", padx=12, pady=(8, 2))
        self.lbl_pub  = tk.Label(self.status_frm, text="", bg=SURFACE,
                                 font=("Consolas", 9), anchor="w")
        self.lbl_pub.pack(fill="x", padx=12, pady=(2, 8))
        self._refresh_status()

        btn_row = tk.Frame(self, bg=BG)
        btn_row.pack(fill="x", padx=20, pady=16)
        styled_btn(btn_row, "  Anahtar Çifti Üret  ", self._gen,
                   color=ACCENT).pack(side="left")
        styled_btn(btn_row, "Yenile", self._refresh_status,
                   color=SURFACE).pack(side="left", padx=8)

        section_label(self, "  Log").pack(fill="x", padx=20, pady=(4, 4))
        self.log = LogBox(self)
        self.log.pack(fill="both", expand=True, padx=20, pady=(0, 16))

    def _refresh_status(self):
        def fmt(path):
            if path.exists():
                size = path.stat().st_size
                mtime = datetime.fromtimestamp(path.stat().st_mtime).strftime("%Y-%m-%d %H:%M")
                return f"✔  {path.name}  ({size} B, {mtime})", SUCCESS
            return f"✘  {path.name}  — bulunamadı", ERROR

        t, c = fmt(PRIVATE_KEY_PATH)
        self.lbl_priv.config(text=t, fg=c)
        t, c = fmt(PUBLIC_KEY_PATH)
        self.lbl_pub.config(text=t, fg=c)

    def _gen(self):
        if PRIVATE_KEY_PATH.exists():
            if not messagebox.askyesno(
                "Dikkat",
                "Zaten bir anahtar çifti mevcut.\n"
                "Yeniden üretirseniz eski lisanslar GEÇERSİZ olur!\n\n"
                "Devam edilsin mi?"
            ):
                return
        self.log.clear()
        def run():
            ok = generate_rsa_keys(lambda m, c=None: self.log.append(m, c))
            if ok:
                self.after(0, self._refresh_status)
        threading.Thread(target=run, daemon=True).start()


# ═══════════════════════════════════════════════════════════════════════════════
#  Sekme 3: Makine ID
# ═══════════════════════════════════════════════════════════════════════════════
class MachineTab(tk.Frame):
    def __init__(self, parent):
        super().__init__(parent, bg=BG)
        self._build()

    def _build(self):
        section_label(self, "  Bu Bilgisayarın Makine Kimliği").pack(
            fill="x", padx=20, pady=(20, 12))

        mid_frm = tk.Frame(self, bg=SURFACE, bd=0,
                           highlightthickness=1, highlightbackground=BORDER)
        mid_frm.pack(padx=40, pady=8)
        tk.Label(mid_frm, text="Makine ID", bg=SURFACE, fg=FG_DIM,
                 font=("Segoe UI", 9)).pack(pady=(12, 2))
        self.v_mid = tk.StringVar(value="—")
        tk.Label(mid_frm, textvariable=self.v_mid, bg=SURFACE, fg=ACCENT,
                 font=("Consolas", 18, "bold")).pack(padx=40, pady=(0, 12))

        btn_row = tk.Frame(self, bg=BG)
        btn_row.pack(pady=8)
        styled_btn(btn_row, "  Kimliği Al  ", self._fetch).pack(side="left")
        styled_btn(btn_row, "Kopyala", self._copy, color=SURFACE).pack(side="left", padx=8)

        tk.Label(self, text=(
            "Müşteri bilgisayarından bu ID'yi alıp\n"
            "'Lisans Oluştur' sekmesine yapıştırın."
        ), bg=BG, fg=FG_DIM, font=("Segoe UI", 9), justify="center").pack(pady=16)

    def _fetch(self):
        mid = get_machine_id()
        self.v_mid.set(mid)

    def _copy(self):
        mid = self.v_mid.get()
        if mid and mid != "—":
            self.clipboard_clear()
            self.clipboard_append(mid)
            messagebox.showinfo("Kopyalandı", f"{mid}\npanoye kopyalandı.")


# ═══════════════════════════════════════════════════════════════════════════════
#  Ana Pencere
# ═══════════════════════════════════════════════════════════════════════════════
class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("CutOpt Pro — Lisans Yöneticisi")
        self.configure(bg=BG)
        self.resizable(False, False)
        self._center(700, 640)
        self._apply_style()
        self._build()

    def _center(self, w, h):
        self.geometry(f"{w}x{h}")
        self.update_idletasks()
        x = (self.winfo_screenwidth()  - w) // 2
        y = (self.winfo_screenheight() - h) // 2
        self.geometry(f"{w}x{h}+{x}+{y}")

    def _apply_style(self):
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure("TNotebook",
                        background=BG, borderwidth=0, tabmargins=[0, 0, 0, 0])
        style.configure("TNotebook.Tab",
                        background=SURFACE, foreground=FG_DIM,
                        font=("Segoe UI", 9), padding=[18, 8],
                        borderwidth=0)
        style.map("TNotebook.Tab",
                  background=[("selected", PANEL)],
                  foreground=[("selected", FG)])
        style.configure("TScrollbar", background=PANEL, troughcolor=SURFACE,
                        borderwidth=0, arrowsize=12)

    def _build(self):
        # Başlık barı
        header = tk.Frame(self, bg=SURFACE, height=52)
        header.pack(fill="x")
        header.pack_propagate(False)
        tk.Label(header, text="CutOpt Pro", bg=SURFACE, fg=ACCENT,
                 font=("Segoe UI", 13, "bold")).pack(side="left", padx=20, pady=10)
        tk.Label(header, text="Lisans Yöneticisi · Geliştirici Aracı",
                 bg=SURFACE, fg=FG_DIM, font=("Segoe UI", 9)).pack(side="left")

        # Sekme çubuğu
        nb = ttk.Notebook(self)
        nb.pack(fill="both", expand=True, padx=0, pady=0)

        tab_lic  = LicenseTab(nb)
        tab_keys = KeysTab(nb)
        tab_mid  = MachineTab(nb)

        nb.add(tab_lic,  text="  Lisans Oluştur  ")
        nb.add(tab_keys, text="  RSA Anahtarlar  ")
        nb.add(tab_mid,  text="  Makine ID  ")

        # Alt bar
        footer = tk.Frame(self, bg=SURFACE, height=24)
        footer.pack(fill="x", side="bottom")
        footer.pack_propagate(False)
        key_status = "Private key mevcut" if PRIVATE_KEY_PATH.exists() else "⚠ Private key YOK"
        key_color  = SUCCESS if PRIVATE_KEY_PATH.exists() else WARNING
        tk.Label(footer, text=key_status, bg=SURFACE, fg=key_color,
                 font=("Segoe UI", 8)).pack(side="right", padx=16)
        tk.Label(footer, text="DEV ONLY — Dağıtılmaz", bg=SURFACE, fg=FG_DIM,
                 font=("Segoe UI", 8)).pack(side="left", padx=16)


if __name__ == "__main__":
    App().mainloop()
