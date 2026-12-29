#!/usr/bin/env python3
"""entelektuel.py - entelektüel yapı (8.3): kaynakça uyumlaştırma, ortak atıf, bibliyografik eşleşme, tarih yazımı, RPYS, patlamalar."""
import collections, difflib, math, re
import numpy as np
import pandas as pd
from scipy import sparse
from unidecode import unidecode

import ag
from ortak import kleinberg, ondalik, sayi, yuzde

duz = lambda s: " ".join(re.sub(r"[^a-z0-9 ]", " ", unidecode(str(s)).lower()).split())
sade = lambda x: re.sub(r"[^a-z]", "", unidecode(str(x)).lower())


def ad_ayir(ad):
    t = [x for x in re.split(r"[\s.]+", unidecode(str(ad)).strip()) if x]
    return (t[0], t[1][0] if len(t) > 1 else "") if t else ("", "")


def scopus_kaynak(r):
    y = re.findall(r"\((\d{4})\)", r)
    if not y: return None
    au, _, kalan = r.strip().partition(", "); sur, h = ad_ayir(au.split("; ")[0]); p = [t.strip() for t in kalan.split(", ")]
    j = next((k for k in range(1, len(p) - 1) if re.match(r"^(\d+|pp\.)", p[k + 1]) and not re.match(r"^\d", p[k])), None)
    if j is not None: ba, ka, ci = ", ".join(p[:j]), p[j], p[j + 1] if re.match(r"^\d+$", p[j + 1]) else ""
    else: ba, ka, ci = p[0], "", ""
    return {"sur": sur, "sn": sade(sur), "h": h.lower(), "yil": int(y[-1]), "cilt": ci, "baslik": ba, "kaynak": ka.upper(), "doi": "", "sayfa": "", "vt": "S"}


def wos_kaynak(r):
    p = [x.strip() for x in r.strip().split(", ")]
    if not p or p[0].startswith("[Anonymous]"): return None
    i = next((k for k in (1, 2) if k < len(p) and re.match(r"^\d{4}$", p[k])), None)
    if i is None: return None
    sur, h = ad_ayir(p[0]); bul = lambda d: next((x.group(1) for q in p if (x := re.match(d, q))), ""); dm = re.search(r"(10\.\d{4,9}/[^\s,\]\[;]+)", r)
    return {"sur": sur, "sn": sade(sur), "h": h.lower(), "yil": int(p[i]), "cilt": bul(r"^V(\d+)$"), "baslik": "", "kaynak": (p[i + 1] if i + 1 < len(p) else "").upper(),
            "doi": dm.group(1).lower().rstrip(".") if dm else "", "sayfa": bul(r"^P(\d+)$"), "vt": "W"}


