"""
QR Generator Testleri - backend/utils/qr_generator.py

pytest ile çalıştırın:
    pytest tests/test_qr_generator.py -v
"""

import pytest
import io
from backend.utils.qr_generator import (
    generate_qr_code,
    validate_qr_generation
)


class TestGenerateQRCode:
    """generate_qr_code() fonksiyonu testleri."""

    def test_valid_qr_generation(self):
        """Geçerli proje bilgisi ile QR kod oluşturulmalı."""
        proje = {"proje_ismi": "Test Projesi"}
        qr_buf = generate_qr_code(proje)

        assert isinstance(qr_buf, io.BytesIO)
        assert qr_buf.tell() == 0  # İmlec başta
        assert len(qr_buf.getvalue()) > 0  # Veri var

    def test_qr_with_full_info(self):
        """Tam proje bilgisi ile QR kod oluşturulmalı."""
        proje = {
            "proje_ismi": "Fabrika İnşaatı",
            "firma_ismi": "ABC İnşaat",
            "hazirlayan": "Ahmet Yılmaz",
            "yuklenici_firma": "XYZ Müteahhitlik"
        }

        qr_buf = generate_qr_code(proje)
        assert len(qr_buf.getvalue()) > 0

    def test_empty_proje_ismi_raises_error(self):
        """Boş proje ismi ValueError fırlatmalı."""
        with pytest.raises(ValueError, match="Proje ismi boş olamaz"):
            generate_qr_code({})

    def test_whitespace_proje_ismi_raises_error(self):
        """Sadece boşluk içeren proje ismi ValueError fırlatmalı."""
        with pytest.raises(ValueError):
            generate_qr_code({"proje_ismi": "   "})


class TestValidateQRGeneration:
    """validate_qr_generation() fonksiyonu testleri."""

    def test_valid_proje_returns_true(self):
        """Geçerli proje bilgisi True dönmeli."""
        assert validate_qr_generation({"proje_ismi": "Test"}) is True

    def test_empty_proje_returns_false(self):
        """Boş proje bilgisi False dönmeli."""
        assert validate_qr_generation({}) is False
        assert validate_qr_generation({"proje_ismi": ""}) is False
        assert validate_qr_generation({"proje_ismi": "  "}) is False
