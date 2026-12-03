import csv
import html
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional

from core.models import KontrolSonucu, SiteDurumu, SiteKaydi, http_kodu_kisa_metin


def sure_formatla(saniye: Optional[int]) -> str:
    """Saniye cinsinden süreyi okunabilir Türkçe metne çevirir."""
    if saniye is None or saniye < 0:
        return "-"
    if saniye < 60:
        return f"{saniye} sn"
    dakika, sn = divmod(saniye, 60)
    if dakika < 60:
        return f"{dakika} dk {sn} sn"
    saat, dk = divmod(dakika, 60)
    return f"{saat} sa {dk} dk"


class GecmisYoneticisi:
    """Kesinti ve erişim olaylarını SQLite üzerinde saklar ve rapor çıktıları üretir."""

    def __init__(self, db_yolu: Path):
        self.db_yolu = Path(db_yolu)
        self.db_yolu.parent.mkdir(parents=True, exist_ok=True)
        self._tablo_hazirla()

    def _baglan(self) -> sqlite3.Connection:
        bag = sqlite3.connect(str(self.db_yolu))
        bag.row_factory = sqlite3.Row
        return bag

    def _tablo_hazirla(self):
        with self._baglan() as bag:
            bag.execute(
                """
                CREATE TABLE IF NOT EXISTS olay_gecmisi (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    kurum_adi TEXT NOT NULL,
                    url TEXT NOT NULL,
                    olay_turu TEXT NOT NULL,
                    baslangic_zamani TEXT NOT NULL,
                    bitis_zamani TEXT,
                    sure_saniye INTEGER,
                    detay TEXT
                )
                """
            )
            bag.execute(
                "CREATE INDEX IF NOT EXISTS idx_olay_url ON olay_gecmisi (url, bitis_zamani)"
            )

    def olay_kaydet_veya_guncelle(
        self,
        sonuc: KontrolSonucu,
        onceki_sonuc: Optional[KontrolSonucu],
    ):
        """Durum değişikliklerini ve kesinti sürelerini veritabanına işler."""
        simdi = sonuc.kontrol_zamani or datetime.now()
        simdi_iso = simdi.isoformat(timespec="seconds")

        with self._baglan() as bag:
            acik_kesinti = bag.execute(
                """
                SELECT id, baslangic_zamani FROM olay_gecmisi
                WHERE url = ? AND olay_turu = 'KESİNTİ' AND bitis_zamani IS NULL
                ORDER BY id DESC LIMIT 1
                """,
                (sonuc.site.url,),
            ).fetchone()

            if sonuc.durum == SiteDurumu.CEVRIMDISI:
                if acik_kesinti is None:
                    bag.execute(
                        """
                        INSERT INTO olay_gecmisi
                            (kurum_adi, url, olay_turu, baslangic_zamani, bitis_zamani, sure_saniye, detay)
                        VALUES (?, ?, 'KESİNTİ', ?, NULL, NULL, ?)
                        """,
                        (
                            sonuc.site.kurum_adi,
                            sonuc.site.url,
                            simdi_iso,
                            sonuc.hata_mesaji or "Erişim sağlanamadı",
                        ),
                    )
            else:
                if acik_kesinti is not None:
                    try:
                        baslangic_dt = datetime.fromisoformat(acik_kesinti["baslangic_zamani"])
                        gecen_sn = max(1, int((simdi - baslangic_dt).total_seconds()))
                    except Exception:
                        gecen_sn = None

                    bag.execute(
                        """
                        UPDATE olay_gecmisi
                        SET bitis_zamani = ?, sure_saniye = ?
                        WHERE id = ?
                        """,
                        (simdi_iso, gecen_sn, acik_kesinti["id"]),
                    )

                    bag.execute(
                        """
                        INSERT INTO olay_gecmisi
                            (kurum_adi, url, olay_turu, baslangic_zamani, bitis_zamani, sure_saniye, detay)
                        VALUES (?, ?, 'ERİŞİM SAĞLANDI', ?, ?, ?, ?)
                        """,
                        (
                            sonuc.site.kurum_adi,
                            sonuc.site.url,
                            simdi_iso,
                            simdi_iso,
                            gecen_sn,
                            f"Tekrar çevrimiçi ({sonuc.yanit_suresi_ms} ms)"
                            if sonuc.yanit_suresi_ms is not None
                            else "Tekrar çevrimiçi",
                        ),
                    )
                elif (
                    onceki_sonuc is not None
                    and onceki_sonuc.durum != SiteDurumu.UYARI
                    and sonuc.durum == SiteDurumu.UYARI
                ):
                    bag.execute(
                        """
                        INSERT INTO olay_gecmisi
                            (kurum_adi, url, olay_turu, baslangic_zamani, bitis_zamani, sure_saniye, detay)
                        VALUES (?, ?, 'UYARI', ?, ?, NULL, ?)
                        """,
                        (
                            sonuc.site.kurum_adi,
                            sonuc.site.url,
                            simdi_iso,
                            simdi_iso,
                            sonuc.hata_mesaji,
                        ),
                    )

    def kayitlari_getir(
        self,
        limit: int = 500,
        sadece_kesintiler: bool = False,
    ) -> List[Dict]:
        sorgu = "SELECT * FROM olay_gecmisi"
        parametreler: list = []
        if sadece_kesintiler:
            sorgu += " WHERE olay_turu = 'KESİNTİ'"
        sorgu += " ORDER BY id DESC LIMIT ?"
        parametreler.append(limit)

        with self._baglan() as bag:
            satirlar = bag.execute(sorgu, parametreler).fetchall()
            return [dict(s) for s in satirlar]

    def gecmisi_temizle(self):
        with self._baglan() as bag:
            bag.execute("DELETE FROM olay_gecmisi")

    def gecmis_csv_aktar(self, dosya_yolu: Path, kayitlar: List[Dict]):
        with dosya_yolu.open("w", encoding="utf-8-sig", newline="") as f:
            yazici = csv.writer(f, delimiter=";")
            yazici.writerow(
                ["Tarih / Saat", "Kurum / Platform", "URL", "Olay Türü", "Kesinti Süresi", "Açıklama / Hata"]
            )
            for k in kayitlar:
                try:
                    tarih_str = datetime.fromisoformat(k["baslangic_zamani"]).strftime("%d.%m.%Y %H:%M:%S")
                except Exception:
                    tarih_str = k["baslangic_zamani"]

                if k["olay_turu"] == "KESİNTİ" and k["bitis_zamani"] is None:
                    sure_str = "Devam Ediyor"
                else:
                    sure_str = sure_formatla(k["sure_saniye"])

                yazici.writerow(
                    [
                        tarih_str,
                        k["kurum_adi"],
                        k["url"],
                        k["olay_turu"],
                        sure_str,
                        k["detay"] or "-",
                    ]
                )

    @staticmethod
    def anlik_csv_rapor_olustur(
        dosya_yolu: Path,
        siteler: List[SiteKaydi],
        sonuclar: Dict[str, KontrolSonucu],
    ):
        with dosya_yolu.open("w", encoding="utf-8-sig", newline="") as f:
            yazici = csv.writer(f, delimiter=";")
            yazici.writerow(
                [
                    "Sıra",
                    "Kurum / Platform",
                    "URL",
                    "Tür",
                    "Durum",
                    "HTTP Kodu",
                    "Yanıt Süresi (ms)",
                    "SSL Kalan Gün",
                    "Açıklama / Hata",
                    "Son Kontrol",
                ]
            )
            for idx, site in enumerate(siteler, start=1):
                sonuc = sonuclar.get(site.url)
                yazici.writerow(
                    [
                        idx,
                        site.kurum_adi,
                        site.url,
                        site.tur,
                        sonuc.durum.value if sonuc else SiteDurumu.BEKLIYOR.value,
                        http_kodu_kisa_metin(sonuc.http_kodu) if sonuc else "-",
                        sonuc.yanit_suresi_ms if (sonuc and sonuc.yanit_suresi_ms is not None) else "-",
                        sonuc.ssl_kalan_gun if (sonuc and sonuc.ssl_kalan_gun is not None) else "-",
                        sonuc.hata_mesaji if sonuc else "Tarama bekleniyor",
                        sonuc.kontrol_zamani.strftime("%d.%m.%Y %H:%M:%S") if sonuc else "-",
                    ]
                )

    @staticmethod
    def anlik_html_rapor_olustur(
        siteler: List[SiteKaydi],
        sonuclar: Dict[str, KontrolSonucu],
    ) -> str:
        """PDF çıktısı için kurumsal HTML rapor şablonu üretir."""
        degerler = list(sonuclar.values())
        cevr = sum(1 for r in degerler if r.durum == SiteDurumu.CEVRIMICI)
        uyari = sum(1 for r in degerler if r.durum == SiteDurumu.UYARI)
        disi = sum(1 for r in degerler if r.durum == SiteDurumu.CEVRIMDISI)
        sureler = [
            r.yanit_suresi_ms
            for r in degerler
            if r.yanit_suresi_ms is not None and r.durum != SiteDurumu.CEVRIMDISI
        ]
        ort_ms = f"{int(sum(sureler) / len(sureler))} ms" if sureler else "-"
        rapor_zamani = datetime.now().strftime("%d.%m.%Y %H:%M:%S")

        satir_html_listesi: List[str] = []
        for idx, site in enumerate(siteler, start=1):
            sonuc = sonuclar.get(site.url)
            durum_str = sonuc.durum.value if sonuc else SiteDurumu.BEKLIYOR.value

            if sonuc and sonuc.durum == SiteDurumu.CEVRIMICI:
                renk, arka = "#166534", "#DCFCE7"
            elif sonuc and sonuc.durum == SiteDurumu.UYARI:
                renk, arka = "#92400E", "#FEF3C7"
            elif sonuc and sonuc.durum == SiteDurumu.CEVRIMDISI:
                renk, arka = "#991B1B", "#FEE2E2"
            else:
                renk, arka = "#475569", "#E2E8F0"

            http_str = html.escape(http_kodu_kisa_metin(sonuc.http_kodu)) if sonuc else "-"
            ms_str = f"{sonuc.yanit_suresi_ms}" if (sonuc and sonuc.yanit_suresi_ms is not None) else "-"
            ssl_str = f"{sonuc.ssl_kalan_gun}" if (sonuc and sonuc.ssl_kalan_gun is not None) else "-"
            aciklama_str = html.escape(sonuc.hata_mesaji if sonuc else "Tarama bekleniyor")
            kurum_str = html.escape(site.kurum_adi)
            url_str = html.escape(site.url)
            tur_str = "Ana Site" if "Ana" in site.tur else "Alt Alan Adı"

            satir_html_listesi.append(
                f"""
                <tr>
                    <td style="text-align:center;">{idx}</td>
                    <td><b>{kurum_str}</b><br><span style="color:#64748B; font-size:8pt;">{url_str}</span></td>
                    <td style="text-align:center;">{tur_str}</td>
                    <td style="text-align:center;">
                        <span style="background-color:{arka}; color:{renk}; padding:2px 6px; border-radius:4px; font-weight:bold;">
                            {durum_str}
                        </span>
                    </td>
                    <td style="text-align:center;">{http_str}</td>
                    <td style="text-align:center;">{ms_str}</td>
                    <td style="text-align:center;">{ssl_str}</td>
                    <td>{aciklama_str}</td>
                </tr>
                """
            )

        return f"""
        <html>
        <head>
            <meta charset="utf-8">
            <style>
                body {{ font-family: 'DejaVu Sans', Arial, sans-serif; color: #0F172A; font-size: 9pt; }}
                .ust {{ background-color: #0B2545; color: #FFFFFF; padding: 14px 18px; border-radius: 6px; }}
                .ust h1 {{ margin: 0; font-size: 14pt; }}
                .ust p {{ margin: 4px 0 0 0; font-size: 9pt; color: #CBD5E1; }}
                .ozet-tablo {{ width: 100%; border-collapse: separate; border-spacing: 8px; margin: 12px 0; }}
                .ozet-hucre {{ background-color: #F8FAFC; border: 1px solid #CBD5E1; border-radius: 6px; padding: 8px 12px; text-align: center; }}
                .ozet-baslik {{ font-size: 8pt; color: #475569; }}
                .ozet-deger {{ font-size: 13pt; font-weight: bold; margin-top: 2px; }}
                .veri-tablo {{ width: 100%; border-collapse: collapse; margin-top: 8px; font-size: 8.5pt; }}
                .veri-tablo th {{ background-color: #1E3A5F; color: #FFFFFF; padding: 7px 6px; text-align: left; border: 1px solid #1E3A5F; }}
                .veri-tablo td {{ padding: 6px; border: 1px solid #CBD5E1; vertical-align: middle; }}
                .veri-tablo tr:nth-child(even) {{ background-color: #F8FAFC; }}
                .alt-not {{ margin-top: 12px; font-size: 8pt; color: #64748B; text-align: right; }}
            </style>
        </head>
        <body>
            <div class="ust">
                <h1>Samsun Büyükşehir Belediyesi — Kurumsal Web İzleme Raporu</h1>
                <p>Bilgi İşlem Daire Başkanlığı  •  Rapor Tarihi: {rapor_zamani}</p>
            </div>

            <table class="ozet-tablo">
                <tr>
                    <td class="ozet-hucre"><div class="ozet-baslik">Toplam Platform</div><div class="ozet-deger" style="color:#2563EB;">{len(siteler)}</div></td>
                    <td class="ozet-hucre"><div class="ozet-baslik">Çevrimiçi</div><div class="ozet-deger" style="color:#16A34A;">{cevr}</div></td>
                    <td class="ozet-hucre"><div class="ozet-baslik">Uyarılı / Yavaş</div><div class="ozet-deger" style="color:#D97706;">{uyari}</div></td>
                    <td class="ozet-hucre"><div class="ozet-baslik">Çevrimdışı / Hatalı</div><div class="ozet-deger" style="color:#DC2626;">{disi}</div></td>
                    <td class="ozet-hucre"><div class="ozet-baslik">Ort. Yanıt Süresi</div><div class="ozet-deger" style="color:#0284C7;">{ort_ms}</div></td>
                </tr>
            </table>

            <table class="veri-tablo">
                <thead>
                    <tr>
                        <th style="width:4%; text-align:center;">#</th>
                        <th style="width:25%;">Kurum / Platform</th>
                        <th style="width:9%; text-align:center;">Tür</th>
                        <th style="width:10%; text-align:center;">Durum</th>
                        <th style="width:12%; text-align:center;">HTTP</th>
                        <th style="width:7%; text-align:center;">Süre (ms)</th>
                        <th style="width:7%; text-align:center;">SSL (Gün)</th>
                        <th style="width:26%;">Açıklama / Hata</th>
                    </tr>
                </thead>
                <tbody>
                    {''.join(satir_html_listesi)}
                </tbody>
            </table>

            <div class="alt-not">Samsun Büyükşehir Belediyesi Kurumsal Web İzleme Paneli tarafından oluşturulmuştur.</div>
        </body>
        </html>
        """