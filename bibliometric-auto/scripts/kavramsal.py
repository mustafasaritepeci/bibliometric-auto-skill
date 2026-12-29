#!/usr/bin/env python3
"""kavramsal.py - kavramsal yapı (8.5): terim sıklığı, eş kelime ağı, tematik harita, trend, evrim, yükselen/azalan terimler, MCA, konu modeli."""
import collections, itertools, math, re
import numpy as np
import pandas as pd
from scipy.stats import fisher_exact

import ag
from ortak import TOHUM, bh, ondalik, pq, sayi, yuzde
from veri import donem_belirle

BOLGE = {"motor": ("Motor", "Motor"), "temel": ("Temel", "Basic"), "nis": ("Niş", "Niche"), "gelisen": ("Gelişmekte olan / gerileyen", "Emerging or declining")}


def asgari(a, n):
    return a["parametreler"]["asgari_terim"] or (3 if n < 200 else 5 if n <= 1000 else 10)


def terim_sec(df, a, s):
    """Yazar anahtar kelimeleri %50'den az doluysa veri tabanı terimleri, o da yoksa başlık ve özetten türetilen ikili/üçlü terimler."""
    oran = lambda c: (df[c].map(len) > 0).mean()
    if oran("DE") >= .5: return df.DE, "DE"
    for c in ("ID_s", "ID_w"):
        if oran(c) >= .5: return df[c], c
    from sklearn.feature_extraction.text import CountVectorizer
    metin = (df["title"] + ". " + df["abstract"]).str.lower()
    try:
        v = CountVectorizer(ngram_range=(2, 3), stop_words="english", min_df=asgari(a, len(df)), max_df=.5, max_features=400, token_pattern=r"(?u)\b[a-z][a-z\-]{2,}\b"); M = v.fit_transform(metin); ad = v.get_feature_names_out()
    except ValueError: return None, "yok"
    return pd.Series([[ad[j] for j in M[i].indices] for i in range(len(df))], index=df.index), "turetilmis"


def tematik(T, yil, alt, P, ust):
    """Cobo vd. (2011): temalar, Callon merkeziliği ve yoğunluğu; bölgeler medyan eşikle."""
    c = collections.Counter(k for l in T for k in l); og = [k for k, n in c.most_common(ust) if n >= alt]
    if len(og) < 6: return pd.DataFrame(), {}
    g, C = ag.birliktelik(T, og); tut = np.where(C.sum(1) > 0)[0]
    if len(tut) < 6: return pd.DataFrame(), {}
    og = [og[i] for i in tut]; g, C = g[tut], C[np.ix_(tut, tut)]; kl, mod, coz = ag.kumele(ag.birliktelik_gucu(C), P); cal = ag.callon(C, g, kl); r = []
    for k in range(1, kl.max() + 1):
        i = np.where(kl == k)[0]
        if len(i) < P["tema_asgari_terim"]: continue
        te = [og[j] for j in i[np.argsort(-g[i], kind="stable")]]; ks = set(te); be = [bool(ks & set(l)) for l in T]
        r.append({"tema": " · ".join(te[:3]), "etiket": te[0], "terim_n": len(te), "gorulme": int(g[i].sum()), "n": sum(be), "ort_yil": round(float(yil[be].mean()), 2), "merkezilik": cal[k][0], "yogunluk": cal[k][1], "terimler": te})
    t = pd.DataFrame(r)
    if len(t):
        mc, md = t.merkezilik.median(), t.yogunluk.median(); t["bolge"] = [("motor" if y >= md else "temel") if x >= mc else ("nis" if y >= md else "gelisen") for x, y in zip(t.merkezilik, t.yogunluk)]
    return t, {"terim": len(og), "modulerlik": round(mod, 3), "cozunurluk": coz}


