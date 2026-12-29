#!/usr/bin/env python3
"""performans.py - veri setinin genel görünümü (8.1) ve performans analizi (8.2)."""
import collections, math
import numpy as np
import pandas as pd
from scipy import stats

from ortak import bh, g_indeks, h_indeks, ondalik, sayi, yuzde


def genel(df, a, s, ilgi):
    m, dl, N = s.m, a["dil"], len(df); f = lambda x, n=0: sayi(x, n, dl); y = lambda x: yuzde(x, 1, dl)
    au = {x for l in df.AU for x in l}; tek = df[df.n_au == 1]
    vt = df.source_db.value_counts(); dil = df["language"].replace("", "–").value_counts(); T = df.tur.value_counts()
    oa = (df["open_access"].str.strip() != "")
    ref = s.nesne.get("kaynakca", {}); at = f"{f(df.TC.mean(), 2)} / {f(df.TC.median(), 1)}"
    L = [(m("Zaman aralığı", "Time span"), f"{df.year.min()}–{df.year.max()}"), (m("Yayın", "Documents"), f(N)), (m("Kaynak (dergi, bildiri kitabı vb.)", "Sources"), f(df[df.source != ""].source.nunique())),
         (m("Tekil yazar", "Authors"), f(len(au))), (m("Tek yazarlı yayın", "Single-authored documents"), f(len(tek))), (m("Yayın başına yazar", "Authors per document"), f(df.n_au.mean(), 2)),
         (m("Uluslararası ortak yazarlık", "International co-authorship"), y(100 * df.MCP.mean())), (m("Tekil yazar anahtar kelimesi (normalleştirilmiş)", "Unique author keywords (normalized)"), f(len({k for l in df.DE for k in l}))),
         (m("Yayın–kaynak bağlantısı (yayın içi yinelenenler çıkarıldı)", "Document–reference links (within-document duplicates removed)"), f(ref["bag"]) if ref else "–"),
         (m("Tekil atıf yapılan kaynak", "Unique cited references"), f(ref["tekil"]) if ref else "–"),
         (m("Ortalama yayın yaşı (yıl)", "Mean document age (years)"), f((df.yas - 1).mean(), 2)), (m("Yayın başına atıf (ortalama / medyan)", "Citations per document (mean / median)"), at),
         (m("Toplam atıf", "Total citations"), f(df.TC.sum())), (m("Atıf almamış yayın", "Uncited documents"), y(100 * (df.TC == 0).mean()))]
    L += [(m(f"Belge türü: {t}", f"Document type: {t}"), f"{f(n)} ({y(100 * n / N)})") for t, n in T.items()]
    L += [(m(f"Dil: {t}", f"Language: {t}"), f"{f(n)} ({y(100 * n / N)})") for t, n in dil.head(5).items()]
    if oa.any(): L.append((m("Açık erişim etiketi olan yayın", "Documents with an open-access tag"), y(100 * oa.mean())))
    L += [(m(f"Veri tabanı: {'yalnız ' if '+' not in t and len(vt) > 1 else ''}{t}", f"Database: {t}{' only' if '+' not in t and len(vt) > 1 else ''}"), f"{f(n)} ({y(100 * n / N)})") for t, n in vt.items() if t != "–"]
    s.gosterge["genel"] = {"n": N, "kaynak": int(df[df.source != ""].source.nunique()), "yazar": len(au), "tek_yazarli": len(tek), "yayin_basina_yazar": round(df.n_au.mean(), 2), "mcp_yuzde": round(100 * df.MCP.mean(), 1),
                           "yas": round((df.yas - 1).mean(), 2), "atif_toplam": int(df.TC.sum()), "atif_ort": round(df.TC.mean(), 2), "atif_medyan": float(df.TC.median()), "atifsiz_yuzde": round(100 * (df.TC == 0).mean(), 1),
                           "tur": T.to_dict(), "vt": vt.to_dict(), "anahtar_kelime": len({k for l in df.DE for k in l})}
    s.tablo("genel", "8.1", ("Veri setinin genel görünümü", "Overview of the dataset"), pd.DataFrame(L, columns=[m("Gösterge", "Indicator"), m("Değer", "Value")]),
            (f"n = {N} yayın. {ilgi}", f"n = {N} documents. {ilgi}"),
            (f"Veri seti {df.year.min()}–{df.year.max()} yıllarını kapsayan {f(N)} yayından ve {f(len(au))} yazardan oluşmaktadır. Yayınların {y(100 * df.MCP.mean())} kadarı birden çok ülkeden/bölgeden yazar içermektedir.",
             f"The dataset contains {f(N)} documents by {f(len(au))} authors published in {df.year.min()}–{df.year.max()}. {y(100 * df.MCP.mean())} of the documents have authors from more than one country/region."))


