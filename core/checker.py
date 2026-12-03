import html
import re
import socket
import ssl
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional, Tuple
from urllib.parse import urlparse

from core.models import (
    KontrolSonucu,
    SiteDurumu,
    SiteKaydi,
    http_kodu_kisa_metin,
)

VARSAYILAN_USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/124.0.0.0 Safari/537.36 SBB-WebMonitor/1.0"
)
YAVAS_YANIT_ESIGI_MS = 3000
TITLE_DESENI = re.compile(r"<title[^>]*>(.*?)</title>", re.IGNORECASE | re.DOTALL)


def _html_baslik_ayikla(veri: bytes) -> str:
    """HTML içeriğinden <title> etiketini Türkçe karakter kodlamalarını koruyarak çıkarır."""
    if not veri:
        return "-"

    metin = ""
    for kodlama in ("utf-8", "iso-8859-9", "windows-1254", "latin-1"):
        try:
            metin = veri.decode(kodlama)
            break
        except UnicodeDecodeError:
            continue

    eslesme = TITLE_DESENI.search(metin)
    if not eslesme:
        return "-"

    temiz = html.unescape(eslesme.group(1))
    temiz = re.sub(r"\s+", " ", temiz).strip()
    return temiz[:140] if temiz else "-"


def _ssl_sertifika_kontrol(
    host: str,
    port: int,
    timeout: float,
) -> Tuple[Optional[int], str, bool]:
    """
    Sunucunun SSL/TLS sertifikasını denetler.
    Dönüş: (kalan_gun, ssl_notu, dogrulama_hatasi_var_mi)
    """
    baglam = ssl.create_default_context()
    try:
        with socket.create_connection((host, port), timeout=timeout) as soket:
            with baglam.wrap_socket(soket, server_hostname=host) as tls:
                sertifika = tls.getpeercert()
                bitis_str = sertifika.get("notAfter") if sertifika else None
                if not bitis_str:
                    return None, "Sertifika tarihi okunamadı", False

                bitis_dt = datetime.strptime(bitis_str, "%b %d %H:%M:%S %Y %Z").replace(
                    tzinfo=timezone.utc
                )
                simdi_utc = datetime.now(timezone.utc)
                kalan_gun = (bitis_dt - simdi_utc).days

                if kalan_gun < 0:
                    return 0, "SSL Doğrulama Hatası: certificate has expired", True
                if kalan_gun <= 7:
                    return kalan_gun, f"Kritik: Sertifika {kalan_gun} gün içinde doluyor", True
                if kalan_gun <= 30:
                    return kalan_gun, f"Uyarı: Sertifika {kalan_gun} gün içinde doluyor", True
                return kalan_gun, f"Geçerli ({kalan_gun} gün kaldı)", False

    except ssl.SSLCertVerificationError as e:
        neden = getattr(e, "verify_message", "") or str(e)
        return 0, f"SSL Doğrulama Hatası: {neden}", True
    except (ssl.SSLError, socket.timeout, TimeoutError, ConnectionError, OSError) as e:
        return None, f"TLS Bağlantı Hatası: {e}", False


def _http_istegi_yap(
    url: str,
    timeout: float,
    ssl_dogrula: bool = True,
) -> Tuple[Optional[int], Optional[int], str, str, str]:
    """
    Tek bir HTTP veya HTTPS isteği yürütür.
    Dönüş: (http_kodu, yanit_suresi_ms, sayfa_basligi, son_url, hata_metni)
    """
    istek = urllib.request.Request(
        url,
        headers={
            "User-Agent": VARSAYILAN_USER_AGENT,
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "tr-TR,tr;q=0.9,en-US;q=0.8,en;q=0.7",
        },
    )

    if url.lower().startswith("https://"):
        if ssl_dogrula:
            ssl_baglam = ssl.create_default_context()
        else:
            ssl_baglam = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
            ssl_baglam.check_hostname = False
            ssl_baglam.verify_mode = ssl.CERT_NONE
        acici = urllib.request.build_opener(urllib.request.HTTPSHandler(context=ssl_baglam))
    else:
        acici = urllib.request.build_opener()

    baslangic = time.perf_counter()
    try:
        with acici.open(istek, timeout=timeout) as yanit:
            govde = yanit.read(65536)
            gecen_ms = max(1, int((time.perf_counter() - baslangic) * 1000))
            baslik = _html_baslik_ayikla(govde)
            return yanit.getcode(), gecen_ms, baslik, yanit.geturl(), ""

    except urllib.error.HTTPError as e:
        gecen_ms = max(1, int((time.perf_counter() - baslangic) * 1000))
        try:
            govde = e.read(32768)
        except Exception:
            govde = b""
        baslik = _html_baslik_ayikla(govde)
        return e.code, gecen_ms, baslik, e.geturl(), ""

    except (socket.timeout, TimeoutError):
        return None, None, "-", url, f"Bağlantı Zaman Aşımı (>{int(timeout)} sn)"

    except urllib.error.URLError as e:
        sebep = e.reason
        if isinstance(sebep, (socket.timeout, TimeoutError)):
            return None, None, "-", url, f"Bağlantı Zaman Aşımı (>{int(timeout)} sn)"
        if isinstance(sebep, socket.gaierror):
            return None, None, "-", url, "DNS Çözümlenemedi (Alan adı bulunamadı)"
        return None, None, "-", url, f"Bağlantı Hatası: {sebep}"

    except Exception as e:
        return None, None, "-", url, f"Bağlantı Hatası: {e}"


