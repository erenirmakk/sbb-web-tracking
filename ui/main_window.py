import csv
import io
import math
import shutil
import webbrowser
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional
from urllib.parse import urlparse

from PyQt6.QtCore import QPointF, QRectF, QSize, Qt, QTimer, pyqtSignal
from PyQt6.QtGui import (
    QAction,
    QColor,
    QCursor,
    QFont,
    QIcon,
    QImage,
    QPageLayout,
    QPainter,
    QPen,
    QPixmap,
    QTextDocument,
)
from PyQt6.QtPrintSupport import QPrinter
from PyQt6.QtWidgets import (
    QAbstractItemView,
    QApplication,
    QCheckBox,
    QComboBox,
    QDialog,
    QFileDialog,
    QFormLayout,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMenu,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QSystemTrayIcon,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from core.history import GecmisYoneticisi, sure_formatla
from core.loader import siteleri_yukle
from core.models import (
    KontrolSonucu,
    SiteDurumu,
    SiteKaydi,
    http_kodu_kisa_metin,
    http_kodu_tam_metin,
)
from ui.styles import ACIK_TEMA, KOYU_TEMA
from ui.worker import TaramaIscisi

DESTEKLENEN_RESIMLER = {".png", ".jpg", ".jpeg", ".webp", ".ico", ".bmp"}


def resim_yukle(dosya_yolu: Optional[Path]) -> QPixmap:
    """PNG, JPG, ICO ve WEBP dahil tüm görselleri güvenle QPixmap olarak yükler."""
    if not dosya_yolu or not dosya_yolu.exists():
        return QPixmap()

    if dosya_yolu.suffix.lower() != ".webp":
        pm = QPixmap(str(dosya_yolu))
        if not pm.isNull():
            return pm

    try:
        from PIL import Image

        tampon = io.BytesIO()
        with Image.open(dosya_yolu) as img:
            img.convert("RGBA").save(tampon, format="PNG")
        pm = QPixmap()
        if pm.loadFromData(tampon.getvalue(), "PNG"):
            return pm
    except Exception:
        pass

    return QPixmap(str(dosya_yolu))


def ikon_olustur(ad: str, renk: str = "#FFFFFF", boyut: int = 16) -> QIcon:
    """Harici dosya gerektirmeyen net vektör ikonlar üretir."""
    goruntu = QImage(boyut * 2, boyut * 2, QImage.Format.Format_ARGB32_Premultiplied)
    goruntu.fill(Qt.GlobalColor.transparent)

    p = QPainter(goruntu)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.scale((boyut * 2) / 24.0, (boyut * 2) / 24.0)

    kalem = QPen(
        QColor(renk),
        2.1,
        Qt.PenStyle.SolidLine,
        Qt.PenCapStyle.RoundCap,
        Qt.PenJoinStyle.RoundJoin,
    )
    p.setPen(kalem)
    p.setBrush(Qt.BrushStyle.NoBrush)

    if ad == "tepsi":
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor("#0B2545"))
        p.drawRoundedRect(QRectF(2.0, 2.0, 20.0, 20.0), 5.0, 5.0)
        p.setPen(QPen(QColor("#38BDF8"), 2.0, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawEllipse(QPointF(12.0, 12.0), 6.2, 6.2)
        p.drawLine(QPointF(12.0, 12.0), QPointF(16.2, 7.8))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor("#22C55E"))
        p.drawEllipse(QPointF(12.0, 12.0), 2.1, 2.1)
    elif ad == "tara":
        p.drawArc(QRectF(4.0, 4.0, 16.0, 16.0), 40 * 16, 285 * 16)
        p.drawLine(QPointF(16.5, 4.2), QPointF(20.0, 4.2))
        p.drawLine(QPointF(20.0, 4.2), QPointF(20.0, 8.0))
    elif ad == "ay":
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(renk))
        p.drawEllipse(QPointF(12.0, 12.0), 7.5, 7.5)
        p.setCompositionMode(QPainter.CompositionMode.CompositionMode_Clear)
        p.drawEllipse(QPointF(15.2, 9.2), 6.2, 6.2)
    elif ad == "gunes":
        p.drawEllipse(QPointF(12.0, 12.0), 4.2, 4.2)
        for aci in range(0, 360, 45):
            rad = math.radians(aci)
            x1, y1 = 12.0 + math.cos(rad) * 7.2, 12.0 + math.sin(rad) * 7.2
            x2, y2 = 12.0 + math.cos(rad) * 9.8, 12.0 + math.sin(rad) * 9.8
            p.drawLine(QPointF(x1, y1), QPointF(x2, y2))
    elif ad == "ekle":
        p.drawLine(QPointF(12.0, 5.0), QPointF(12.0, 19.0))
        p.drawLine(QPointF(5.0, 12.0), QPointF(19.0, 12.0))
    elif ad == "rapor":
        p.drawRoundedRect(QRectF(5.0, 3.5, 14.0, 17.0), 2.0, 2.0)
        p.drawLine(QPointF(8.5, 8.5), QPointF(15.5, 8.5))
        p.drawLine(QPointF(8.5, 12.0), QPointF(15.5, 12.0))
        p.drawLine(QPointF(8.5, 15.5), QPointF(12.5, 15.5))
    elif ad == "gecmis":
        p.drawArc(QRectF(4.5, 4.5, 15.0, 15.0), 30 * 16, 300 * 16)
        p.drawLine(QPointF(4.5, 5.0), QPointF(4.5, 9.5))
        p.drawLine(QPointF(4.5, 9.5), QPointF(9.0, 9.5))
        p.drawLine(QPointF(12.0, 8.0), QPointF(12.0, 12.2))
        p.drawLine(QPointF(12.0, 12.2), QPointF(15.2, 14.0))
    elif ad == "ac":
        p.drawLine(QPointF(14.0, 4.0), QPointF(20.0, 4.0))
        p.drawLine(QPointF(20.0, 4.0), QPointF(20.0, 10.0))
        p.drawLine(QPointF(11.0, 13.0), QPointF(20.0, 4.0))
        p.drawLine(QPointF(10.0, 5.0), QPointF(5.0, 5.0))
        p.drawLine(QPointF(5.0, 5.0), QPointF(5.0, 19.0))
        p.drawLine(QPointF(5.0, 19.0), QPointF(19.0, 19.0))
        p.drawLine(QPointF(19.0, 19.0), QPointF(19.0, 14.0))
    elif ad == "duzenle":
        p.drawLine(QPointF(4.5, 19.5), QPointF(8.5, 18.5))
        p.drawLine(QPointF(8.5, 18.5), QPointF(19.0, 8.0))
        p.drawLine(QPointF(19.0, 8.0), QPointF(16.0, 5.0))
        p.drawLine(QPointF(16.0, 5.0), QPointF(5.5, 15.5))
        p.drawLine(QPointF(5.5, 15.5), QPointF(4.5, 19.5))
    elif ad == "sil":
        p.drawLine(QPointF(4.0, 6.5), QPointF(20.0, 6.5))
        p.drawLine(QPointF(9.0, 6.5), QPointF(9.5, 4.0))
        p.drawLine(QPointF(9.5, 4.0), QPointF(14.5, 4.0))
        p.drawLine(QPointF(14.5, 4.0), QPointF(15.0, 6.5))
        p.drawRoundedRect(QRectF(6.5, 6.5, 11.0, 13.5), 1.5, 1.5)
        p.drawLine(QPointF(10.0, 10.5), QPointF(10.0, 16.5))
        p.drawLine(QPointF(14.0, 10.5), QPointF(14.0, 16.5))
    elif ad == "logo":
        p.drawRoundedRect(QRectF(3.5, 4.5, 17.0, 15.0), 2.5, 2.5)
        p.drawEllipse(QPointF(8.5, 9.2), 1.6, 1.6)
        p.drawLine(QPointF(5.0, 17.5), QPointF(10.0, 12.5))
        p.drawLine(QPointF(10.0, 12.5), QPointF(13.5, 15.5))
        p.drawLine(QPointF(13.5, 15.5), QPointF(16.2, 12.8))
        p.drawLine(QPointF(16.2, 12.8), QPointF(19.0, 16.5))
    elif ad == "kopyala":
        p.drawRoundedRect(QRectF(9.0, 9.0, 11.0, 11.0), 2.0, 2.0)
        p.drawLine(QPointF(6.0, 15.0), QPointF(5.0, 15.0))
        p.drawLine(QPointF(5.0, 15.0), QPointF(5.0, 5.0))
        p.drawLine(QPointF(5.0, 5.0), QPointF(15.0, 5.0))
        p.drawLine(QPointF(15.0, 5.0), QPointF(15.0, 6.0))
    elif ad == "detay":
        p.drawEllipse(QPointF(12.0, 12.0), 8.5, 8.5)
        p.drawLine(QPointF(12.0, 11.0), QPointF(12.0, 16.5))
        p.drawPoint(QPointF(12.0, 7.8))
    elif ad == "saat":
        p.drawEllipse(QPointF(12.0, 12.0), 8.5, 8.5)
        p.drawLine(QPointF(12.0, 7.0), QPointF(12.0, 12.0))
        p.drawLine(QPointF(12.0, 12.0), QPointF(15.8, 14.0))
    elif ad == "kurum":
        p.drawRoundedRect(QRectF(4.5, 5.0, 15.0, 14.5), 2.0, 2.0)
        p.drawLine(QPointF(9.0, 9.0), QPointF(9.0, 10.5))
        p.drawLine(QPointF(15.0, 9.0), QPointF(15.0, 10.5))
        p.drawLine(QPointF(9.0, 13.5), QPointF(9.0, 15.0))
        p.drawLine(QPointF(15.0, 13.5), QPointF(15.0, 15.0))
        p.drawLine(QPointF(12.0, 19.5), QPointF(12.0, 16.5))
    elif ad == "panel":
        p.drawRoundedRect(QRectF(4.0, 5.0, 16.0, 14.0), 2.2, 2.2)
        p.drawLine(QPointF(4.0, 9.5), QPointF(20.0, 9.5))
    elif ad == "cikis":
        p.drawLine(QPointF(10.0, 5.0), QPointF(5.5, 5.0))
        p.drawLine(QPointF(5.5, 5.0), QPointF(5.5, 19.0))
        p.drawLine(QPointF(5.5, 19.0), QPointF(10.0, 19.0))
        p.drawLine(QPointF(10.5, 12.0), QPointF(19.0, 12.0))
        p.drawLine(QPointF(15.5, 8.5), QPointF(19.0, 12.0))
        p.drawLine(QPointF(15.5, 15.5), QPointF(19.0, 12.0))

    p.end()
    return QIcon(QPixmap.fromImage(goruntu))


