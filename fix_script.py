import sys

filepath = r"c:\Users\Zekeriya KARACA\Desktop\kesim_qt_build\frontend\ui_stok.py"
with open(filepath, "r", encoding="utf-8") as f:
    lines = f.readlines()

new_lines = []
skip = False
for i, line in enumerate(lines):
    if i == 346:
        skip = True
        
        # Insert corrected versions
        new_lines.extend("""    def temizle(self):
        if not self.app.data["stok"]:
            QMessageBox.information(self, tr("msg_bilgi"), tr("msg_stok_bos")); return
        if QMessageBox.question(self, tr("msg_onay"),
                tr("msg_stok_sil_onay")
                ) != QMessageBox.StandardButton.Yes: return
        self._ctrl.stok_temizle()
        self.refresh()
        toast(self, tr("msg_stok_temizlendi"), "warning")

    def excel_yukle(self):
        # Trial kullanıcıları da butonla yükleyebiliyor (limitli)
        if not check_feature(self, self.app, "batch_import"):
            return
        dosya, _ = QFileDialog.getOpenFileName(
            self, "Stok Excel Seç",
            os.path.dirname(STOK_EXCEL_FILE),
            "Excel (*.xlsx);;Tümü (*.*)")
        if not dosya: return
        self._process_excel(dosya)

    def _process_excel(self, dosya):
        try:
            ret = QMessageBox.question(self, "Yükleme Modu",
                "Mevcut stoğun üzerine eklensin mi?\\n\\n"
                "Evet → Üstüne ekle\\nHayır → Temizleyip yükle",
                QMessageBox.StandardButton.Yes |
                QMessageBox.StandardButton.No  |
                QMessageBox.StandardButton.Cancel)
            if ret == QMessageBox.StandardButton.Cancel: return
            mod = "ekle" if ret == QMessageBox.StandardButton.Yes else "degistir"
            
            # Limit kontrolü
            res = getattr(self.app, "_license_result", None)
            max_s = -1
            if res:
                max_s = res.ozellikler.get("max_parca", -1)

            n, hatalar = self._ctrl.excel_yukle(dosya, mod, max_total=max_s)

            limit_uyarisi = next((h for h in hatalar if h.startswith("limit:")), None)
            diger_hatalar = [h for h in hatalar if not h.startswith("limit:")]

            if diger_hatalar:
                QMessageBox.warning(self, "Uyarı", "\\n".join(diger_hatalar))
            
            if limit_uyarisi:
                QMessageBox.information(self, "Lisans Sınırı", limit_uyarisi.replace("limit:", ""))

            if n > 0:
                self.refresh()
                toast(self, f"{n} stok kaydı yüklendi", "success")
        except Exception as e:
            QMessageBox.critical(self, "Hata", str(e))

    def excel_export(self):
        if not check_feature(self, self.app, "excel_export"):
            return
        try:
            self._ctrl.excel_export()
            self.refresh()
            toast(self, tr("msg_excel_aktar_basarili"), "success")
        except Exception as e:
            QMessageBox.critical(self, "Hata", str(e))

    def csv_import(self):
        if not check_feature(self, self.app, "batch_import"):
            return
        dosya, _ = QFileDialog.getOpenFileName(
            self, "CSV Dosyası Seç", "", "CSV Files (*.csv);;All Files (*.*)")
        if not dosya:
            return
        self._process_csv(dosya)

    def _process_csv(self, dosya):
        progress = ProgressDialog(self, "CSV İçe Aktarma")
        progress.show()

        try:
            progress.set_progress(0, 100, tr("csv_okunuyor"))
            rows, errors = self._batch_service.csv_oku(dosya, tip="stok")

            if progress.is_cancelled():
                progress.fail(tr("csv_iptal"))
                return

            if not rows and errors:
                progress.fail(tr("csv_dogrulaniyor") + ":\\n" + "\\n".join(errors[:5]))
                return

            progress.set_progress(30, 100, tr("csv_dogrulaniyor"))
            valid_rows, val_errors = self._batch_service.validate_batch(rows, tip="stok")

            if progress.is_cancelled():
                progress.fail("İşlem kullanıcı tarafından iptal edildi.")
                return

            if not valid_rows:
                progress.fail("\\n".join(val_errors[:10]))
                return

            # Kayıt ekleme döngüsü (Limitli)
            res = getattr(self.app, "_license_result", None)
            max_s = -1
            if res:
                max_s = res.ozellikler.get("max_parca", -1)

            progress.set_progress(60, 100, tr("csv_ekleniyor", n=len(valid_rows)))
            
            eklenen = 0
            atlanan = 0
            for k, row in enumerate(valid_rows):
                if progress.is_cancelled():
                    progress.fail(tr("csv_iptal"))
                    return

                if max_s > 0 and len(self.app.data["stok"]) >= max_s:
                    atlanan = len(valid_rows) - k
                    break

                self.app.data["stok"].append(row)
                eklenen += 1
                if k % 10 == 0:
                    progress.set_progress(60 + int((k / len(valid_rows)) * 30), 100,
                                        f"{k}/{len(valid_rows)} kayıt eklendi...")

            progress.set_progress(100, 100, tr("csv_tamamlandi"))
            summary = tr("csv_basarili_mesaj", n=eklenen)
            if atlanan > 0:
                summary += f"\\n\\nLisans sınırınız ({max_s}) nedeniyle {atlanan} kayıt atlandı."
            if val_errors:
                summary += f"\\n" + tr("csv_hata_mesaj", n=len(val_errors))

            progress.finish(summary, val_errors[:20] if val_errors else None)
            self.refresh()
            toast(self, tr("n_kayit_eklendi", n=eklenen), "success")

        except Exception as e:
            progress.fail(f"Beklenmeyen hata:\\n{str(e)}")

    def stok_dosyasi_ac(self):
        if not os.path.exists(STOK_EXCEL_FILE):
            if QMessageBox.question(self, tr("msg_dosya_yok"),
                    tr("msg_dosya_yok_ac")
                    ) == QMessageBox.StandardButton.Yes:
                self.excel_export()
            else: return
        try:
            os.startfile(STOK_EXCEL_FILE)
        except Exception as e:
            QMessageBox.critical(self, tr("msg_hata"),
                tr("msg_dosya_acilamadi", e=e, yol=STOK_EXCEL_FILE))

    # --- DRAG & DROP EVENTS ---
    def resizeEvent(self, event):
        super().resizeEvent(event)
        if hasattr(self, 'drop_overlay'):
            self.drop_overlay.setGeometry(self.rect())

    def dragEnterEvent(self, event):
        # Sürükle-bırak sadece Pro sürümünde aktif
        if not check_feature(self, self.app, "drag_drop"):
            event.ignore()
            return

        if event.mimeData().hasUrls():
            urls = event.mimeData().urls()
            if urls:
                path = urls[0].toLocalFile().lower()
                if path.endswith('.xlsx') or path.endswith('.csv'):
                    event.acceptProposedAction()
                    self.drop_overlay.raise_()
                    self.drop_overlay.show()
                    return
        event.ignore()

    def dragLeaveEvent(self, event):
        if hasattr(self, 'drop_overlay'):
            self.drop_overlay.hide()

    def dropEvent(self, event):
        if hasattr(self, 'drop_overlay'):
            self.drop_overlay.hide()
        
        # Sürükle-bırak kontrolü
        if not check_feature(self, self.app, "drag_drop"):
            return

        urls = event.mimeData().urls()
        if urls:
            path = urls[0].toLocalFile()
            if path.lower().endswith('.xlsx'):
                self._process_excel(path)
            elif path.lower().endswith('.csv'):
                self._process_csv(path)

""".splitlines(keepends=True))
    
    if i == 543: # This corresponds to `class _StokEkleDlg(QDialog):` line in the original file
        skip = False
        
    if not skip:
        new_lines.append(line)

with open(filepath, "w", encoding="utf-8") as f:
    f.writelines(new_lines)

print("Done")
