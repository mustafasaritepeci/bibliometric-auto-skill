#!/usr/bin/env python3
"""sosyal.py - sosyal yapı (8.4): iş birliği göstergeleri, ortak yazarlık, kurum ve ülke/bölge ağları."""
import collections
import numpy as np
import pandas as pd

import ag
from ortak import ondalik, sayi, yuzde


def calistir(df, a, s):
    m, dl, P, N = s.m, a["dil"], a["parametreler"], len(df); esik = P["ortaklik_asgari_yayin"]; cok = int((df.n_au >= 2).sum())
    if cok < 20: return s.atla("sosyal", "8.4", ("Sosyal yapı analizleri", "Social-structure analyses"), (f"çok yazarlı yayın {cok} (< 20)", f"{cok} multi-authored documents (< 20)"))
    t = df.groupby("yil").agg(n=("n_au", "size"), yazar_ort=("n_au", "mean"), tek=("n_au", lambda x: 100 * (x == 1).mean()), mcp=("MCP", lambda x: 100 * x.mean())).reset_index()
    s.tablo("isbirligi", "8.4", ("Yıllara göre iş birliği göstergeleri", "Collaboration indicators by year"), t, (f"n = {N}. Gelecek tarihli yayınlar arama yılına katıldı.", f"n = {N}. Early-view documents are grouped with the search year."),
            (f"Yayın başına yazar sayısı {sayi(df.n_au.mean(), 2, dl)}, çok ülkeli/bölgeli yayın oranı {yuzde(100 * df.MCP.mean(), 1, dl)}.", f"The mean number of authors is {sayi(df.n_au.mean(), 2, dl)}; {yuzde(100 * df.MCP.mean(), 1, dl)} of the documents are multi-country/region."))
    # ortak yazarlık
    c = collections.Counter(x for l in df.AU for x in l); og = [x for x, n in c.most_common() if n >= esik]; g, C = ag.birliktelik(df.AU, og) if og else (None, np.zeros((0, 0)))
    if len(og) >= 5 and (C > 0).any():
        import networkx as nx
        oz = ag.ozet(C); w = C.sum(1); sec = ag.bagli_alt_kume(C, list(np.argsort(-(g * 1000 + w), kind="stable")), P["ortak_yazarlik_dugum"]); D = C[np.ix_(sec, sec)]
        kl, _ = ag.leiden((D > 0).astype(float), P["cozunurluk"]); X = ag.bilesen_yerlesimi(D); s.gosterge["ortak_yazarlik"] = {**oz, "cizilen": len(sec)}
        r = []
        for no, b in enumerate(sorted(nx.connected_components(nx.from_numpy_array(C)), key=lambda x: (-len(x), min(x)))[:P["tablo_satir"]], 1):
            u = {og[i] for i in b}
            if len(u) < 2: break
            v = df[[any(x in u for x in l) for l in df.AU]]
            r.append({"bilesen": no, "yazar_n": len(u), "n": len(v), "TC": int(v.TC.sum()), "ulkeler": ", ".join(x for x, _ in collections.Counter(x for l in v.CO for x in l).most_common(2)), "yazarlar": "; ".join(sorted(u, key=lambda x: (-c[x], x))[:5])})
        s.tablo("ortak_yazarlik", "8.4", ("Ortak yazarlık ağının en büyük bileşenleri", "Largest components of the co-authorship network"), pd.DataFrame(r).head(10), (f"En az {esik} yayını olan {len(og)} yazar; {oz['bag']} bağ; {oz['bilesen']} bileşen ({oz['bagsiz']} bağsız yazar).", f"{len(og)} authors with at least {esik} documents; {oz['bag']} links; {oz['bilesen']} components ({oz['bagsiz']} isolated authors)."),
                (f"En büyük bileşen {oz['en_buyuk_bilesen']} yazardan oluşmaktadır.", f"The largest component contains {oz['en_buyuk_bilesen']} authors."), tam=pd.DataFrame(r))
        kis = lambda x: (x.partition(", ")[0].title() + " " + "".join(q[0] for q in x.partition(", ")[2].split() if q[0] != "[")).strip()
        s.nesne["ag_ortak_yazarlik"] = {"etiket": [kis(og[i]) for i in sec], "tam_etiket": [og[i] for i in sec], "C": D, "X": X, "sikistir": False, "kume": kl, "agirlik": g[sec]}
        s.sekil("ortak_yazarlik", "8.4", ("Ortak yazarlık ağı", "Co-authorship network"), ("ag", "ag_ortak_yazarlik"), (f"En üretken {len(sec)} yazar (en az {esik} yayın ve çizilen ağ içinde en az bir bağ). Düğüm boyutu yayın, renk küme, bağ kalınlığı ortak yayın sayısıdır.", f"The {len(sec)} most productive authors (at least {esik} documents and one link within the drawn network). Node size: documents; color: cluster; line width: joint documents."))
    else: s.atla("ortak_yazarlik", "8.4", ("Ortak yazarlık ağı", "Co-authorship network"), (f"en az {esik} yayını olan bağlı yazar yok ya da çok az", f"too few connected authors with at least {esik} documents"))
    if 100 * (df.CO.map(len) > 0).mean() < 70: return s.atla("kurum_ulke_agi", "8.4", ("Kurum ve ülke/bölge iş birliği ağları", "Institution and country/region networks"), ("adres alanı %70'ten az dolu", "affiliations available for less than 70%"))
    # kurumlar
    ad = s.nesne["bilgi"]["kurum_ad"]; c = collections.Counter(x for l in df.INST for x in l); og = [x for x, n in c.most_common() if n >= esik]; ac = lambda x: ad.get(x, x)
    if len(og) >= 5:
        g, C = ag.birliktelik(df.INST, og); oz = ag.ozet(C); s.gosterge["kurum_agi"] = oz
        cift = sorted(((ac(og[i]), ac(og[j]), int(C[i, j])) for i in range(len(og)) for j in range(i + 1, len(og)) if C[i, j] > 0), key=lambda x: -x[2])
        if cift:
            t = pd.DataFrame(cift, columns=["kurum_1", "kurum_2", "ortak"])
            s.tablo("kurum_ciftleri", "8.4", ("En güçlü kurum çiftleri", "Strongest institutional collaborations"), t.head(P["tablo_satir"]), (f"En az {esik} yayını olan {len(og)} kurum; {oz['bag']} bağ. Ana kurum ve bağlı hastane gibi çiftler aynı kuruma ait olabilir.", f"{len(og)} institutions with at least {esik} documents; {oz['bag']} links. Some pairs may belong to the same parent institution."), (f"En güçlü çift: {t.kurum_1[0]} – {t.kurum_2[0]} ({t.ortak[0]} ortak yayın).", f"The strongest pair is {t.kurum_1[0]} – {t.kurum_2[0]} ({t.ortak[0]} joint documents)."), tam=t)
            w = C.sum(1); sec = [i for i in np.argsort(-(w * 100 + g), kind="stable") if w[i] > 0][:P["kurum_dugum"]]; D = C[np.ix_(sec, sec)]; S = ag.birliktelik_gucu(D); kl, _, _ = ag.kumele(S, P)
            s.nesne["ag_kurum"] = {"etiket": [ac(og[i]) for i in sec], "C": D, "S": S, "X": ag.yerlesim(S, 6), "kume": kl, "agirlik": g[sec]}
    # ülkeler/bölgeler
    c = collections.Counter(x for l in df.CO for x in l); og = [x for x, n in c.most_common() if n >= esik]
    if len(og) < 5: return s.atla("ulke_agi", "8.4", ("Ülke/bölge iş birliği ağı", "Country/region collaboration network"), ("yeterli ülke/bölge yok", "too few countries/regions"))
    g, C = ag.birliktelik(df.CO, og); oz = ag.ozet(C); w = C.sum(1)
    if not (C > 0).any(): return s.atla("ulke_agi", "8.4", ("Ülke/bölge iş birliği ağı", "Country/region collaboration network"), ("ülkeler/bölgeler arasında bağ yok", "no links between countries/regions"))
    t = pd.DataFrame(sorted(((og[i], og[j], int(C[i, j])) for i in range(len(og)) for j in range(i + 1, len(og)) if C[i, j] > 0), key=lambda x: -x[2]), columns=["ulke_1", "ulke_2", "ortak"])
    s.tablo("ulke_ciftleri", "8.4", ("En güçlü ülke/bölge çiftleri", "Strongest country/region collaborations"), t.head(P["tablo_satir"]), (f"En az {esik} yayını olan {len(og)} ülke/bölge; {oz['bag']} bağ.", f"{len(og)} countries/regions with at least {esik} documents; {oz['bag']} links."), (f"En güçlü çift: {t.ulke_1[0]} – {t.ulke_2[0]} ({t.ortak[0]} ortak yayın).", f"The strongest pair is {t.ulke_1[0]} – {t.ulke_2[0]} ({t.ortak[0]} joint documents)."), tam=t)
    o = pd.DataFrame({"ulke": og, "n": g.astype(int), "ortak_n": (C > 0).sum(1), "tls": w.astype(int)}).sort_values(["tls", "ortak_n", "ulke"], ascending=[False, False, True])
    s.tablo("ulke_ortaklari", "8.4", ("En çok ortağı olan ülkeler/bölgeler", "Countries/regions with the most collaboration links"), o.head(P["tablo_satir"]), ("Toplam bağ gücü, ortak yayın sayılarının toplamıdır.", "Total link strength is the sum of joint documents."), tam=o)
    sec = ag.bagli_alt_kume(C, list(range(len(og))), P["ulke_dugum"]); D = C[np.ix_(sec, sec)]; S = ag.birliktelik_gucu(D); kl, mod, coz = ag.kumele(S, P)
    s.gosterge["ulke_agi"] = {**oz, "cizilen": len(sec), "kume": int(kl.max()), "modulerlik": round(mod, 3), "cozunurluk": coz}
    s.nesne["ag_ulke"] = {"etiket": [og[i] for i in sec], "C": D, "S": S, "X": ag.yerlesim(S), "kume": kl, "agirlik": g[sec]}
    s.sekil("ulke_agi", "8.4", ("Ülke/bölge iş birliği ağı", "Country/region collaboration network"), ("ag", "ag_ulke"), (f"En üretken {len(sec)} ülke/bölge (çizilen ağ içinde en az bir bağ); birliktelik gücü; Leiden (çözünürlük = {sayi(coz, 2, dl)}; tohum = 42); {kl.max()} küme; modülerlik = {ondalik(mod, 3, dl)}. Düğüm boyutu yayın, bağ kalınlığı ortak yayın sayısıdır.", f"The {len(sec)} most productive countries/regions (at least one link within the drawn network); association strength; Leiden (resolution = {sayi(coz, 2, dl)}; seed = 42); {kl.max()} clusters; modularity = {ondalik(mod, 3, dl)}. Node size: documents; line width: joint documents."))