def calistir(df, a, s):
    m, dl, P, N = s.m, a["dil"], a["parametreler"], len(df); T, kay = terim_sec(df, a, s)
    kad = {"DE": ("yazar anahtar kelimeleri", "author keywords"), "ID_s": ("Scopus dizin terimleri", "Scopus index keywords"), "ID_w": ("WoS Keywords Plus terimleri", "WoS Keywords Plus"), "turetilmis": ("başlık ve özetten türetilmiş terimler", "terms derived from titles and abstracts")}
    if T is None: return s.atla("kavramsal", "8.5", ("Kavramsal yapı analizleri", "Conceptual-structure analyses"), ("anahtar kelime ve türetilebilir terim yok", "no keywords or derivable terms"))
    if kay == "turetilmis" and (df["title"].map(len) > 0).any(): s.not_ek.append(m("Anahtar kelime alanı yetersiz olduğu için kavramsal analizler türetilmiş terimlerle sınırlı yapıldı.", "Because keywords are insufficient, the conceptual analyses are limited to derived terms."))
    dolu = int((T.map(len) > 0).sum()); c = collections.Counter(k for l in T for k in l); s.nesne["terim"] = T; s.nesne["terim_turu"] = kay
    kn = (f"Kaynak: {kad[kay][0]} ({dolu} yayın).", f"Source: {kad[kay][1]} ({dolu} documents)."); alt = asgari(a, N)
    # terim sıklığı
    kol = [(kad[k][0 if dl == "tr" else 1], collections.Counter(x for l in d for x in l)) for k, d in (("DE", df.DE), ("ID_s", df.ID_s), ("ID_w", df.ID_w)) if d.map(len).any()] or [(kad[kay][0 if dl == "tr" else 1], c)]
    if kay == "turetilmis": kol.insert(0, (kad[kay][0 if dl == "tr" else 1], c))
    kol = list({k: v for k, v in kol}.items())
    def sik(n): return pd.concat([pd.DataFrame(v.most_common(n), columns=[k[:1].upper() + k[1:], f"n ({i})" if len(kol) > 1 else "n"]) for i, (k, v) in enumerate(kol, 1)], axis=1)
    s.gosterge["terim"] = {"kaynak": kay, "yayin": dolu, "tekil": len(c), "tek_gecen_yuzde": round(100 * sum(v == 1 for v in c.values()) / max(1, len(c)), 1)}
    s.tablo("terim", "8.5", ("En sık geçen terimler", "Most frequent terms"), sik(P["tablo_satir"]), (f"{kn[0]} Normalleştirme düzeyi: {a['anahtar_kelime']['duzey']}. Veri tabanı terimleri ayrı sütunlardadır ve ağ analizlerine karıştırılmadı.", f"{kn[1]} Normalization: {'basic' if a['anahtar_kelime']['duzey'] == 'temel' else 'advanced'}. Database keywords are shown separately and are not mixed into the networks."),
            (f"{len(c)} tekil terimin {yuzde(s.gosterge['terim']['tek_gecen_yuzde'], 1, dl)} kadarı bir kez geçmektedir. En sık terim {c.most_common(1)[0][0]} ({c.most_common(1)[0][1]}).", f"{yuzde(s.gosterge['terim']['tek_gecen_yuzde'], 1, dl)} of {len(c)} unique terms occur once. The most frequent term is {c.most_common(1)[0][0]} ({c.most_common(1)[0][1]})."), tam=sik(200))
    # eş kelime ağı
    og = [k for k, n in c.most_common(P["es_kelime_dugum"]) if n >= alt]; AK = ("Eş kelime ağı", "Keyword co-occurrence network"); TK = ("Tematik harita", "Thematic map")
    if dolu < 50 or len(og) < 9: s.atla("es_kelime", "8.5", AK, (f"terimi olan yayın {dolu}, eşiği karşılayan terim {len(og)} (en az 50 ve 9 gerekir)", f"{dolu} documents with terms, {len(og)} terms above the threshold (at least 50 and 9 required)"))
    else:
        g, C = ag.birliktelik(T, og); S = ag.birliktelik_gucu(C); kl, mod, coz = ag.kumele(S, P); X = ag.yerlesim(S, 10); arad, yak = ag.dugum_olculeri(C); U = [np.array([k in l for l in T]) for k in og]
        t = pd.DataFrame({"kume": kl, "terim": og, "gorulme": g.astype(int), "bag": (C > 0).sum(1), "tls": C.sum(1).astype(int), "aradalik": arad, "yakinlik": yak, "ort_yil": [df.yil[u].mean() for u in U], "ort": [df.TC[u].mean() for u in U], "x": X[:, 0], "y": X[:, 1]})
        oz = pd.DataFrame([{"kume": k, "terim_n": len(v), "gorulme": int(v.gorulme.sum()), "ort_yil": round(float(np.average(v.ort_yil, weights=v.gorulme)), 1), "terimler": "; ".join(v.sort_values(["gorulme", "terim"], ascending=[False, True]).terim)} for k, v in t.groupby("kume")])
        s.gosterge["es_kelime"] = {"dugum": len(og), "esik": int(c[og[-1]]), "bag": int((np.triu(C, 1) > 0).sum()), "kume": int(kl.max()), "modulerlik": round(mod, 3), "cozunurluk": coz}
        nt = (f"{kn[0]} En sık {len(og)} terim (≥ {c[og[-1]]} görülme); birliktelik gücü; Leiden (çözünürlük = {sayi(coz, 2, dl)}; tohum = 42); modülerlik = {ondalik(mod, 3, dl)}.", f"{kn[1]} The {len(og)} most frequent terms (≥ {c[og[-1]]} occurrences); association strength; Leiden (resolution = {sayi(coz, 2, dl)}; seed = 42); modularity = {ondalik(mod, 3, dl)}.")
        s.tablo("es_kelime_kume", "8.5", ("Eş kelime kümeleri", "Keyword co-occurrence clusters"), oz, nt, (f"Ağda {kl.max()} küme ve {s.gosterge['es_kelime']['bag']} bağ vardır.", f"The network has {kl.max()} clusters and {s.gosterge['es_kelime']['bag']} links."))
        ti = t.sort_values(["tls", "terim"], ascending=[False, True]); s.tablo("es_kelime_dugum", "8.5", ("Eş kelime ağı düğüm göstergeleri", "Node indicators of the co-occurrence network"), ti[["terim", "kume", "gorulme", "bag", "tls", "aradalik", "ort_yil", "ort"]].head(P["tablo_satir"]), ("TBG = toplam bağ gücü. Aradalıkta uzaklık = 1 / bağ gücü.", "TLS = total link strength. Distance for betweenness = 1 / link strength."), tam=ti)
        s.nesne["ag_es_kelime"] = {"etiket": og, "C": C, "S": S, "X": X, "kume": kl, "agirlik": g, "puan": t.ort_yil.values}
        gs = (" Düğüm boyutu görülme, bağ kalınlığı birlikte görülme sayısıdır.", " Node size: occurrences; line width: co-occurrences.")
        s.sekil("es_kelime", "8.5", AK, ("ag", "ag_es_kelime"), (nt[0] + gs[0] + " Renk kümedir.", nt[1] + gs[1] + " Color: cluster."))
        s.sekil("es_kelime_yil", "8.5", ("Eş kelime ağı: ortalama yayın yılı", "Keyword co-occurrence network: mean publication year"), ("ag_puan", "ag_es_kelime"), (nt[0] + gs[0] + " Renk ortalama yayın yılıdır.", nt[1] + gs[1] + " Color: mean publication year."))
    # tematik harita
    ta = P["tematik_asgari"] or max(3, alt - 1); t, b = tematik(T, df.yil, ta, P, P["tematik_azami_terim"]) if dolu >= 50 else (pd.DataFrame(), {})
    if len(t) < 3: s.atla("tematik", "8.5", TK, (f"en az {P['tema_asgari_terim']} terimli tema sayısı {len(t)} (< 3)", f"{len(t)} themes with at least {P['tema_asgari_terim']} terms (< 3)"))
    else:
        s.gosterge["tematik"] = {**b, "tema": len(t), "bolge": t.bolge.value_counts().to_dict()}; s.nesne["tematik"] = t; t2 = t.assign(bolge=t.bolge.map(lambda x: m(*BOLGE[x])))
        nt = (f"{kn[0]} En az {ta} kez geçen {b['terim']} terim; en az {P['tema_asgari_terim']} terimli temalar; Callon merkeziliği ve yoğunluğu; bölgeler medyana göre.", f"{kn[1]} {b['terim']} terms occurring at least {ta} times; themes with at least {P['tema_asgari_terim']} terms; Callon centrality and density; quadrants by medians.")
        s.tablo("tematik", "8.5", ("Tematik haritadaki temalar", "Themes on the thematic map"), t2[["tema", "terim_n", "gorulme", "n", "ort_yil", "merkezilik", "yogunluk", "bolge"]], nt, (f"{len(t)} temanın {sum(t.bolge == 'motor')} tanesi motor, {sum(t.bolge == 'temel')} tanesi temel, {sum(t.bolge == 'nis')} tanesi niş, {sum(t.bolge == 'gelisen')} tanesi gelişmekte olan/gerileyen bölgededir.", f"Of {len(t)} themes, {sum(t.bolge == 'motor')} are motor, {sum(t.bolge == 'temel')} basic, {sum(t.bolge == 'nis')} niche and {sum(t.bolge == 'gelisen')} emerging or declining."), tam=t2.assign(terimler=t.terimler.map("; ".join)))
        s.sekil("tematik", "8.5", ("Tematik harita (stratejik diyagram)", "Thematic map (strategic diagram)"), ("tematik", t), (nt[0] + " Daire boyutu görülme sayısıdır.", nt[1] + " Circle size: occurrences."))
    trend(df, a, s, T, c, alt, kn); evrim(df, a, s, T, alt, kn); yukselen(df, a, s, T, kn, dolu); mca(df, a, s, T, c, kn); konu(df, a, s)


