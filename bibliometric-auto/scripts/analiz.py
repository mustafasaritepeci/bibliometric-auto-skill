#!/usr/bin/env python3
"""analiz.py - bibliyometrik analiz iş akışı.

  python analiz.py tani     --girdi DOSYA [DOSYA…] --ayar ayarlar.json --calisma-dizini analiz     Aşama 1–2 (KN1)
  python analiz.py plan     --calisma-dizini analiz [--ayar …]                                     Aşama 3 (KN2)
  python analiz.py calistir --calisma-dizini analiz --cikti ciktilar [--ayar …] [--altkume …]      Aşama 4 (KN3)
  python analiz.py kontrol  --cikti ciktilar --calisma-dizini analiz                               kalite denetimi

Ortak: --parametre ad=değer (yinelenebilir). --modul performans entelektuel … yalnız seçilen aileleri çalıştırır.
--altkume "yil>=2023" | "tur=Review" | "vt=WoS" | "dil=English" | "AI=Kategori adı"
Çıkış kodu 3: kullanıcı kararı bekleniyor.
"""
import argparse, importlib, json, os, pickle, re, sys, warnings
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import pandas as pd

import veri
from ortak import Sonuc, ayar_oku, dur, json_metin, json_oku, json_yaz

AILE = ["performans", "entelektuel", "sosyal", "kavramsal", "konuya_ozel", "duyarlilik"]
AILE_AD = {"performans": "Performans analizi", "entelektuel": "Entelektüel yapı", "sosyal": "Sosyal yapı", "kavramsal": "Kavramsal yapı", "konuya_ozel": "Konuya özel analizler ve boşluk göstergeleri", "duyarlilik": "Duyarlılık denetimi"}


def yaz(o, kod=0):
    sys.stdout.reconfigure(encoding="utf-8"); print(json_metin(o)); sys.exit(kod)


def oku(a):
    y = os.path.join(a.calisma_dizini, "veri.pkl")
    if not os.path.exists(y): dur("Önce 'tani' komutunu çalıştırın")
    with open(y, "rb") as f: o = pickle.load(f)
    ayar = ayar_oku(a.ayar or o["ayar_yolu"], (o["parametre"] if not a.ayar else []) + a.parametre)
    if a.ayar or a.parametre:                      # ön işlemeyi etkileyen bir ayar değiştiyse veriyi yeniden kur
        if any(ayar[k] != o["ayar"][k] for k in ("kayit", "anahtar_kelime", "arama_tarihi", "dil", "kurum_adlari", "ek_kaynakca")):
            o["ham"], o["tanima"] = veri.yukle(o["girdi"], ayar); o["df"], o["bilgi"], o["th"] = veri.onisle(o["ham"], ayar)
    return o, ayar


def bekleyen(t, ayar):
    k = []
    if t["sorunlar"]["dahil_disi_satir"] and ayar["kayit"]["dahil_disi"] == "sor": k.append(f"{len(t['sorunlar']['dahil_disi_satir'])} satırda inclusion_decision 'Dahil' değil → kayit.dahil_disi = cikar | koru")
    if t["sorunlar"]["yinelenen_gruplar"] and ayar["kayit"]["mukerrer"] == "sor": k.append(f"{len(t['sorunlar']['yinelenen_gruplar'])} grupta aynı DOI ya da başlık + yıl → kayit.mukerrer = birlestir | koru")
    return k


def tani(a):
    ayar = ayar_oku(a.ayar, a.parametre); g = [os.path.abspath(x) for x in a.girdi]
    for x in g:
        if not os.path.exists(x): dur(f"Dosya yok: {x}")
    ham, t = veri.yukle(g, ayar); df, b, th = veri.onisle(ham, ayar); os.makedirs(a.calisma_dizini, exist_ok=True)
    with open(os.path.join(a.calisma_dizini, "veri.pkl"), "wb") as f: pickle.dump({"ham": ham, "df": df, "bilgi": b, "th": th, "tanima": t, "girdi": g, "ayar_yolu": a.ayar and os.path.abspath(a.ayar), "parametre": a.parametre, "ayar": ayar}, f)
    th.to_csv(os.path.join(a.calisma_dizini, "es_anlamlilar.csv"), index=False, encoding="utf-8-sig"); D, oto = veri.donem_belirle(df, ayar); bk = bekleyen(t, ayar)
    o = {"asama": "1–2 (KN1)", **t, "on_isleme": {k: v for k, v in b.items() if k != "kurum_ad"}, "donemler": {e: int(((df.yil >= x) & (df.yil <= y)).sum()) for x, y, e in D}, "donem_otomatik": oto, "es_anlamlilar_dosyasi": os.path.join(a.calisma_dizini, "es_anlamlilar.csv"),
         "sik_terimler": pd.Series([k for l in df.DE for k in l], dtype=str).value_counts().head(30).to_dict(), "varsayilanda_kalan_kararlar": [k for k in ("donemler", "karsilastirma_yili", "kayit.atif_olcusu", "kayit.yazar_anahtari", "anahtar_kelime.duzey", "anahtar_kelime.esanlamlilar") if k not in ayar["_kullanici"]], "karar_bekleyen": bk}
    json_yaz(os.path.join(a.calisma_dizini, "tani.json"), o)
    o["alan_eslestirme"] = [x for x in o["alan_eslestirme"] if x["guven"] != "yüksek"]; o["sorunlar"] = {k: (v if not isinstance(v, list) else {"n": len(v), "ornek": v[:10]}) for k, v in o["sorunlar"].items()}; yaz(o)


