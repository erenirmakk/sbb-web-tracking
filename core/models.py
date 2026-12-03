from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Dict, Optional, Tuple


class SiteDurumu(str, Enum):
    CEVRIMICI = "Çevrimiçi"
    UYARI = "Uyarılı"
    CEVRIMDISI = "Çevrimdışı"
    BEKLIYOR = "Bekliyor"


HTTP_DURUM_SOZLUGU: Dict[int, Tuple[str, str]] = {
    100: ("Devam", "İstek alındı, istemcinin devam etmesi bekleniyor"),
    101: ("Protokol Değişimi", "Sunucu protokol değiştirme isteğini kabul etti"),
    200: ("OK", "İstek başarıyla tamamlandı"),
    201: ("Oluşturuldu", "Yeni kaynak başarıyla oluşturuldu"),
    202: ("Kabul Edildi", "İstek alındı ancak henüz işlenmedi"),
    204: ("İçerik Yok", "İstek başarılı, döndürülecek içerik bulunmuyor"),
    206: ("Kısmi İçerik", "Kaynağın yalnızca istenen bölümü döndürüldü"),
    301: ("Kalıcı Yönl.", "Sayfa kalıcı olarak yeni bir adrese taşındı"),
    302: ("Geçici Yönl.", "Sayfa geçici olarak başka bir adrese yönlendirildi"),
    303: ("Diğerine Bak", "Yanıt başka bir adres üzerinden GET ile alınmalı"),
    304: ("Değişmedi", "Önbellekteki sürüm güncel, yeniden indirilmedi"),
    307: ("Geçici Yönl.", "İstek yöntemi korunarak geçici yönlendirme yapıldı"),
    308: ("Kalıcı Yönl.", "İstek yöntemi korunarak kalıcı yönlendirme yapıldı"),
    400: ("Hatalı İstek", "Sunucu sözdizimi hatası nedeniyle isteği anlayamadı"),
    401: ("Yetkisiz", "Kimlik doğrulaması (oturum açma) gerekiyor"),
    403: ("Erişim Yasak", "Sunucu veya güvenlik duvarı (WAF) erişimi reddetti"),
    404: ("Bulunamadı", "İstenen sayfa veya kaynak sunucuda bulunamadı"),
    405: ("İzin Verilmedi", "Kullanılan HTTP yöntemi bu adres için desteklenmiyor"),
    406: ("Kabul Edilemez", "İstenen içerik biçimi sunucu tarafından sunulamıyor"),
    408: ("Zaman Aşımı", "Sunucu istemciden gelen isteği beklerken zaman aşımına uğradı"),
    409: ("Çakışma", "İstek sunucudaki mevcut kaynak durumuyla çakışıyor"),
    410: ("Kalıcı Silinmiş", "Kaynak kalıcı olarak kaldırılmış ve artık mevcut değil"),
    413: ("Veri Çok Büyük", "Gönderilen istek boyutu sunucu sınırını aşıyor"),
    415: ("Desteklenmeyen Tür", "Gönderilen veri biçimi sunucu tarafından desteklenmiyor"),
    422: ("İşlenemeyen Veri", "İstek biçimi doğru ancak içerik doğrulaması başarısız"),
    429: ("Çok Fazla İstek", "Kısa sürede çok fazla istek gönderildi (Hız sınırı)"),
    500: ("Sunucu Hatası", "Sunucu içinde beklenmeyen bir yazılım veya yapılandırma hatası oluştu"),
    501: ("Uygulanmamış", "Sunucu bu istek yöntemini desteklemiyor"),
    502: ("Hatalı Ağ Geçidi", "Ara sunucu (Proxy/Gateway) üst sunucudan geçersiz yanıt aldı"),
    503: ("Hizmet Dışı", "Sunucu bakım nedeniyle veya aşırı yük altında geçici olarak kapalı"),
    504: ("Ağ Geçidi Zaman Aşımı", "Ara sunucu üst sunucudan zamanında yanıt alamadı"),
}


def http_kodu_kisa_metin(kod: Optional[int]) -> str:
    """Tablo ve rapor hücreleri için '200 OK', '404 Bulunamadı' biçiminde kısa metin döndürür."""
    if kod is None:
        return "-"
    bilgi = HTTP_DURUM_SOZLUGU.get(kod)
    if bilgi:
        return f"{kod} {bilgi[0]}"
    if 200 <= kod < 300:
        return f"{kod} Başarılı"
    if 300 <= kod < 400:
        return f"{kod} Yönlendirme"
    if 400 <= kod < 500:
        return f"{kod} İstemci Hatası"
    if 500 <= kod < 600:
        return f"{kod} Sunucu Hatası"
    return str(kod)


def http_kodu_tam_metin(kod: Optional[int]) -> str:
    """Detay ekranı ve ipucu balonları için kodun tam açıklamasını döndürür."""
    if kod is None:
        return "Yanıt Yok"
    bilgi = HTTP_DURUM_SOZLUGU.get(kod)
    if bilgi:
        return f"{kod} ({bilgi[0]}) — {bilgi[1]}"
    return http_kodu_kisa_metin(kod)


@dataclass
class SiteKaydi:
    kurum_adi: str
    url: str
    tur: str = "Alt Alan Adı (Subdomain)"
    resmi_listede: str = "Hayır"
    aciklama: str = ""


@dataclass
class KontrolSonucu:
    site: SiteKaydi
    durum: SiteDurumu
    http_kodu: Optional[int] = None
    yanit_suresi_ms: Optional[int] = None
    ssl_kalan_gun: Optional[int] = None
    ssl_notu: str = ""
    hata_mesaji: str = ""
    sayfa_basligi: str = "-"
    son_url: str = ""
    kontrol_zamani: datetime = field(default_factory=datetime.now)