def yillik(df, a, s):
    m, dl, Y, N = s.m, a["dil"], a["arama_yili"], len(df)
    yr = df.groupby("year").size().reindex(range(df.year.min(), df.year.max() + 1), fill_value=0)
    t = pd.DataFrame({"yil": yr.index, "n": yr.values}); t["pay"] = 100 * t.n / N; t["kumulatif"] = t.n.cumsum()
    t["degisim"] = t.n.pct_change().replace([np.inf, -np.inf], np.nan) * 100
    t["durum"] = np.where(t.yil > Y, m("gelecek tarihli", "early view"), np.where(t.yil == Y, m("tamamlanmamış", "incomplete"), m("tamamlanmış", "complete")))
    tam = t[(t.yil < Y) & (t.n > 0)]; g = {}
    if len(tam) >= 3:
        ar = a["buyume_araliklari"] or [[int(tam.yil.min()), Y - 1]]
        for b, e in ar:
            if e >= Y: raise ValueError(f"Büyüme aralığı tamamlanmamış yılı içeremez: {b}–{e}")
            u = tam[(tam.yil >= b) & (tam.yil <= e)]; ad = f"{b}–{e}"; g[ad] = {}
            if yr.get(b, 0) and yr.get(e, 0) and e > b: g[ad]["cagr"] = round(100 * ((yr[e] / yr[b]) ** (1 / (e - b)) - 1), 1)
            if len(u) >= 3:
                r = stats.linregress(u.yil, np.log(u.n)); g[ad]["log_dogrusal"] = round(100 * (math.exp(r.slope) - 1), 1); g[ad]["R2"] = round(r.rvalue ** 2, 3)
                g[ad]["yayinsiz_yil"] = [int(x) for x in range(b, e + 1) if not yr.get(x, 0)]
    else: s.atla("buyume", "8.2", ("Büyüme oranları", "Growth rates"), (f"tamamlanmış yıl sayısı {len(tam)} (< 3)", f"{len(tam)} complete years (< 3)"))
    s.gosterge["buyume"] = g; s.gosterge["yillik"] = {int(k): int(v) for k, v in yr.items()}
    nt = "; ".join(f"{k}: CAGR = {yuzde(v.get('cagr'), 1, dl)}" + (m(", log-doğrusal büyüme = ", ", log-linear growth = ") + yuzde(v["log_dogrusal"], 1, dl) + f" (R² = {ondalik(v['R2'], 3, dl)})" if "R2" in v else "") for k, v in g.items())
    son = tam.iloc[-1] if len(tam) else t.iloc[-1]
    s.tablo("yillik", "8.2", ("Yıllara göre yayın sayısı", "Annual scientific production"), t,
            (f"n = {N}. Tamamlanmamış ({Y}) ve gelecek tarihli yıllar büyüme hesaplarına alınmadı. {nt}", f"n = {N}. Incomplete ({Y}) and later years are excluded from the growth calculations. {nt}"),
            (f"En çok yayın {int(t.n.max())} yayınla {int(t.yil[t.n.idxmax()])} yılındadır; son tamamlanmış yılda ({int(son.yil)}) {int(son.n)} yayın vardır.", f"Output peaked at {int(t.n.max())} documents in {int(t.yil[t.n.idxmax()])}; the last complete year ({int(son.yil)}) has {int(son.n)} documents."))
    s.sekil("yillik", "8.2", ("Yıllık ve kümülatif yayın sayısı", "Annual and cumulative number of documents"), ("yillik", t),
            ("Açık renkli sütunlar tamamlanmamış ya da gelecek tarihli yılları gösterir.", "Lighter bars mark incomplete or early-view years."))
    c = df.groupby("year").agg(n=("TC", "size"), TC=("TC", "sum"), ort=("TC", "mean"), med=("TC", "median"), yillik_ort=("TCy", "mean")).reset_index().rename(columns={"year": "yil"})
    s.tablo("yillik_atif", "8.2", ("Yayın yılına göre atıf", "Citations by publication year"), c, (f"n = {N}. Yıllık ortalama atıf = atıf / (arama yılı − yayın yılı + 1).", f"n = {N}. Mean citations per year = citations / (search year − publication year + 1)."),
            (f"Yayın başına ortalama atıf en yüksek {int(c.yil[c.ort.idxmax()])} yılındadır ({sayi(c.ort.max(), 1, dl)}).", f"Mean citations per document are highest for {int(c.yil[c.ort.idxmax()])} ({sayi(c.ort.max(), 1, dl)})."))
    s.sekil("yillik_atif", "8.2", ("Yayın yılına göre yıllık ortalama atıf", "Mean citations per year by publication year"), ("yillik_atif", c), ("Tek yayınlı yıllarda ortalama o yayının değeridir.", "For years with a single document, the mean is the value of that document."))