def uygunluk(df, ayar, bilgi):
    n = len(df); d = lambda c: round(100 * float((df[c].map(len) > 0).mean()), 1); tam = df[df.year < ayar["arama_yili"]].year.nunique(); D, _ = veri.donem_belirle(df, ayar); dn = [int(((df.yil >= x) & (df.yil <= y)).sum()) for x, y, _ in D]
    ref = round(100 * float(((df.references_scopus.str.strip() != "") | (df.references_wos.str.strip() != "")).mean()), 1); de = d("DE"); ters = max(d("ID_s"), d("ID_w")); oz = df.abstract[df.abstract != ""]; medyan = float(oz.str.split().map(len).median()) if len(oz) else 0; cok = int((df.n_au >= 2).sum()); yz = len({x for l in df.AU for x in l}); R = {v: k for k, w in ayar["arastirma_sorulari"].items() for v in w}
    terim = "Yapılacak" if de >= 50 else "Sınırlı yapılacak"; tg = "" if de >= 50 else ("veri tabanı terimleriyle" if ters >= 50 else "başlık ve özetten türetilmiş terimlerle"); L = []
    def e(ad, aile, alan, do, ok, ger="", sinir=False): L.append({"analiz": ad, "alan": alan, "dolu_yuzde": do, "durum": "Atlanacak" if not ok else ("Sınırlı yapılacak" if sinir else "Yapılacak"), "gerekce": ger, "arastirma_sorusu": R.get(aile, "")})
    e("Genel görünüm", "performans", "–", 100.0, n >= 1); e("Yıllık üretim, büyüme", "performans", "year", 100.0, tam >= 3, f"{tam} tamamlanmış yıl"); e("Atıf göstergeleri", "performans", "cited_by", bilgi["atif_dolu"], bilgi["atif_dolu"] >= 80 or df.TC.sum() > 0, "boş atıf 0 sayılır" if bilgi["atif_dolu"] < 100 else ""); e("Yazarlar, Lotka", "performans", "authors", d("AU"), yz >= 50, f"{yz} tekil yazar"); ks = df[df.source != ""].source.nunique(); e("Kaynaklar, Bradford", "performans", "source", round(100 * float((df.source != "").mean()), 1), ks >= 10, f"{ks} kaynak"); e("Kurum, ülke/bölge, SCP/MCP", "performans", "affiliations", d("CO"), d("CO") >= 70)
    e("Ortak atıf, eşleşme, tarih yazımı, RPYS, patlama", "entelektuel", "references", ref, ref >= 50 and n * ref / 100 >= 50, "" if ref else "kaynakça yok"); e("İş birliği ağları", "sosyal", "authors, affiliations", d("CO"), cok >= 20, f"{cok} çok yazarlı yayın"); e("Terim sıklığı, eş kelime ağı, tematik harita", "kavramsal", "author_keywords", de, n >= 50, tg, de < 50); e("Tematik evrim, yükselen/azalan terimler", "kavramsal", "author_keywords + year", de, len(D) >= 2 and min(dn) >= 30, f"dönemler: {dn}", de < 50); e("MCA", "kavramsal", "author_keywords", de, n >= 100, tg, de < 50); e("Konu modeli", "kavramsal", "abstract", round(100 * len(oz) / n, 1), len(oz) >= 100 and medyan >= 50, f"{len(oz)} özet, medyan {medyan:.0f} sözcük")
    e("Konuya özel analizler", "konuya_ozel", "kodlama sözlüğü", None, bool(ayar["kodlama_sozlugu"]), "" if ayar["kodlama_sozlugu"] else "sözlük verilmedi"); e("Araştırma boşluğu göstergeleri", "konuya_ozel", "terim, kodlama, bölge", None, n >= 50); return L