def trend(df, a, s, T, c, alt, kn):
    P, dl = a["parametreler"], a["dil"]; ys = sorted(df.yil.unique())
    if len(ys) < 3: return s.atla("trend", "8.5", ("Trend terimleri", "Trend topics"), ("üçten az yıl", "fewer than three years"))
    r = []; Y = collections.defaultdict(list)
    for l, y in zip(T, df.yil):
        for k in l: Y[k].append(y)
    for k, n in c.most_common(200):
        if n >= alt: q = np.percentile(Y[k], [25, 50, 75]); r.append({"terim": k, "n": n, "q1": q[0], "medyan": q[1], "q3": q[2], "aralik": q[2] - q[0]})
    if not r: return s.atla("trend", "8.5", ("Trend terimleri", "Trend topics"), ("eşiği karşılayan terim yok", "no terms above the threshold"))
    t = pd.DataFrame(r); g = t.sort_values(["medyan", "n", "terim"], ascending=[False, False, True])
    s.tablo("trend", "8.5", ("Trend terimleri: medyan yıl", "Trend topics: median year"), g.head(P["tablo_satir"]), (f"{kn[0]} En az {alt} görülme; Ç1 ve Ç3 birinci ve üçüncü çeyrektir.", f"{kn[1]} At least {alt} occurrences; Q1 and Q3 are the first and third quartiles."), tam=g)
    son = ys[-12:]; ust = [k for k, _ in c.most_common(20)]; w = df.yil.value_counts(); H = pd.DataFrame([[100 * sum(y == x for x in Y[k]) / w[y] for y in son] for k in ust], index=ust, columns=son)
    s.sekil("trend", "8.5", ("En sık terimlerin yıllara göre payı", "Annual share of the most frequent terms"), ("isi", (H, s.m("Yayın payı (%)", "Share of documents (%)"), 1)), ("Hücre, o yılın yayınları içinde terimi taşıyanların yüzdesidir.", "Cells show the percentage of the year's documents that carry the term."))


