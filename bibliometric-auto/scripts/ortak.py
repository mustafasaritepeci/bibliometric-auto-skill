#!/usr/bin/env python3
"""ortak.py - ayarlar, istatistikler ve sonuç kabı (diğer betikler kullanır)."""
import copy, json, math, os, re, sys
import numpy as np
import pandas as pd

SURUM = "1.0.0"
TOHUM = 42

VARSAYILAN = {
    "proje": "analiz",
    "dil": "tr",                       # tr | en : tablo, şekil ve rapor dili
    "arama_tarihi": None,              # YYYY-AA-GG (zorunlu)
    "veri_kaynagi": None,              # notlarda geçen kaynak adı; boşsa veriden yazılır
    "arastirma_sorulari": {},          # {"AS1": ["performans"], "AS2": ["entelektuel", "sosyal", "kavramsal"], ...}
    "kayit": {
        "atif_olcusu": "buyuk",        # buyuk | scopus | wos | wos_tum
        "yazar_anahtari": "otomatik",  # otomatik | kimlik | tam_ad | soyad_basharf
        "mukerrer": "sor",             # sor | birlestir | koru
        "dahil_disi": "sor",           # inclusion_decision 'Dahil' olmayan satırlar: sor | cikar | koru
    },
    "donemler": None,                  # [[null, 2022], [2023, 2024], [2025, null]]; boşsa yaklaşık eşit yayınlı 3 dönem
    "karsilastirma_yili": None,        # iki dönemli karşılaştırmada ikinci dönemin ilk yılı; boşsa son dönemin ilk yılı
    "buyume_araliklari": None,         # [[2015, 2025]]; boşsa ilk yıl – son tamamlanmış yıl
    "anahtar_kelime": {
        "duzey": "gelismis",           # temel: küçük harf + tekil + sözlük; gelismis: ek olarak yazım, ayraç ve kısaltma birleştirmeleri
        "esanlamlilar": None,          # CSV/TXT: label, replace by
        "genel_terimler": [],          # küme etiketlerinde kullanılmayacak terimler
        "arama_terimleri": None,       # düzenli ifade: arama bloğu terimleri (F1 çiftlerinde işaretlenir)
    },
    "kurum_adlari": None,              # JSON: {"kurum anahtarı": "Gösterilecek ad"}
    "ek_kaynakca": None,               # JSON: {"record_id": {"references_scopus": "...", "references_wos": "..."}}
    "kodlama_sozlugu": None,           # JSON: konuya özel kodlama sözlüğü
    "parametreler": {
        "tablo_satir": 20,
        "asgari_terim": None,          # boşsa n < 200 → 3; 200–1.000 → 5; > 1.000 → 10
        "es_kelime_dugum": 50, "ortak_yazarlik_dugum": 50, "kurum_dugum": 50, "ulke_dugum": 40, "ortak_atif_dugum": 50,
        "ortaklik_asgari_yayin": 2,
        "eslesme_asgari_ortak": 2, "eslesme_asgari_atif": 0, "eslesme_asgari_kaynakca": 5, "eslesme_azami_belge": 500,
        "tarih_yazimi_dugum": 30, "rpys_baslangic": 1950, "rpys_tepe_son_yil": None,
        "patlama_s": 2.0, "patlama_gama": 1.0, "patlama_asgari": 6, "patlama_baslangic": None,
        "cozunurluk": 1.0, "cozunurluk_adimi": 0.25, "tek_dev_kume_orani": 0.8,
        "tematik_asgari": None, "tematik_azami_terim": 250, "tema_asgari_terim": 3,
        "evrim_asgari": None,          # dönem başına asgari terim sıklığı; ör. [3, 3, 5]
        "yukselen_asgari": 5, "q_esigi": 0.10,
        "mca_terim": 50, "mca_k": [3, 6],
        "konu_k": [3, 8], "konu_terim": 10,
        "bosluk_terim": 40, "bosluk_beklenen": 3, "bosluk_kategori_beklenen": 5, "bosluk_oran": 0.5,
        "sekil_bag": 10,               # düğüm başına çizilen en güçlü bağ
    },
}
SERBEST = {"arastirma_sorulari"}


def dur(mesaj, kod=1):
    print(json.dumps({"hata": mesaj}, ensure_ascii=False)); sys.exit(kod)


def json_oku(y):
    with open(y, encoding="utf-8-sig") as f:
        return json.load(f)