def kaynaklar(df, a, s):
    m, dl, P = s.m, a["dil"], a["parametreler"]; d = df[df.source != ""]; N = len(d)
    g = d.groupby("source"); t = g.agg(n=("TC", "size"), TC=("TC", "sum"), ilk=("year", "min"), tur=("tur", lambda x: x.mode().iat[0])).reset_index()
    t["h"] = t.source.map(g.TC.apply(h_indeks)); t["g"] = t.source.map(g.TC.apply(g_indeks))
    t = t.sort_values(["n", "TC", "source"], ascending=[False, False, True]).reset_index(drop=True); t["kum"] = t.n.cumsum()
    if len(t) < 10: s.atla("bradford", "8.2", ("Bradford bölgeleri", "Bradford zones"), (f"kaynak sayısı {len(t)} (< 10)", f"{len(t)} sources (< 10)")); t["bolge"] = np.nan
    else:
        b1 = int(t.index[t.kum >= N / 3][0]); b2 = max(int(t.index[t.kum >= 2 * N / 3][0]), b1 + 1)          # sınırdaki kaynak önceki bölgeye
        t["bolge"] = np.where(t.index <= b1, 1, np.where(t.index <= b2, 2, 3))
    s.tablo("kaynaklar", "8.2", ("En üretken kaynaklar", "Most productive sources"), t[["source", "n", "TC", "h", "g", "ilk", "bolge"]].head(P["tablo_satir"]),
            (f"n = {N}. h- ve g-indeksi yalnız veri setindeki yayınlarla hesaplandı.", f"n = {N}. The h- and g-indices are computed within the dataset only."),
            (f"En üretken kaynak {t.n[0]} yayınla {t.source[0].title()}; kaynakların {yuzde(100 * (t.n == 1).mean(), 1, dl)} kadarında tek yayın vardır.", f"The most productive source is {t.source[0].title()} with {t.n[0]} documents; {yuzde(100 * (t.n == 1).mean(), 1, dl)} of the sources have a single document."),
            tam=t[["source", "tur", "n", "TC", "h", "g", "ilk", "kum", "bolge"]])
    s.nesne["kaynaklar"] = t
    if t.bolge.notna().all():
        z = t.groupby("bolge").agg(kaynak=("source", "size"), n=("n", "sum")).reset_index(); z["pay"] = 100 * z.n / N
        s.gosterge["bradford"] = z[["bolge", "kaynak", "n"]].to_dict("records")
        s.tablo("bradford", "8.2", ("Bradford bölgeleri", "Bradford zones"), z, ("Kaynaklar yayın sayısına göre sıralandı ve kümülatif yayın üç eşit parçaya bölündü; sınırdaki kaynak önceki bölgeye alındı.", "Sources were ranked by output and the cumulative number of documents was split into three equal parts; the source at a boundary belongs to the earlier zone."),
                (f"Çekirdek bölgede {z.kaynak[0]} kaynak ve {z.n[0]} yayın vardır.", f"The core zone contains {z.kaynak[0]} sources and {z.n[0]} documents."))
        s.sekil("bradford", "8.2", ("Bradford eğrisi", "Bradford curve"), ("bradford", t), ("Yatay eksen logaritmiktir (kaynak sırası).", "The horizontal axis (source rank) is logarithmic."))


