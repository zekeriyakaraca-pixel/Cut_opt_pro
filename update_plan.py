import re
import datetime

plan_path = 'V2_GUNCELLEME_PLANI.md'

with open(plan_path, 'r', encoding='utf-8') as f:
    content = f.read()

# Replace header dates and status
content = re.sub(
    r'> Son Güncelleme: .*',
    f'> Son Güncelleme: {datetime.datetime.now().strftime("%d.%m.%Y")}',
    content
)
content = re.sub(
    r'> Durum: .*',
    '> Durum: Aktif — Faz 1 ve Faz 2 tamamlandı, Faz 3 devam ediyor',
    content
)

new_tamamlananlar = '> Tamamlananlar: PDF/Excel Export ✅ | Kısayollar ✅ | Undo/Redo ✅ | Oto. Kaydet ✅ | Dashboard ✅ | Arama ✅ | Tema ✅ | Maliyet Takibi ✅ | Testler ✅'

content = re.sub(
    r'> Tamamlananlar: .*',
    new_tamamlananlar,
    content
)

# Update footers
content = re.sub(
    r'> \*\*Son Güncelleme:\*\* .*',
    f'> **Son Güncelleme:** {datetime.datetime.now().strftime("%d.%m.%Y")}',
    content
)
content = re.sub(
    r'> \*\*Durum:\*\* .*',
    '> **Durum:** Faz 1 ve Faz 2 tamamlandı, Faz 3 devam ediyor',
    content
)
content = re.sub(
    r'> \*\*Tamamlananlar:\*\* .*',
    '> **Tamamlananlar:** PDF/Excel Export ✅ | Kısayollar ✅ | Undo/Redo ✅ | Oto. Kaydet ✅ | Dashboard ✅ | Arama ✅ | Tema ✅ | Maliyet Takibi ✅ | Testler ✅',
    content
)
content = re.sub(
    r'> \*\*Sonraki Adım:\*\* .*',
    '> **Sonraki Adım:** Responsive Tasarım, Batch İşlemler veya Performans Optimizasyonu',
    content
)

# Function to mark headers as completed
def mark_completed(header_text):
    global content
    # Look for "### 3. Undo/Redo Sistemi ⭐⭐" or similar
    # Replace with "### 3. Undo/Redo Sistemi ⭐⭐ ✅" if not already there
    # It might already have ✅ or not.
    pattern = rf'(### \d+\.\s*{header_text}.*?)(?:\s*✅)?\n'
    content = re.sub(pattern, r'\1 ✅\n', content)

completed_features = [
    "Undo/Redo Sistemi",
    "Gelişmiş Arama & Filtreleme",
    "Dashboard & İstatistikler",
    "Otomatik Kaydetme & Recovery",
    "Dark/Light Tema Geçişi",
    "Maliyet Takibi",
    "İhracat/İthalat",
    "Test Coverage"
]

for feature in completed_features:
    mark_completed(feature)

with open(plan_path, 'w', encoding='utf-8') as f:
    f.write(content)

print('Plan updated successfully.')