def kaynakca(df, a, s):
    """İki veri tabanının kaynakçalarını ortak anahtarda toplar: soyadı | baş harf | yıl | cilt. Yerel atıfları (LCS) ekler."""
    Y = a["arama_yili"]; ham, ayrismayan, giren = {}, 0, collections.Counter()
    for i, S, W in zip(df.index, df["references_scopus"], df["references_wos"]):
        L = []
        for p in re.split(r"(?<=\(\d{4}\)); ", S) if S.strip() else []:
            d = scopus_kaynak(p) if len(p) >= 15 else None
            if d and d["sn"] and d["yil"] <= Y + 1: L.append(d); giren["S"] += 1
            else: ayrismayan += 1
        for p in W.split("; ") if W.strip() else []:
            d = wos_kaynak(p)
            if d and d["sn"] and d["yil"] <= Y + 1: L.append(d); giren["W"] += 1
            else: ayrismayan += 1
        if L: ham[i] = L
    if not ham: return None
    cilt = collections.defaultdict(set)
    for L in ham.values():
        for d in L:
            if d["cilt"]: cilt[d["sn"], d["h"], d["yil"]].add(d["cilt"])
    def anahtar(d):                                    # cildi eksik kayıt, tek ciltli gruba bağlanır
        V = cilt.get((d["sn"], d["h"], d["yil"]), ())
        return f"{d['sn']}|{d['h']}|{d['yil']}|{d['cilt'] or (next(iter(V)) if len(V) == 1 else '')}"
    K, havuz = {}, collections.defaultdict(list)
    for i, L in ham.items():
        for d in L: d["k"] = anahtar(d); havuz[d["k"]].append(d)
        K[i] = sorted({d["k"] for d in L})
    B, iki = {}, 0; sik = lambda L: collections.Counter(L).most_common(1)[0][0]
    for k, D in havuz.items():
        S = [d for d in D if d["vt"] == "S"]; iki += bool(S) and len(S) < len(D); T = S or D; sur = sik(d["sur"] for d in T); ks = [d["kaynak"] for d in T if d["kaynak"]]
        ks = sik(ks) if ks else ""; ba = sik(d["baslik"] for d in S) if S else ""
        B[k] = {"anahtar": k, "etiket": f"{sur.title() if sur.isupper() and len(sur) > 3 else sur} ({D[0]['yil']})", "sur": sur, "yil": D[0]["yil"], "baslik": ba or ks.title(), "kaynak": ks}
    say = collections.Counter(k for v in K.values() for k in v)
    # veri seti içi atıflar: Scopus başlık başlangıcı + yıl ± 1; WoS DOI ya da soyadı + yıl + cilt + sayfa
    bas, doi, scs = collections.defaultdict(list), {}, {}
    for i, r in df.iterrows():
        bas[" ".join(duz(r.title).split()[:8])].append(i)
        if r.doi: doi[r.doi] = i
        sn = sade(r.AU1.split(",")[0]) if "," in r.AU1 else sade(ad_ayir(r.AU1)[0]); c, p = (re.sub(r"\.0$", "", str(r[x]).strip()) for x in ("volume", "page_start"))
        if c and p: scs[sn, int(r.year), c, p] = i
    E, tur, ic = set(), collections.Counter(), set(); yil = df.year.to_dict()
    for i, L in ham.items():
        for d in L:
            j = None
            if d["vt"] == "S":
                t = " ".join(duz(d["baslik"]).split()[:8])
                if len(t.split()) >= 4:
                    ay = [x for x in bas.get(t, ()) if abs(yil[x] - d["yil"]) <= 1]
                    if ay: j, n = (ay[0] if len(ay) == 1 else max(ay, key=lambda x: difflib.SequenceMatcher(None, duz(df.at[x, "title"]), duz(d["baslik"]), False).ratio())), "baslik_yil"
            elif d["doi"] and d["doi"] in doi: j, n = doi[d["doi"]], "doi"
            elif d["cilt"] and d["sayfa"]:
                for dy in (0, -1, 1):
                    x = scs.get((d["sn"], d["yil"] + dy, d["cilt"], d["sayfa"]))
                    if x is not None: j, n = x, "soyadi_yil_cilt_sayfa"; break
            if j is not None and j != i:
                if (i, j) not in E: tur[n] += 1
                E.add((i, j)); ic.add(d["k"])
    lcs = collections.Counter(j for _, j in E); df["LCS"] = [lcs.get(i, 0) for i in df.index]
    s.nesne["kaynakca"] = {"K": K, "B": B, "say": say, "E": E, "ic": ic, "bag": sum(map(len, K.values())), "tekil": len(say)}
    s.gosterge["kaynakca"] = {"kaynakcali_yayin": len(K), "ayristirilan_scopus": giren["S"], "ayristirilan_wos": giren["W"], "ayristirilamayan": ayrismayan, "iki_bicimde": iki, "bag": sum(map(len, K.values())), "tekil": len(say),
                              "tek_atifli_yuzde": round(100 * sum(c == 1 for c in say.values()) / len(say), 1), "ic_atif": len(E), "ic_eslesme": dict(tur), "yerel_atifli_yayin": int((df.LCS > 0).sum())}
    return s.nesne["kaynakca"]


def kume_etiketi(dDE, hepsi, N, genel, n=6):
    """Küme içinde payı genele göre yüksek anahtar kelimeler."""
    c = collections.Counter(x for l in dDE for x in l); alt = 2 if len(dDE) >= 12 else 1
    p = {w: (k / len(dDE)) / (hepsi[w] / N) * math.log(1 + k) for w, k in c.items() if k >= alt and w not in genel}
    return [w for w, _ in sorted(p.items(), key=lambda x: (-x[1], x[0]))[:n]]


