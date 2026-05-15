# Akyapak CNC (.PRG) Export Entegrasyon Planı

Mevcut kesim ve delik programı verilerini kullanarak Akyapak CNC makinesine uygun takım halindeki `.PRG` (G-Code) dosyalarını (Kesim, Delik, Markalama ve Özet) üretecek tak-çıkar (plug-and-play) bir dışa aktarma modülü planı.

## Sorular (Geri Bildirim Gerekli)

> [!WARNING]  
> Lütfen aşağıdaki sorulara göz atıp geri bildirimde bulunun:
> 1. **Takım Kütüphanesi:** Matkap çapına göre seçilecek Takım No (M6T1 vb.), Devir (S) ve İlerleme (F) değerleri projeden projeye değişiyor mu, yoksa genel ayarlara bir kere kaydedilip hep aynı değerlerin kullanılması daha mı iyi olur?
> 2. **Markalama İşlemi (`*3.PRG`):** Şu anki programımızda parça üzerine yazı yazma (markalama) verisi var mı? Yoksa şimdilik boş/şablon bir `*3.PRG` dosyası mı üretelim?
> 3. **Z Eksen Derinlik Hesaplaması:** `Z-14.1` gibi delme derinlikleri için profil et kalınlığına (tf veya tw) manuel bir "patlatma payı" (örn. +5mm) eklenmesi uygun mudur?

## Sistem Analizi ve Gerekli Parametreler

Akyapak `.PRG` dosyalarını üretebilmemiz için mevcut sistemde olmayan ancak CNC makinesinin ihtiyaç duyduğu bazı parametreler bulunmaktadır. Bu parametreler yeni bir ayar penceresi ile kullanıcıdan alınacaktır:

1. **Makine ve Proje Ayarları:**
   - **CNC Program ID (Örn: 9911):** Üretilecek G-Code dosyalarının içine ve adına yazılacak iş numarası.
   - **Güvenli Z Mesafesi (Dönüş Boyu):** Takım değiştirirken veya boştaki hareketlerde makinenin yükseleceği Z ekseni değeri (Örn: `Z20` veya `Z350`).
   
2. **Takım Kütüphanesi (Tool Library):**
   - Her bir delik çapı için atanacak matkap ve değerleri:
     - **Çap (mm)** -> **Takım No** (Örn: Çap 14 -> T1)
     - **İş Mili Devri (Spindle Speed - S):** (Örn: S2=1550)
     - **İlerleme Hızı (Feed - F):** (Örn: F450)

3. **Makro M/G Kod Standartları:**
   - Soğutma suyu aç/kapat (M7, M9)
   - Delme çevrimi başla/bitir (M102, G01)

## Yapılacak Değişiklikler

### 1. Backend (İş Mantığı ve Dosya Üretimi)

Bu kısım mevcut mimariye tamamen yeni bir dosya olarak eklenecek ve `backend/export_manager.py` yapısına benzeyecektir.

- **[YENİ] `backend/cnc_export_manager.py`:**
  Aşağıdaki işlevleri barındıran yepyeni bir sınıf:
  - `generate_saw_prg(*1.PRG)`: `app.data` içindeki optimizasyon kesim sonuçlarını hesaplayıp, mutlak (absolute) A ekseni koordinatlarına (Örn: `A746`, `A2115`) dönüştürecek.
  - `generate_drill_prg(*2.PRG)`: Parça bazlı delik verilerini, kesim planındaki yerleşimine göre kaydırıp (offset), X ve Y koordinatlarına dönüştürecek. Matkap çapına göre Takım Kütüphanesi'nden uygun Devir (S) ve İlerleme (F) kodlarını yerleştirecek.
  - `generate_mark_prg(*3.PRG)`: Markalama şablonu oluşturacak.
  - `generate_summary_prg(*4.PRG)`: Profil detaylarını (`PROFIL(...)`) ve kesim özetlerini (`KES(...)`) içeren insan okuyabilir veri dosyasını üretecek.

---

### 2. Frontend (Kullanıcı Arayüzü)

Mevcut UI'a sadece Dışa Aktar menüsünden ulaşılabilecek yeni bir pencere eklenecektir.

- **[YENİ] `frontend/dialogs/cnc_settings_dialog.py`:**
  Kullanıcının `.PRG` çıktısı almadan önce Makine Parametrelerini ve Takım Kütüphanesini dolduracağı/düzenleyeceği diyalog penceresi.
  - CNC Program ID girişi
  - Dönüş Boyları (Z ekseni güvenlik mesafeleri)
  - Matkap Çapı -> Takım/Devir/İlerleme eşleştirme tablosu (Bu veriler `app_config.json` içine kaydedilecek ki kullanıcı her seferinde girmek zorunda kalmasın).

- **[DEĞİŞİKLİK] `main.py`:**
  Sadece dışa aktarım (export) menüsüne yeni bir tetikleyici eklenecek.
  `gelismis_export_dialog` fonksiyonuna `Akyapak CNC (.PRG)` seçeneği eklenecek ve bu seçilirse `CNCSettingsDialog` penceresi açılacak.

## Doğrulama Planı

1. Programı çalıştırıp örnek bir veriyle Dışa Aktar -> Akyapak CNC seçilecektir.
2. Açılan ekrandan parametreler girilip dışa aktarılacaktır.
3. Çıkan 4 farklı PRG dosyası (1,2,3,4) referans klasördeki yapıyla birebir karşılaştırılarak (G-Code sentaksı, takım bilgileri, M kodları) hatasız çalıştığı doğrulanacaktır.