def monogram_olustur(metin: str, boyut: int = 24) -> QPixmap:
    """Favicon yoksa kurum baş harflerinden temiz kurumsal rozet üretir."""
    kelimeler = [k for k in metin.replace("(", "").split() if k]
    harfler = (kelimeler[0][0] + (kelimeler[1][0] if len(kelimeler) > 1 else "")).upper() if kelimeler else "WB"

    pixmap = QPixmap(boyut, boyut)
    pixmap.fill(Qt.GlobalColor.transparent)

    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setBrush(QColor("#1B4965"))
    painter.setPen(Qt.PenStyle.NoPen)
    painter.drawRoundedRect(0, 0, boyut, boyut, 5, 5)

    painter.setPen(QColor("#FFFFFF"))
    font = QFont("DejaVu Sans", 8, QFont.Weight.Bold)
    painter.setFont(font)
    painter.drawText(pixmap.rect(), Qt.AlignmentFlag.AlignCenter, harfler)
    painter.end()
    return pixmap


class SuruklenebilirTablo(QTableWidget):
    """Satırların basılı tutulup sürüklenerek yeniden sıralanmasını ve kenarlarda otomatik kaymasını sağlar."""

    satir_tasindi = pyqtSignal(int, int)

    def __init__(self, satir_sayisi: int, sutun_sayisi: int, parent=None):
        super().__init__(satir_sayisi, sutun_sayisi, parent)
        self.setDragEnabled(True)
        self.setAcceptDrops(True)
        self.viewport().setAcceptDrops(True)
        self.setDragDropOverwriteMode(False)
        self.setDropIndicatorShown(True)
        self.setAutoScroll(True)
        self.setAutoScrollMargin(48)
        self.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.setDragDropMode(QAbstractItemView.DragDropMode.InternalMove)

        self._kaydirma_timer = QTimer(self)
        self._kaydirma_timer.setInterval(45)
        self._kaydirma_timer.timeout.connect(self._kenar_kaydir)

    def _kenar_kaydir(self):
        if not (QApplication.mouseButtons() & Qt.MouseButton.LeftButton):
            self._kaydirma_timer.stop()
            return

        konum = self.viewport().mapFromGlobal(QCursor.pos())
        y = konum.y()
        yukseklik = self.viewport().height()
        kaydirma = self.verticalScrollBar()

        if y < 44:
            adim = 2 if y < 12 else 1
            kaydirma.setValue(max(kaydirma.minimum(), kaydirma.value() - adim))
            self.viewport().update()
        elif y > yukseklik - 44:
            adim = 2 if y > yukseklik - 12 else 1
            kaydirma.setValue(min(kaydirma.maximum(), kaydirma.value() + adim))
            self.viewport().update()

    def dragEnterEvent(self, event):
        if event.source() == self:
            if not self._kaydirma_timer.isActive():
                self._kaydirma_timer.start()
            event.acceptProposedAction()
        else:
            super().dragEnterEvent(event)

    def dragMoveEvent(self, event):
        if event.source() == self:
            if not self._kaydirma_timer.isActive():
                self._kaydirma_timer.start()
            super().dragMoveEvent(event)
            event.acceptProposedAction()
        else:
            super().dragMoveEvent(event)

    def dropEvent(self, event):
        self._kaydirma_timer.stop()
        if event.source() != self:
            super().dropEvent(event)
            return

        secili_satirlar = self.selectionModel().selectedRows()
        kaynak_satir = secili_satirlar[0].row() if secili_satirlar else self.currentRow()
        if kaynak_satir < 0:
            event.ignore()
            return

        konum = event.position().toPoint()
        hedef_indeks = self.indexAt(konum)
        hedef_satir = hedef_indeks.row()
        gosterge = self.dropIndicatorPosition()

        if hedef_satir < 0:
            yeni_indeks = 0 if konum.y() <= 0 else self.rowCount() - 1
        elif gosterge == QAbstractItemView.DropIndicatorPosition.OnItem:
            yeni_indeks = hedef_satir
        elif gosterge == QAbstractItemView.DropIndicatorPosition.AboveItem:
            yeni_indeks = hedef_satir - 1 if kaynak_satir < hedef_satir else hedef_satir
        elif gosterge == QAbstractItemView.DropIndicatorPosition.BelowItem:
            ekleme_yeri = hedef_satir + 1
            yeni_indeks = ekleme_yeri - 1 if kaynak_satir < ekleme_yeri else ekleme_yeri
        else:
            yeni_indeks = self.rowCount() - 1

        yeni_indeks = max(0, min(self.rowCount() - 1, yeni_indeks))

        event.setDropAction(Qt.DropAction.IgnoreAction)
        event.accept()

        if yeni_indeks != kaynak_satir:
            self.satir_tasindi.emit(kaynak_satir, yeni_indeks)


class KpiKarti(QFrame):
    tiklandi = pyqtSignal(str)

    def __init__(self, baslik: str, filtre_anahtari: str, vurgu_rengi: str = "#0F294A"):
        super().__init__()
        self.setObjectName("KpiKart")
        self.filtre_anahtari = filtre_anahtari
        self.setCursor(Qt.CursorShape.PointingHandCursor)

        duzen = QVBoxLayout(self)
        duzen.setContentsMargins(14, 10, 14, 10)
        duzen.setSpacing(4)

        self.baslik_lbl = QLabel(baslik)
        self.baslik_lbl.setObjectName("KpiBaslik")

        self.deger_lbl = QLabel("-")
        self.deger_lbl.setObjectName("KpiDeger")
        self.deger_lbl.setStyleSheet(f"color: {vurgu_rengi};")

        duzen.addWidget(self.baslik_lbl)
        duzen.addWidget(self.deger_lbl)

    def deger_ata(self, metin: str):
        self.deger_lbl.setText(metin)

    def mousePressEvent(self, event):
        if self.filtre_anahtari:
            self.tiklandi.emit(self.filtre_anahtari)
        super().mousePressEvent(event)


class SiteFormPenceresi(QDialog):
    """Yeni web sitesi eklemek veya mevcut kaydı düzenlemek için modal form."""

    def __init__(self, site: Optional[SiteKaydi] = None, parent=None):
        super().__init__(parent)
        self.duzenleme_modu = site is not None
        self.setWindowTitle("Web Sitesini Düzenle" if self.duzenleme_modu else "Yeni Web Sitesi Ekle")
        self.setMinimumWidth(460)

        duzen = QVBoxLayout(self)
        duzen.setSpacing(14)
        duzen.setContentsMargins(20, 18, 20, 18)

        form = QFormLayout()
        form.setSpacing(10)

        self.ad_input = QLineEdit(site.kurum_adi if site else "")
        self.ad_input.setPlaceholderText("Örn: Samsun Büyükşehir Belediyesi")

        self.url_input = QLineEdit(site.url if site else "")
        self.url_input.setPlaceholderText("Örn: https://www.samsun.bel.tr")

        self.tur_combo = QComboBox()
        self.tur_combo.addItems(["Ana Web Sitesi", "Alt Alan Adı (Subdomain)"])
        if site and site.tur:
            indeks = self.tur_combo.findText(site.tur)
            if indeks >= 0:
                self.tur_combo.setCurrentIndex(indeks)
            elif "Alt" in site.tur:
                self.tur_combo.setCurrentIndex(1)

        self.resmi_combo = QComboBox()
        self.resmi_combo.setEditable(True)
        self.resmi_combo.addItems(["Evet", "Hayır", "Evet (Ana Site)"])
        if site and site.resmi_listede:
            indeks = self.resmi_combo.findText(site.resmi_listede)
            if indeks >= 0:
                self.resmi_combo.setCurrentIndex(indeks)
            else:
                self.resmi_combo.setCurrentText(site.resmi_listede)
        else:
            self.resmi_combo.setCurrentText("Evet")

        self.aciklama_input = QLineEdit(site.aciklama if site else "")
        self.aciklama_input.setPlaceholderText("İsteğe bağlı kısa açıklama")

        form.addRow("<b>Kurum / Platform:</b>", self.ad_input)
        form.addRow("<b>Web Adresi (URL):</b>", self.url_input)
        form.addRow("<b>Kategori / Tür:</b>", self.tur_combo)
        form.addRow("<b>Resmi Listede:</b>", self.resmi_combo)
        form.addRow("<b>Açıklama:</b>", self.aciklama_input)
        duzen.addLayout(form)

        self.hemen_tara_chk = QCheckBox("Kaydettikten sonra bu siteyi hemen tara")
        self.hemen_tara_chk.setChecked(True)
        duzen.addWidget(self.hemen_tara_chk)

        buton_satiri = QHBoxLayout()
        buton_satiri.addStretch()

        iptal_btn = QPushButton("İptal")
        iptal_btn.clicked.connect(self.reject)

        kaydet_btn = QPushButton("Güncelle" if self.duzenleme_modu else "Listeye Ekle")
        kaydet_btn.setObjectName("DialogAnaButon")
        kaydet_btn.clicked.connect(self._dogrula_ve_kabul)

        buton_satiri.addWidget(iptal_btn)
        buton_satiri.addWidget(kaydet_btn)
        duzen.addLayout(buton_satiri)

    def _dogrula_ve_kabul(self):
        ad = self.ad_input.text().strip()
        url = self.url_input.text().strip()

        if not ad:
            QMessageBox.warning(self, "Eksik Bilgi", "Lütfen kurum veya platform adını girin.")
            self.ad_input.setFocus()
            return
        if not url:
            QMessageBox.warning(self, "Eksik Bilgi", "Lütfen geçerli bir web adresi (URL) girin.")
            self.url_input.setFocus()
            return

        if "://" not in url:
            url = f"https://{url}"
            self.url_input.setText(url)

        parsed = urlparse(url)
        if not parsed.netloc or "." not in parsed.netloc:
            QMessageBox.warning(self, "Geçersiz URL", "Lütfen geçerli bir alan adı girin (örn: https://samsun.bel.tr).")
            self.url_input.setFocus()
            return

        self.accept()

    def site_verisi(self) -> SiteKaydi:
        return SiteKaydi(
            kurum_adi=self.ad_input.text().strip(),
            url=self.url_input.text().strip(),
            tur=self.tur_combo.currentText(),
            resmi_listede=self.resmi_combo.currentText().strip() or "Hayır",
            aciklama=self.aciklama_input.text().strip(),
        )