def _eslesme(df, K, P, atif, azami=None):
    azami = azami or P["eslesme_azami_belge"]
    aday = [i for i in K if df.at[i, "TC"] >= atif and len(K[i]) >= P["eslesme_asgari_kaynakca"]]; kesilen = max(0, len(aday) - azami)
    if kesilen: aday = sorted(sorted(aday, key=lambda i: (-df.at[i, "TC"], str(df.at[i, "record_id"])))[:azami], key=df.index.get_loc)
    if len(aday) < 3: return None
    v = {}; r, c = [], []
    for x, i in enumerate(aday):
        for k in K[i]: r.append(x); c.append(v.setdefault(k, len(v)))
    M = sparse.csr_matrix((np.ones(len(r)), (r, c))); B = np.asarray((M @ M.T).todense()); np.fill_diagonal(B, 0); B[B < P["eslesme_asgari_ortak"]] = 0
    n, et = sparse.csgraph.connected_components(sparse.csr_matrix(B), directed=False); b = np.where(et == np.bincount(et).argmax())[0]
    return ([aday[i] for i in b], B[np.ix_(b, b)], len(aday), kesilen) if len(b) >= 3 else None


def calistir(df, a, s):
    m, dl, P, Y = s.m, a["dil"], a["parametreler"], a["arama_yili"]; Q = s.nesne.get("kaynakca"); N = len(df)
    AD = ("Entelektüel yapı analizleri", "Intellectual-structure analyses")
    if not Q: return s.atla("entelektuel", "8.3", AD, ("kaynakça alanı yok ya da ayrıştırılamadı; toplam atıf sayısından ortak atıf ya da eşleşme üretilmez", "reference lists are missing or could not be parsed; co-citation or coupling cannot be derived from citation counts"))
    K, B, say = Q["K"], Q["B"], Q["say"]; oran = 100 * len(K) / N
    if oran < 50 or len(K) < 50:
        s.atla("entelektuel", "8.3", AD, (f"kaynakçalı yayın {len(K)} ({yuzde(oran, 1, dl)}); en az 50 yayın ve %50 gerekir", f"{len(K)} documents with references ({yuzde(oran, 1, dl)}); at least 50 documents and 50% are required")); return
    nk = (f"Kaynakçası bulunan {len(K)} yayın.", f"{len(K)} documents with reference lists.")
    # en çok atıf yapılan kaynaklar ve yayın organları
    sirali = [k for k, _ in say.most_common()]
    et = collections.Counter(); ad = {}
    top = sirali[:max(P["ortak_atif_dugum"], 30)]; tekr = collections.Counter(B[k]["etiket"] for k in top)
    for k in top:
        e = B[k]["etiket"]
        if tekr[e] > 1: et[e] += 1; e = e.replace(")", "abcdefghijklmnop"[min(et[e], 16) - 1] + ")")
        ad[k] = e
    t = pd.DataFrame([{"kaynak": ad.get(k, B[k]["etiket"]), "baslik": B[k]["baslik"], "yayin_organi": B[k]["kaynak"], "yerel": say[k], "sette": m("evet", "yes") if k in Q["ic"] else m("hayır", "no")} for k in sirali[:30]])
    s.tablo("atif_yapilan", "8.3", ("En çok atıf yapılan kaynaklar", "Most cited references"), t.head(P["tablo_satir"]),
            (f"{nk[0]} {Q['tekil']} tekil kaynak; anahtar: ilk yazarın soyadı + baş harfi + yıl + (varsa) cilt. Aynı anahtarı paylaşan farklı çalışmalar birleşmiş olabilir.", f"{nk[1]} {Q['tekil']} unique references; key: first author's surname + initial + year + volume (if available). Different works that share a key may be merged."),
            (f"En çok atıf yapılan kaynak {t.kaynak[0]} ({t.yerel[0]} yayın). Kaynakların {yuzde(s.gosterge['kaynakca']['tek_atifli_yuzde'], 1, dl)} kadarına yalnız bir yayın atıf yapmıştır.", f"The most cited reference is {t.kaynak[0]} ({t.yerel[0]} documents). {yuzde(s.gosterge['kaynakca']['tek_atifli_yuzde'], 1, dl)} of the references are cited by only one document."), tam=t)
    so = collections.Counter(x for v in K.values() for x in {B[k]["kaynak"] for k in v if len(B[k]["kaynak"]) > 3})
    s.tablo("atif_yapilan_organ", "8.3", ("En sık atıf yapılan yayın organları", "Most cited sources"), pd.DataFrame(so.most_common(25), columns=["yayin_organi", "atif_yapan"]).head(P["tablo_satir"]), (f"{nk[0]} Yazımları farklı dergi adları birleştirilmedi.", f"{nk[1]} Spelling variants of source titles were not merged."))
    # ortak atıf
    og = sirali[:P["ortak_atif_dugum"]]; g, C = ag.birliktelik(K.values(), og)
    if (C > 0).any():
        S = ag.birliktelik_gucu(C); kl, mod, coz = ag.kumele(S, P); X = ag.yerlesim(S)
        t = pd.DataFrame({"kume": kl, "kaynak": [ad[k] for k in og], "baslik": [B[k]["baslik"] for k in og], "yil": [B[k]["yil"] for k in og], "yerel": g.astype(int), "tls": C.sum(1).astype(int), "x": X[:, 0], "y": X[:, 1]})
        oz = pd.DataFrame([{"kume": k, "n": len(u), "uyeler": "; ".join(f"{r.kaynak}, {r.yerel}" for r in u.sort_values(["yerel", "kaynak"], ascending=[False, True]).itertuples())} for k, u in t.groupby("kume")])
        s.gosterge["ortak_atif"] = {"dugum": len(og), "esik": int(say[og[-1]]), "bag": int((np.triu(C, 1) > 0).sum()), "kume": int(kl.max()), "modulerlik": round(mod, 3), "cozunurluk": coz}
        nt = (f"En çok atıf yapılan {len(og)} kaynak (≥ {say[og[-1]]} yerel atıf); birliktelik gücü; Leiden (çözünürlük = {sayi(coz, 2, dl)}; tohum = 42); modülerlik = {ondalik(mod, 3, dl)}.", f"The {len(og)} most cited references (≥ {say[og[-1]]} local citations); association strength; Leiden (resolution = {sayi(coz, 2, dl)}; seed = 42); modularity = {ondalik(mod, 3, dl)}.")
        s.tablo("ortak_atif", "8.3", ("Ortak atıf kümeleri", "Co-citation clusters"), oz, (nt[0] + " Sayılar yerel atıftır.", nt[1] + " Numbers are local citations."), (f"Ağda {kl.max()} küme ve {s.gosterge['ortak_atif']['bag']} bağ vardır.", f"The network has {kl.max()} clusters and {s.gosterge['ortak_atif']['bag']} links."), tam=t.sort_values(["kume", "yerel"], ascending=[True, False]))
        s.nesne["ag_ortak_atif"] = {"etiket": [ad[k] for k in og], "C": C, "S": S, "X": X, "kume": kl, "agirlik": g}
        s.sekil("ortak_atif", "8.3", ("Ortak atıf ağı", "Co-citation network"), ("ag", "ag_ortak_atif"), (nt[0] + " Düğüm boyutu yerel atıf, renk küme, bağ kalınlığı ortak atıf sayısıdır.", nt[1] + " Node size: local citations; color: cluster; line width: co-citations."))
    # bibliyografik eşleşme
    e = _eslesme(df, K, P, P["eslesme_asgari_atif"])
    if e:
        L, C, aday, kes = e; S = ag.birliktelik_gucu(C); kl, mod, coz = ag.kumele(S, P); X = ag.yerlesim(S, 6); u = df.loc[L]; hep = collections.Counter(x for l in u.DE for x in l); gen = set(a["anahtar_kelime"]["genel_terimler"])
        t = pd.DataFrame({"kume": kl, "record_id": u.record_id.values, "kisa": u.kisa.values, "title": u.title.values, "year": u.year.values, "TC": u.TC.values, "tls": C.sum(1).astype(int), "x": X[:, 0], "y": X[:, 1]})
        oz = []
        for k in range(1, kl.max() + 1):
            v = u[kl == k]; oz.append({"kume": k, "n": len(v), "ort_yil": round(v.year.mean(), 1), "ort": round(v.TC.mean(), 1), "terimler": "; ".join(kume_etiketi(v.DE, hep, len(u), gen)), "belgeler": "; ".join(v.sort_values(["TC", "record_id"], ascending=[False, True]).kisa.head(3))})
        oz = pd.DataFrame(oz); G = {"aday": aday, "belge": len(L), "kume": int(kl.max()), "modulerlik": round(mod, 3), "cozunurluk": coz, "kesilen": kes}
        if P["eslesme_asgari_atif"] > 0:                # atıf eşiği yeni yayınları dışlar: eşiksiz duyarlılık denetimi
            from sklearn.metrics import adjusted_rand_score
            e2 = _eslesme(df, K, P, 0, 3000)
            if e2:
                k2, m2, _ = ag.kumele(ag.birliktelik_gucu(e2[1]), P); h1, h2 = dict(zip(L, kl)), dict(zip(e2[0], k2)); o = [i for i in L if i in h2]
                G["esiksiz"] = {"belge": len(e2[0]), "kume": int(k2.max()), "modulerlik": round(m2, 3), "ARI": round(adjusted_rand_score([h1[i] for i in o], [h2[i] for i in o]), 3)}
        s.gosterge["eslesme"] = G; es = P["eslesme_asgari_atif"]
        nt = (f"{'Atıf ≥ ' + str(es) + '; ' if es else ''}kaynakça ≥ {P['eslesme_asgari_kaynakca']}; ortak kaynak ≥ {P['eslesme_asgari_ortak']}; {aday} aday yayından en büyük bağlı bileşen ({len(L)} yayın); Leiden (çözünürlük = {sayi(coz, 2, dl)}; tohum = 42); modülerlik = {ondalik(mod, 3, dl)}." + (f" En çok atıf alan {P['eslesme_azami_belge']} yayınla sınırlandı ({kes} yayın dışarıda)." if kes else "") + (f" Atıf eşiği olmadan: {G['esiksiz']['belge']} yayın, {G['esiksiz']['kume']} küme, ARI = {ondalik(G['esiksiz']['ARI'], 2, dl)}." if "esiksiz" in G else ""),
              f"{'Citations ≥ ' + str(es) + '; ' if es else ''}references ≥ {P['eslesme_asgari_kaynakca']}; shared references ≥ {P['eslesme_asgari_ortak']}; largest connected component ({len(L)} documents) of {aday} candidates; Leiden (resolution = {sayi(coz, 2, dl)}; seed = 42); modularity = {ondalik(mod, 3, dl)}." + (f" Limited to the {P['eslesme_azami_belge']} most cited documents ({kes} left out)." if kes else "") + (f" Without the citation threshold: {G['esiksiz']['belge']} documents, {G['esiksiz']['kume']} clusters, ARI = {ondalik(G['esiksiz']['ARI'], 2, dl)}." if "esiksiz" in G else ""))
        nt = (nt[0][0].upper() + nt[0][1:], nt[1][0].upper() + nt[1][1:])
        s.tablo("eslesme", "8.3", ("Bibliyografik eşleşme kümeleri", "Bibliographic coupling clusters"), oz.head(P["tablo_satir"]), (nt[0] + " Terimler: küme içinde payı ağın geneline göre yüksek yazar anahtar kelimeleri.", nt[1] + " Terms: author keywords over-represented in the cluster."), (f"Ağda {kl.max()} küme vardır; en büyük küme {int((kl == 1).sum())} yayın içerir.", f"The network has {kl.max()} clusters; the largest contains {int((kl == 1).sum())} documents."), tam=oz)
        s.nesne["ag_eslesme"] = {"etiket": list(u.kisa), "C": C, "S": S, "X": X, "kume": kl, "agirlik": u.TC.values + 1, "belge": t, "puan": u.yil.values.astype(float)}
        s.sekil("eslesme", "8.3", ("Bibliyografik eşleşme ağı", "Bibliographic coupling network"), ("ag", "ag_eslesme"), (nt[0] + " Düğüm boyutu atıf, renk küme, bağ kalınlığı ortak kaynak sayısıdır; en çok atıf alan yayınlar etiketlendi.", nt[1] + " Node size: citations; color: cluster; line width: shared references; the most cited documents are labeled."))
    else: s.atla("eslesme", "8.3", ("Bibliyografik eşleşme", "Bibliographic coupling"), ("eşikleri karşılayan bağlı yayın yok", "no connected documents meet the thresholds"))
    # tarih yazımı
    h = df[df.LCS > 0].sort_values(["LCS", "TC", "record_id"], ascending=[False, False, True]).head(P["tarih_yazimi_dugum"])
    if len(h) >= 5:
        E = [(i, j) for i, j in Q["E"] if i in h.index and j in h.index]; s.gosterge["tarih_yazimi"] = {"dugum": len(h), "bag": len(E)}; ie = s.gosterge["kaynakca"]
        s.tablo("tarih_yazimi", "8.3", ("Yerel atıf puanı en yüksek yayınlar", "Documents with the highest local citation scores"), h[["kisa", "title", "LCS", "TC"]].head(P["tablo_satir"]),
                (f"Veri seti içinde {ie['ic_atif']} doğrudan atıf eşleşti (başlık + yıl: {ie['ic_eslesme'].get('baslik_yil', 0)}; DOI: {ie['ic_eslesme'].get('doi', 0)}; soyadı + yıl + cilt + sayfa: {ie['ic_eslesme'].get('soyadi_yil_cilt_sayfa', 0)}).", f"{ie['ic_atif']} direct citations were matched within the dataset (title + year: {ie['ic_eslesme'].get('baslik_yil', 0)}; DOI: {ie['ic_eslesme'].get('doi', 0)}; surname + year + volume + page: {ie['ic_eslesme'].get('soyadi_yil_cilt_sayfa', 0)})."),
                (f"Yerel atfı en yüksek yayın {h.kisa.iloc[0]} ({h.LCS.iloc[0]} atıf).", f"{h.kisa.iloc[0]} has the highest local citation score ({h.LCS.iloc[0]})."), tam=df[df.LCS > 0].sort_values(["LCS", "TC", "record_id"], ascending=[False, False, True])[["record_id", "kisa", "title", "source", "LCS", "TC"]])
        s.sekil("tarih_yazimi", "8.3", ("Tarih yazımı (doğrudan atıf ağı)", "Historiograph (direct citation network)"), ("tarih", (h[["kisa", "yil", "LCS"]], E)), (f"Yerel atfı en yüksek {len(h)} yayın; ok, atıf yapandan atıf alana gider; düğüm boyutu yerel atıftır.", f"The {len(h)} documents with the most local citations; arrows point from the citing to the cited document; node size: local citations."))
    # RPYS
    b0 = P["rpys_baslangic"]; ry = collections.Counter(B[k]["yil"] for v in K.values() for k in v); r = pd.Series(ry).reindex(range(b0, Y + 1), fill_value=0)
    t = pd.DataFrame({"yil": r.index, "n": r.values, "medyan5": r.rolling(5, center=True, min_periods=1).median().values}); t["sapma"] = t.n - t.medyan5; sy = P["rpys_tepe_son_yil"] or Y - 12
    te = t[(t.yil <= sy) & (t.sapma > 0)].sort_values(["sapma", "yil"], ascending=[False, True]).head(6).copy(); te["kaynaklar"] = ["; ".join(f"{B[k]['etiket']}, {say[k]}" for k in [k for k in sirali if B[k]["yil"] == y][:3]) for y in te.yil]
    s.nesne["rpys_son"] = sy; s.gosterge["rpys"] = te[["yil", "n", "sapma"]].to_dict("records")
    s.tablo("rpys", "8.3", ("RPYS tepe yılları", "RPYS peak years"), te, (f"Beş yıllık medyandan sapma; {b0}–{Y} arası atıf yapılan kaynaklar; tepeler {sy} yılına kadar arandı.", f"Deviation from the five-year median; references published in {b0}–{Y}; peaks searched up to {sy}."), (f"En büyük sapma {te.yil.iloc[0]} yılındadır.", f"The largest deviation is in {te.yil.iloc[0]}.") if len(te) else "", tam=t)
    s.sekil("rpys", "8.3", ("Referans yayın yılı spektroskopisi", "Reference publication year spectroscopy"), ("rpys", t), (f"Çizgi, beş yıllık medyandan sapmadır. Sonraki yılların yüksek sayıları tarihsel tepeleri örttüğü için {sy} sonrası çizilmedi.", f"The line shows the deviation from the five-year median. Years after {sy} are not drawn because their high counts would hide the historical peaks."))
    patlama(df, a, s, K, B, ad, sirali, say)


