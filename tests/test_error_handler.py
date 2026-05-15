"""
tests/test_error_handler.py — GlobalExceptionHandler ve wrap_slot testleri
=========================================================================
Qt gerektirmez — saf Python mantığı test edilir.
"""

import sys
import pytest

from backend.utils.error_handler import GlobalExceptionHandler, wrap_slot


# ─────────────────────────────────────────────
#  GlobalExceptionHandler testleri
# ─────────────────────────────────────────────

class TestGlobalExceptionHandler:

    def setup_method(self):
        """Her test öncesi parent sıfırla."""
        GlobalExceptionHandler._parent_widget = None
        # sys.excepthook'u orijinaline döndür
        sys.excepthook = sys.__excepthook__

    def teardown_method(self):
        """Her test sonrası sys.excepthook'u sıfırla."""
        sys.excepthook = sys.__excepthook__

    def test_install_sets_excepthook(self):
        """install() sys.excepthook'u değiştirmeli."""
        sentinel = object()
        GlobalExceptionHandler.install(sentinel)
        assert sys.excepthook is GlobalExceptionHandler.handle_exception
        assert GlobalExceptionHandler._parent_widget is sentinel

    def test_install_stores_parent(self):
        """install() parent_widget'ı saklamalı."""
        class FakeWidget:
            pass
        w = FakeWidget()
        GlobalExceptionHandler.install(w)
        assert GlobalExceptionHandler._parent_widget is w

    def test_keyboard_interrupt_uses_default_hook(self):
        """KeyboardInterrupt orijinal hook'a iletilmeli."""
        called = []
        original = sys.__excepthook__
        sys.__excepthook__ = lambda *a: called.append(a)
        try:
            GlobalExceptionHandler.handle_exception(
                KeyboardInterrupt, KeyboardInterrupt(), None
            )
            assert len(called) == 1
        finally:
            sys.__excepthook__ = original

    def test_handle_exception_logs_without_parent(self):
        """Parent yokken hata log'a yazılmalı, dialog açılmamalı."""
        from unittest.mock import patch
        GlobalExceptionHandler._parent_widget = None
        with patch("backend.utils.error_handler.log") as mock_log:
            GlobalExceptionHandler.handle_exception(
                ValueError, ValueError("test hatası"), None
            )
        mock_log.critical.assert_called_once()
        call_msg = mock_log.critical.call_args[0][0]
        assert "test hatası" in call_msg or "İstisna" in call_msg

    def test_handle_exception_emits_signal(self):
        """handle_exception uygulama_hatasi sinyalini emit etmeli."""
        received = []
        try:
            from frontend.state.signals import get_signals, reset_signals
            reset_signals()
            sigs = get_signals()
            sigs.uygulama_hatasi.connect(lambda msg: received.append(msg))

            GlobalExceptionHandler._parent_widget = None
            GlobalExceptionHandler.handle_exception(
                RuntimeError, RuntimeError("sinyal testi"), None
            )
            assert len(received) == 1
            assert "sinyal testi" in received[0]
        except ImportError:
            pytest.skip("Qt/PySide6 mevcut değil")
        finally:
            try:
                reset_signals()
            except Exception:
                pass


# ─────────────────────────────────────────────
#  wrap_slot testleri
# ─────────────────────────────────────────────

class TestWrapSlot:

    def test_successful_call_passes_through(self):
        """Hata olmadığında wrap_slot şeffaf çalışmalı."""
        @wrap_slot
        def add(a, b):
            return a + b

        assert add(2, 3) == 5

    def test_exception_is_caught(self):
        """İstisna fırlatıldığında program çökmemeli."""
        @wrap_slot
        def boom():
            raise ValueError("patlama")

        # Çağrı hata fırlatmamalı
        result = boom()
        assert result is None   # wrap_slot except dalı None döner

    def test_wraps_preserves_name(self):
        """functools.wraps — fonksiyon adı korunmalı."""
        @wrap_slot
        def my_handler():
            pass

        assert my_handler.__name__ == "my_handler"

    def test_wraps_preserves_docstring(self):
        """functools.wraps — docstring korunmalı."""
        @wrap_slot
        def documented():
            """Bu bir belgeleme."""
            pass

        assert documented.__doc__ == "Bu bir belgeleme."

    def test_exception_in_slot_emits_signal(self):
        """İstisna durumunda uygulama_hatasi sinyali emit edilmeli."""
        received = []
        try:
            from frontend.state.signals import get_signals, reset_signals
            reset_signals()
            sigs = get_signals()
            sigs.uygulama_hatasi.connect(lambda msg: received.append(msg))

            @wrap_slot
            def bad_slot():
                raise TypeError("tip hatası")

            bad_slot()
            assert len(received) == 1
            assert "tip hatası" in received[0]
        except ImportError:
            pytest.skip("Qt/PySide6 mevcut değil")
        finally:
            try:
                reset_signals()
            except Exception:
                pass