def evrim(df, a, s, T, alt, kn):
    P, dl, m = a["parametreler"], a["dil"], s.m; D, oto = donem_belirle(df, a); AD = ("Tematik evrim", "Thematic evolution"); n = [int(((df.yil >= b) & (df.yil <= e)).sum()) for b, e, _ in D]
    if len(D) < 2 or min(n) < 30: return s.atla("evrim", "8.5", AD, (f"dönem başına yayın: {n} (en az 2 dönem ve 30 yayın gerekir)", f"documents per period: {n} (at least 2 periods and 30 documents required)"))
    af = P["evrim_asgari"] or [3 if x < 200 else 5 if x <= 1000 else 10 for x in n]; af = af if isinstance(af, list) else [af] * len(D)
    if len(af) != len(D): raise ValueError("evrim_asgari dönem sayısı kadar değer içermeli")
    E, S_ = [], []
    for (b, e, ad), f in zip(D, af):
        i = (df.yil >= b) & (df.yil <= e); t, _ = tematik(T[i], df.yil[i], f, P, P["tematik_azami_terim"]); S_.append(collections.Counter(k for l in T[i] for k in l)); E.append(t.assign(donem=ad) if len(t) else t)
    if sum(len(t) > 0 for t in E) < 2: return s.atla("evrim", "8.5", AD, ("en az iki dönemde tema oluşmadı", "themes did not form in at least two periods"))
    L = []
    for x in range(len(D) - 1):
        for _, p in E[x].iterrows():
            for _, q in E[x + 1].iterrows():
                o = set(p.terimler) & set(q.terimler)
                if o: L.append({"donem_1": D[x][2], "tema_1": p.etiket, "donem_2": D[x + 1][2], "tema_2": q.etiket, "ortak_terim": "; ".join(sorted(o)), "kapsama": round(len(o) / min(len(p.terimler), len(q.terimler)), 3),
                               "agirlikli": round(sum(min(S_[x][w], S_[x + 1][w]) for w in o) / min(sum(S_[x][w] for w in p.terimler), sum(S_[x + 1][w] for w in q.terimler)), 3)})
    t = pd.concat([x for x in E if len(x)], ignore_index=True); l = pd.DataFrame(L, columns=["donem_1", "tema_1", "donem_2", "tema_2", "ortak_terim", "kapsama", "agirlikli"]).sort_values(["agirlikli", "tema_1", "tema_2"], ascending=[False, True, True])
    s.gosterge["evrim"] = {"donem": {d[2]: k for d, k in zip(D, n)}, "tema": t.donem.value_counts().to_dict(), "otomatik_donem": oto}; s.nesne["evrim"] = (t, l, [d[2] for d in D]); don = ", ".join(f"{d[2]} (n = {k}, ≥ {f})" for d, k, f in zip(D, n, af))
    nt = (f"{kn[0]} Dönemler ve asgari terim sıklığı: {don}.", f"{kn[1]} Periods and minimum term frequency: {don}."); t2 = t.assign(bolge=t.bolge.map(lambda x: m(*BOLGE[x])))
    s.tablo("evrim_tema", "8.5", ("Dönemlere göre temalar", "Themes by period"), t2[["donem", "tema", "terim_n", "gorulme", "n", "merkezilik", "yogunluk", "bolge"]].head(max(P["tablo_satir"], 25)), nt, tam=t2.assign(terimler=t.terimler.map("; ".join)))
    if len(l): s.tablo("evrim_bag", "8.5", ("Dönemler arası en güçlü tema bağları", "Strongest links between themes of consecutive periods"), l.head(P["tablo_satir"]), ("Ağırlıklı kapsama = ortak terimlerin iki dönemdeki küçük sıklıklarının toplamı / küçük temanın toplam sıklığı.", "Weighted inclusion = sum of the smaller frequencies of the shared terms / total frequency of the smaller theme."), tam=l)
    s.sekil("evrim", "8.5", ("Tematik evrim", "Thematic evolution"), ("evrim", "evrim"), (nt[0] + " Bağ kalınlığı ağırlıklı kapsama indeksidir; 0,10'un altındaki bağlar çizilmedi.", nt[1] + " Line width: weighted inclusion index; links below .10 are not drawn."))


