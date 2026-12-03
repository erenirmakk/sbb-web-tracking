import sys
from pathlib import Path

from PyQt6.QtWidgets import QApplication

from ui.main_window import AnaPencere


def main():
    proje_koku = Path(__file__).resolve().parent
    csv_yolu = proje_koku / "data" / "siteler.csv"
    ikon_klasoru = proje_koku / "assets" / "icons"

    uygulama = QApplication(sys.argv)
    uygulama.setApplicationName("SBB Kurumsal Web İzleme Paneli")

    pencere = AnaPencere(csv_yolu=csv_yolu, ikon_klasoru=ikon_klasoru)
    pencere.show()
    sys.exit(uygulama.exec())


if __name__ == "__main__":
    main()