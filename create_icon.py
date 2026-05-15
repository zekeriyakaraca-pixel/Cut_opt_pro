"""
Basit bir icon oluşturucu
CutOpt Pro için renkli icon dosyası üretir
"""

from PIL import Image, ImageDraw, ImageFont
import os

def create_cutopt_icon():
    """CutOpt Pro için basit bir icon oluştur"""
    # Farklı boyutlar için icon seti
    sizes = [16, 32, 48, 64, 128, 256]
    images = []

    for size in sizes:
        # Yeni görsel oluştur
        img = Image.new('RGBA', (size, size), (0, 0, 0, 0))
        draw = ImageDraw.Draw(img)

        # Gradyan arka plan (Mavi)
        for i in range(size):
            alpha = int(255 * (1 - i / size))
            draw.ellipse(
                [0, 0, size-1, size-1],
                fill=(14, 42, 74, alpha),
                outline=(56, 189, 248, 255),
                width=max(1, size // 32)
            )

        # Turuncu çizgi (kesim simgesi)
        line_width = max(2, size // 16)
        draw.line(
            [(size//4, size//4), (3*size//4, 3*size//4)],
            fill=(249, 115, 22, 255),
            width=line_width
        )

        # Harf ekle (C harfi)
        if size >= 32:
            try:
                font_size = size // 2
                # Font yükleme (Windows için)
                try:
                    font = ImageFont.truetype("arial.ttf", font_size)
                except:
                    font = ImageFont.load_default()

                text = "C"
                bbox = draw.textbbox((0, 0), text, font=font)
                text_width = bbox[2] - bbox[0]
                text_height = bbox[3] - bbox[1]

                position = ((size - text_width) // 2, (size - text_height) // 2 - size // 8)
                draw.text(position, text, fill=(255, 255, 255, 255), font=font)
            except Exception as e:
                print(f"Metin eklenemedi (size {size}): {e}")

        images.append(img)

    # .ico formatında kaydet
    output_path = "icon.ico"
    images[0].save(
        output_path,
        format='ICO',
        sizes=[(img.width, img.height) for img in images],
        append_images=images[1:]
    )

    print(f"✓ Icon dosyası oluşturuldu: {output_path}")
    return output_path

if __name__ == "__main__":
    try:
        create_cutopt_icon()
        print("Icon başarıyla oluşturuldu!")
    except Exception as e:
        print(f"Hata: {e}")
        print("Not: Pillow kütüphanesi gereklidir: pip install Pillow")