def karsilastirma(df, a):
    """İki dönemli karşılaştırmanın sınırı: ikinci dönemin ilk yılı."""
    return a["karsilastirma_yili"] or donem_belirle(df, a)[0][-1][0]


def yukselen(df, a, s, T, kn, dolu):
    P, dl, m = a["parametreler"], a["dil"], s.m; y = karsilastirma(df, a); i = df.yil < y; n1, n2 = int(i.sum()), int((~i).sum()); AD = ("Yükselen ve azalan terimler", "Rising and declining terms")
    if min(n1, n2) < 30: return s.atla("yukselen", "8.5", AD, (f"dönem başına yayın: {n1}, {n2} (< 30)", f"documents per period: {n1}, {n2} (< 30)"))
    c1, c2 = (collections.Counter(k for l in T[x] for k in l) for x in (i, ~i)); k1, k2 = int((T[i].map(len) > 0).sum()), int((T[~i].map(len) > 0).sum()); r = []
    for k in sorted(set(c1) | set(c2)):
        u, v = c1[k], c2[k]
        if u + v >= P["yukselen_asgari"]: r.append({"terim": k, "n1": u, "p1": 100 * u / n1, "n2": v, "p2": 100 * v / n2, "fark": 100 * (v / n2 - u / n1), "p": fisher_exact([[u, n1 - u], [v, n2 - v]])[1], "p_dolu": fisher_exact([[u, k1 - u], [v, k2 - v]])[1]})
    if not r: return s.atla("yukselen", "8.5", AD, ("eşiği karşılayan terim yok", "no terms above the threshold"))
    t = pd.DataFrame(r); t["q"] = bh(t.p); t["q_dolu"] = bh(t.p_dolu); t["yon"] = np.where(t.fark > 0, m("yükselen", "rising"), m("azalan", "declining")); t = t.sort_values(["p", "terim"], kind="stable").reset_index(drop=True); an = t[t.q < P["q_esigi"]]
    s.gosterge["yukselen"] = {"sinir": y, "n1": n1, "n2": n2, "sinanan": len(t), "anlamli": len(an), "anlamli_dolu_payda": int((t.q_dolu < P["q_esigi"]).sum())}
    s.tablo("yukselen", "8.5", AD, t.drop(columns=["p_dolu"]).head(max(10, min(len(an), P["tablo_satir"]))), (f"{kn[0]} Dönemler: ≤ {y - 1} (n = {n1}) ve ≥ {y} (n = {n2}). En az {P['yukselen_asgari']} kez geçen {len(t)} terim; Fisher kesin testi, Benjamini–Hochberg. q (dolu): payda yalnız terimi olan yayınlar ({k1} ve {k2}).", f"{kn[1]} Periods: ≤ {y - 1} (n = {n1}) and ≥ {y} (n = {n2}). {len(t)} terms with at least {P['yukselen_asgari']} occurrences; Fisher's exact test, Benjamini–Hochberg. q (with terms): only documents with terms as the denominator ({k1} and {k2})."),
            (f"{len(an)} terimin dönem payı anlamlı biçimde farklıdır (q < {ondalik(P['q_esigi'], 2, dl)}): {'; '.join(an.terim.head(8)) or '–'}.", f"The share of {len(an)} terms differs significantly between the periods (q < {ondalik(P['q_esigi'], 2, dl)}): {'; '.join(an.terim.head(8)) or '–'}."), tam=t)