def _yanit_degerlendir(
    site: SiteKaydi,
    http_kodu: int,
    yanit_suresi_ms: int,
    sayfa_basligi: str,
    son_url: str,
    ssl_kalan_gun: Optional[int],
    ssl_notu: str,
    ssl_hatali: bool,
    http_fallback_kullanildi: bool = False,
) -> KontrolSonucu:
    """Alınan HTTP kodu, yanıt süresi ve SSL bilgisine göre nihai durum kararını üretir."""
    fallback_etiket = " [HTTP Port 80 Fallback]" if http_fallback_kullanildi else ""

    if 200 <= http_kodu < 400:
        if http_fallback_kullanildi:
            durum = SiteDurumu.UYARI
            aciklama = f"HTTP (Port 80) üzerinden erişilebilir — HTTPS kapalı ({yanit_suresi_ms} ms)"
        elif ssl_hatali:
            durum = SiteDurumu.UYARI
            aciklama = ssl_notu
        elif yanit_suresi_ms > YAVAS_YANIT_ESIGI_MS:
            durum = SiteDurumu.UYARI
            aciklama = f"Yavaş yanıt ({yanit_suresi_ms} ms)"
        else:
            durum = SiteDurumu.CEVRIMICI
            aciklama = f"Erişilebilir ({yanit_suresi_ms} ms)"
    elif http_kodu in (401, 403):
        durum = SiteDurumu.UYARI
        aciklama = f"{http_kodu_kisa_metin(http_kodu)} ({yanit_suresi_ms} ms){fallback_etiket}"
    else:
        durum = SiteDurumu.CEVRIMDISI
        aciklama = f"{http_kodu_kisa_metin(http_kodu)} ({yanit_suresi_ms} ms){fallback_etiket}"

    return KontrolSonucu(
        site=site,
        durum=durum,
        http_kodu=http_kodu,
        yanit_suresi_ms=yanit_suresi_ms,
        ssl_kalan_gun=ssl_kalan_gun,
        ssl_notu=ssl_notu,
        hata_mesaji=aciklama,
        sayfa_basligi=sayfa_basligi,
        son_url=son_url,
        kontrol_zamani=datetime.now(),
    )