def plan(a):
    o, ayar = oku(a); from kavramsal import asgari
    y = {"asama": "3 (KN2)", "kayit": len(o["df"]), "karar_bekleyen": bekleyen(o["tanima"], ayar), "uygunluk": uygunluk(o["df"], ayar, o["bilgi"]), "donemler": [d[2] for d in veri.donem_belirle(o["df"], ayar)[0]], "asgari_terim": asgari(ayar, len(o["df"])), "parametreler": ayar["parametreler"], "kullanicinin_belirledikleri": ayar["_kullanici"]}
    json_yaz(os.path.join(a.calisma_dizini, "plan.json"), y); yaz(y)


def altkume(df, ifade, ayar):
    m = re.match(r"^\s*([\w]+)\s*(>=|<=|=|>|<)\s*(.+?)\s*$", ifade)
    if not m: dur(f"Alt küme ifadesi anlaşılamadı: {ifade}")
    k, i, d = m.groups(); al = {"yil": "yil", "tur": "tur", "vt": "source_db", "dil": "language", "bolge": "bolge", "ulke": "CO1"}
    if k == "yil":
        d = int(d); v = {">=": df.yil >= d, "<=": df.yil <= d, "=": df.yil == d, ">": df.yil > d, "<": df.yil < d}[i]
    elif k in al: v = df[al[k]].astype(str).str.lower() == d.lower()
    elif ayar["kodlama_sozlugu"]:
        from konuya_ozel import kodla
        K, _ = kodla(df, ayar["kodlama_sozlugu"], ayar["dil"])
        if k not in K or d not in K[k][1]: dur(f"Boyut ya da kategori yok: {k} = {d}")
        v = K[k][1][d]
    else: dur(f"Bilinmeyen alt küme alanı: {k}")
    if not v.any(): dur(f"Alt kümede kayıt yok: {ifade}")
    return df[v].copy()


def duyarlilik(df, ayar, s):
    """Kümeleme çözümlerinin farklı çözünürlük, tohum ve Louvain ile kararlılığı (düzeltilmiş Rand indeksi)."""
    from sklearn.metrics import adjusted_rand_score as ari
    import ag
    r = []; c0 = ayar["parametreler"]["cozunurluk"]
    for k, ad in (("ag_ortak_atif", ("Ortak atıf", "Co-citation")), ("ag_eslesme", ("Bibliyografik eşleşme", "Bibliographic coupling")), ("ag_es_kelime", ("Eş kelime", "Keyword co-occurrence")), ("ag_ulke", ("Ülke/bölge", "Country/region"))):
        o = s.nesne.get(k)
        if not o: continue
        for c in (c0 - .25, c0, c0 + .25):
            q = [ag.leiden(o["S"], c, t) for t in range(42, 52)]; r.append({"ag": s.m(*ad), "yontem": "Leiden", "cozunurluk": c, "kume_n": int(q[0][0].max()), "modulerlik": q[0][1], "ari": float(np.mean([ari(o["kume"], x[0]) for x in q]))})
        q = ag.louvain(o["S"]); r.append({"ag": s.m(*ad), "yontem": "Louvain", "cozunurluk": 1.0, "kume_n": int(q[0].max()), "modulerlik": q[1], "ari": ari(o["kume"], q[0])})
    if r: s.tablo("duyarlilik", "8.8", ("Küme çözümlerinin kararlılığı", "Stability of the cluster solutions"), pd.DataFrame(r), ("ARI: ana çözümle düzeltilmiş Rand indeksi; Leiden satırlarında 10 tohumun ortalaması. Küme sayısı ve modülerlik ilk tohuma (42) aittir.", "ARI: adjusted Rand index with the main solution; mean of 10 seeds for Leiden. Clusters and modularity refer to the first seed (42)."), ("ARI 1'e yakınsa kümeler seçilen ayara az, 0'a yakınsa çok duyarlıdır.", "Values near 1 indicate little and values near 0 strong dependence on the setting."))
    else: s.atla("duyarlilik", "8.8", ("Duyarlılık denetimi", "Sensitivity checks"), ("kümelenmiş ağ yok", "no clustered networks"))