def mca(df, a, s, T, c, kn):
    P, dl, m = a["parametreler"], a["dil"], s.m; og = [k for k, _ in c.most_common(P["mca_terim"])]; u = T[[bool(set(og) & set(l)) for l in T]]; AD = ("Çoklu uyum analizi", "Multiple correspondence analysis")
    if len(u) < 100 or len(og) < 30: return s.atla("mca", "8.5", AD, (f"{len(u)} yayın, {len(og)} terim (en az 100 ve 30 gerekir)", f"{len(u)} documents, {len(og)} terms (at least 100 and 30 required)"))
    from sklearn.cluster import KMeans
    from sklearn.metrics import silhouette_score
    Z = np.array([[k in l for k in og] for l in map(set, u)], float); J = len(og); Zi = np.hstack([Z, 1 - Z]); Q = Zi / Zi.sum(); r, k = Q.sum(1), Q.sum(0)
    _, sv, Vt = np.linalg.svd((Q - np.outer(r, k)) / np.sqrt(np.outer(r, k)), full_matrices=False); e = sv ** 2; l = e[e > 1 / J]; b = (J / (J - 1) * (l - 1 / J)) ** 2; b = 100 * b / b.sum()
    X = ((Vt.T[:, :2] * sv[:2]) / np.sqrt(k)[:, None])[:J]; X = X * np.where(X[np.abs(X).argmax(0), [0, 1]] < 0, -1, 1); sil = {}; iyi = None
    for q in range(P["mca_k"][0], P["mca_k"][1] + 1):
        km = KMeans(q, n_init=30, random_state=TOHUM).fit(X); sil[q] = round(float(silhouette_score(X, km.labels_)), 3)
        if iyi is None or sil[q] > sil[iyi[0]]: iyi = (q, km.labels_)
    kl = ag._sirala(iyi[1]); t = pd.DataFrame({"kume": kl, "terim": og, "boyut_1": X[:, 0], "boyut_2": X[:, 1], "gorulme": [c[x] for x in og]})
    s.gosterge["mca"] = {"yayin": len(u), "terim": J, "k": iyi[0], "siluet": sil, "benzecri_1": round(b[0], 1), "benzecri_2": round(b[1], 1)}
    oz = pd.DataFrame([{"kume": x, "terim_n": len(v), "terimler": "; ".join(v.sort_values(["gorulme", "terim"], ascending=[False, True]).terim)} for x, v in t.groupby("kume")])
    nt = (f"{kn[0]} En sık {J} terim, {len(u)} yayın. Benzécri düzeltmeli açıklanan pay: 1. boyut {yuzde(b[0], 1, dl)}, 2. boyut {yuzde(b[1], 1, dl)}. k-ortalamalar, k = {iyi[0]} ({P['mca_k'][0]}–{P['mca_k'][1]} arasında en yüksek siluet: {ondalik(sil[iyi[0]], 3, dl)}).", f"{kn[1]} The {J} most frequent terms, {len(u)} documents. Benzécri-corrected inertia: dimension 1 {yuzde(b[0], 1, dl)}, dimension 2 {yuzde(b[1], 1, dl)}. k-means, k = {iyi[0]} (highest silhouette for k = {P['mca_k'][0]}–{P['mca_k'][1]}: {ondalik(sil[iyi[0]], 3, dl)}).")
    s.tablo("mca", "8.5", ("MCA terim kümeleri", "MCA term clusters"), oz, nt, tam=t.sort_values(["kume", "gorulme"], ascending=[True, False])); s.sekil("mca", "8.5", ("Kavramsal harita (MCA)", "Conceptual map (MCA)"), ("mca", (t, b)), nt)