class DetayPenceresi(QDialog):
    def __init__(self, sonuc: KontrolSonucu, parent=None):
        super().__init__(parent)
        self.setWindowTitle(f"Platform Detayı — {sonuc.site.kurum_adi}")
        self.setMinimumWidth(520)

        duzen = QVBoxLayout(self)
        duzen.setContentsMargins(20, 18, 20, 18)
        form = QFormLayout()
        form.setSpacing(10)

        def satir_ekle(etiket: str, deger: str):
            lbl = QLabel(deger or "-")
            lbl.setWordWrap(True)
            lbl.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
            form.addRow(f"<b>{etiket}:</b>", lbl)

        satir_ekle("Kurum / Platform", sonuc.site.kurum_adi)
        satir_ekle("Kategori / Tür", sonuc.site.tur)
        satir_ekle("Resmi Listede", sonuc.site.resmi_listede)
        satir_ekle("Kayıtlı URL", sonuc.site.url)
        satir_ekle("Yönlenen Son URL", sonuc.son_url)
        satir_ekle("Durum", sonuc.durum.value)
        satir_ekle("HTTP Kodu", http_kodu_tam_metin(sonuc.http_kodu))
        satir_ekle("Açıklama / Hata", sonuc.hata_mesaji)
        satir_ekle("Yanıt Süresi", f"{sonuc.yanit_suresi_ms} ms" if sonuc.yanit_suresi_ms is not None else "-")
        satir_ekle(
            "SSL Sertifikası",
            f"{sonuc.ssl_kalan_gun} gün kaldı ({sonuc.ssl_notu})"
            if sonuc.ssl_kalan_gun is not None
            else (sonuc.ssl_notu or "-"),
        )
        satir_ekle("Sayfa Başlığı (<title>)", sonuc.sayfa_basligi)
        satir_ekle("Kurum Açıklaması", sonuc.site.aciklama)
        satir_ekle("Son Kontrol", sonuc.kontrol_zamani.strftime("%d.%m.%Y %H:%M:%S"))

        duzen.addLayout(form)

        buton_satiri = QHBoxLayout()
        ac_btn = QPushButton("Tarayıcıda Aç")
        ac_btn.setObjectName("DialogAnaButon")
        ac_btn.clicked.connect(lambda: webbrowser.open(sonuc.site.url))
        kapat_btn = QPushButton("Kapat")
        kapat_btn.clicked.connect(self.accept)
        buton_satiri.addStretch()
        buton_satiri.addWidget(ac_btn)
        buton_satiri.addWidget(kapat_btn)
        duzen.addLayout(buton_satiri)