def site_kontrol_et(site: SiteKaydi, timeout: float = 7.0) -> KontrolSonucu:
    """
    Bir web platformunu kontrol eder.
    HTTPS bağlantısı başarısız olursa otomatik olarak HTTP (Port 80) fallback dener.
    """
    hedef_url = site.url.strip()
    if "://" not in hedef_url:
        hedef_url = f"https://{hedef_url}"

    ayristirilmis = urlparse(hedef_url)
    sema = ayristirilmis.scheme.lower()
    host = ayristirilmis.hostname or ""
    port = ayristirilmis.port or (443 if sema == "https" else 80)

    if not host:
        return KontrolSonucu(
            site=site,
            durum=SiteDurumu.CEVRIMDISI,
            hata_mesaji="Geçersiz URL biçimi",
            son_url=hedef_url,
        )

    # 1. Ön DNS Çözümleme Kontrolü
    try:
        socket.getaddrinfo(host, port)
    except socket.gaierror:
        return KontrolSonucu(
            site=site,
            durum=SiteDurumu.CEVRIMDISI,
            hata_mesaji="DNS Çözümlenemedi (Alan adı bulunamadı)",
            son_url=hedef_url,
        )

    # 2. Doğrudan HTTP tanımlı adresler
    if sema == "http":
        http_kodu, ms, baslik, son_url, hata = _http_istegi_yap(hedef_url, timeout, ssl_dogrula=False)
        if http_kodu is None:
            return KontrolSonucu(
                site=site,
                durum=SiteDurumu.CEVRIMDISI,
                ssl_notu="HTTP (SSL yok)",
                hata_mesaji=hata,
                son_url=son_url,
            )
        return _yanit_degerlendir(
            site=site,
            http_kodu=http_kodu,
            yanit_suresi_ms=ms or 0,
            sayfa_basligi=baslik,
            son_url=son_url,
            ssl_kalan_gun=None,
            ssl_notu="HTTP (SSL kullanılmıyor)",
            ssl_hatali=False,
            http_fallback_kullanildi=False,
        )

    # 3. HTTPS Denemesi (Sertifika + HTTP Yanıtı)
    ssl_kalan_gun, ssl_notu, ssl_hatali = _ssl_sertifika_kontrol(host, port, timeout=min(timeout, 5.0))
    http_kodu, ms, baslik, son_url, https_hata = _http_istegi_yap(
        hedef_url,
        timeout=timeout,
        ssl_dogrula=not ssl_hatali,
    )

    if http_kodu is not None:
        return _yanit_degerlendir(
            site=site,
            http_kodu=http_kodu,
            yanit_suresi_ms=ms or 0,
            sayfa_basligi=baslik,
            son_url=son_url,
            ssl_kalan_gun=ssl_kalan_gun,
            ssl_notu=ssl_notu,
            ssl_hatali=ssl_hatali,
            http_fallback_kullanildi=False,
        )

    # 4. Otomatik HTTP (Port 80) Fallback (Özel port belirtilmemişse)
    if ayristirilmis.port is None:
        http_url = "http://" + hedef_url[len("https://"):]
        fb_kodu, fb_ms, fb_baslik, fb_son_url, _fb_hata = _http_istegi_yap(
            http_url,
            timeout=min(timeout, 5.0),
            ssl_dogrula=False,
        )
        if fb_kodu is not None:
            return _yanit_degerlendir(
                site=site,
                http_kodu=fb_kodu,
                yanit_suresi_ms=fb_ms or 0,
                sayfa_basligi=fb_baslik,
                son_url=fb_son_url,
                ssl_kalan_gun=None,
                ssl_notu="HTTPS kapalı (HTTP Port 80 üzerinden yanıt alındı)",
                ssl_hatali=False,
                http_fallback_kullanildi=True,
            )

    return KontrolSonucu(
        site=site,
        durum=SiteDurumu.CEVRIMDISI,
        ssl_kalan_gun=ssl_kalan_gun,
        ssl_notu=ssl_notu if ssl_hatali else "",
        hata_mesaji=https_hata or "Erişim sağlanamadı",
        son_url=hedef_url,
    )


def favicon_indir(url: str, hedef_klasor: Path, timeout: float = 4.0) -> Optional[Path]:
    """Kurum web sitesinin favicon simgesini yerel önbelleğe indirir (HTTPS -> HTTP fallback destekli)."""
    hedef_klasor.mkdir(parents=True, exist_ok=True)
    ayristirilmis = urlparse(url if "://" in url else f"https://{url}")
    host = (ayristirilmis.hostname or "").lower()
    if not host:
        return None

    guvenli_ad = host.replace(":", "_").replace("/", "_")
    kayit_yolu = hedef_klasor / f"{guvenli_ad}.ico"
    if kayit_yolu.exists() and kayit_yolu.stat().st_size > 0:
        return kayit_yolu

    ssl_baglam = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    ssl_baglam.check_hostname = False
    ssl_baglam.verify_mode = ssl.CERT_NONE
    acici = urllib.request.build_opener(urllib.request.HTTPSHandler(context=ssl_baglam))

    aday_urller = [f"{ayristirilmis.scheme or 'https'}://{ayristirilmis.netloc}/favicon.ico"]
    if (ayristirilmis.scheme or "https").lower() == "https" and ayristirilmis.port is None:
        aday_urller.append(f"http://{host}/favicon.ico")

    for ikon_url in aday_urller:
        try:
            istek = urllib.request.Request(ikon_url, headers={"User-Agent": VARSAYILAN_USER_AGENT})
            with acici.open(istek, timeout=timeout) as yanit:
                veri = yanit.read(131072)
                icerik_turu = yanit.headers.get("Content-Type", "").lower()
                if veri and ("image" in icerik_turu or "icon" in icerik_turu or veri[:4] == b"\x00\x00\x01\x00"):
                    kayit_yolu.write_bytes(veri)
                    return kayit_yolu
        except Exception:
            continue

    return None