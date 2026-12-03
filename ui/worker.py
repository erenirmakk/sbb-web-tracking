import html
import re
import socket
import ssl
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from urllib.error import HTTPError, URLError
from urllib.parse import urljoin, urlparse
from urllib.request import Request, build_opener, HTTPSHandler

from PyQt6.QtCore import QThread, pyqtSignal

from core.models import KontrolSonucu, SiteDurumu, SiteKaydi

TARAYICI_BASLIKLARI = {
    "User-Agent": (
        "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
    "Accept-Language": "tr-TR,tr;q=0.9,en-US;q=0.8,en;q=0.7",
    "Cache-Control": "no-cache",
    "Pragma": "no-cache",
}

YAVAS_ESIK_MS = 3000
SSL_UYARI_GUN = 30
ISTEK_ZAMAN_ASIMI = 10


class TaramaIscisi(QThread):
    """Web sitelerini eşzamanlı tarayan, SSL ve favicon denetimi yapan arka plan işçisi."""

    site_guncellendi = pyqtSignal(object)
    ikonlar_hazir = pyqtSignal(dict)
    tarama_bitti = pyqtSignal(list, float)
    hata_olustu = pyqtSignal(str)

    def __init__(
        self,
        siteler: List[SiteKaydi],
        ikon_klasoru: Path,
        ikon_indir: bool = False,
        maks_is_parcacigi: int = 10,
    ):
        super().__init__()
        self.siteler = list(siteler)
        self.ikon_klasoru = Path(ikon_klasoru)
        self.ikon_klasoru.mkdir(parents=True, exist_ok=True)
        self.ikon_indir = ikon_indir
        self.maks_is_parcacigi = maks_is_parcacigi

    def run(self):
        baslangic = time.perf_counter()
        sonuclar: List[KontrolSonucu] = []
        hazir_ikonlar: Dict[str, Path] = {}

        try:
            with ThreadPoolExecutor(max_workers=self.maks_is_parcacigi) as havuz:
                gorevler = {
                    havuz.submit(self._tek_site_isle, site): site for site in self.siteler
                }
                for tamamlanan in as_completed(gorevler):
                    sonuc, ikon_yolu = tamamlanan.result()
                    sonuclar.append(sonuc)
                    if ikon_yolu and ikon_yolu.exists():
                        hazir_ikonlar[sonuc.site.url] = ikon_yolu
                    self.site_guncellendi.emit(sonuc)

            if hazir_ikonlar:
                self.ikonlar_hazir.emit(hazir_ikonlar)

            toplam_sure = time.perf_counter() - baslangic
            self.tarama_bitti.emit(sonuclar, toplam_sure)
        except Exception as e:
            self.hata_olustu.emit(f"Tarama sırasında beklenmeyen hata: {e}")

    def _tek_site_isle(self, site: SiteKaydi) -> Tuple[KontrolSonucu, Optional[Path]]:
        sonuc, html_icerik, son_url = self._site_tara_retry(site)
        ikon_yolu = self._ikon_bul_veya_indir(site, son_url, html_icerik)
        return sonuc, ikon_yolu

    def _site_tara_retry(self, site: SiteKaydi) -> Tuple[KontrolSonucu, str, str]:
        sonuc, html_icerik, son_url = self._http_ve_ssl_kontrol(site)
        if sonuc.durum == SiteDurumu.CEVRIMDISI:
            time.sleep(0.8)
            sonuc, html_icerik, son_url = self._http_ve_ssl_kontrol(site)
        return sonuc, html_icerik, son_url

    def _http_ve_ssl_kontrol(self, site: SiteKaydi) -> Tuple[KontrolSonucu, str, str]:
        url = site.url.strip()
        if "://" not in url:
            url = f"https://{url}"

        ssl_baglam = ssl.create_default_context()
        ssl_baglam.check_hostname = False
        ssl_baglam.verify_mode = ssl.CERT_NONE
        acici = build_opener(HTTPSHandler(context=ssl_baglam))

        istek = Request(url, headers=TARAYICI_BASLIKLARI, method="GET")
        basla = time.perf_counter()

        http_kodu: Optional[int] = None
        son_url = url
        html_icerik = ""
        hata_metni = ""
        durum = SiteDurumu.CEVRIMICI

        try:
            with acici.open(istek, timeout=ISTEK_ZAMAN_ASIMI) as yanit:
                http_kodu = yanit.getcode()
                son_url = yanit.geturl() or url
                ham_veri = yanit.read(40_960)
                yanit_ms = int((time.perf_counter() - basla) * 1000)

                icerik_tipi = yanit.headers.get("Content-Type", "")
                html_icerik = self._metin_coz(ham_veri, icerik_tipi)
                hata_metni = f"Erişilebilir ({yanit_ms} ms)"

        except HTTPError as e:
            yanit_ms = int((time.perf_counter() - basla) * 1000)
            http_kodu = e.code
            son_url = e.geturl() or url
            try:
                ham_veri = e.read(20_480)
                html_icerik = self._metin_coz(ham_veri, e.headers.get("Content-Type", ""))
            except Exception:
                pass

            if http_kodu in (401, 403, 429):
                durum = SiteDurumu.UYARI
                hata_metni = f"Erişim Kısıtlı / WAF Koruması (HTTP {http_kodu})"
            elif http_kodu >= 500:
                durum = SiteDurumu.CEVRIMDISI
                hata_metni = f"Sunucu Hatası (HTTP {http_kodu})"
            else:
                durum = SiteDurumu.CEVRIMDISI
                hata_metni = f"Sayfa Bulunamadı / İstemci Hatası (HTTP {http_kodu})"

        except URLError as e:
            yanit_ms = None
            durum = SiteDurumu.CEVRIMDISI
            sebep = str(e.reason)
            if "Name or service not known" in sebep or "getaddrinfo" in sebep:
                hata_metni = "DNS Çözümlenemedi (Alan adı bulunamadı)"
            elif "timed out" in sebep.lower():
                hata_metni = f"Bağlantı Zaman Aşımı (>{ISTEK_ZAMAN_ASIMI} sn)"
            elif "Connection refused" in sebep:
                hata_metni = "Bağlantı Reddedildi (Sunucu portu kapalı)"
            else:
                hata_metni = f"Bağlantı Hatası: {sebep}"

        except socket.timeout:
            yanit_ms = None
            durum = SiteDurumu.CEVRIMDISI
            hata_metni = f"Zaman Aşımı (>{ISTEK_ZAMAN_ASIMI} sn)"

        except Exception as e:
            yanit_ms = None
            durum = SiteDurumu.CEVRIMDISI
            hata_metni = f"Ağ Hatası: {e}"

        # SSL Sertifika Denetimi
        ssl_gun, ssl_notu, ssl_sorunlu = self._ssl_denetle(son_url)

        # Uyarı Durumu Kontrolleri (Site açık ama performans veya SSL uyarısı var)
        uyari_notlari: List[str] = []
        if durum == SiteDurumu.CEVRIMICI:
            if yanit_ms is not None and yanit_ms > YAVAS_ESIK_MS:
                durum = SiteDurumu.UYARI
                uyari_notlari.append(f"Yavaş yanıt ({yanit_ms} ms)")

            if ssl_sorunlu:
                durum = SiteDurumu.UYARI
                uyari_notlari.append(ssl_notu)
            elif ssl_gun is not None and ssl_gun <= SSL_UYARI_GUN:
                durum = SiteDurumu.UYARI
                uyari_notlari.append(f"SSL bitimine {ssl_gun} gün kaldı")

            if uyari_notlari:
                hata_metni = " • ".join(uyari_notlari)

        sayfa_basligi = self._baslik_ayikla(html_icerik)

        return (
            KontrolSonucu(
                site=site,
                durum=durum,
                http_kodu=http_kodu,
                yanit_suresi_ms=yanit_ms,
                ssl_kalan_gun=ssl_gun,
                ssl_notu=ssl_notu,
                hata_mesaji=hata_metni,
                sayfa_basligi=sayfa_basligi,
                son_url=son_url,
                kontrol_zamani=datetime.now(),
            ),
            html_icerik,
            son_url,
        )

    def _ssl_denetle(self, url: str) -> Tuple[Optional[int], str, bool]:
        """HTTPS sunucusunun sertifika geçerliliğini ve kalan gün sayısını döndürür."""
        ayrisik = urlparse(url)
        if ayrisik.scheme.lower() != "https" or not ayrisik.hostname:
            return None, "HTTPS kullanılmıyor", True

        host = ayrisik.hostname
        port = ayrisik.port or 443

        try:
            baglam = ssl.create_default_context()
            with socket.create_connection((host, port), timeout=5) as soket:
                with baglam.wrap_socket(soket, server_hostname=host) as ssock:
                    sertifika = ssock.getpeercert()
                    bitis_str = sertifika.get("notAfter")
                    if not bitis_str:
                        return None, "Geçerli SSL", False

                    bitis = datetime.strptime(bitis_str, "%b %d %H:%M:%S %Y %Z").replace(
                        tzinfo=timezone.utc
                    )
                    kalan = (bitis - datetime.now(timezone.utc)).days
                    if kalan <= 0:
                        return 0, "Sertifika süresi dolmuş", True
                    return kalan, f"Geçerli ({bitis.strftime('%d.%m.%Y')})", False

        except ssl.SSLCertVerificationError as e:
            sebep = getattr(e, "verify_message", None) or str(e)
            return 0, f"SSL Doğrulama Hatası: {sebep}", True
        except Exception:
            return None, "SSL bilgisi alınamadı", False

    def _metin_coz(self, ham_veri: bytes, icerik_tipi: str) -> str:
        kodlama_eslesme = re.search(r"charset=([^\s;\"']+)", icerik_tipi, re.IGNORECASE)
        adaylar = []
        if kodlama_eslesme:
            adaylar.append(kodlama_eslesme.group(1).strip())
        adaylar.extend(["utf-8", "iso-8859-9", "windows-1254"])

        for kodlama in adaylar:
            try:
                return ham_veri.decode(kodlama)
            except Exception:
                continue
        return ham_veri.decode("utf-8", errors="replace")

    def _baslik_ayikla(self, html_metin: str) -> str:
        if not html_metin:
            return "-"
        eslesme = re.search(r"<title[^>]*>(.*?)</title>", html_metin, re.IGNORECASE | re.DOTALL)
        if not eslesme:
            return "-"
        temiz = re.sub(r"\s+", " ", html.unescape(eslesme.group(1))).strip()
        return temiz[:140] if temiz else "-"

    def _domain_anahtari(self, url: str) -> str:
        ayrisik = urlparse(url if "://" in url else f"https://{url}")
        host = (ayrisik.netloc or ayrisik.path).lower().strip()
        if host.startswith("www."):
            host = host[4:]
        return host.replace(":", "_").replace("/", "_")

    def _onbellek_ikon_bul(self, anahtar: str) -> Optional[Path]:
        for uzanti in (".png", ".ico", ".jpg", ".jpeg", ".webp"):
            aday = self.ikon_klasoru / f"{anahtar}{uzanti}"
            if aday.exists() and aday.stat().st_size > 64:
                return aday
        return None

    def _ikon_bul_veya_indir(
        self, site: SiteKaydi, son_url: str, html_icerik: str
    ) -> Optional[Path]:
        anahtar = self._domain_anahtari(site.url)
        mevcut = self._onbellek_ikon_bul(anahtar)
        if mevcut:
            return mevcut

        if not self.ikon_indir:
            return None

        aday_linkler: List[str] = []
        if html_icerik:
            for tag in re.findall(r"<link\b[^>]*>", html_icerik, re.IGNORECASE):
                rel_m = re.search(r"""rel\s*=\s*["']([^"']+)["']""", tag, re.IGNORECASE)
                href_m = re.search(r"""href\s*=\s*["']([^"']+)["']""", tag, re.IGNORECASE)
                if rel_m and href_m and "icon" in rel_m.group(1).lower():
                    aday_linkler.append(urljoin(son_url, href_m.group(1).strip()))

        ayrisik = urlparse(son_url)
        if ayrisik.scheme and ayrisik.netloc:
            aday_linkler.append(f"{ayrisik.scheme}://{ayrisik.netloc}/favicon.ico")

        ssl_baglam = ssl.create_default_context()
        ssl_baglam.check_hostname = False
        ssl_baglam.verify_mode = ssl.CERT_NONE
        acici = build_opener(HTTPSHandler(context=ssl_baglam))

        for ikon_url in aday_linkler:
            try:
                istek = Request(ikon_url, headers=TARAYICI_BASLIKLARI)
                with acici.open(istek, timeout=5) as yanit:
                    veri = yanit.read(262_144)
                    if len(veri) < 64:
                        continue
                    # HTML hata sayfası dönmüşse kaydetme
                    baslangic_kucuk = veri[:120].lstrip().lower()
                    if baslangic_kucuk.startswith((b"<!doctype", b"<html", b"<?xml")):
                        continue

                    uzanti = self._ikon_uzantisi_belirle(veri, ikon_url)
                    hedef = self.ikon_klasoru / f"{anahtar}{uzanti}"
                    hedef.write_bytes(veri)
                    return hedef
            except Exception:
                continue

        return None

    def _ikon_uzantisi_belirle(self, veri: bytes, ikon_url: str) -> str:
        if veri.startswith(b"\x89PNG"):
            return ".png"
        if veri.startswith(b"\xff\xd8\xff"):
            return ".jpg"
        if veri.startswith(b"RIFF") and veri[8:12] == b"WEBP":
            return ".webp"
        if veri.startswith(b"\x00\x00\x01\x00"):
            return ".ico"
        yol_uzanti = Path(urlparse(ikon_url).path).suffix.lower()
        return yol_uzanti if yol_uzanti in {".png", ".ico", ".jpg", ".jpeg", ".webp"} else ".png"