def patlama(df, a, s, K, B, ad, sirali, say):
    P, Y, dl = a["parametreler"], a["arama_yili"], a["dil"]; ys = list(range(P["patlama_baslangic"] or max(int(df.yil.min()), Y - 11), Y + 1))
    if len(ys) < 5: return s.atla("patlama", "8.3", ("Patlama çözümlemesi", "Burst detection"), ("beş yıldan kısa dönem", "period shorter than five years"))
    son = []; yil = df.yil.to_dict()
    d = [sum(yil[i] == y for i in K) for y in ys]; kim = collections.defaultdict(collections.Counter)
    for i, v in K.items():
        for k in v:
            if say[k] >= P["patlama_asgari"]: kim[k][yil[i]] += 1
    for k in sirali:
        if say[k] < P["patlama_asgari"]: break
        for x, z, g in kleinberg([kim[k][y] for y in ys], d, P["patlama_s"], P["patlama_gama"]): son.append({"tur": "K", "oge": ad.get(k, B[k]["etiket"]), "aciklama": B[k]["baslik"], "n": say[k], "bas": ys[x], "bit": ys[z], "guc": round(g, 2)})
    kc = collections.Counter(k for l in df.DE for k in l); dk = [int((df.yil == y).sum()) for y in ys]; tk = collections.defaultdict(collections.Counter)
    for l, y in zip(df.DE, df.yil):
        for k in l: tk[k][y] += 1
    for k, n in kc.most_common():
        if n < P["patlama_asgari"]: break
        for x, z, g in kleinberg([tk[k][y] for y in ys], dk, P["patlama_s"], P["patlama_gama"]): son.append({"tur": "T", "oge": k, "aciklama": "", "n": n, "bas": ys[x], "bit": ys[z], "guc": round(g, 2)})
    if not son: return s.atla("patlama", "8.3", ("Patlama çözümlemesi", "Burst detection"), ("patlama gösteren öğe bulunmadı", "no bursts were detected"))
    t = pd.DataFrame(son).sort_values(["tur", "guc", "oge"], ascending=[True, False, True]).reset_index(drop=True); s.gosterge["patlama"] = {"kaynak": int((t.tur == "K").sum()), "terim": int((t.tur == "T").sum())}
    s.nesne["patlama"] = t; g = t.assign(tur=t.tur.map({"K": s.m("atıf yapılan kaynak", "cited reference"), "T": s.m("yazar anahtar kelimesi", "author keyword")}))
    nt = (f"İki durumlu Kleinberg algoritması (s = {sayi(P['patlama_s'], 0, dl)}, γ = {sayi(P['patlama_gama'], 0, dl)}); yıllık yığınlar {ys[0]}–{ys[-1]}; en az {P['patlama_asgari']} görülme.", f"Two-state Kleinberg algorithm (s = {sayi(P['patlama_s'], 0, dl)}, γ = {sayi(P['patlama_gama'], 0, dl)}); annual batches {ys[0]}–{ys[-1]}; at least {P['patlama_asgari']} occurrences.")
    n_ = P["tablo_satir"] // 2; kisa_ = pd.concat([g[t.tur == "K"].head(n_), g[t.tur == "T"].head(n_)])
    s.tablo("patlama", "8.3", ("Atıf ve terim patlamaları", "Citation and keyword bursts"), kisa_, nt, (f"{s.gosterge['patlama']['kaynak']} kaynakta ve {s.gosterge['patlama']['terim']} anahtar kelimede patlama saptandı.", f"Bursts were detected for {s.gosterge['patlama']['kaynak']} references and {s.gosterge['patlama']['terim']} keywords."), tam=g)
    s.sekil("patlama", "8.3", ("Patlama zaman çizelgesi", "Burst timeline"), ("patlama", (t, ys)), nt)
