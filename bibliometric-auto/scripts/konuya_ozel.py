#!/usr/bin/env python3
"""konuya_ozel.py - kodlama sözlüğü (8.6), veri tabanı kapsamı ve araştırma boşluğu göstergeleri (8.7).

Kodlama sözlüğü biçimi: references/kodlama_sozlugu.md
"""
import collections, itertools, re
import numpy as np
import pandas as pd
from scipy.stats import fisher_exact, mannwhitneyu

from kavramsal import BOLGE, karsilastirma
from ortak import bh, dur, json_oku, ondalik, sayi, yuzde
from ulkeler import BOLGE_AD


def ad_(x, dl):
    return x if isinstance(x, str) else x.get(dl) or next(iter(x.values()))


def sozluk_oku(yol, dl):
    d = json_oku(yol)
    if not d.get("boyutlar"): dur("Kodlama sözlüğünde 'boyutlar' listesi olmalı")
    kod = [b["kod"] for b in d["boyutlar"]]
    if len(set(kod)) != len(kod): dur("Kodlama sözlüğünde boyut kodları tekil olmalı")
    for b in d["boyutlar"]:
        for k in b["kategoriler"]:
            for x in ("desen", "desen_harf_duyarli"):
                try: re.compile(k.get(x) or "")
                except re.error as e: dur(f"Geçersiz düzenli ifade ({b['kod']} / {ad_(k['ad'], dl)}): {e}")
    for e in d.get("eslesmeler", []):
        if not set(e) <= set(kod): dur(f"Eşleşmede tanımsız boyut: {e}")
    return d


def kodla(df, yol, dl):
    """Başlık + özet + yazar anahtar kelimelerinde düzenli ifade arar. Dönüş: {boyut: (ad, tablo, kalan kategorisi)}."""
    S = sozluk_oku(yol, dl); ham = df["title"] + ". " + df["abstract"] + ". " + df["author_keywords"]; kucuk = ham.str.lower(); son = {}
    bul = lambda d, h: h.str.contains(re.compile(d, re.I if h is kucuk else 0), regex=True).values
    import warnings
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        for b in S["boyutlar"]:
            M = pd.DataFrame(index=df.index); kalan = b.get("kalan", {"tr": "Belirtilmemiş", "en": "Unspecified"})
            for k in sorted(b["kategoriler"], key=lambda x: bool(x.get("yalniz_diger_yoksa"))):
                v = bul(k["desen"], kucuk) if k.get("desen") else np.zeros(len(df), bool)
                if k.get("desen_harf_duyarli"): v = v | bul(k["desen_harf_duyarli"], ham)
                if k.get("belge_turu"): v = v | df.tur.isin(k["belge_turu"]).values
                if k.get("yalniz_diger_yoksa"): v = v & ~M.any(axis=1).values
                M[ad_(k["ad"], dl)] = v
            kl = ad_(kalan, dl); M[kl] = ~M.any(axis=1); son[b["kod"]] = (ad_(b["ad"], dl), M, kl)
    return son, S