def _json_cevir(o):
    if isinstance(o, (np.integer,)): return int(o)
    if isinstance(o, (np.floating,)): return None if np.isnan(o) else float(o)
    if isinstance(o, (np.bool_,)): return bool(o)
    if isinstance(o, np.ndarray): return o.tolist()
    if isinstance(o, (set, frozenset)): return sorted(o)
    return str(o)


def json_metin(o, girinti=1):
    return json.dumps(o, ensure_ascii=False, indent=girinti, default=_json_cevir)


def json_yaz(y, o):
    os.makedirs(os.path.dirname(os.path.abspath(y)), exist_ok=True)
    with open(y, "w", encoding="utf-8") as f:
        f.write(json_metin(o))


def _birlestir(temel, ek, yol, kaynak):
    for k, v in ek.items():
        if k.startswith("_"):
            continue
        ad = f"{yol}{k}"
        if k not in temel:
            dur(f"Ayar dosyasında tanınmayan alan: {ad}")
        if isinstance(temel[k], dict) and k not in SERBEST:
            if not isinstance(v, dict): dur(f"Ayar bir nesne olmalı: {ad}")
            _birlestir(temel[k], v, ad + ".", kaynak)
        else:
            temel[k] = v; kaynak.add(ad)


def ayar_oku(yol=None, ek=None):
    """Varsayılanlar + ayar dosyası + komut satırı (--parametre ad=değer). a['_kullanici']: kullanıcının verdiği alanlar."""
    a = copy.deepcopy(VARSAYILAN); kaynak = set()
    kok = os.getcwd()
    if yol:
        kok = os.path.dirname(os.path.abspath(yol)); _birlestir(a, json_oku(yol), "", kaynak)
    for s in ek or []:
        ad, _, d = s.partition("=")
        try: d = json.loads(d)
        except ValueError: pass
        ad = ad.strip()
        if ad in a["parametreler"]: ad = "parametreler." + ad
        h = d
        for p in reversed(ad.split(".")): h = {p: h}
        _birlestir(a, h, "", kaynak)
    if a["dil"] not in ("tr", "en"): dur("dil 'tr' ya da 'en' olmalı")
    if not a["arama_tarihi"] or not re.match(r"^\d{4}-\d{2}-\d{2}$", str(a["arama_tarihi"])):
        dur("arama_tarihi zorunlu (YYYY-AA-GG): atıf sayıları ve tamamlanmamış yıl bu tarihe göre belirlenir")
    for u, k in ((a, "kurum_adlari"), (a, "ek_kaynakca"), (a, "kodlama_sozlugu"), (a["anahtar_kelime"], "esanlamlilar")):
        if u[k]:
            y = u[k] if os.path.isabs(u[k]) else os.path.join(kok, u[k])
            if not os.path.exists(y): dur(f"Ayar dosyasında verilen dosya yok: {u[k]}")
            u[k] = y
    for ad, izin in (("atif_olcusu", ("buyuk", "scopus", "wos", "wos_tum")), ("yazar_anahtari", ("otomatik", "kimlik", "tam_ad", "soyad_basharf")),
                     ("mukerrer", ("sor", "birlestir", "koru")), ("dahil_disi", ("sor", "cikar", "koru"))):
        if a["kayit"][ad] not in izin: dur(f"kayit.{ad} şunlardan biri olmalı: {', '.join(izin)}")
    if a["anahtar_kelime"]["duzey"] not in ("temel", "gelismis"): dur("anahtar_kelime.duzey 'temel' ya da 'gelismis' olmalı")
    if a["donemler"]:
        o = None
        for i, (b, s) in enumerate(a["donemler"]):
            if (b is None and i) or (s is None and i < len(a["donemler"]) - 1) or (o is not None and b != o + 1) or (b and s and b > s):
                dur("donemler ardışık ve boşluksuz olmalı, ör. [[null, 2022], [2023, 2024], [2025, null]]")
            o = s
    a["arama_yili"] = int(a["arama_tarihi"][:4])
    a["_kullanici"] = sorted(kaynak)
    return a


# ------------------------------------------------------------ istatistik
def h_indeks(c):
    c = sorted(c, reverse=True)
    return sum(1 for i, x in enumerate(c, 1) if x >= i)


def g_indeks(c):
    s = g = 0
    for i, x in enumerate(sorted(c, reverse=True), 1):
        s += x
        if s >= i * i: g = i
    return g


def bh(p):
    """Benjamini–Hochberg q değerleri."""
    p = np.asarray(p, float); m = len(p); q = np.empty(m); onceki = 1.0
    for sira, i in list(enumerate(np.argsort(p, kind="stable"), 1))[::-1]:
        onceki = min(onceki, p[i] * m / sira); q[i] = onceki
    return q


