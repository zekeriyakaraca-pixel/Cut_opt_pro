# CutOpt Pro — Güvenlik Açığı Analiz Raporu
> Tarih: 23.03.2026 (İlk Analiz) | Güncelleme: 24.03.2026 | Versiyon: v2.4 | Analist: Antigravity AI

---

## Özet

| Kategori | Adet |
|---|---|
| 🔴 Kritik | 0 (2 düzeltildi ✅) |
| 🟠 Orta | 1 isteğe bağlı (3 düzeltildi ✅) |
| 🟡 Düşük | 0 (2 düzeltildi ✅) |
| ✅ Temiz | Eval/Exec/Pickle yok · SQL Injection yok · XSS riski yok |

---

## ✅ KR-1 — credentials.json Kaynak Dizininde Açık Tutuluyor

**Durum:** ✅ DÜZELTİLDİ (24.03.2026)

**Dosya:** [backend/drive_sync.py](file:///c:/Users/sumbul/Desktop/kesim_qt_build/backend/drive_sync.py)

`credentials.json` artık proje kök dizini yerine `%LOCALAPPDATA%\CutOptPro\` altında aranıyor:
```python
self._cred_path = os.path.join(_get_appdata_path(), "credentials.json")
```
`.gitignore`'a da eklendi — yanlışlıkla GitHub'a gönderilme riski yok.

---

## ✅ KR-2 — token.json Sabit Metin Olarak Diske Yazılıyor (İzin Kısıtlaması Yok)

**Durum:** ✅ DÜZELTİLDİ (24.03.2026)

**Dosya:** [backend/drive_sync.py](file:///c:/Users/sumbul/Desktop/kesim_qt_build/backend/drive_sync.py)

`token.json` yazıldıktan hemen sonra dosya izni `chmod 600` (sadece sahip okuyabilir) olarak ayarlanıyor:
```python
os.chmod(self._token_path, stat.S_IRUSR | stat.S_IWUSR)
```

---

## 🟠 OR-1 — Yedek ZIP Dosyası Şifreli Değil

**Dosya:** [backend/utils/backup_manager.py](file:///c:/Users/sumbul/Desktop/kesim_qt_build/backend/utils/backup_manager.py)  
**Risk:** [yedekler/](file:///c:/Users/sumbul/Desktop/kesim_qt_build/main.py#814-818) klasöründeki `.zip` dosyaları şifresiz. Fiziksel erişimi olan biri tüm proje verilerine ulaşabilir.

**Düzeltme (Orta Vade):**
```python
import zipfile
# Basit parola koruması (AES-256 için pyzipper kütüphanesi gerekir)
# pip install pyzipper
import pyzipper
with pyzipper.AESZipFile(zip_path, "w", compression=pyzipper.ZIP_DEFLATED,
                         encryption=pyzipper.WZ_AES) as zf:
    zf.setpassword(b"kullanici_parolasi")
    zf.write(source_file)
```

**Programa Etkisi:** İsteğe bağlı. Varsayılan olarak şifresiz bırakılabilir, kullanıcı "Şifreli Yedek Al" seçeneği eklenebilir.

---

## ✅ OR-2 — Log Dosyası DEBUG Seviyesinde Sabit — Hassas Veriler Loglanabilir

**Durum:** ✅ DÜZELTİLDİ (24.03.2026)

**Dosya:** [backend/log.py](file:///c:/Users/sumbul/Desktop/kesim_qt_build/backend/log.py)

Log seviyesi artık ortam değişkenine göre dinamik:
```python
_is_dev = bool(os.environ.get("CUTOPT_DEV"))
log.setLevel(logging.DEBUG if _is_dev else logging.INFO)
```
Üretimde `INFO`, geliştirmede `CUTOPT_DEV=1` ile `DEBUG` modu.

---

## ✅ OR-3 — Doğrulama Hatası Uyarı Olarak Kaydedilip Devam Ediliyor

**Durum:** ✅ DÜZELTİLDİ (24.03.2026)

**Dosya:** [backend/dogrula.py](file:///c:/Users/sumbul/Desktop/kesim_qt_build/backend/dogrula.py)

`_GECERSIZ_KAR` regex filtresi eklendi — `<>`, `../`, `;|&$` gibi zararlı karakterler reddediliyor:
```python
elif _GECERSIZ_KAR.search(cinsi):
    hatalar.append(f"Profil cinsi geçersiz karakter içeriyor: '{cinsi}'")
```

---

## ✅ OR-4 — Path Traversal Riski (Excel Import / Template Yükle)

**Durum:** ✅ DÜZELTİLDİ (24.03.2026)

**Dosya:** [backend/template_manager.py](file:///c:/Users/sumbul/Desktop/kesim_qt_build/backend/template_manager.py)

`is_unsafe_path()` yardımcı fonksiyonu ile path traversal koruması aktif:
```python
if is_unsafe_path(hedef_dir, TEMPLATES_DIR):
    log.error(f"Path traversal engellendi: {hedef_dir}")
    return False
```
`projeler/` ve `templates/` dışına çıkma denemeleri engelleniyor.

---

## ✅ DR-1 — App.log Dosyası Açık Okunabilir

**Durum:** ✅ DÜZELTİLDİ (24.03.2026)

**Dosya:** [backend/log.py](file:///c:/Users/sumbul/Desktop/kesim_qt_build/backend/log.py)

`logs/app.log` artık sadece dosya sahibi tarafından okunabiliyor:
```python
os.chmod(LOG_FILE, _stat.S_IRUSR | _stat.S_IWUSR)  # chmod 600
```

---

## ✅ DR-2 — credentials.json .gitignore'da Belirtilmeli

**Durum:** ✅ DÜZELTİLDİ (23.03.2026)

`.gitignore` dosyası oluşturuldu ve aşağıdaki girdiler eklendi:
```
credentials.json
token.json
*.token
client_secret*.json
logs/
```

---

## 🟡 DR-3 — Google Drive Scope Geniş Olabilir

**Dosya:** [backend/drive_sync.py](file:///c:/Users/sumbul/Desktop/kesim_qt_build/backend/drive_sync.py) satır 45  
**Kod:**
```python
SCOPES = ["https://www.googleapis.com/auth/drive.file"]
```

**Durum:** `drive.file` scope zaten en kısıtlı seçenek (sadece uygulama tarafından oluşturulan dosyalara erişim). ✅ Bu kısım doğru yapılmış.

---

## ✅ Temiz Alanlar

| Alan | Durum |
|---|---|
| SQL Injection | ✅ Yok — SQLite/ORM kullanılmıyor, JSON tabanlı |
| eval() / exec() | ✅ Yok — kod tabanında hiç kullanılmıyor |
| pickle.load() | ✅ Yok — JSON tercih edilmiş |
| XSS | ✅ Yok — web arayüzü yok, Qt desktop |
| Atomik dosya yazma | ✅ Var — [file_operations.py](file:///c:/Users/sumbul/Desktop/kesim_qt_build/tests/test_file_operations.py) temp→rename kullanıyor |
| Input doğrulama | ✅ Büyük ölçüde var — [dogrula.py](file:///c:/Users/sumbul/Desktop/kesim_qt_build/backend/dogrula.py) kapsamlı kontrol yapıyor |

---

## Düzeltme Özeti

| # | Açık | Durum | Tarih |
|---|---|---|---|
| 1 | KR-1: credentials.json yeri | ✅ Tamamlandı | 24.03.2026 |
| 2 | KR-2: token.json izni | ✅ Tamamlandı | 24.03.2026 |
| 3 | DR-2: .gitignore güncelle | ✅ Tamamlandı | 23.03.2026 |
| 4 | OR-2: Log seviyesi | ✅ Tamamlandı | 24.03.2026 |
| 5 | OR-3: Karakter filtresi | ✅ Tamamlandı | 24.03.2026 |
| 6 | OR-4: Path traversal | ✅ Tamamlandı | 24.03.2026 |
| 7 | DR-1: Log dosyası izni | ✅ Tamamlandı | 24.03.2026 |
| 8 | DR-3: Drive scope | ✅ Zaten doğru | — |
| 9 | OR-1: Yedek şifreleme | 🟡 İsteğe Bağlı | — |