def yazarlar(df, a, s):
    m, dl, P, Y = s.m, a["dil"], a["parametreler"], a["arama_yili"]
    D = collections.defaultdict(list)
    for i, l in df.AU.items():
        for x in l: D[x].append(i)
    if not D: return s.atla("yazarlar", "8.2", ("Yazarlar", "Authors"), ("yazar alanı boş", "author field is empty"))
    tc, yl, nn = df.TC.to_dict(), df.year.to_dict(), df.n_au.to_dict()
    t = pd.DataFrame([{"yazar": x, "n": len(ix), "kesirli": sum(1 / nn[i] for i in ix), "TC": int(sum(tc[i] for i in ix)), "h": h_indeks(tc[i] for i in ix), "g": g_indeks(tc[i] for i in ix),
                       "ilk": min(yl[i] for i in ix), "son": max(yl[i] for i in ix)} for x, ix in D.items()])
    t["m"] = t.h / (Y - t.ilk.clip(upper=Y) + 1); t = t.sort_values(["n", "TC", "yazar"], ascending=[False, False, True]).reset_index(drop=True)
    kr = {"kimlik": ("veri tabanı yazar kimliğiyle", "database author IDs"), "tam_ad": ("tam adla", "full names"), "soyad_basharf": ("soyadı ve baş harfle; eş adlı yazarlar birleşmiş olabilir", "surname and first initial; authors with the same name may be merged")}[s.nesne["bilgi"]["yazar_anahtari"]]
    s.tablo("yazarlar", "8.2", ("En üretken yazarlar", "Most productive authors"), t[["yazar", "n", "kesirli", "TC", "h", "g", "m", "ilk", "son"]].head(P["tablo_satir"]),
            (f"Yazarlar {kr[0]} ayrıştırıldı. İndeksler yalnız veri setindeki yayınlarla hesaplandı.", f"Authors were distinguished by {kr[1]}. The indices are computed within the dataset only."),
            (f"{len(t)} yazarın {yuzde(100 * (t.n == 1).mean(), 1, dl)} kadarının tek yayını vardır; en çok yayın {t.n[0]}.", f"{yuzde(100 * (t.n == 1).mean(), 1, dl)} of the {len(t)} authors have a single document; the maximum is {t.n[0]}."), tam=t[["yazar", "n", "kesirli", "TC", "h", "g", "m", "ilk", "son"]])
    s.gosterge["yazar"] = {"n": len(t), "en_az_2": int((t.n >= 2).sum()), "en_az_3": int((t.n >= 3).sum())}
    l = t.n.value_counts().sort_index().reset_index(); l.columns = ["yayin", "yazar"]; A = l.yazar.sum()
    if len(t) < 50 or len(l) < 3:
        return s.atla("lotka", "8.2", ("Lotka yasası", "Lotka's law"), (f"{len(t)} yazar, {len(l)} üretkenlik düzeyi (en az 50 ve 3 gerekir)", f"{len(t)} authors, {len(l)} productivity levels (at least 50 and 3 required)"))
    r = stats.linregress(np.log10(l.yayin), np.log10(l.yazar)); be = -r.slope; l["oran"] = l.yazar / A; ilk = l.oran.iloc[0]
    l["beklenen_2"] = A * ilk / l.yayin ** 2.0; l["beklenen_b"] = A * ilk / l.yayin ** be
    ks = lambda b: float(np.max(np.abs(np.cumsum(l.oran.values) - np.cumsum((l.yayin.values ** -b) / (l.yayin.values ** -b).sum())))); kr1 = 1.63 / math.sqrt(A)
    bh_ = collections.defaultdict(set)
    for x, ix in D.items(): bh_[x.partition(", ")[0] + ", " + x.partition(", ")[2][:1]] |= set(ix)
    li = pd.Series([len(v) for v in bh_.values()]).value_counts().sort_index()
    bi = -stats.linregress(np.log10(li.index.values), np.log10(li.values)).slope if len(li) >= 3 else None
    G = {"beta": round(be, 2), "R2": round(r.rvalue ** 2, 3), "KS_D": round(ks(2.0), 4), "KS_kritik_01": round(kr1, 4), "KS_D_beta": round(ks(be), 4), "duzey": len(l), "beta_soyad_basharf": None if bi is None else round(bi, 2)}
    s.gosterge["lotka"] = G
    ay = G["KS_D"] > G["KS_kritik_01"]; o = lambda x, n: ondalik(x, n, dl) if abs(x) < 1 else sayi(x, n, dl)
    s.tablo("lotka", "8.2", ("Lotka dağılımı", "Lotka distribution"), l,
            (f"β̂ = {o(be, 2)} (log-log en küçük kareler, {len(l)} düzey, R² = {o(G['R2'], 3)}). β = 2 için Kolmogorov–Smirnov D = {o(G['KS_D'], 3)}, kritik değer (α = 0,01) = {o(kr1, 3)}." + (f" Soyadı + baş harf eşleştirmesiyle β̂ = {o(bi, 2)}." if bi else ""),
             f"β̂ = {o(be, 2)} (log-log least squares, {len(l)} levels, R² = {o(G['R2'], 3)}). Kolmogorov–Smirnov D for β = 2 = {o(G['KS_D'], 3)}, critical value (α = .01) = {o(kr1, 3)}." + (f" With surname + initial matching, β̂ = {o(bi, 2)}." if bi else "")),
            (f"Gözlenen dağılım β = 2 beklentisinden {'ayrılmaktadır' if ay else 'ayrılmamaktadır'} (D {'>' if ay else '≤'} kritik değer).", f"The observed distribution {'departs' if ay else 'does not depart'} from the β = 2 expectation (D {'>' if ay else '≤'} critical value)."))
    s.sekil("lotka", "8.2", ("Lotka dağılımı", "Lotka distribution"), ("lotka", l), ("İki eksen de logaritmiktir.", "Both axes are logarithmic."))


