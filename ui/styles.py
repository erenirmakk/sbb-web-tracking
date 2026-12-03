ACIK_TEMA = """
QMainWindow, #MerkezWidget {
    background-color: #F1F5F9;
    color: #0F172A;
    font-family: "Segoe UI", "DejaVu Sans", sans-serif;
    font-size: 13px;
}

/* Üst Kurumsal Başlık */
#UstBaslik {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #0B2545, stop:1 #133C6B);
    border-bottom: 2px solid #091D36;
}
#BaslikAna {
    color: #FFFFFF;
    font-size: 18px;
    font-weight: 700;
    background: transparent;
}
#BaslikAlt {
    color: #CBD5E1;
    font-size: 12px;
    font-weight: 500;
    background: transparent;
}

/* Üst Bar Kontrolleri */
#HeaderCombo {
    background-color: #1B4270;
    color: #FFFFFF;
    border: 1px solid #356091;
    border-radius: 7px;
    padding: 6px 12px;
    min-height: 22px;
    font-weight: 600;
}
#HeaderCombo:hover {
    background-color: #235086;
}
#HeaderCombo::drop-down {
    border: none;
    width: 22px;
}
#HeaderCombo QAbstractItemView {
    background-color: #FFFFFF;
    color: #0F172A;
    border: 1px solid #CBD5E1;
    selection-background-color: #DBEAFE;
    selection-color: #1E3A8A;
    outline: none;
}

#AnaButon {
    background-color: #2563EB;
    color: #FFFFFF;
    border: none;
    border-radius: 7px;
    padding: 7px 14px;
    font-weight: 600;
}
#AnaButon:hover {
    background-color: #1D4ED8;
}
#AnaButon:disabled {
    background-color: #64748B;
    color: #E2E8F0;
}

#EkleButon {
    background-color: #0F766E;
    color: #FFFFFF;
    border: none;
    border-radius: 7px;
    padding: 7px 14px;
    font-weight: 600;
}
#EkleButon:hover {
    background-color: #0D9488;
}

#IkincilButon {
    background-color: #1E4976;
    color: #FFFFFF;
    border: 1px solid #3B6998;
    border-radius: 7px;
    padding: 7px 13px;
    font-weight: 600;
}
#IkincilButon:hover {
    background-color: #285B8F;
}

/* KPI Kartları */
#KpiKart {
    background-color: #FFFFFF;
    border: 1px solid #DCE3EC;
    border-radius: 10px;
}
#KpiKart:hover {
    border: 1px solid #94A3B8;
    background-color: #FAFCFF;
}
#KpiBaslik {
    color: #475569;
    font-size: 12px;
    font-weight: 600;
    background: transparent;
}
#KpiDeger {
    font-size: 22px;
    font-weight: 700;
    background: transparent;
}

/* Arama ve Filtre Çubuğu */
QLineEdit {
    background-color: #FFFFFF;
    color: #0F172A;
    border: 1px solid #CBD5E1;
    border-radius: 7px;
    padding: 7px 12px;
    selection-background-color: #2563EB;
    selection-color: #FFFFFF;
}
QLineEdit:focus {
    border: 1px solid #2563EB;
}
QLineEdit::placeholder {
    color: #64748B;
}

#FiltreCombo, QDialog QComboBox {
    background-color: #FFFFFF;
    color: #0F172A;
    border: 1px solid #CBD5E1;
    border-radius: 7px;
    padding: 7px 12px;
}
#FiltreCombo:hover, QDialog QComboBox:hover {
    border: 1px solid #94A3B8;
}
#FiltreCombo QAbstractItemView, QDialog QComboBox QAbstractItemView {
    background-color: #FFFFFF;
    color: #0F172A;
    border: 1px solid #CBD5E1;
    selection-background-color: #DBEAFE;
    selection-color: #1E3A8A;
    outline: none;
}

/* Ana İzleme Tablosu */
QTableWidget {
    background-color: #FFFFFF;
    alternate-background-color: #F8FAFC;
    color: #0F172A;
    border: 1px solid #CBD5E1;
    border-radius: 10px;
    gridline-color: #E2E8F0;
    selection-background-color: #DBEAFE;
    selection-color: #0F172A;
    outline: none;
}
QTableWidget::item {
    color: #0F172A;
    padding: 4px;
}
QTableWidget::item:selected {
    background-color: #DBEAFE;
    color: #0F172A;
}
QHeaderView::section {
    background-color: #E2E8F0;
    color: #1E293B;
    font-weight: 700;
    font-size: 12px;
    padding: 9px 6px;
    border: none;
    border-bottom: 1px solid #CBD5E1;
    border-right: 1px solid #DCE3EC;
}

#HucreKap {
    background: transparent;
}
#KurumAdLbl {
    color: #0F172A;
    font-weight: 600;
    font-size: 13px;
    background: transparent;
}
#KurumUrlLbl {
    color: #475569;
    font-size: 11px;
    background: transparent;
}

#TabloAcButon {
    background-color: #EFF6FF;
    color: #1D4ED8;
    border: 1px solid #BFDBFE;
    border-radius: 6px;
    padding: 4px 8px;
    font-weight: 600;
    font-size: 12px;
}
#TabloAcButon:hover {
    background-color: #2563EB;
    color: #FFFFFF;
    border: 1px solid #2563EB;
}

/* Sağ Tık Menüsü */
QMenu {
    background-color: #FFFFFF;
    color: #0F172A;
    border: 1px solid #CBD5E1;
    border-radius: 8px;
    padding: 5px;
}
QMenu::item {
    padding: 7px 18px 7px 10px;
    border-radius: 5px;
    color: #0F172A;
}
QMenu::item:selected {
    background-color: #EFF6FF;
    color: #1D4ED8;
}
QMenu::item:disabled {
    color: #94A3B8;
}
QMenu::separator {
    height: 1px;
    background: #E2E8F0;
    margin: 4px 6px;
}

/* Alt Kurumsal Durum Çubuğu (Footer) */
#AltFooter {
    background-color: #FFFFFF;
    border-top: 1px solid #CBD5E1;
}
#KurumAltRozet {
    background-color: #EFF6FF;
    border: 1px solid #DBEAFE;
    border-radius: 8px;
}
#KurumAltLbl {
    color: #0F294A;
    font-size: 12px;
    font-weight: 700;
    background: transparent;
}
#TaramaDurumLbl {
    color: #475569;
    font-size: 12px;
    font-weight: 500;
    background: transparent;
}
#SaatRozet {
    background-color: #F8FAFC;
    border: 1px solid #CBD5E1;
    border-radius: 8px;
}
#SaatLbl {
    color: #0F294A;
    font-size: 12px;
    font-weight: 700;
    background: transparent;
}
QProgressBar {
    background-color: #E2E8F0;
    border: none;
    border-radius: 5px;
    text-align: center;
    color: #0F172A;
    font-size: 10px;
    font-weight: 700;
}
QProgressBar::chunk {
    background-color: #2563EB;
    border-radius: 5px;
}

/* Diyaloglar & Mesaj Kutuları */
QDialog, QMessageBox {
    background-color: #FFFFFF;
    color: #0F172A;
}
QDialog QLabel, QMessageBox QLabel, QCheckBox {
    color: #0F172A;
    background: transparent;
}
QDialog QPushButton, QMessageBox QPushButton {
    background-color: #F1F5F9;
    color: #0F172A;
    border: 1px solid #CBD5E1;
    border-radius: 6px;
    padding: 6px 14px;
    font-weight: 600;
    min-width: 72px;
}
QDialog QPushButton:hover, QMessageBox QPushButton:hover {
    background-color: #E2E8F0;
}
QDialog QPushButton#DialogAnaButon {
    background-color: #2563EB;
    color: #FFFFFF;
    border: none;
}
QDialog QPushButton#DialogAnaButon:hover {
    background-color: #1D4ED8;
}

/* Kaydırma Çubukları */
QScrollBar:vertical {
    background: #F1F5F9;
    width: 10px;
    border-radius: 5px;
}
QScrollBar::handle:vertical {
    background: #CBD5E1;
    border-radius: 5px;
    min-height: 24px;
}
QScrollBar::handle:vertical:hover {
    background: #94A3B8;
}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    height: 0px;
}
#LogoKapsul {
    background-color: #FFFFFF;
    border: 1px solid #CBD5E1;
    border-radius: 7px;
}
#AltLogoKapsul {
    background-color: #0B2545;
    border: 1px solid #1E3A5F;
    border-radius: 6px;
}
"""