def calistir(df, a, s):
    m, dl, P, N = s.m, a["dil"], a["parametreler"], len(df); y = karsilastirma(df, a); i1 = (df.yil < y).values; n1, n2 = int(i1.sum()), int((~i1).sum())
    if a["kodlama_sozlugu"]:
        K, S = s.nesne.get("kod") or kodla(df, a["kodlama_sozlugu"], dl); s.nesne["kod"] = (K, S); nt = ("Kodlama başlık, özet ve yazar anahtar kelimelerinde düzenli ifadelerle yapıldı; bir yayın birden çok kategoriye girebilir.", "Coding used regular expressions on titles, abstracts and author keywords; a document can belong to several categories.")
        R = []
        for kod, (ad, M, kl) in K.items():
            t = pd.DataFrame({"boyut": ad, "kategori": M.columns, "n": M.sum().values.astype(int)}); t["pay"] = 100 * t.n / N; t["ort"] = [df.TC[M[c]].mean() for c in M]; t["n1"] = [int(M[c].values[i1].sum()) for c in M]; t["n2"] = t.n - t.n1; t["p1"], t["p2"] = 100 * t.n1 / max(1, n1), 100 * t.n2 / max(1, n2)
            t["p"] = [fisher_exact([[u, n1 - u], [v, n2 - v]])[1] for u, v in zip(t.n1, t.n2)]; t["q"] = bh(t.p)
            bl = ~M[kl].values; b1, b2 = int((bl & i1).sum()), int((bl & ~i1).sum()); g = t.kategori != kl                 # duyarlılık: payda yalnız kategorisi belirlenebilen yayınlar
            t["q_dolu"] = np.nan
            if min(b1, b2) > 0: t.loc[g, "q_dolu"] = bh([fisher_exact([[u, b1 - u], [v, b2 - v]])[1] for u, v in zip(t.n1[g], t.n2[g])])
            R.append(t)
        t = pd.concat(R, ignore_index=True); s.gosterge["kodlama"] = {k: v[1].sum().astype(int).to_dict() for k, v in K.items()}
        s.tablo("kategori", "8.6", ("Kategori dağılımı", "Distribution of categories"), t[["boyut", "kategori", "n", "pay", "ort"]], (f"n = {N}. {nt[0]}", f"n = {N}. {nt[1]}"), tam=t)
        d0 = S["boyutlar"][0]["kod"]; bu = K[d0][1].sum().drop(K[d0][2]).sort_values(ascending=False)
        if len(bu): s.oge[-1]["gozlem"] = m(f"{K[d0][0]} boyutunda en sık kategori {bu.index[0]} ({int(bu.iloc[0])} yayın, {yuzde(100 * bu.iloc[0] / N, 1, dl)}).", f"The most frequent category of {K[d0][0]} is {bu.index[0]} ({int(bu.iloc[0])} documents, {yuzde(100 * bu.iloc[0] / N, 1, dl)}).")
        eslesme = [tuple(e) for e in S.get("eslesmeler", [])] or list(itertools.combinations(K, 2))[:3]
        for no, (x, z) in enumerate(eslesme):
            A, B = K[x][1], K[z][1].drop(columns=K[z][2]); adx, adz = K[x][0], K[z][0]; r = []
            for u in A:
                for v in B:
                    o = int((A[u] & B[v]).sum()); na, nb = int(A[u].sum()), int(B[v].sum()); e = na * nb / N; r.append({"kategori_1": u, "kategori_2": v, "gozlenen": o, "beklenen": e, "lift": o / e if e else np.nan, "p": fisher_exact([[o, na - o], [nb - o, N - na - nb + o]])[1]})
            L = pd.DataFrame(r); L["q"] = bh(L.p); kb = P["bosluk_kategori_beklenen"]; L["yorum"] = np.where(L.beklenen < kb, m("yorumlanmaz", "not interpreted"), "")
            C = L.pivot(index="kategori_1", columns="kategori_2", values="gozlenen").loc[A.columns, B.columns]; F = L.pivot(index="kategori_1", columns="kategori_2", values="lift").loc[A.columns, B.columns]; an = L[(L.q < .05) & (L.beklenen >= kb)].sort_values("lift", ascending=False)
            s.gosterge.setdefault("eslesme_kategori", {})[f"{x}x{z}"] = {"hucre": len(L), "anlamli_q05": len(an)}; g = C.astype(int).astype(str) + " (" + F.map(lambda q: sayi(q, 2, dl)) + ")"
            s.tablo(f"eslesme_{x}_{z}", "8.6", (f"{adx} × {adz}: yayın sayısı ve lift", f"{adx} × {adz}: documents and lift"), g.rename_axis(adx).reset_index(), (f"n = {N}. Ayraçta lift = gözlenen / beklenen. Hücre başına Fisher kesin testi, tabloda Benjamini–Hochberg; beklenen değeri {kb}'in altındaki hücreler yorumlanmaz.", f"n = {N}. Lift = observed / expected in parentheses. Fisher's exact test per cell with Benjamini–Hochberg correction within the table; cells with an expected count below {kb} are not interpreted."),
                    (f"{len(L)} hücrenin {len(an)} tanesi bağımsızlıktan anlamlı biçimde ayrılmaktadır (q < 0,05)" + (f"; en yüksek lift {an.kategori_1.iloc[0]} – {an.kategori_2.iloc[0]} ({sayi(an.lift.iloc[0], 2, dl)})." if len(an) else "."), f"{len(an)} of {len(L)} cells depart significantly from independence (q < .05)" + (f"; the highest lift is {an.kategori_1.iloc[0]} – {an.kategori_2.iloc[0]} ({sayi(an.lift.iloc[0], 2, dl)})." if len(an) else ".")), tam=L)
            if no < 2: s.sekil(f"eslesme_{x}_{z}", "8.6", (f"{adx} × {adz}: lift", f"{adx} × {adz}: lift"), ("lift", (F, C, L.pivot(index="kategori_1", columns="kategori_2", values="beklenen").loc[A.columns, B.columns], L.pivot(index="kategori_1", columns="kategori_2", values="q").loc[A.columns, B.columns], kb)), ("Hücrede yayın sayısı ve lift yazar. Çerçeve: q < 0,05. Soluk hücre: beklenen değer eşiğin altında.", "Cells show documents and lift. Outline: q < .05. Faded: expected count below the threshold."))
        if min(n1, n2) >= 30:
            q0 = P["q_esigi"]; an = t[t.q < q0]; s.gosterge["kategori_donem"] = {"sinir": y, "anlamli": len(an)}
            s.tablo("kategori_donem", "8.6", ("Dönemlere göre kategori payları", "Category shares by period"), t[["boyut", "kategori", "n1", "p1", "n2", "p2", "p", "q", "q_dolu"]], (f"Dönemler: ≤ {y - 1} (n = {n1}) ve ≥ {y} (n = {n2}). Fisher kesin testi; Benjamini–Hochberg her boyut içinde. q (dolu): payda yalnız kategorisi belirlenebilen yayınlar.", f"Periods: ≤ {y - 1} (n = {n1}) and ≥ {y} (n = {n2}). Fisher's exact test; Benjamini–Hochberg within each dimension. q (with category): only documents whose category could be identified."),
                    (f"{len(an)} kategorinin payı dönemler arasında anlamlı biçimde farklıdır (q < {ondalik(q0, 2, dl)}).", f"The share of {len(an)} categories differs significantly between the periods (q < {ondalik(q0, 2, dl)})."))
            u = t[t.boyut == K[d0][0]]; s.sekil("kategori_donem", "8.6", (f"{K[d0][0]}: dönem payları", f"{K[d0][0]}: shares by period"), ("paylar", u.set_index("kategori")[["p1", "p2"]].rename(columns={"p1": f"≤ {y - 1}", "p2": f"≥ {y}"})), ("Anlamlılık sınamaları dönem payları tablosundadır.", "Significance tests are reported in the table of period shares."))
        else: s.atla("kategori_donem", "8.6", ("Dönemsel karşılaştırma", "Period comparison"), (f"dönem başına yayın: {n1}, {n2} (< 30)", f"documents per period: {n1}, {n2} (< 30)"))
    else: s.atla("kodlama", "8.6", ("Konuya özel analizler", "Topic-specific analyses"), ("kodlama sözlüğü verilmedi", "no coding dictionary was provided"))
    if min(n1, n2) >= 30:                              # iş birliği göstergeleri ve bölge payları
        u, v = df[i1], df[~i1]; ora = lambda f: (100 * f(u).mean(), 100 * f(v).mean(), fisher_exact([[int(f(u).sum()), n1 - int(f(u).sum())], [int(f(v).sum()), n2 - int(f(v).sum())]])[1]); L = [(m("Yayın başına yazar (ort.)", "Authors per document (mean)"), u.n_au.mean(), v.n_au.mean(), mannwhitneyu(u.n_au, v.n_au).pvalue), (m("Tek yazarlı yayın (%)", "Single-authored (%)"), *ora(lambda d: d.n_au == 1)), (m("Çok ülkeli/bölgeli yayın (%)", "Multi-country/region (%)"), *ora(lambda d: d.MCP))]
        L += [(m(*BOLGE_AD[b]) + " (%)", *ora(lambda d: d.bolge == b)) for b in df[df.bolge != ""].bolge.value_counts().index]
        s.tablo("donem_isbirligi", "8.6", ("Dönemlere göre iş birliği göstergeleri ve sorumlu yazar bölgeleri", "Collaboration indicators and corresponding-author regions by period"), pd.DataFrame(L, columns=["gosterge", "d1", "d2", "p"]), (f"Dönemler: ≤ {y - 1} (n = {n1}) ve ≥ {y} (n = {n2}). Ortalamada Mann–Whitney U, oranlarda Fisher kesin testi; p değerleri düzeltilmemiştir. Bölgeler Dünya Bankası sınıflamasıdır.", f"Periods: ≤ {y - 1} (n = {n1}) and ≥ {y} (n = {n2}). Mann–Whitney U for the mean, Fisher's exact test for proportions; p values are not corrected. World Bank regions."))
    vt = [x for x in df.source_db.unique() if x != "–"]
    if len(vt) > 1:
        r = []
        for x in sorted(vt, key=lambda q: (-q.count("+"), q)):
            u = df[df.source_db == x]; o = {"vt": x, "n": len(u), "ort_yil": u.year.mean(), "ort": u.TC.mean(), "med": u.TC.median(), "kaynak_n": u.source.nunique()}; o.update({f"{q} (%)": 100 * (u.tur == q).mean() for q in df.tur.value_counts().index[:4]}); o.update({f"{q} (%)": 100 * (u.CO1 == q).mean() for q in df.CO1.value_counts().index[:1]}); r.append(o)
        t = pd.DataFrame(r); tek = sum(o["n"] for o in r if "+" not in o["vt"]); s.gosterge["kapsam"] = {o["vt"]: o["n"] for o in r}
        s.tablo("kapsam", "8.6", ("Veri tabanı kapsam gruplarının karşılaştırması", "Comparison of database coverage groups"), t, (f"n = {N}. '+' işareti iki veri tabanında da bulunan yayınları gösterir.", f"n = {N}. '+' marks documents found in both databases."), (f"Yayınların {yuzde(100 * tek / N, 1, dl)} kadarı yalnız bir veri tabanındadır.", f"{yuzde(100 * tek / N, 1, dl)} of the documents are found in only one database."))
        s.sekil("kapsam", "8.6", ("Yıllara göre veri tabanı kapsamı", "Database coverage by year"), ("yigin", pd.crosstab(df.yil, df.source_db)), ("Gelecek tarihli yayınlar arama yılına katıldı.", "Early-view documents are grouped with the search year."))
    bosluk(df, a, s)