def kurum_ulke(df, a, s):
    m, dl, P, N = s.m, a["dil"], a["parametreler"], len(df); oran = 100 * (df.CO.map(len) > 0).mean()
    if oran < 70: return s.atla("kurum_ulke", "8.2", ("Kurumlar ve ülkeler/bölgeler", "Institutions and countries/regions"), (f"adres alanı {yuzde(oran, 1, dl)} dolu (< %70)", f"affiliations available for {yuzde(oran, 1, dl)} (< 70%)"))
    ad = s.nesne["bilgi"]["kurum_ad"]; I = collections.defaultdict(list)
    for i, l in df.INST.items():
        for k in l: I[k].append(i)
    t = pd.DataFrame([{"kurum": ad.get(k, k), "ulke": next((c for c, _ in collections.Counter(c for j in v for c in df.at[j, "CO"]).most_common(1)), ""), "n": len(v), "TC": int(df.loc[v].TC.sum())} for k, v in I.items()])
    if len(t):
        t = t.sort_values(["n", "TC", "kurum"], ascending=[False, False, True]).reset_index(drop=True); s.gosterge["kurum"] = len(t)
        s.tablo("kurumlar", "8.2", ("En üretken kurumlar", "Most productive institutions"), t.head(P["tablo_satir"]), (f"n = {N}. Tam sayım: bir yayın, yazarlarının kurumlarının her birine sayılır. Ülke/bölge, kurumun yayınlarında en sık geçen değerdir.", f"n = {N}. Full counting: a document counts once for each of its institutions. The country/region is the most frequent one in the institution's documents."),
                (f"{len(t)} kurumdan en üretkeni {t.n[0]} yayınla {t.kurum[0]}.", f"Of {len(t)} institutions, {t.kurum[0]} is the most productive ({t.n[0]} documents)."), tam=t)
    c = df.dropna(subset=["CO1"]).groupby("CO1").agg(n=("TC", "size"), MCP=("MCP", "sum"), TC=("TC", "sum")).reset_index().rename(columns={"CO1": "ulke"})
    c["SCP"] = c.n - c.MCP; c["MCP_oran"] = 100 * c.MCP / c.n; c["ort"] = c.TC / c.n; c["pay"] = 100 * c.n / N
    her = collections.Counter(x for l in df.CO for x in l); c["herhangi"] = c.ulke.map(her).fillna(0).astype(int)
    c = c.sort_values(["n", "TC", "ulke"], ascending=[False, False, True]).reset_index(drop=True)
    s.gosterge["ulke"] = {"herhangi": len(her), "sorumlu": len(c), "bolge": df[df.bolge != ""].bolge.value_counts().to_dict()}
    s.tablo("ulkeler", "8.2", ("Sorumlu yazarın ülkesine/bölgesine göre yayınlar", "Documents by corresponding author's country/region"), c[["ulke", "n", "pay", "SCP", "MCP", "MCP_oran", "TC", "ort", "herhangi"]].head(P["tablo_satir"]),
            (f"n = {N}. SCP = tek ülkeli/bölgeli yayın; MCP = çok ülkeli/bölgeli yayın. Sorumlu yazar adresi yoksa ilk adres kullanıldı.", f"n = {N}. SCP = single-country/region publications; MCP = multiple-country/region publications. The first affiliation was used when the corresponding address was missing."),
            (f"{c.ulke[0]} {c.n[0]} yayınla ({yuzde(c.pay[0], 1, dl)}) ilk sıradadır.", f"{c.ulke[0]} ranks first with {c.n[0]} documents ({yuzde(c.pay[0], 1, dl)})."), tam=c)
    s.sekil("scp_mcp", "8.2", ("Ülkelere/bölgelere göre SCP ve MCP", "SCP and MCP by country/region"), ("scp_mcp", c.head(P["tablo_satir"])), ("SCP = tek ülkeli/bölgeli, MCP = çok ülkeli/bölgeli yayın.", "SCP = single-country/region, MCP = multiple-country/region publications."))