KOYU_TEMA = """
QMainWindow, #MerkezWidget {
    background-color: #0B1120;
    color: #F1F5F9;
    font-family: "Segoe UI", "DejaVu Sans", sans-serif;
    font-size: 13px;
}

/* Üst Kurumsal Başlık */
#UstBaslik {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #0F172A, stop:1 #1E293B);
    border-bottom: 1px solid #334155;
}
#BaslikAna {
    color: #F8FAFC;
    font-size: 18px;
    font-weight: 700;
    background: transparent;
}
#BaslikAlt {
    color: #94A3B8;
    font-size: 12px;
    font-weight: 500;
    background: transparent;
}

/* Üst Bar Kontrolleri */
#HeaderCombo {
    background-color: #1E293B;
    color: #F8FAFC;
    border: 1px solid #334155;
    border-radius: 7px;
    padding: 6px 12px;
    min-height: 22px;
    font-weight: 600;
}
#HeaderCombo:hover {
    background-color: #273549;
}
#HeaderCombo::drop-down {
    border: none;
    width: 22px;
}
#HeaderCombo QAbstractItemView {
    background-color: #1E293B;
    color: #F8FAFC;
    border: 1px solid #334155;
    selection-background-color: #2563EB;
    selection-color: #FFFFFF;
    outline: none;
}

#AnaButon {
    background-color: #2563EB;
    color: #FFFFFF;
    border: none;
    border-radius: 7px;
    padding: 7px 14px;
    font-weight: 600;
}
#AnaButon:hover {
    background-color: #3B82F6;
}
#AnaButon:disabled {
    background-color: #334155;
    color: #94A3B8;
}

#EkleButon {
    background-color: #0D9488;
    color: #FFFFFF;
    border: none;
    border-radius: 7px;
    padding: 7px 14px;
    font-weight: 600;
}
#EkleButon:hover {
    background-color: #14B8A6;
}

#IkincilButon {
    background-color: #1E293B;
    color: #F8FAFC;
    border: 1px solid #475569;
    border-radius: 7px;
    padding: 7px 13px;
    font-weight: 600;
}
#IkincilButon:hover {
    background-color: #334155;
}

/* KPI Kartları */
#KpiKart {
    background-color: #111C30;
    border: 1px solid #24324A;
    border-radius: 10px;
}
#KpiKart:hover {
    border: 1px solid #3B82F6;
    background-color: #16233B;
}
#KpiBaslik {
    color: #94A3B8;
    font-size: 12px;
    font-weight: 600;
    background: transparent;
}
#KpiDeger {
    font-size: 22px;
    font-weight: 700;
    background: transparent;
}

/* Arama ve Filtre Çubuğu */
QLineEdit {
    background-color: #111C30;
    color: #F8FAFC;
    border: 1px solid #2A3B55;
    border-radius: 7px;
    padding: 7px 12px;
    selection-background-color: #2563EB;
    selection-color: #FFFFFF;
}
QLineEdit:focus {
    border: 1px solid #38BDF8;
}
QLineEdit::placeholder {
    color: #64748B;
}

#FiltreCombo, QDialog QComboBox {
    background-color: #111C30;
    color: #F8FAFC;
    border: 1px solid #2A3B55;
    border-radius: 7px;
    padding: 7px 12px;
}
#FiltreCombo:hover, QDialog QComboBox:hover {
    border: 1px solid #475569;
}
#FiltreCombo QAbstractItemView, QDialog QComboBox QAbstractItemView {
    background-color: #1E293B;
    color: #F8FAFC;
    border: 1px solid #334155;
    selection-background-color: #2563EB;
    selection-color: #FFFFFF;
    outline: none;
}

/* Ana İzleme Tablosu */
QTableWidget {
    background-color: #111C30;
    alternate-background-color: #162238;
    color: #E2E8F0;
    border: 1px solid #24324A;
    border-radius: 10px;
    gridline-color: #1E2E4A;
    selection-background-color: #1E3A5F;
    selection-color: #FFFFFF;
    outline: none;
}
QTableWidget::item {
    color: #E2E8F0;
    padding: 4px;
}
QTableWidget::item:selected {
    background-color: #1E3A5F;
    color: #FFFFFF;
}
QHeaderView::section {
    background-color: #0F172A;
    color: #CBD5E1;
    font-weight: 700;
    font-size: 12px;
    padding: 9px 6px;
    border: none;
    border-bottom: 1px solid #24324A;
    border-right: 1px solid #1E2E4A;
}

#HucreKap {
    background: transparent;
}
#KurumAdLbl {
    color: #F1F5F9;
    font-weight: 600;
    font-size: 13px;
    background: transparent;
}
#KurumUrlLbl {
    color: #94A3B8;
    font-size: 11px;
    background: transparent;
}

#TabloAcButon {
    background-color: #1E3A5F;
    color: #93C5FD;
    border: 1px solid #2B4F7E;
    border-radius: 6px;
    padding: 4px 8px;
    font-weight: 600;
    font-size: 12px;
}
#TabloAcButon:hover {
    background-color: #2563EB;
    color: #FFFFFF;
    border: 1px solid #3B82F6;
}

/* Sağ Tık Menüsü */
QMenu {
    background-color: #1E293B;
    color: #F1F5F9;
    border: 1px solid #334155;
    border-radius: 8px;
    padding: 5px;
}
QMenu::item {
    padding: 7px 18px 7px 10px;
    border-radius: 5px;
    color: #F1F5F9;
}
QMenu::item:selected {
    background-color: #2563EB;
    color: #FFFFFF;
}
QMenu::item:disabled {
    color: #64748B;
}
QMenu::separator {
    height: 1px;
    background: #334155;
    margin: 4px 6px;
}

/* Alt Kurumsal Durum Çubuğu (Footer) */
#AltFooter {
    background-color: #0F172A;
    border-top: 1px solid #24324A;
}
#KurumAltRozet {
    background-color: #162238;
    border: 1px solid #24324A;
    border-radius: 8px;
}
#KurumAltLbl {
    color: #E2E8F0;
    font-size: 12px;
    font-weight: 700;
    background: transparent;
}
#TaramaDurumLbl {
    color: #94A3B8;
    font-size: 12px;
    font-weight: 500;
    background: transparent;
}
#SaatRozet {
    background-color: #162238;
    border: 1px solid #2A3B55;
    border-radius: 8px;
}
#SaatLbl {
    color: #38BDF8;
    font-size: 12px;
    font-weight: 700;
    background: transparent;
}
QProgressBar {
    background-color: #1E293B;
    border: none;
    border-radius: 5px;
    text-align: center;
    color: #F8FAFC;
    font-size: 10px;
    font-weight: 700;
}
QProgressBar::chunk {
    background-color: #38BDF8;
    border-radius: 5px;
}

/* Diyaloglar & Mesaj Kutuları */
QDialog, QMessageBox {
    background-color: #0F172A;
    color: #F1F5F9;
}
QDialog QLabel, QMessageBox QLabel, QCheckBox {
    color: #E2E8F0;
    background: transparent;
}
QDialog QPushButton, QMessageBox QPushButton {
    background-color: #1E293B;
    color: #F1F5F9;
    border: 1px solid #334155;
    border-radius: 6px;
    padding: 6px 14px;
    font-weight: 600;
    min-width: 72px;
}
QDialog QPushButton:hover, QMessageBox QPushButton:hover {
    background-color: #334155;
}
QDialog QPushButton#DialogAnaButon {
    background-color: #2563EB;
    color: #FFFFFF;
    border: none;
}
QDialog QPushButton#DialogAnaButon:hover {
    background-color: #3B82F6;
}

/* Kaydırma Çubukları */
QScrollBar:vertical {
    background: #0F172A;
    width: 10px;
    border-radius: 5px;
}
QScrollBar::handle:vertical {
    background: #334155;
    border-radius: 5px;
    min-height: 24px;
}
QScrollBar::handle:vertical:hover {
    background: #475569;
}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    height: 0px;
}
#LogoKapsul {
    background-color: #F8FAFC;
    border: 1px solid #475569;
    border-radius: 7px;
}
#AltLogoKapsul {
    background-color: #0B2545;
    border: 1px solid #334155;
    border-radius: 6px;
}
"""