def bosluk(df, a, s):
    m, dl, P, N = s.m, a["dil"], a["parametreler"], len(df); T = s.nesne.get("terim"); R = []; o_ = P["bosluk_oran"]; cer = re.compile(a["anahtar_kelime"]["arama_terimleri"], re.I) if a["anahtar_kelime"]["arama_terimleri"] else None; G = {}
    if T is not None:
        c = collections.Counter(k for l in T for k in l); og = [k for k, _ in c.most_common(P["bosluk_terim"])]; n = int((T.map(len) > 0).sum()); H = [set(l) for l in T]
        for x, y in itertools.combinations(og, 2):
            e = c[x] * c[y] / n
            if e >= P["bosluk_beklenen"]:
                o = sum(x in l and y in l for l in H)
                if o / e < o_: ar = bool(cer and (cer.search(x) or cer.search(y))); R.append({"tur": "F1", "oge_1": x, "oge_2": y, "gozlenen": o, "beklenen": round(e, 1), "oran": round(o / e, 2), "aciklama": m("arama terimi içerir; içerik boşluğu sayılmaz", "contains a search term; not a content gap") if ar else ""})
        G["F1"] = sum(r["tur"] == "F1" for r in R); G["F1_icerik"] = sum(r["tur"] == "F1" and not r["aciklama"] for r in R)
    if s.nesne.get("kod"):
        K, S = s.nesne["kod"]
        for x, y in [tuple(e) for e in S.get("eslesmeler", [])] or list(itertools.combinations(K, 2)):
            A, B = K[x][1].drop(columns=K[x][2]), K[y][1].drop(columns=K[y][2])
            for u in A:
                for v in B:
                    e = A[u].sum() * B[v].sum() / N; o = int((A[u] & B[v]).sum())
                    if e >= P["bosluk_kategori_beklenen"] and o / e < o_: R.append({"tur": "F2", "oge_1": u, "oge_2": v, "gozlenen": o, "beklenen": round(e, 1), "oran": round(o / e, 2), "aciklama": f"{K[x][0]} × {K[y][0]}"})
        G["F2"] = sum(r["tur"] == "F2" for r in R)
    R.sort(key=lambda r: (r["tur"], bool(r["tur"] == "F1" and r["aciklama"]), r["oran"], r["oge_1"], r["oge_2"]))
    t = s.nesne.get("tematik")
    if t is not None: R += [{"tur": "F3", "oge_1": r.tema, "oge_2": "", "gozlenen": r.n, "beklenen": np.nan, "oran": np.nan, "aciklama": m(*BOLGE[r.bolge]) + m(" tema", " theme")} for r in t.itertuples() if r.bolge in ("nis", "gelisen")]
    ev = s.nesne.get("evrim")
    if ev:
        e, l, D = ev
        for x in range(len(D) - 1):
            gu = set(l[(l.donem_1 == D[x]) & (l.agirlikli >= .1)].tema_1)
            R += [{"tur": "F3", "oge_1": r.tema, "oge_2": "", "gozlenen": r.n, "beklenen": np.nan, "oran": np.nan, "aciklama": m(f"{D[x]} teması; sonraki döneme güçlü bağı yok", f"theme of {D[x]}; no strong link to the next period")} for r in e[e.donem == D[x]].itertuples() if r.etiket not in gu]
    b = df[df.bolge != ""].bolge.value_counts(); nb = int(b.sum())
    if nb: R += [{"tur": "F4", "oge_1": m(*v), "oge_2": "", "gozlenen": int(b.get(k, 0)), "beklenen": np.nan, "oran": np.nan, "aciklama": m("bölge payı ", "regional share ") + yuzde(100 * b.get(k, 0) / nb, 1, dl)} for k, v in BOLGE_AD.items() if b.get(k, 0) / nb < .05]
    if not R: return s.atla("bosluk", "8.7", ("Araştırma boşluğu göstergeleri", "Research-gap indicators"), ("ölçütleri karşılayan gösterge yok", "no indicator meets the criteria"))
    t = pd.DataFrame(R); s.gosterge["bosluk"] = {**G, "F3": int((t.tur == "F3").sum()), "F4": int((t.tur == "F4").sum())}; ic = t[~((t.tur == "F1") & (t.aciklama != ""))]
    s.tablo("bosluk", "8.7", ("Araştırma boşluğu göstergeleri", "Research-gap indicators"), pd.concat([ic[ic.tur == k].head(8) for k in ("F1", "F2", "F3", "F4")]), (f"F1: en sık {P['bosluk_terim']} terimden beklenen ≥ {P['bosluk_beklenen']} ve gözlenen/beklenen < {ondalik(o_, 1, dl)} olan çiftler; F2: beklenen ≥ {P['bosluk_kategori_beklenen']} olan kategori kesişimleri; F3: niş, gelişmekte olan/gerileyen ya da sönen temalar; F4: payı %5'in altındaki bölgeler. Göstergeler kesin boşluk değil, veri setinde görece az temsil edilen alanlardır; F4 veri tabanı kapsamından da kaynaklanabilir.", f"F1: pairs of the {P['bosluk_terim']} most frequent terms with expected ≥ {P['bosluk_beklenen']} and observed/expected < {ondalik(o_, 1, dl)}; F2: category pairs with expected ≥ {P['bosluk_kategori_beklenen']}; F3: niche, emerging/declining or fading themes; F4: regions with a share below 5%. The indicators show areas that are relatively under-represented in the dataset, not confirmed gaps; F4 may also reflect database coverage."),
            ("; ".join(f"{k}: {v}" for k, v in s.gosterge["bosluk"].items() if k != "F1_icerik") + " gösterge.", "Indicators: " + "; ".join(f"{k}: {v}" for k, v in s.gosterge["bosluk"].items() if k != "F1_icerik") + "."), tam=t)