class GecmisPenceresi(QDialog):
    """Kaydedilmiş kesinti ve erişim olaylarını listeleyen geçmiş penceresi."""

    def __init__(self, gecmis_yoneticisi: GecmisYoneticisi, parent=None):
        super().__init__(parent)
        self.gecmis_yoneticisi = gecmis_yoneticisi
        self.kayitlar: List[Dict] = []

        self.setWindowTitle("Kesinti ve Erişim Geçmişi")
        self.resize(960, 560)

        duzen = QVBoxLayout(self)
        duzen.setContentsMargins(18, 16, 18, 16)
        duzen.setSpacing(12)

        ust_satir = QHBoxLayout()
        self.sadece_kesinti_chk = QCheckBox("Yalnızca kesinti kayıtlarını göster")
        self.sadece_kesinti_chk.toggled.connect(self._listeyi_yenile)

        self.ozet_lbl = QLabel("")
        ust_satir.addWidget(self.sadece_kesinti_chk)
        ust_satir.addStretch()
        ust_satir.addWidget(self.ozet_lbl)
        duzen.addLayout(ust_satir)

        self.tablo = QTableWidget(0, 5)
        self.tablo.setHorizontalHeaderLabels(
            ["Tarih / Saat", "Kurum / Platform", "Olay", "Kesinti Süresi", "Açıklama / Hata"]
        )
        self.tablo.verticalHeader().setVisible(False)
        self.tablo.setAlternatingRowColors(True)
        self.tablo.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.tablo.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)

        baslik = self.tablo.horizontalHeader()
        baslik.setSectionResizeMode(0, QHeaderView.ResizeMode.Fixed)
        baslik.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        baslik.setSectionResizeMode(2, QHeaderView.ResizeMode.Fixed)
        baslik.setSectionResizeMode(3, QHeaderView.ResizeMode.Fixed)
        baslik.setSectionResizeMode(4, QHeaderView.ResizeMode.Stretch)

        self.tablo.setColumnWidth(0, 150)
        self.tablo.setColumnWidth(2, 145)
        self.tablo.setColumnWidth(3, 120)

        duzen.addWidget(self.tablo)

        alt_satir = QHBoxLayout()
        temizle_btn = QPushButton("Geçmişi Temizle")
        temizle_btn.clicked.connect(self._gecmis_temizle)

        csv_btn = QPushButton("CSV Olarak Aktar")
        csv_btn.clicked.connect(self._csv_aktar)

        kapat_btn = QPushButton("Kapat")
        kapat_btn.setObjectName("DialogAnaButon")
        kapat_btn.clicked.connect(self.accept)

        alt_satir.addWidget(temizle_btn)
        alt_satir.addWidget(csv_btn)
        alt_satir.addStretch()
        alt_satir.addWidget(kapat_btn)
        duzen.addLayout(alt_satir)

        self._listeyi_yenile()

    def _listeyi_yenile(self):
        self.kayitlar = self.gecmis_yoneticisi.kayitlari_getir(
            limit=500,
            sadece_kesintiler=self.sadece_kesinti_chk.isChecked(),
        )
        self.tablo.setRowCount(len(self.kayitlar))

        for satir, k in enumerate(self.kayitlar):
            self.tablo.setRowHeight(satir, 36)
            try:
                tarih_str = datetime.fromisoformat(k["baslangic_zamani"]).strftime("%d.%m.%Y %H:%M:%S")
            except Exception:
                tarih_str = k["baslangic_zamani"]

            tarih_item = QTableWidgetItem(tarih_str)
            tarih_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self.tablo.setItem(satir, 0, tarih_item)

            kurum_item = QTableWidgetItem(f"{k['kurum_adi']}  ({k['url']})")
            self.tablo.setItem(satir, 1, kurum_item)

            olay = k["olay_turu"]
            olay_item = QTableWidgetItem(olay)
            olay_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            font = olay_item.font()
            font.setBold(True)
            olay_item.setFont(font)
            if olay == "KESİNTİ":
                olay_item.setForeground(QColor("#DC2626"))
            elif olay == "ERİŞİM SAĞLANDI":
                olay_item.setForeground(QColor("#16A34A"))
            else:
                olay_item.setForeground(QColor("#D97706"))
            self.tablo.setItem(satir, 2, olay_item)

            if olay == "KESİNTİ" and k["bitis_zamani"] is None:
                sure_str = "Devam Ediyor"
            else:
                sure_str = sure_formatla(k["sure_saniye"])
            sure_item = QTableWidgetItem(sure_str)
            sure_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self.tablo.setItem(satir, 3, sure_item)

            detay_item = QTableWidgetItem(k["detay"] or "-")
            self.tablo.setItem(satir, 4, detay_item)

        self.ozet_lbl.setText(f"Toplam {len(self.kayitlar)} kayıt listeleniyor")

    def _csv_aktar(self):
        if not self.kayitlar:
            QMessageBox.information(self, "Kayıt Yok", "Dışa aktarılacak geçmiş kaydı bulunmuyor.")
            return

        varsayilan_ad = f"SBB_Kesinti_Gecmisi_{datetime.now().strftime('%Y%m%d_%H%M')}.csv"
        yol, _ = QFileDialog.getSaveFileName(
            self,
            "Geçmişi CSV Olarak Kaydet",
            str(Path.home() / varsayilan_ad),
            "CSV Dosyası (*.csv)",
        )
        if not yol:
            return

        self.gecmis_yoneticisi.gecmis_csv_aktar(Path(yol), self.kayitlar)
        QMessageBox.information(self, "Aktarım Tamamlandı", f"Kesinti geçmişi kaydedildi:\n{yol}")

    def _gecmis_temizle(self):
        if not self.kayitlar:
            return
        cevap = QMessageBox.question(
            self,
            "Geçmişi Temizle",
            "Kaydedilmiş tüm kesinti ve erişim geçmişi kalıcı olarak silinecek. Emin misiniz?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if cevap == QMessageBox.StandardButton.Yes:
            self.gecmis_yoneticisi.gecmisi_temizle()
            self._listeyi_yenile()


class AnaPencere(QMainWindow):
    def __init__(self, csv_yolu: Path, ikon_klasoru: Path):
        super().__init__()
        self.csv_yolu = csv_yolu
        self.ikon_klasoru = ikon_klasoru
        self.koyu_mod = False
        self.bildirimler_aktif = True
        self._tamamen_cikis = False
        self._ilk_tarama_yapildi = False
        self._tepsi_bilgisi_gosterildi = False

        self.gecmis_yoneticisi = GecmisYoneticisi(self.csv_yolu.parent / "kesinti_gecmisi.db")

        self.ozel_logo_klasoru = Path(__file__).resolve().parent.parent / "assets" / "ozel_logolar"
        self.ozel_logo_klasoru.mkdir(parents=True, exist_ok=True)

        self.siteler: List[SiteKaydi] = siteleri_yukle(csv_yolu)
        self.satir_haritasi: Dict[str, int] = {s.url: i for i, s in enumerate(self.siteler)}
        self.sonuclar: Dict[str, KontrolSonucu] = {}
        self.ikon_haritasi: Dict[str, Path] = {}
        self.aktif_isci: Optional[TaramaIscisi] = None
        self.tamamlanan_sayisi = 0

        self.setWindowTitle("Samsun Büyükşehir Belediyesi — Kurumsal Web İzleme Paneli")
        self.resize(1340, 760)

        self._arayuz_kur()
        self._sistem_tepsisi_kur()
        self._tablo_doldur()
        self._tema_uygula()

        self._saati_guncelle()
        self.saat_zamanlayici = QTimer(self)
        self.saat_zamanlayici.timeout.connect(self._saati_guncelle)
        self.saat_zamanlayici.start(1000)

        self.oto_zamanlayici = QTimer(self)
        self.oto_zamanlayici.timeout.connect(lambda: self.taramayi_baslat(ikon_indir=False))

        QTimer.singleShot(300, lambda: self.taramayi_baslat(ikon_indir=True))

    # --- Raporlama ve Kesinti Geçmişi ---

    def _gecmis_penceresi_ac(self):
        pencere = GecmisPenceresi(self.gecmis_yoneticisi, self)
        pencere.exec()

    def _rapor_disa_aktar(self):
        zaman_etiketi = datetime.now().strftime("%Y%m%d_%H%M")
        varsayilan_yol = Path.home() / f"SBB_Web_Izleme_Raporu_{zaman_etiketi}.pdf"

        dosya_yolu, secilen_filtre = QFileDialog.getSaveFileName(
            self,
            "Kurumsal Durum Raporu Oluştur",
            str(varsayilan_yol),
            "Kurumsal PDF Raporu (*.pdf);;Excel Uyumlu CSV (*.csv)",
        )
        if not dosya_yolu:
            return

        hedef = Path(dosya_yolu)
        if not hedef.suffix:
            hedef = hedef.with_suffix(".csv" if "CSV" in secilen_filtre else ".pdf")

        try:
            if hedef.suffix.lower() == ".csv":
                self.gecmis_yoneticisi.anlik_csv_rapor_olustur(hedef, self.siteler, self.sonuclar)
            else:
                html_icerik = self.gecmis_yoneticisi.anlik_html_rapor_olustur(self.siteler, self.sonuclar)
                yazici = QPrinter(QPrinter.PrinterMode.HighResolution)
                yazici.setOutputFormat(QPrinter.OutputFormat.PdfFormat)
                yazici.setOutputFileName(str(hedef))
                yazici.setPageOrientation(QPageLayout.Orientation.Landscape)

                belge = QTextDocument()
                belge.setHtml(html_icerik)
                belge.print(yazici)

            self.durum_lbl.setText(f"Rapor kaydedildi: {hedef.name}")
            cevap = QMessageBox.question(
                self,
                "Rapor Oluşturuldu",
                f"Rapor başarıyla kaydedildi:\n<b>{hedef}</b>\n\nDosyayı şimdi açmak ister misiniz?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.Yes,
            )
            if cevap == QMessageBox.StandardButton.Yes:
                webbrowser.open(hedef.as_uri())
        except Exception as e:
            QMessageBox.warning(self, "Rapor Hatası", f"Rapor oluşturulurken hata oluştu:\n{e}")

    # --- Sistem Tepsisi ve Bildirimler ---

    def _tepsi_ikonu_olustur(self) -> QIcon:
        logo_yolu = self._sbb_logosu_bul()
        if logo_yolu:
            pm = resim_yukle(logo_yolu)
            if not pm.isNull():
                return QIcon(
                    pm.scaled(64, 64, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
                )
        return ikon_olustur("tepsi", "#FFFFFF", 32)

    def _sistem_tepsisi_kur(self):
        uygulama_ikonu = self._tepsi_ikonu_olustur()
        self.setWindowIcon(uygulama_ikonu)

        self.tepsi_ikonu: Optional[QSystemTrayIcon] = None
        if not QSystemTrayIcon.isSystemTrayAvailable():
            return

        uygulama = QApplication.instance()
        if uygulama:
            uygulama.setQuitOnLastWindowClosed(False)

        self.tepsi_ikonu = QSystemTrayIcon(uygulama_ikonu, self)
        self.tepsi_ikonu.setToolTip("SBB Kurumsal Web İzleme Paneli")

        tepsi_menu = QMenu(self)

        goster_aksiyon = QAction(ikon_olustur("panel", "#2563EB", 15), "Paneli Göster", self)
        goster_aksiyon.triggered.connect(self._pencereyi_one_getir)

        tara_aksiyon = QAction(ikon_olustur("tara", "#0F766E", 15), "Tümünü Şimdi Tara", self)
        tara_aksiyon.triggered.connect(lambda: self.taramayi_baslat(ikon_indir=False))

        gecmis_aksiyon = QAction(ikon_olustur("gecmis", "#475569", 15), "Kesinti Geçmişi", self)
        gecmis_aksiyon.triggered.connect(self._gecmis_penceresi_ac)

        self.tepsi_bildirim_aksiyon = QAction("Kesinti Bildirimleri", self)
        self.tepsi_bildirim_aksiyon.setCheckable(True)
        self.tepsi_bildirim_aksiyon.setChecked(True)
        self.tepsi_bildirim_aksiyon.toggled.connect(self._bildirim_durumu_degisti)

        cikis_aksiyon = QAction(ikon_olustur("cikis", "#DC2626", 15), "Uygulamadan Çık", self)
        cikis_aksiyon.triggered.connect(self._uygulamadan_cik)

        tepsi_menu.addAction(goster_aksiyon)
        tepsi_menu.addAction(tara_aksiyon)
        tepsi_menu.addAction(gecmis_aksiyon)
        tepsi_menu.addSeparator()
        tepsi_menu.addAction(self.tepsi_bildirim_aksiyon)
        tepsi_menu.addSeparator()
        tepsi_menu.addAction(cikis_aksiyon)

        self.tepsi_ikonu.setContextMenu(tepsi_menu)
        self.tepsi_ikonu.activated.connect(self._tepsi_tiklandi)
        self.tepsi_ikonu.messageClicked.connect(self._pencereyi_one_getir)
        self.tepsi_ikonu.show()

    def _tepsi_tiklandi(self, sebep: QSystemTrayIcon.ActivationReason):
        if sebep in (
            QSystemTrayIcon.ActivationReason.Trigger,
            QSystemTrayIcon.ActivationReason.DoubleClick,
        ):
            if self.isVisible() and not self.isMinimized():
                self.hide()
            else:
                self._pencereyi_one_getir()

    def _pencereyi_one_getir(self):
        self.showNormal()
        self.raise_()
        self.activateWindow()

    def _bildirim_durumu_degisti(self, aktif: bool):
        self.bildirimler_aktif = aktif
        self.durum_lbl.setText(
            "Masaüstü kesinti bildirimleri açıldı." if aktif else "Masaüstü kesinti bildirimleri kapatıldı."
        )

    def _bildirim_gonder(
        self,
        baslik: str,
        mesaj: str,
        tur: QSystemTrayIcon.MessageIcon = QSystemTrayIcon.MessageIcon.Warning,
        sure_ms: int = 6000,
    ):
        if not self.bildirimler_aktif or not self.tepsi_ikonu or not self.tepsi_ikonu.isVisible():
            return
        self.tepsi_ikonu.showMessage(baslik, mesaj, tur, sure_ms)

    def _uygulamadan_cik(self):
        self._tamamen_cikis = True
        self.oto_zamanlayici.stop()
        self.saat_zamanlayici.stop()
        if self.tepsi_ikonu:
            self.tepsi_ikonu.hide()
        QApplication.quit()

    def closeEvent(self, event):
        if (
            not self._tamamen_cikis
            and self.tepsi_ikonu is not None
            and self.tepsi_ikonu.isVisible()
        ):
            event.ignore()
            self.hide()
            if not self._tepsi_bilgisi_gosterildi:
                self._tepsi_bilgisi_gosterildi = True
                self.tepsi_ikonu.showMessage(
                    "SBB Web İzleme Paneli",
                    "Uygulama arka planda çalışmaya devam ediyor. Tamamen kapatmak için sağ alttaki simgeden 'Uygulamadan Çık'ı seçin.",
                    QSystemTrayIcon.MessageIcon.Information,
                    4500,
                )
            return
        super().closeEvent(event)

    # --- Logo ve Dosya Yönetimi ---

    def _sbb_logosu_bul(self) -> Optional[Path]:
        proje_koku = Path(__file__).resolve().parent.parent
        aranacak_klasorler = [
            proje_koku / "assets",
            self.ikon_klasoru,
            proje_koku / "assets" / "icons",
            proje_koku / "assets" / "icon",
        ]
        for klasor in aranacak_klasorler:
            if not klasor.exists():
                continue
            for dosya in klasor.iterdir():
                if (
                    dosya.is_file()
                    and dosya.stem.lower() == "sbb_logo"
                    and dosya.suffix.lower() in DESTEKLENEN_RESIMLER
                ):
                    return dosya
        return None

    def _alt_logosu_bul(self, koyu: bool = False) -> Optional[Path]:
        proje_koku = Path(__file__).resolve().parent.parent
        aranacak_klasorler = [
            proje_koku / "assets",
            self.ikon_klasoru,
            proje_koku / "assets" / "icons",
            proje_koku / "assets" / "icon",
        ]
        hedefler = ("alt_logo_dark", "alt_logo", "sbb_logo") if koyu else ("alt_logo", "sbb_logo")

        for hedef_ad in hedefler:
            for klasor in aranacak_klasorler:
                if not klasor.exists():
                    continue
                for dosya in klasor.iterdir():
                    if (
                        dosya.is_file()
                        and dosya.stem.lower() == hedef_ad
                        and dosya.suffix.lower() in DESTEKLENEN_RESIMLER
                    ):
                        return dosya
        return None

    def _domain_anahtari(self, url: str) -> str:
        parsed = urlparse(url if "://" in url else f"https://{url}")
        host = (parsed.netloc or parsed.path).lower().strip()
        if host.startswith("www."):
            host = host[4:]
        return host.replace(":", "_").replace("/", "_")

    def _ozel_logo_bul(self, url: str) -> Optional[Path]:
        if not self.ozel_logo_klasoru.exists():
            return None
        anahtar = self._domain_anahtari(url)
        aday_isimler = {anahtar, f"www.{anahtar}"}
        for dosya in self.ozel_logo_klasoru.iterdir():
            if (
                dosya.is_file()
                and dosya.stem.lower() in aday_isimler
                and dosya.suffix.lower() in DESTEKLENEN_RESIMLER
            ):
                return dosya
        return None

    def _aktif_ikon_bul(self, url: str) -> Optional[Path]:
        return self._ozel_logo_bul(url) or self.ikon_haritasi.get(url)

    def _ozel_logo_ata(self, satir: int, site: SiteKaydi):
        dosya_yolu, _ = QFileDialog.getOpenFileName(
            self,
            f"Logo Seç — {site.kurum_adi}",
            str(Path.home()),
            "Resim Dosyaları (*.png *.jpg *.jpeg *.webp *.ico *.bmp)",
        )
        if not dosya_yolu:
            return

        kaynak = Path(dosya_yolu)
        pixmap = resim_yukle(kaynak)
        if pixmap.isNull():
            if kaynak.suffix.lower() == ".webp":
                QMessageBox.warning(
                    self,
                    "WebP Desteği Eksik",
                    "WebP görsellerini okuyabilmek için Pillow paketi gerekiyor.\n"
                    "Terminalde şu komutu çalıştırıp tekrar deneyin:\n\npip install pillow",
                )
            else:
                QMessageBox.warning(self, "Geçersiz Görsel", "Seçilen dosya geçerli bir resim olarak okunamadı.")
            return

        anahtar = self._domain_anahtari(site.url)

        for eski in self.ozel_logo_klasoru.iterdir():
            if eski.is_file() and eski.stem.lower() in {anahtar, f"www.{anahtar}"}:
                if eski.resolve() != kaynak.resolve():
                    eski.unlink(missing_ok=True)

        if kaynak.suffix.lower() == ".webp":
            hedef = self.ozel_logo_klasoru / f"{anahtar}.png"
            pixmap.save(str(hedef), "PNG")
        else:
            hedef = self.ozel_logo_klasoru / f"{anahtar}{kaynak.suffix.lower()}"
            if kaynak.resolve() != hedef.resolve():
                shutil.copy2(kaynak, hedef)

        self.tablo.setCellWidget(satir, 1, self._kurum_hucresi_olustur(site, hedef))

    def _ozel_logo_kaldir(self, satir: int, site: SiteKaydi):
        ozel = self._ozel_logo_bul(site.url)
        if ozel and ozel.exists():
            ozel.unlink(missing_ok=True)
        otomatik_ikon = self.ikon_haritasi.get(site.url)
        self.tablo.setCellWidget(satir, 1, self._kurum_hucresi_olustur(site, otomatik_ikon))

    def _csv_kaydet(self):
        """Mevcut CSV dosyasının ayırıcı ve sütun başlıklarını koruyarak güncel listeyi yazar."""
        ayirici = ","
        basliklar = ["Kurum Adı", "URL", "Tür", "Resmi Listede Yer Alma Durumu", "Açıklama"]

        if self.csv_yolu.exists():
            try:
                ham = self.csv_yolu.read_text(encoding="utf-8-sig")
                ilk_satir = next((s for s in ham.splitlines() if s.strip()), "")
                if ilk_satir:
                    if ilk_satir.count(";") > ilk_satir.count(","):
                        ayirici = ";"
                    okunan = [h.strip() for h in next(csv.reader([ilk_satir], delimiter=ayirici), []) if h.strip()]
                    if okunan:
                        basliklar = okunan
            except Exception:
                pass

        def alan_degeri(baslik: str, site: SiteKaydi, sira_no: int) -> str:
            b = (
                baslik.lower()
                .replace("ı", "i")
                .replace("ü", "u")
                .replace("ö", "o")
                .replace("ç", "c")
                .replace("ş", "s")
                .replace("ğ", "g")
            )
            if any(k in b for k in ("resmi", "liste")):
                return site.resmi_listede
            if any(k in b for k in ("url", "link", "adres")):
                return site.url
            if any(k in b for k in ("tur", "kategori", "tip", "type")):
                return site.tur
            if any(k in b for k in ("aciklama", "not", "detay", "desc")):
                return site.aciklama
            if any(k in b for k in ("kurum", "platform", "isim", "name", "ad", "baslik", "site")):
                return site.kurum_adi
            if b in ("#", "no", "id", "sira", "sira no"):
                return str(sira_no)
            if "web" in b:
                return site.url
            return ""

        with self.csv_yolu.open("w", encoding="utf-8-sig", newline="") as f:
            yazici = csv.writer(f, delimiter=ayirici)
            yazici.writerow(basliklar)
            for idx, site in enumerate(self.siteler, start=1):
                yazici.writerow([alan_degeri(b, site, idx) for b in basliklar])

    # --- Sürükle-Bırak Sıralama ---

    def _site_sirasi_degistir(self, eski_indeks: int, yeni_indeks: int):
        if not (0 <= eski_indeks < len(self.siteler) and 0 <= yeni_indeks < len(self.siteler)):
            return
        if eski_indeks == yeni_indeks:
            return

        site = self.siteler.pop(eski_indeks)
        self.siteler.insert(yeni_indeks, site)
        self._csv_kaydet()
        self._tabloyu_yeniden_kur()
        self.tablo.selectRow(yeni_indeks)
        self.durum_lbl.setText(f"'{site.kurum_adi}' {yeni_indeks + 1}. sıraya taşındı.")

    # --- Site Ekle / Düzenle / Sil ---

    def _yeni_site_ekle(self):
        diyalog = SiteFormPenceresi(parent=self)
        if diyalog.exec() != QDialog.DialogCode.Accepted:
            return

        yeni_site = diyalog.site_verisi()
        if any(s.url.rstrip("/").lower() == yeni_site.url.rstrip("/").lower() for s in self.siteler):
            QMessageBox.warning(self, "Mevcut Kayıt", "Bu web adresi zaten listede bulunuyor.")
            return

        self.siteler.append(yeni_site)
        self._csv_kaydet()
        self._tabloyu_yeniden_kur()
        self.durum_lbl.setText(f"'{yeni_site.kurum_adi}' listeye eklendi.")

        if diyalog.hemen_tara_chk.isChecked():
            self.taramayi_baslat([yeni_site], ikon_indir=True)

    def _site_duzenle(self, satir: int):
        eski_site = self.siteler[satir]
        diyalog = SiteFormPenceresi(site=eski_site, parent=self)
        if diyalog.exec() != QDialog.DialogCode.Accepted:
            return

        guncel_site = diyalog.site_verisi()
        for idx, s in enumerate(self.siteler):
            if idx != satir and s.url.rstrip("/").lower() == guncel_site.url.rstrip("/").lower():
                QMessageBox.warning(self, "Mevcut Kayıt", "Bu web adresi başka bir satırda zaten kayıtlı.")
                return

        if eski_site.url != guncel_site.url:
            self.sonuclar.pop(eski_site.url, None)
            eski_ikon = self.ikon_haritasi.pop(eski_site.url, None)
            if eski_ikon:
                self.ikon_haritasi[guncel_site.url] = eski_ikon

        self.siteler[satir] = guncel_site
        self._csv_kaydet()
        self._tabloyu_yeniden_kur()
        self.durum_lbl.setText(f"'{guncel_site.kurum_adi}' güncellendi.")

        if diyalog.hemen_tara_chk.isChecked():
            self.taramayi_baslat([guncel_site], ikon_indir=True)

    def _site_sil(self, satir: int):
        site = self.siteler[satir]
        cevap = QMessageBox.question(
            self,
            "Siteyi Listeden Kaldır",
            f"<b>{site.kurum_adi}</b> ({site.url}) kaydını listeden silmek istediğinize emin misiniz?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if cevap != QMessageBox.StandardButton.Yes:
            return

        self.siteler.pop(satir)
        self.sonuclar.pop(site.url, None)
        self._csv_kaydet()
        self._tabloyu_yeniden_kur()
        self.durum_lbl.setText(f"'{site.kurum_adi}' listeden silindi.")

    def _tabloyu_yeniden_kur(self):
        self.satir_haritasi = {s.url: i for i, s in enumerate(self.siteler)}
        self.tablo.setRowCount(len(self.siteler))
        self._tablo_doldur()

        for url, sonuc in list(self.sonuclar.items()):
            satir = self.satir_haritasi.get(url)
            if satir is not None:
                self._satira_sonuc_yaz(satir, sonuc)

        self._kpi_guncelle()
        self._filtreleri_uygula()

    # --- Arayüz Kurulumu ---

    def _arayuz_kur(self):
        merkez = QWidget()
        merkez.setObjectName("MerkezWidget")
        self.setCentralWidget(merkez)
        ana_duzen = QVBoxLayout(merkez)
        ana_duzen.setContentsMargins(0, 0, 0, 0)
        ana_duzen.setSpacing(0)

        # 1. Üst Kurumsal Başlık Çubuğu
        ust_bar = QFrame()
        ust_bar.setObjectName("UstBaslik")
        ust_duzen = QHBoxLayout(ust_bar)
        ust_duzen.setContentsMargins(20, 12, 20, 12)
        ust_duzen.setSpacing(8)

        self.sbb_logo_lbl = QLabel()
        self.sbb_logo_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.sbb_logo_lbl.setStyleSheet("background: transparent;")
        logo_yolu = self._sbb_logosu_bul()
        if logo_yolu:
            pixmap = resim_yukle(logo_yolu)
            if not pixmap.isNull():
                self.sbb_logo_lbl.setPixmap(
                    pixmap.scaledToHeight(44, Qt.TransformationMode.SmoothTransformation)
                )
                ust_duzen.addWidget(self.sbb_logo_lbl)
                ust_duzen.addSpacing(4)

        baslik_kutu = QVBoxLayout()
        baslik_kutu.setContentsMargins(0, 0, 0, 0)
        baslik_kutu.setSpacing(2)

        baslik_lbl = QLabel("Samsun Büyükşehir Belediyesi")
        baslik_lbl.setObjectName("BaslikAna")

        alt_baslik_lbl = QLabel("Kurumsal Web İzleme Paneli")
        alt_baslik_lbl.setObjectName("BaslikAlt")

        baslik_kutu.addWidget(baslik_lbl)
        baslik_kutu.addWidget(alt_baslik_lbl)
        ust_duzen.addLayout(baslik_kutu)

        ust_duzen.addStretch()

        self.oto_combo = QComboBox()
        self.oto_combo.setObjectName("HeaderCombo")
        self.oto_combo.addItem("Oto Tarama: Kapalı", 0)
        self.oto_combo.addItem("Her 1 Dakika", 60_000)
        self.oto_combo.addItem("Her 5 Dakika", 300_000)
        self.oto_combo.addItem("Her 15 Dakika", 900_000)
        self.oto_combo.currentIndexChanged.connect(self._oto_tarama_degisti)

        self.gecmis_btn = QPushButton(" Geçmiş")
        self.gecmis_btn.setObjectName("IkincilButon")
        self.gecmis_btn.setIcon(ikon_olustur("gecmis", "#E2E8F0", 16))
        self.gecmis_btn.setIconSize(QSize(15, 15))
        self.gecmis_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.gecmis_btn.setToolTip("Kesinti ve erişim geçmişini görüntüle")
        self.gecmis_btn.clicked.connect(self._gecmis_penceresi_ac)

        self.rapor_btn = QPushButton(" Rapor Al")
        self.rapor_btn.setObjectName("IkincilButon")
        self.rapor_btn.setIcon(ikon_olustur("rapor", "#E2E8F0", 16))
        self.rapor_btn.setIconSize(QSize(15, 15))
        self.rapor_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.rapor_btn.setToolTip("Anlık durum raporunu PDF veya Excel (CSV) olarak indir")
        self.rapor_btn.clicked.connect(self._rapor_disa_aktar)

        self.ekle_btn = QPushButton(" Site Ekle")
        self.ekle_btn.setObjectName("EkleButon")
        self.ekle_btn.setIcon(ikon_olustur("ekle", "#FFFFFF", 16))
        self.ekle_btn.setIconSize(QSize(15, 15))
        self.ekle_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.ekle_btn.clicked.connect(self._yeni_site_ekle)

        self.tema_btn = QPushButton(" Koyu Mod")
        self.tema_btn.setObjectName("IkincilButon")
        self.tema_btn.setIconSize(QSize(15, 15))
        self.tema_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.tema_btn.clicked.connect(self._tema_degistir)

        self.tara_btn = QPushButton(" Tümünü Tara")
        self.tara_btn.setObjectName("AnaButon")
        self.tara_btn.setIcon(ikon_olustur("tara", "#FFFFFF", 16))
        self.tara_btn.setIconSize(QSize(15, 15))
        self.tara_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.tara_btn.clicked.connect(lambda: self.taramayi_baslat(ikon_indir=False))

        ust_duzen.addWidget(self.oto_combo)
        ust_duzen.addWidget(self.gecmis_btn)
        ust_duzen.addWidget(self.rapor_btn)
        ust_duzen.addWidget(self.ekle_btn)
        ust_duzen.addWidget(self.tema_btn)
        ust_duzen.addWidget(self.tara_btn)
        ana_duzen.addWidget(ust_bar)

        # İçerik Alanı
        icerik = QVBoxLayout()
        icerik.setContentsMargins(18, 14, 18, 12)
        icerik.setSpacing(12)

        # 2. KPI Özet Kartları
        kpi_duzen = QHBoxLayout()
        kpi_duzen.setSpacing(12)

        self.kart_toplam = KpiKarti("Toplam Platform", "Tümü", "#2563EB")
        self.kart_cevr = KpiKarti("Çevrimiçi", SiteDurumu.CEVRIMICI.value, "#16A34A")
        self.kart_uyari = KpiKarti("Uyarılı / Yavaş", SiteDurumu.UYARI.value, "#D97706")
        self.kart_disi = KpiKarti("Çevrimdışı / Hatalı", SiteDurumu.CEVRIMDISI.value, "#DC2626")
        self.kart_ort = KpiKarti("Ort. Yanıt Süresi", "", "#0284C7")

        for kart in (self.kart_toplam, self.kart_cevr, self.kart_uyari, self.kart_disi, self.kart_ort):
            kart.tiklandi.connect(self._kpi_filtrele)
            kpi_duzen.addWidget(kart)

        self.kart_toplam.deger_ata(str(len(self.siteler)))
        icerik.addLayout(kpi_duzen)

        # 3. Arama ve Filtre Çubuğu
        filtre_duzen = QHBoxLayout()
        filtre_duzen.setSpacing(10)

        self.arama_kutusu = QLineEdit()
        self.arama_kutusu.setPlaceholderText("Kurum adı, URL, HTTP kodu veya hata açıklamasına göre ara...")
        self.arama_kutusu.textChanged.connect(self._filtreleri_uygula)

        self.durum_combo = QComboBox()
        self.durum_combo.setObjectName("FiltreCombo")
        self.durum_combo.addItems(["Tümü", SiteDurumu.CEVRIMICI.value, SiteDurumu.UYARI.value, SiteDurumu.CEVRIMDISI.value])
        self.durum_combo.currentTextChanged.connect(self._filtreleri_uygula)

        self.tur_combo = QComboBox()
        self.tur_combo.setObjectName("FiltreCombo")
        self.tur_combo.addItems(["Tüm Türler", "Ana Web Sitesi", "Alt Alan Adı (Subdomain)"])
        self.tur_combo.currentTextChanged.connect(self._filtreleri_uygula)

        filtre_duzen.addWidget(self.arama_kutusu, stretch=3)
        filtre_duzen.addWidget(self.durum_combo, stretch=1)
        filtre_duzen.addWidget(self.tur_combo, stretch=1)
        icerik.addLayout(filtre_duzen)

        # 4. Sürüklenebilir Ana İzleme Tablosu
        self.tablo = SuruklenebilirTablo(len(self.siteler), 9)
        self.tablo.setHorizontalHeaderLabels(
            ["#", "Kurum / Platform", "Tür", "Durum", "HTTP", "Süre (ms)", "SSL (Gün)", "Açıklama / Hata", "İşlem"]
        )
        self.tablo.verticalHeader().setVisible(False)
        self.tablo.setAlternatingRowColors(True)
        self.tablo.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.tablo.setShowGrid(True)
        self.tablo.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.tablo.customContextMenuRequested.connect(self._sag_tik_menusu)
        self.tablo.cellDoubleClicked.connect(self._satir_cift_tiklandi)
        self.tablo.satir_tasindi.connect(self._site_sirasi_degistir)

        baslik = self.tablo.horizontalHeader()
        baslik.setSectionResizeMode(0, QHeaderView.ResizeMode.Fixed)
        baslik.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        baslik.setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        baslik.setSectionResizeMode(3, QHeaderView.ResizeMode.Fixed)
        baslik.setSectionResizeMode(4, QHeaderView.ResizeMode.Fixed)
        baslik.setSectionResizeMode(5, QHeaderView.ResizeMode.Fixed)
        baslik.setSectionResizeMode(6, QHeaderView.ResizeMode.Fixed)
        baslik.setSectionResizeMode(7, QHeaderView.ResizeMode.Stretch)
        baslik.setSectionResizeMode(8, QHeaderView.ResizeMode.Fixed)

        self.tablo.setColumnWidth(0, 48)
        self.tablo.setColumnWidth(3, 118)
        self.tablo.setColumnWidth(4, 142)
        self.tablo.setColumnWidth(5, 86)
        self.tablo.setColumnWidth(6, 86)
        self.tablo.setColumnWidth(8, 86)

        icerik.addWidget(self.tablo)
        ana_duzen.addLayout(icerik, stretch=1)

        # 5. Modern Kurumsal Alt Çubuk (Footer)
        alt_footer = QFrame()
        alt_footer.setObjectName("AltFooter")
        footer_duzen = QHBoxLayout(alt_footer)
        footer_duzen.setContentsMargins(18, 9, 18, 9)
        footer_duzen.setSpacing(14)

        kurum_rozet = QFrame()
        kurum_rozet.setObjectName("KurumAltRozet")
        kurum_rozet_duzen = QHBoxLayout(kurum_rozet)
        kurum_rozet_duzen.setContentsMargins(10, 4, 12, 4)
        kurum_rozet_duzen.setSpacing(8)

        self.alt_logo_kapsul = QFrame()
        self.alt_logo_kapsul.setObjectName("AltLogoKapsul")
        alt_kapsul_duzen = QHBoxLayout(self.alt_logo_kapsul)
        alt_kapsul_duzen.setContentsMargins(6, 3, 6, 3)
        alt_kapsul_duzen.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.kurum_ikon_lbl = QLabel()
        self.kurum_ikon_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.kurum_ikon_lbl.setStyleSheet("background: transparent; border: none;")
        alt_kapsul_duzen.addWidget(self.kurum_ikon_lbl)

        self.kurum_alt_lbl = QLabel("Samsun Büyükşehir Belediyesi  •  Bilgi İşlem Daire Başkanlığı")
        self.kurum_alt_lbl.setObjectName("KurumAltLbl")

        kurum_rozet_duzen.addWidget(self.alt_logo_kapsul)
        kurum_rozet_duzen.addWidget(self.kurum_alt_lbl)
        footer_duzen.addWidget(kurum_rozet)

        footer_duzen.addStretch()

        self.durum_lbl = QLabel("Hazır")
        self.durum_lbl.setObjectName("TaramaDurumLbl")

        self.ilerleme_bar = QProgressBar()
        self.ilerleme_bar.setFixedWidth(180)
        self.ilerleme_bar.setFixedHeight(10)
        self.ilerleme_bar.setTextVisible(False)
        self.ilerleme_bar.setRange(0, max(1, len(self.siteler)))
        self.ilerleme_bar.setValue(0)

        footer_duzen.addWidget(self.durum_lbl)
        footer_duzen.addWidget(self.ilerleme_bar)

        footer_duzen.addStretch()

        saat_rozet = QFrame()
        saat_rozet.setObjectName("SaatRozet")
        saat_rozet_duzen = QHBoxLayout(saat_rozet)
        saat_rozet_duzen.setContentsMargins(10, 5, 12, 5)
        saat_rozet_duzen.setSpacing(7)

        self.saat_ikon_lbl = QLabel()
        self.saat_ikon_lbl.setStyleSheet("background: transparent;")
        self.tarih_saat_lbl = QLabel()
        self.tarih_saat_lbl.setObjectName("SaatLbl")

        saat_rozet_duzen.addWidget(self.saat_ikon_lbl)
        saat_rozet_duzen.addWidget(self.tarih_saat_lbl)
        footer_duzen.addWidget(saat_rozet)

        ana_duzen.addWidget(alt_footer)

    def _saati_guncelle(self):
        aylar = [
            "Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran",
            "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık",
        ]
        gunler = [
            "Pazartesi", "Salı", "Çarşamba", "Perşembe",
            "Cuma", "Cumartesi", "Pazar",
        ]
        simdi = datetime.now()
        metin = (
            f"{simdi.day:02d} {aylar[simdi.month - 1]} {simdi.year} "
            f"{gunler[simdi.weekday()]}  •  {simdi.strftime('%H:%M:%S')}"
        )
        self.tarih_saat_lbl.setText(metin)

    def _kurum_hucresi_olustur(self, site: SiteKaydi, ikon_yolu: Optional[Path] = None) -> QWidget:
        kap = QWidget()
        kap.setObjectName("HucreKap")
        duzen = QHBoxLayout(kap)
        duzen.setContentsMargins(8, 4, 8, 4)
        duzen.setSpacing(10)

        logo_kapsul = QFrame()
        logo_kapsul.setObjectName("LogoKapsul")
        logo_kapsul.setFixedSize(30, 30)
        kapsul_duzen = QHBoxLayout(logo_kapsul)
        kapsul_duzen.setContentsMargins(2, 2, 2, 2)
        kapsul_duzen.setAlignment(Qt.AlignmentFlag.AlignCenter)

        logo_lbl = QLabel()
        logo_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        logo_lbl.setStyleSheet("background: transparent; border: none;")
        pixmap = resim_yukle(ikon_yolu)
        if not pixmap.isNull():
            logo_lbl.setPixmap(
                pixmap.scaled(
                    24,
                    24,
                    Qt.AspectRatioMode.KeepAspectRatio,
                    Qt.TransformationMode.SmoothTransformation,
                )
            )
        else:
            logo_lbl.setPixmap(monogram_olustur(site.kurum_adi, 24))

        kapsul_duzen.addWidget(logo_lbl)

        metin_duzen = QVBoxLayout()
        metin_duzen.setContentsMargins(0, 0, 0, 0)
        metin_duzen.setSpacing(1)

        ad_lbl = QLabel(site.kurum_adi)
        ad_lbl.setObjectName("KurumAdLbl")

        url_lbl = QLabel(site.url)
        url_lbl.setObjectName("KurumUrlLbl")

        metin_duzen.addWidget(ad_lbl)
        metin_duzen.addWidget(url_lbl)

        duzen.addWidget(logo_kapsul)
        duzen.addLayout(metin_duzen)
        duzen.addStretch()
        return kap

    def _durum_rozeti_olustur(self, durum: SiteDurumu) -> QWidget:
        renk_haritasi = {
            SiteDurumu.CEVRIMICI: ("#DCFCE7", "#166534", "#86EFAC"),
            SiteDurumu.UYARI: ("#FEF3C7", "#92400E", "#FCD34D"),
            SiteDurumu.CEVRIMDISI: ("#FEE2E2", "#991B1B", "#FCA5A5"),
            SiteDurumu.BEKLIYOR: ("#E2E8F0", "#475569", "#CBD5E1"),
        }
        arka, yazi, kenar = renk_haritasi[durum]

        kap = QWidget()
        kap.setObjectName("HucreKap")
        duzen = QHBoxLayout(kap)
        duzen.setContentsMargins(6, 4, 6, 4)
        duzen.setAlignment(Qt.AlignmentFlag.AlignCenter)

        rozet = QLabel(durum.value)
        rozet.setAlignment(Qt.AlignmentFlag.AlignCenter)
        rozet.setStyleSheet(
            f"background-color: {arka}; color: {yazi}; border: 1px solid {kenar}; "
            "border-radius: 10px; padding: 3px 10px; font-weight: 700; font-size: 11px;"
        )
        duzen.addWidget(rozet)
        return kap

    def _tablo_ac_butonu_olustur(self, url: str) -> QWidget:
        ac_kap = QWidget()
        ac_kap.setObjectName("HucreKap")
        ac_duzen = QHBoxLayout(ac_kap)
        ac_duzen.setContentsMargins(6, 7, 6, 7)

        ac_btn = QPushButton(" Aç")
        ac_btn.setObjectName("TabloAcButon")
        ikon_renk = "#93C5FD" if self.koyu_mod else "#1D4ED8"
        ac_btn.setIcon(ikon_olustur("ac", ikon_renk, 13))
        ac_btn.setIconSize(QSize(13, 13))
        ac_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        ac_btn.setToolTip(f"Tarayıcıda aç: {url}")
        ac_btn.clicked.connect(lambda _=False, u=url: webbrowser.open(u))
        ac_duzen.addWidget(ac_btn)
        return ac_kap

    def _tablo_doldur(self):
        for satir, site in enumerate(self.siteler):
            self.tablo.setRowHeight(satir, 50)

            no_item = QTableWidgetItem(str(satir + 1))
            no_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            no_item.setToolTip("Sırayı değiştirmek için satırı basılı tutup sürükleyin")
            self.tablo.setItem(satir, 0, no_item)

            self.tablo.setCellWidget(
                satir, 1, self._kurum_hucresi_olustur(site, self._aktif_ikon_bul(site.url))
            )

            kisa_tur = "Ana Site" if "Ana" in site.tur else "Alt Alan Adı"
            tur_item = QTableWidgetItem(kisa_tur)
            tur_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self.tablo.setItem(satir, 2, tur_item)

            self.tablo.setCellWidget(satir, 3, self._durum_rozeti_olustur(SiteDurumu.BEKLIYOR))

            for sutun in (4, 5, 6):
                bos = QTableWidgetItem("-")
                bos.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                self.tablo.setItem(satir, sutun, bos)

            self.tablo.setItem(satir, 7, QTableWidgetItem("Tarama bekleniyor..."))
            self.tablo.setCellWidget(satir, 8, self._tablo_ac_butonu_olustur(site.url))

    def taramayi_baslat(self, siteler_alt_kume: Optional[List[SiteKaydi]] = None, ikon_indir: bool = False):
        if self.aktif_isci and self.aktif_isci.isRunning():
            return

        hedef_siteler = siteler_alt_kume if siteler_alt_kume else self.siteler
        if not hedef_siteler:
            return

        self.tamamlanan_sayisi = 0
        self.ilerleme_bar.setRange(0, len(hedef_siteler))
        self.ilerleme_bar.setValue(0)
        self.tara_btn.setEnabled(False)
        self.tara_btn.setText(" Taranıyor...")
        self.durum_lbl.setText(f"{len(hedef_siteler)} platform taranıyor...")

        self.aktif_isci = TaramaIscisi(hedef_siteler, self.ikon_klasoru, ikon_indir=ikon_indir)
        self.aktif_isci.site_guncellendi.connect(self._site_sonucu_isle)
        self.aktif_isci.ikonlar_hazir.connect(self._ikonlari_uygula)
        self.aktif_isci.tarama_bitti.connect(self._tarama_tamamlandi)
        self.aktif_isci.hata_olustu.connect(self._tarama_hatasi)
        self.aktif_isci.start()

    def _satira_sonuc_yaz(self, satir: int, sonuc: KontrolSonucu):
        self.tablo.setCellWidget(satir, 3, self._durum_rozeti_olustur(sonuc.durum))

        http_kisa = http_kodu_kisa_metin(sonuc.http_kodu)
        http_item = QTableWidgetItem(http_kisa)
        http_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
        http_item.setToolTip(http_kodu_tam_metin(sonuc.http_kodu))
        if sonuc.http_kodu is not None:
            if 400 <= sonuc.http_kodu < 500:
                http_item.setForeground(QColor("#D97706"))
            elif sonuc.http_kodu >= 500:
                http_item.setForeground(QColor("#DC2626"))
        self.tablo.setItem(satir, 4, http_item)

        ms_item = QTableWidgetItem(f"{sonuc.yanit_suresi_ms}" if sonuc.yanit_suresi_ms is not None else "-")
        ms_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
        if sonuc.yanit_suresi_ms and sonuc.yanit_suresi_ms > 3000:
            ms_item.setForeground(QColor("#D97706"))
        self.tablo.setItem(satir, 5, ms_item)

        ssl_metin = f"{sonuc.ssl_kalan_gun}" if sonuc.ssl_kalan_gun is not None else "-"
        ssl_item = QTableWidgetItem(ssl_metin)
        ssl_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
        if sonuc.ssl_kalan_gun is not None:
            if sonuc.ssl_kalan_gun <= 7:
                ssl_item.setForeground(QColor("#DC2626"))
            elif sonuc.ssl_kalan_gun <= 30:
                ssl_item.setForeground(QColor("#D97706"))
        self.tablo.setItem(satir, 6, ssl_item)

        aciklama_item = QTableWidgetItem(sonuc.hata_mesaji or "OK")
        aciklama_item.setToolTip(sonuc.hata_mesaji)
        self.tablo.setItem(satir, 7, aciklama_item)

    def _site_sonucu_isle(self, sonuc: KontrolSonucu):
        satir = self.satir_haritasi.get(sonuc.site.url)
        if satir is None:
            return

        onceki_sonuc = self.sonuclar.get(sonuc.site.url)
        self.sonuclar[sonuc.site.url] = sonuc

        try:
            self.gecmis_yoneticisi.olay_kaydet_veya_guncelle(sonuc, onceki_sonuc)
        except Exception:
            pass

        if onceki_sonuc is not None:
            if (
                onceki_sonuc.durum != SiteDurumu.CEVRIMDISI
                and sonuc.durum == SiteDurumu.CEVRIMDISI
            ):
                self._bildirim_gonder(
                    f"Kesinti Uyarısı — {sonuc.site.kurum_adi}",
                    f"{sonuc.site.url}\n{sonuc.hata_mesaji}",
                    QSystemTrayIcon.MessageIcon.Critical,
                    7500,
                )
            elif (
                onceki_sonuc.durum == SiteDurumu.CEVRIMDISI
                and sonuc.durum == SiteDurumu.CEVRIMICI
            ):
                self._bildirim_gonder(
                    f"Erişim Sağlandı — {sonuc.site.kurum_adi}",
                    f"{sonuc.site.url} tekrar çevrimiçi ({sonuc.yanit_suresi_ms} ms).",
                    QSystemTrayIcon.MessageIcon.Information,
                    5000,
                )

        self.tamamlanan_sayisi += 1
        self.ilerleme_bar.setValue(self.tamamlanan_sayisi)
        self._satira_sonuc_yaz(satir, sonuc)
        self._kpi_guncelle()
        self._filtreleri_uygula()

    def _ikonlari_uygula(self, ikonlar: Dict[str, Path]):
        self.ikon_haritasi.update(ikonlar)
        for url, yol in ikonlar.items():
            if self._ozel_logo_bul(url) is not None:
                continue
            satir = self.satir_haritasi.get(url)
            if satir is not None:
                self.tablo.setCellWidget(satir, 1, self._kurum_hucresi_olustur(self.siteler[satir], yol))

    def _tarama_tamamlandi(self, _sonuclar: list, sure_sn: float):
        self.tara_btn.setEnabled(True)
        self.tara_btn.setText(" Tümünü Tara")
        zaman_str = datetime.now().strftime("%H:%M:%S")
        self.durum_lbl.setText(f"Son tarama: {zaman_str}  •  {sure_sn:.2f} sn")

        if not self._ilk_tarama_yapildi:
            self._ilk_tarama_yapildi = True
            disi_listesi = [
                r.site.kurum_adi
                for r in self.sonuclar.values()
                if r.durum == SiteDurumu.CEVRIMDISI
            ]
            if disi_listesi:
                ornekler = ", ".join(disi_listesi[:3])
                ek = f" (+{len(disi_listesi) - 3} diğer)" if len(disi_listesi) > 3 else ""
                self._bildirim_gonder(
                    f"{len(disi_listesi)} Platform Çevrimdışı",
                    f"Erişilemeyenler: {ornekler}{ek}",
                    QSystemTrayIcon.MessageIcon.Warning,
                    6500,
                )

    def _tarama_hatasi(self, hata: str):
        self.tara_btn.setEnabled(True)
        self.tara_btn.setText(" Tümünü Tara")
        self.durum_lbl.setText("Tarama sırasında hata oluştu.")
        QMessageBox.warning(self, "Tarama Hatası", hata)

    def _kpi_guncelle(self):
        degerler = list(self.sonuclar.values())
        cevr = sum(1 for r in degerler if r.durum == SiteDurumu.CEVRIMICI)
        uyari = sum(1 for r in degerler if r.durum == SiteDurumu.UYARI)
        disi = sum(1 for r in degerler if r.durum == SiteDurumu.CEVRIMDISI)
        sureler = [r.yanit_suresi_ms for r in degerler if r.yanit_suresi_ms is not None and r.durum != SiteDurumu.CEVRIMDISI]
        ort_ms = int(sum(sureler) / len(sureler)) if sureler else 0

        self.kart_toplam.deger_ata(str(len(self.siteler)))
        self.kart_cevr.deger_ata(str(cevr))
        self.kart_uyari.deger_ata(str(uyari))
        self.kart_disi.deger_ata(str(disi))
        self.kart_ort.deger_ata(f"{ort_ms} ms" if sureler else "-")

        if self.tepsi_ikonu:
            self.tepsi_ikonu.setToolTip(
                f"SBB Web İzleme Paneli\n"
                f"Çevrimiçi: {cevr}  •  Uyarılı: {uyari}  •  Çevrimdışı: {disi}"
            )

    def _kpi_filtrele(self, durum_adi: str):
        indeks = self.durum_combo.findText(durum_adi)
        if indeks >= 0:
            self.durum_combo.setCurrentIndex(indeks)

    def _filtreleri_uygula(self):
        arama = self.arama_kutusu.text().strip().lower()
        durum_secim = self.durum_combo.currentText()
        tur_secim = self.tur_combo.currentText()

        for satir, site in enumerate(self.siteler):
            sonuc = self.sonuclar.get(site.url)
            gorunur = True

            if arama:
                hata_metni = sonuc.hata_mesaji.lower() if sonuc else ""
                http_metni = http_kodu_kisa_metin(sonuc.http_kodu).lower() if sonuc else ""
                if (
                    arama not in site.kurum_adi.lower()
                    and arama not in site.url.lower()
                    and arama not in hata_metni
                    and arama not in http_metni
                ):
                    gorunur = False

            if gorunur and durum_secim != "Tümü":
                mevcut_durum = sonuc.durum.value if sonuc else SiteDurumu.BEKLIYOR.value
                if mevcut_durum != durum_secim:
                    gorunur = False

            if gorunur and tur_secim != "Tüm Türler":
                if tur_secim == "Ana Web Sitesi" and "Ana" not in site.tur:
                    gorunur = False
                elif tur_secim == "Alt Alan Adı (Subdomain)" and "Alt Alan" not in site.tur:
                    gorunur = False

            self.tablo.setRowHidden(satir, not gorunur)

    def _satir_cift_tiklandi(self, satir: int, _sutun: int):
        if 0 <= satir < len(self.siteler):
            webbrowser.open(self.siteler[satir].url)

    def _sag_tik_menusu(self, pozisyon):
        indeks = self.tablo.indexAt(pozisyon)
        if not indeks.isValid():
            return
        satir = indeks.row()
        site = self.siteler[satir]
        sonuc = self.sonuclar.get(site.url)
        ozel_logo_var = self._ozel_logo_bul(site.url) is not None
        ikon_renk = "#CBD5E1" if self.koyu_mod else "#334155"

        menu = QMenu(self)

        ac_aksiyon = QAction(ikon_olustur("ac", ikon_renk, 14), "Tarayıcıda Aç", self)
        ac_aksiyon.triggered.connect(lambda: webbrowser.open(site.url))

        kopyala_aksiyon = QAction(ikon_olustur("kopyala", ikon_renk, 14), "URL'yi Kopyala", self)
        kopyala_aksiyon.triggered.connect(lambda: QApplication.clipboard().setText(site.url))

        yenile_aksiyon = QAction(ikon_olustur("tara", ikon_renk, 14), "Sadece Bu Siteyi Yeniden Tara", self)
        yenile_aksiyon.triggered.connect(lambda: self.taramayi_baslat([site], ikon_indir=False))

        detay_aksiyon = QAction(ikon_olustur("detay", ikon_renk, 14), "Teknik Detayları Gör", self)
        detay_aksiyon.setEnabled(sonuc is not None)
        if sonuc:
            detay_aksiyon.triggered.connect(lambda: DetayPenceresi(sonuc, self).exec())

        duzenle_aksiyon = QAction(ikon_olustur("duzenle", ikon_renk, 14), "Siteyi Düzenle...", self)
        duzenle_aksiyon.triggered.connect(lambda: self._site_duzenle(satir))

        sil_aksiyon = QAction(ikon_olustur("sil", "#DC2626", 14), "Siteyi Sil", self)
        sil_aksiyon.triggered.connect(lambda: self._site_sil(satir))

        logo_ata_aksiyon = QAction(ikon_olustur("logo", ikon_renk, 14), "Özel Logo Ata...", self)
        logo_ata_aksiyon.triggered.connect(lambda: self._ozel_logo_ata(satir, site))

        logo_kaldir_aksiyon = QAction(ikon_olustur("sil", ikon_renk, 14), "Özel Logoyu Kaldır", self)
        logo_kaldir_aksiyon.setEnabled(ozel_logo_var)
        logo_kaldir_aksiyon.triggered.connect(lambda: self._ozel_logo_kaldir(satir, site))

        menu.addAction(ac_aksiyon)
        menu.addAction(kopyala_aksiyon)
        menu.addSeparator()
        menu.addAction(yenile_aksiyon)
        menu.addAction(detay_aksiyon)
        menu.addSeparator()
        menu.addAction(duzenle_aksiyon)
        menu.addAction(sil_aksiyon)
        menu.addSeparator()
        menu.addAction(logo_ata_aksiyon)
        menu.addAction(logo_kaldir_aksiyon)
        menu.exec(self.tablo.viewport().mapToGlobal(pozisyon))

    def _oto_tarama_degisti(self):
        ms = self.oto_combo.currentData()
        if ms and ms > 0:
            self.oto_zamanlayici.start(ms)
        else:
            self.oto_zamanlayici.stop()

    def _tema_degistir(self):
        self.koyu_mod = not self.koyu_mod
        self._tema_uygula()

    def _tema_uygula(self):
        self.setStyleSheet(KOYU_TEMA if self.koyu_mod else ACIK_TEMA)

        alt_logo = self._alt_logosu_bul(koyu=self.koyu_mod)
        alt_logo_yuklendi = False
        if alt_logo:
            pm = resim_yukle(alt_logo)
            if not pm.isNull():
                self.kurum_ikon_lbl.setPixmap(
                    pm.scaledToHeight(28, Qt.TransformationMode.SmoothTransformation)
                )
                alt_logo_yuklendi = True

        if self.koyu_mod:
            self.tema_btn.setText(" Açık Mod")
            self.tema_btn.setIcon(ikon_olustur("gunes", "#FACC15", 16))
            if not alt_logo_yuklendi:
                self.kurum_ikon_lbl.setPixmap(ikon_olustur("kurum", "#38BDF8", 15).pixmap(15, 15))
            self.saat_ikon_lbl.setPixmap(ikon_olustur("saat", "#38BDF8", 15).pixmap(15, 15))
        else:
            self.tema_btn.setText(" Koyu Mod")
            self.tema_btn.setIcon(ikon_olustur("ay", "#E2E8F0", 16))
            if not alt_logo_yuklendi:
                self.kurum_ikon_lbl.setPixmap(ikon_olustur("kurum", "#1D4ED8", 15).pixmap(15, 15))
            self.saat_ikon_lbl.setPixmap(ikon_olustur("saat", "#0F294A", 15).pixmap(15, 15))

        for satir, site in enumerate(self.siteler):
            self.tablo.setCellWidget(satir, 8, self._tablo_ac_butonu_olustur(site.url))