def en_cok_atif(df, a, s):
    P, dl = a["parametreler"], a["dil"]
    t = df.sort_values(["TC", "TCy", "record_id"], ascending=[False, False, True])[["record_id", "kisa", "title", "source", "tur", "TC", "TCy"] + (["LCS"] if "LCS" in df else []) + ["doi"]].reset_index(drop=True)
    pay = 100 * t.TC.head(max(1, int(len(t) * .1))).sum() / max(1, t.TC.sum()); s.gosterge["atif_ilk_yuzde10"] = round(pay, 1)
    s.tablo("en_cok_atif", "8.2", ("En çok atıf alan yayınlar", "Most cited documents"), t.drop(columns=["record_id", "doi"]).head(P["tablo_satir"]),
            ("Yerel atıf: veri setindeki yayınlardan alınan atıf." if "LCS" in df else "Kaynakça alanı olmadığı için yerel atıf hesaplanmadı.", "Local citations: citations received from documents in the dataset." if "LCS" in df else "Local citations were not computed because reference lists are missing."),
            (f"En çok atıf alan yayının {int(t.TC[0])} atfı vardır; en çok atıf alan %10'luk dilim toplam atfın {yuzde(pay, 1, dl)} kadarını almıştır.", f"The most cited document has {int(t.TC[0])} citations; the top 10% of documents received {yuzde(pay, 1, dl)} of all citations."), tam=t)


def calistir(df, a, s, ilgi):
    genel(df, a, s, ilgi); yillik(df, a, s); kaynaklar(df, a, s); yazarlar(df, a, s); kurum_ulke(df, a, s)
    if s.nesne["bilgi"]["atif_dolu"] >= 80 or a["kayit"]["atif_olcusu"] == "buyuk" and df.TC.sum() > 0: en_cok_atif(df, a, s)
    else: s.atla("en_cok_atif", "8.2", ("En çok atıf alan yayınlar", "Most cited documents"), ("atıf alanı %80'den az dolu", "citation counts available for less than 80%"))