def konu(df, a, s):
    P, dl, m = a["parametreler"], a["dil"], s.m; oz = df["abstract"]; dil = df["language"].str.lower(); AD = ("Konu modeli", "Topic model"); b = dil[dil != ""].mode(); b = b.iat[0].split(";")[0] if len(b) else "english"; i = (oz != "") & ((dil == "") | dil.str.contains(b, regex=False)); u = oz[i]
    if len(u) < 100 or u.str.split().map(len).median() < 50: return s.atla("konu", "8.5", AD, (f"kullanılabilir özet {len(u)} (en az 100 ve medyan 50 sözcük gerekir)", f"{len(u)} usable abstracts (at least 100 with a median of 50 words required)"))
    if b != "english": return s.atla("konu", "8.5", AD, (f"baskın dil {b}; durak sözcük listesi yalnız İngilizce için var", f"dominant language is {b}; a stop-word list is available only for English"))
    from sklearn.decomposition import NMF
    from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS, TfidfVectorizer
    dur_ = sorted(ENGLISH_STOP_WORDS | set("study studies paper research results result based using used use article findings method methods approach significant proposed analysis data also however among purpose design methodology originality value limitations implications background conclusion conclusions objective aim showed shows found".split()))
    v = TfidfVectorizer(stop_words=dur_, min_df=max(5, int(.01 * len(u))), max_df=.5, max_features=3000, token_pattern=r"(?u)\b[a-z][a-z\-]{2,}\b"); M = v.fit_transform(u.str.lower()); ad = v.get_feature_names_out(); B = (M > 0).astype(float); n = len(u); df_ = np.asarray(B.sum(0)).ravel(); q = P["konu_terim"]
    def npmi(w):
        t = []
        for x, y in itertools.combinations(w, 2):
            o = B[:, x].multiply(B[:, y]).sum()
            t.append(-1.0 if not o else 1.0 if o == n else math.log(o * n / (df_[x] * df_[y])) / -math.log(o / n))
        return float(np.mean(t))
    son = {}
    for k in range(P["konu_k"][0], P["konu_k"][1] + 1):
        z = NMF(k, init="nndsvda", random_state=TOHUM, max_iter=600); W = z.fit_transform(M); te = [np.argsort(-h, kind="stable")[:q] for h in z.components_]; son[k] = (round(float(np.mean([npmi(w) for w in te])), 3), W, te)
    k = max(son, key=lambda x: (son[x][0], -x)); _, W, te = son[k]; ata = W.argmax(1); D, _ = donem_belirle(df, a); yil = df.yil[i].values; r = []
    for x in range(k):
        o = {"konu": x + 1, "terimler": "; ".join(ad[j] for j in te[x]), "n": int((ata == x).sum()), "belgeler": "; ".join(df.kisa[i].values[j] for j in np.argsort(-W[:, x], kind="stable")[:3])}
        for b0, e0, et in D: g = (yil >= b0) & (yil <= e0); o[et + " (%)"] = 100 * (ata[g] == x).mean() if g.any() else np.nan
        r.append(o)
    t = pd.DataFrame(r); s.gosterge["konu"] = {"ozet": len(u), "k": k, "npmi": {x: y[0] for x, y in son.items()}}
    nt = (f"{len(u)} özet ({len(df) - len(u)} yayın dışarıda); TF-IDF + NMF; k = {k} ({P['konu_k'][0]}–{P['konu_k'][1]} arasında en yüksek NPMI tutarlılığı: {ondalik(son[k][0], 3, dl)}); her yayın ağırlığı en yüksek konuya atandı; tohum = 42.", f"{len(u)} abstracts ({len(df) - len(u)} documents left out); TF-IDF + NMF; k = {k} (highest NPMI coherence for k = {P['konu_k'][0]}–{P['konu_k'][1]}: {ondalik(son[k][0], 3, dl)}); each document is assigned to its dominant topic; seed = 42.")
    s.tablo("konu", "8.5", ("Konular", "Topics"), t, nt, (f"En büyük konu {t.n.max()} yayın içerir.", f"The largest topic contains {t.n.max()} documents.")); s.sekil("konu", "8.5", ("Konuların döneme göre payı", "Topic shares by period"), ("paylar", (t.set_index(t.konu.astype(str) + ": " + t.terimler.str.split("; ").str[:3].str.join(", "))[[c for c in t if str(c).endswith(" (%)")]])), nt)