def calistir(a):
    o, ayar = oku(a); bk = bekleyen(o["tanima"], ayar)
    if bk: yaz({"karar_bekleyen": bk, "ileti": "Kararlar ayar dosyasına yazılmadan analiz yapılmaz."}, 3)
    df = o["df"]; warnings.filterwarnings("ignore", category=RuntimeWarning)
    if a.altkume: df = altkume(df, a.altkume, ayar); ayar["_altkume"] = a.altkume; ayar["proje"] += "_altkume"
    s = Sonuc(ayar); s.nesne["bilgi"] = o["bilgi"]; M = a.modul or AILE; n = len(df); df = df.reset_index(drop=True); vt = ayar["veri_kaynagi"] or ", ".join(sorted({q for x in df.source_db.unique() for q in x.split("+")} - {"–"})) or s.m("belirtilmemiş", "not stated")
    ilgi = s.m(f"Veri kaynağı: {vt}; arama tarihi: {ayar['arama_tarihi']}. Atıf ölçüsü: ", f"Data source: {vt}; search date: {ayar['arama_tarihi']}. Citation measure: ") + s.m(*{"buyuk": ("iki veri tabanındaki sayının büyüğü.", "the larger of the two database counts."), "scopus": ("Scopus.", "Scopus."), "wos": ("WoS Core Collection.", "WoS Core Collection."), "wos_tum": ("WoS, tüm veri tabanları.", "WoS, all databases.")}[ayar["kayit"]["atif_olcusu"]])
    if n < 30: s.not_ek.append(s.m(f"Küçük örneklem (n = {n}): yalnız tanımlayıcı analizler yapıldı.", f"Small sample (n = {n}): only descriptive analyses were performed."))
    import entelektuel, performans
    if n >= 1 and ("performans" in M or "entelektuel" in M): entelektuel.kaynakca(df, ayar, s)      # yerel atıf ve bağ sayısı genel görünümde de kullanılır
    if ayar["kodlama_sozlugu"]:
        from konuya_ozel import kodla
        s.nesne["kod"] = kodla(df, ayar["kodlama_sozlugu"], ayar["dil"])
    for ad in AILE:
        if ad not in M: continue
        if ad == "performans": performans.calistir(df, ayar, s, ilgi); continue
        if n < 30: s.atla(ad, {"entelektuel": "8.3", "sosyal": "8.4", "kavramsal": "8.5", "konuya_ozel": "8.6", "duyarlilik": "8.8"}[ad], (AILE_AD[ad], {"entelektuel": "Intellectual structure", "sosyal": "Social structure", "kavramsal": "Conceptual structure", "konuya_ozel": "Topic-specific analyses", "duyarlilik": "Sensitivity checks"}[ad]), (f"yayın sayısı {n} (< 30)", f"{n} documents (< 30)")); continue
        if ad == "duyarlilik": duyarlilik(df, ayar, s)
        else: importlib.import_module(ad).calistir(df, ayar, s)
    if "genel" not in s.gosterge: performans.genel(df, ayar, s, ilgi); s.gosterge["yillik"] = {int(k): int(v) for k, v in df.year.value_counts().sort_index().items()}
    import sunum
    r = sunum.yaz(s, df, o["th"], ayar, a.cikti, o["tanima"])
    with open(os.path.join(a.calisma_dizini, "sonuc.pkl"), "wb") as f: pickle.dump({"oge": [{k: v for k, v in x.items() if k != "ciz"} for x in s.oge], "gosterge": s.gosterge, "nesne": {k: v for k, v in s.nesne.items()}, "ayar": ayar}, f)
    json_yaz(os.path.join(a.calisma_dizini, "son_ayar.json"), {k: v for k, v in ayar.items()})
    yaz({"asama": "4 (KN3)", "kayit": n, "tablo": r["tablo"], "sekil": r["sekil"], "atlanan": s.atlanan, "gostergeler": s.gosterge, "denetim": [x for x in sunum.denetle(a.cikti, ayar) if x["sonuc"] != "tamam"] or "bütün denetimler tamam", "liste": r["liste"].to_dict("records"), "cikti": a.cikti})


def kontrol(a):
    import sunum
    yaz({"denetim": sunum.denetle(a.cikti, json_oku(os.path.join(a.calisma_dizini, "son_ayar.json")))})


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); q = p.add_subparsers(dest="komut", required=True)
    for ad in ("tani", "plan", "calistir", "kontrol"):
        x = q.add_parser(ad); x.add_argument("--calisma-dizini", required=True); x.add_argument("--ayar"); x.add_argument("--parametre", action="append", default=[])
        if ad == "tani": x.add_argument("--girdi", nargs="+", required=True)
        if ad in ("calistir", "kontrol"): x.add_argument("--cikti", required=True)
        if ad == "calistir": x.add_argument("--modul", nargs="+", choices=AILE); x.add_argument("--altkume")
    a = p.parse_args()
    try: globals()[a.komut](a)
    except ValueError as e: dur(str(e))


if __name__ == "__main__":
    main()
