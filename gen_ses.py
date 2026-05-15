import os
import subprocess

os.makedirs('Tanitim_Sesleri', exist_ok=True)
texts = [
    "Üretim süreçlerinde zaman ve malzeme kaybı, karlılığınızı doğrudan etkiler. Kesim listeleriyle boğuşmayı bırakın. Karşınızda: CutOpt Pro.",
    "Microsoft Excel ile tam entegre çalışan sistemimiz sayesinde yüzlerce parçayı saniyeler içinde içe aktarın. Tek bir tıkla, sektörün en akıllı algoritması çalışmaya başlar.",
    "Standart dışı stok boyları, fire payları ve testere kalınlığını dikkate alan CutOpt Pro; profil kesimlerinizi milimetrik olarak haritalandırır. Minimum fire ile maksimum tasarruf sağlarsınız.",
    "Sistem çökmelerine karşı projeleriniz asla kaybolmaz. Google Drive entegrasyonu sayesinde tüm çalışmalarınız otomatik olarak güvende kalır.",
    "Ustaların yeni nesil dijital asistanı: CutOpt Pro. Üretime hız, maliyetlerinize avantaj katmak için hemen cutoptpro.com adresini ziyaret edin ve 15 gün ücretsiz deneyin!"
]

for i, text in enumerate(texts, 1):
    print(f"Sahne {i} uretiliyor...")
    subprocess.run(["python", "-m", "edge_tts", "--voice", "tr-TR-AhmetNeural", "--rate=+10%", "--text", text, "--write-media", f"Tanitim_Sesleri/Sahne_{i}.mp3"], check=True)
print("Tumu basariyla uretildi.")