def kappa(a, b):
    a, b = np.asarray(a, bool), np.asarray(b, bool)
    po = float((a == b).mean()); pe = a.mean() * b.mean() + (1 - a.mean()) * (1 - b.mean())
    return po, (float((po - pe) / (1 - pe)) if pe < 1 else None)


def kleinberg(r, d, s=2.0, gama=1.0):
    """İki durumlu Kleinberg patlaması (yığın verisi): [(başlangıç, bitiş, güç)] dizin olarak."""
    r = np.asarray(r, float); d = np.asarray(d, float); n = len(r)
    if not r.sum(): return []
    p0 = r.sum() / d.sum(); p1 = min(s * p0, 0.9999)
    if p0 >= p1: return []
    lg = math.lgamma

    def m(p, rt, dt):
        return -(lg(dt + 1) - lg(rt + 1) - lg(dt - rt + 1) + rt * math.log(p) + (dt - rt) * math.log(1 - p)) if dt > 0 else 0.0
    gec = gama * math.log(n); M = np.zeros((n, 2)); geri = np.zeros((n, 2), int)
    for t in range(n):
        c0, c1 = m(p0, r[t], d[t]), m(p1, r[t], d[t])
        if t == 0:
            M[t] = [c0, c1 + gec]; continue
        a, b = M[t - 1]
        M[t, 0] = min(a, b) + c0; geri[t, 0] = 0 if a <= b else 1
        M[t, 1] = min(a + gec, b) + c1; geri[t, 1] = 0 if a + gec <= b else 1
    q = np.zeros(n, int); q[-1] = int(np.argmin(M[-1]))
    for t in range(n - 1, 0, -1): q[t - 1] = geri[t, q[t]]
    son = []; t = 0
    while t < n:
        if q[t]:
            b = t
            while t < n and q[t]: t += 1
            son.append((b, t - 1, sum(m(p0, r[k], d[k]) - m(p1, r[k], d[k]) for k in range(b, t))))
        else: t += 1
    return son


# ------------------------------------------------------------ biçim
def sayi(x, ondalik=0, dil="tr"):
    if x is None or (isinstance(x, float) and np.isnan(x)): return "–"
    m = f"{x:,.{ondalik}f}"
    if re.fullmatch(r"-0(\.0+)?", m): m = m[1:]
    return m.replace(",", "\0").replace(".", ",").replace("\0", ".") if dil == "tr" else m


def yuzde(x, ondalik=1, dil="tr"):
    return f"%{sayi(x, ondalik, dil)}" if dil == "tr" else f"{sayi(x, ondalik, dil)}%"


def ondalik(x, n=2, dil="tr"):
    """0–1 aralığındaki katsayılar: İngilizcede baştaki sıfır yazılmaz (APA)."""
    m = sayi(x, n, dil)
    return re.sub(r"^(-?)0\.", r"\1.", m) if dil == "en" and x is not None and abs(x) < 1 else m


def pq(x, dil="tr"):
    if x is None or np.isnan(x): return "–"
    if x < 0.001: return "< 0,001" if dil == "tr" else "< .001"
    return ondalik(x, 3, dil)


class Sonuc:
    """Analiz çıktılarını toplar: tablo ve şekil öğeleri, tekil göstergeler, atlama notları, ara nesneler."""

    def __init__(self, ayar):
        self.a = ayar; self.dil = ayar["dil"]
        self.oge = []; self.gosterge = {}; self.atlanan = []; self.nesne = {}; self.not_ek = []

    def m(self, tr, en):
        return tr if self.dil == "tr" else en

    def tablo(self, kod, bolum, baslik, df, notu, gozlem="", tam=None):
        """df: rapordaki tablo; tam: dosyadaki tam tablo (verilmezse df)."""
        self.oge.append({"tur": "tablo", "kod": kod, "bolum": bolum, "baslik": self.m(*baslik), "df": df, "tam": df if tam is None else tam,
                         "not": self.m(*notu), "gozlem": self.m(*gozlem) if gozlem else ""})

    def sekil(self, kod, bolum, baslik, ciz, notu, gozlem=""):
        self.oge.append({"tur": "sekil", "kod": kod, "bolum": bolum, "baslik": self.m(*baslik), "ciz": ciz,
                         "not": self.m(*notu), "gozlem": self.m(*gozlem) if gozlem else ""})

    def atla(self, kod, bolum, ad, neden):
        self.atlanan.append({"kod": kod, "bolum": bolum, "analiz": self.m(*ad), "gerekce": self.m(*neden)})
