#!/usr/bin/env python3
"""kodlama_dogrula.py - kodlama sözlüğünün insan kodlamasına karşı doğrulanması.

  hazirla  Tabakalı rastgele örneklemden kör kodlama dosyası üretir; sözlük kodları dosyada bulunmaz.
    python kodlama_dogrula.py hazirla --calisma-dizini analiz --cikti kodlama_K1.xlsx [--n 100] [--boyut AI]
  hesapla  Doldurulan dosya(lar)la kategori bazında kesinlik, duyarlılık ve Cohen κ hesaplar.
    python kodlama_dogrula.py hesapla --calisma-dizini analiz --kodlama K1.xlsx [K2.xlsx] --cikti kodlama_uyumu.xlsx

Tabaka: --boyut boyutunda yayının en seyrek kategorisi; tabaka başına en az 5 yayın (varsa). Beşten az kodlanan kategorilerin değerleri kararsızdır.
"""
import argparse, os, pickle, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import pandas as pd

from konuya_ozel import kodla
from ortak import TOHUM, ayar_oku, dur, json_metin, kappa


def yukle(a):
    with open(os.path.join(a.calisma_dizini, "veri.pkl"), "rb") as f: o = pickle.load(f)
    ayar = ayar_oku(a.ayar or o["ayar_yolu"], [] if a.ayar else o["parametre"])
    if not ayar["kodlama_sozlugu"]: dur("Ayar dosyasında kodlama_sozlugu yok")
    return o["df"].reset_index(drop=True), kodla(o["df"].reset_index(drop=True), ayar["kodlama_sozlugu"], ayar["dil"])[0]


def hazirla(a):
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.worksheet.datavalidation import DataValidation
    df, K = yukle(a); b = a.boyut or next(iter(K))
    if b not in K: dur(f"Boyut yok: {b}")
    M = K[b][1]; say = M.sum(); tab = pd.Series([min((say[c], c) for c in M if M.at[i, c])[1] for i in M.index]); rng = np.random.default_rng(TOHUM); n = min(a.n, len(df)); sec = []
    for t, g in tab.groupby(tab): sec += list(rng.choice(g.index, min(len(g), max(5, round(n * len(g) / len(df)))), replace=False))
    if len(sec) > n:                                   # en büyük tabakalardan eksilt
        for _ in range(len(sec) - n):
            c = tab[sec].value_counts(); aday = [i for i in sec if tab[i] == c.index[0]]; sec.remove(aday[-1])
    elif len(sec) < n: sec += list(rng.choice([i for i in df.index if i not in set(sec)], n - len(sec), replace=False))
    rng.shuffle(sec); wb = Workbook(); w = wb.active; w.title = "kodlama"; kat = [f"{k}: {c}" for k, (_, M, kl) in K.items() for c in M if c != kl]; bas = ["record_id", "title", "abstract", "author_keywords"] + kat; sari = PatternFill("solid", fgColor="FFF2CC")
    for j, c in enumerate(bas, 1): h = w.cell(1, j, c); h.font = Font(bold=True, name="Arial", size=9); h.alignment = Alignment(wrap_text=True, vertical="top"); w.column_dimensions[h.column_letter].width = {1: 11, 2: 40, 3: 80, 4: 32}.get(j, 14)
    for i, r in enumerate(sec, 2):
        for j, c in enumerate(bas, 1):
            h = w.cell(i, j, str(df.at[r, c]) if j <= 4 else None); h.alignment = Alignment(wrap_text=True, vertical="top"); h.font = Font(name="Arial", size=9)
            if j <= 4: h.data_type = "s"
            else: h.fill = sari
    from openpyxl.utils import get_column_letter as L
    v = DataValidation(type="list", formula1='"1,0"', allow_blank=True); v.add(f"E2:{L(len(bas))}{len(sec) + 1}"); w.add_data_validation(v); w.freeze_panes = "E2"; k = wb.create_sheet("kilavuz")
    for i, x in enumerate(["Sarı hücrelere yayın kategoriye giriyorsa 1 yazın; girmiyorsa boş bırakın ya da 0 yazın.", "Kategori yalnız çalışmanın kendisini tanımlıyorsa seçilir; terim arka planda, gelecek önerisinde ya da yalnız anahtar sözcükte geçiyorsa seçilmez.", "Bir yayın birden çok kategoriye girebilir. Kod verilemeyen boyutun bütün hücreleri boş kalır.", "Kodlayıcılar birbirinin ve sözlüğün kodlarını görmemelidir."], 1): k.cell(i, 1, x)
    k.column_dimensions["A"].width = 120; wb.save(a.cikti); print(json_metin({"yayin": len(sec), "tabaka": tab[sec].value_counts().to_dict(), "kategori": len(kat), "dosya": a.cikti}))


def hesapla(a):
    df, K = yukle(a); H = [pd.read_excel(y, sheet_name="kodlama", dtype=str, keep_default_na=False) for y in a.kodlama]; kat = [c for c in H[0].columns if ": " in c and c.split(": ", 1)[0] in K]; yer = dict(zip(df.record_id, df.index)); ids = H[0].record_id.tolist()
    for y, h in zip(a.kodlama, H):
        if sorted(h.record_id) != sorted(ids) or not set(ids) <= set(yer): dur(f"{y}: kayıt numaraları eşleşmiyor")
        kotu = sorted(set(np.unique(h[kat].values.astype(str))) - {"", "0", "1", "0.0", "1.0"})
        if kotu: dur(f"{y}: 1, 0 ya da boş dışında değer var: {kotu[:5]}")
    V = [h.set_index("record_id").loc[ids, kat].isin(["1", "1.0"]) for h in H]; R = []
    for c in kat:
        b, k = c.split(": ", 1)
        if k not in K[b][1]: dur(f"Sözlükte olmayan kategori: {c}")
        s = K[b][1].loc[[yer[i] for i in ids], k].values; r = {"boyut": K[b][0], "kategori": k, "sozluk_n": int(s.sum())}
        for i, v in enumerate(V, 1):
            u = v[c].values; r[f"K{i}_n"] = int(u.sum()); r[f"kesinlik_K{i}"] = (s & u).sum() / s.sum() if s.sum() else np.nan; r[f"duyarlilik_K{i}"] = (s & u).sum() / u.sum() if u.sum() else np.nan; r[f"kappa_sozluk_K{i}"] = kappa(s, u)[1]
        if len(V) == 2: r["kappa_K1_K2"] = kappa(V[0][c], V[1][c])[1]
        r["kararsiz"] = "evet" if max(r[f"K{i}_n"] for i in range(1, len(V) + 1)) < 5 else ""; R.append(r)
    t = pd.DataFrame(R); t.round(3).to_excel(a.cikti, index=False); kp = [c for c in t if c.startswith("kappa")]; print(json_metin({"yayin": len(ids), "medyan_kappa": {b: g[g.kararsiz == ""][kp].median().round(3).to_dict() for b, g in t.groupby("boyut", sort=False)}, "dosya": a.cikti}))


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); q = p.add_subparsers(dest="k", required=True)
    for ad in ("hazirla", "hesapla"):
        x = q.add_parser(ad); x.add_argument("--calisma-dizini", required=True); x.add_argument("--ayar"); x.add_argument("--cikti", required=True)
        if ad == "hazirla": x.add_argument("--n", type=int, default=100); x.add_argument("--boyut")
        else: x.add_argument("--kodlama", nargs="+", required=True)
    a = p.parse_args(); globals()[a.k](a)


if __name__ == "__main__":
    main()
