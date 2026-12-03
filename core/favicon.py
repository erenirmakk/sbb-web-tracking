import asyncio
import re
from pathlib import Path
from typing import Dict, List
from urllib.parse import urlparse

import httpx

from .models import SiteKaydi


def domain_dosya_adi(url: str) -> str:
    host = (urlparse(url).hostname or "site").lower()
    return re.sub(r"[^a-z0-9_.-]", "_", host) + ".png"


def _ust_alan_adi(host: str) -> str | None:
    parcalar = host.split(".")
    # .bel.tr, .gov.tr, .com.tr gibi 3 parçalı uzantıları koru
    if len(parcalar) > 3 and parcalar[-1] == "tr" and parcalar[-2] in ("bel", "gov", "com", "org", "edu"):
        return ".".join(parcalar[-3:])
    if len(parcalar) > 2 and parcalar[-1] != "tr":
        return ".".join(parcalar[-2:])
    return None


async def _ikon_indir(istemci: httpx.AsyncClient, host: str) -> bytes | None:
    kaynak_url = f"https://www.google.com/s2/favicons?domain={host}&sz=64"
    try:
        yanit = await istemci.get(kaynak_url)
        # Google varsayılan boş küre ikonu genellikle çok küçük olur; geçerli PNG boyutunu kontrol et
        if yanit.status_code == 200 and len(yanit.content) > 400:
            return yanit.content
    except Exception:
        pass
    return None


async def faviconlari_hazirla(siteler: List[SiteKaydi], ikon_klasoru: str | Path) -> Dict[str, Path]:
    klasor = Path(ikon_klasoru)
    klasor.mkdir(parents=True, exist_ok=True)
    sonuc_haritasi: Dict[str, Path] = {}

    basliklar = {"User-Agent": "Mozilla/5.0 (X11; Linux aarch64) Chrome/128.0.0.0 Safari/537.36"}

    async with httpx.AsyncClient(timeout=6.0, follow_redirects=True, headers=basliklar) as istemci:
        async def islem(site: SiteKaydi):
            dosya = klasor / domain_dosya_adi(site.url)
            if dosya.exists() and dosya.stat().st_size > 400:
                sonuc_haritasi[site.url] = dosya
                return

            host = (urlparse(site.url).hostname or "").lower()
            if not host:
                return

            veri = await _ikon_indir(istemci, host)
            if not veri:
                ust_host = _ust_alan_adi(host)
                if ust_host and ust_host != host:
                    veri = await _ikon_indir(istemci, ust_host)

            if veri:
                dosya.write_bytes(veri)
                sonuc_haritasi[site.url] = dosya

        await asyncio.gather(*(islem(s) for s in siteler))

    return sonuc_haritasi