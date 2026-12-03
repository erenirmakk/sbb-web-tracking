import csv
from pathlib import Path
from typing import List
from .models import SiteKaydi


def siteleri_yukle(csv_yolu: str | Path) -> List[SiteKaydi]:
    yol = Path(csv_yolu)
    if not yol.exists():
        raise FileNotFoundError(f"Site listesi bulunamadı: {yol}")

    siteler: List[SiteKaydi] = []
    with yol.open(mode="r", encoding="utf-8-sig", newline="") as dosya:
        okuyucu = csv.DictReader(dosya)
        for satir in okuyucu:
            url = (satir.get("URL") or "").strip()
            if not url:
                continue
            siteler.append(
                SiteKaydi(
                    kurum_adi=(satir.get("Kurum Adı") or "").strip(),
                    url=url,
                    tur=(satir.get("Tür") or "").strip(),
                    resmi_listede=(satir.get("Resmi Listede Yer Alma Durumu") or "").strip(),
                    aciklama=(satir.get("Açıklama") or "").strip(),
                )
            )
    return siteler