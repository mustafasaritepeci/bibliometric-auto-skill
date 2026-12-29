#!/usr/bin/env python3
"""sunum.py - numaralama, XLSX, DOCX, PNG, tablo/şekil listesi, VOSviewer dosyaları, temiz veri ve kalite denetimi."""
import importlib.metadata as im
import os, platform, re, shutil
import numpy as np
import pandas as pd

import sekil
from ortak import SURUM, VARSAYILAN, json_metin, json_oku, json_yaz, ondalik, pq, sayi

BOLUM = [("8.1", "Veri setinin genel görünümü", "Overview of the dataset"), ("8.2", "Performans analizi", "Performance analysis"), ("8.3", "Entelektüel yapı", "Intellectual structure"), ("8.4", "Sosyal yapı", "Social structure"),
         ("8.5", "Kavramsal yapı", "Conceptual structure"), ("8.6", "Konuya özel analizler ve kapsam", "Topic-specific analyses and coverage"), ("8.7", "Araştırma boşluğu göstergeleri", "Research-gap indicators"), ("8.8", "Duyarlılık denetimi", "Sensitivity checks")]
BASLIK = {k: v.split("|") for k, v in {
 "yil": "Yıl|Year", "n": "Yayın|Documents", "pay": "Pay (%)|Share (%)", "kumulatif": "Kümülatif|Cumulative", "degisim": "Yıllık değişim (%)|Annual change (%)", "durum": "Durum|Status", "TC": "Toplam atıf|Total citations", "ort": "Ort. atıf|Mean citations", "med": "Medyan atıf|Median citations",
 "yillik_ort": "Yıllık ort. atıf|Mean citations per year", "source": "Kaynak|Source", "tur": "Tür|Type", "ilk": "İlk yıl|First year", "son": "Son yıl|Last year", "h": "h|h", "g": "g|g", "m": "m|m", "kum": "Kümülatif|Cumulative", "bolge": "Bölge|Zone", "kaynak": "Kaynak|Sources", "yazar": "Yazar|Author",
 "kesirli": "Kesirli sayım|Fractionalized", "yayin": "Yayın sayısı|Documents", "oran": "Oran|Proportion", "beklenen_2": "Beklenen (β = 2)|Expected (β = 2)", "beklenen_b": "Beklenen (β̂)|Expected (β̂)", "kurum": "Kurum|Institution", "ulke": "Ülke/bölge|Country/region", "SCP": "SCP|SCP", "MCP": "MCP|MCP", "MCP_oran": "MCP (%)|MCP (%)", "herhangi": "Herhangi bir yazar|Any author",
 "kisa": "Yayın|Document", "title": "Başlık|Title", "TCy": "Yıllık atıf|Citations per year", "LCS": "Yerel atıf|Local citations", "record_id": "Kayıt no|Record ID", "doi": "DOI|DOI", "baslik": "Başlık|Title", "yayin_organi": "Yayın organı|Source", "yerel": "Yerel atıf|Local citations", "sette": "Veri setinde|In dataset", "atif_yapan": "Atıf yapan yayın|Citing documents",
 "kume": "Küme|Cluster", "uyeler": "Üyeler|Members", "tls": "Toplam bağ gücü|Total link strength", "x": "x|x", "y": "y|y", "ort_yil": "Ort. yıl|Mean year", "terimler": "Terimler|Terms", "belgeler": "Öne çıkan yayınlar|Leading documents", "year": "Yıl|Year", "medyan5": "5 yıllık medyan|5-year median", "sapma": "Sapma|Deviation", "kaynaklar": "En çok atıf yapılan kaynaklar|Most cited references",
 "oge": "Öğe|Item", "aciklama": "Açıklama|Description", "bas": "Başlangıç|Start", "bit": "Bitiş|End", "guc": "Güç|Strength", "yazar_ort": "Yayın başına yazar|Authors per document", "tek": "Tek yazarlı (%)|Single-authored (%)", "mcp": "MCP (%)|MCP (%)", "bilesen": "Bileşen|Component", "yazar_n": "Yazar|Authors", "ulkeler": "Ülkeler/bölgeler|Countries/regions", "yazarlar": "Yazarlar|Authors",
 "kurum_1": "Kurum 1|Institution 1", "kurum_2": "Kurum 2|Institution 2", "ulke_1": "Ülke/bölge 1|Country/region 1", "ulke_2": "Ülke/bölge 2|Country/region 2", "ortak": "Ortak yayın|Joint documents", "ortak_n": "Ortak sayısı|Partners", "terim": "Terim|Term", "terim_n": "Terim sayısı|Terms (n)", "gorulme": "Görülme|Occurrences", "bag": "Bağ|Links", "aradalik": "Aradalık|Betweenness", "yakinlik": "Yakınlık|Closeness",
 "tema": "Tema|Theme", "etiket": "Etiket|Label", "merkezilik": "Merkezilik|Centrality", "yogunluk": "Yoğunluk|Density", "q1": "Ç1|Q1", "q3": "Ç3|Q3", "medyan": "Medyan yıl|Median year", "aralik": "Çeyrekler arası|IQR", "donem": "Dönem|Period", "donem_1": "Dönem 1|Period 1", "donem_2": "Dönem 2|Period 2", "tema_1": "Tema 1|Theme 1", "tema_2": "Tema 2|Theme 2", "ortak_terim": "Ortak terimler|Shared terms", "kapsama": "Kapsama|Inclusion", "agirlikli": "Ağırlıklı kapsama|Weighted inclusion",
 "n1": "Dönem 1 (n)|Period 1 (n)", "p1": "Dönem 1 (%)|Period 1 (%)", "n2": "Dönem 2 (n)|Period 2 (n)", "p2": "Dönem 2 (%)|Period 2 (%)", "fark": "Fark (puan)|Difference (pp)", "p": "p|p", "q": "q|q", "q_dolu": "q (dolu)|q (with terms)", "p_dolu": "p (dolu)|p (with terms)", "yon": "Yön|Direction", "boyut_1": "Boyut 1|Dimension 1", "boyut_2": "Boyut 2|Dimension 2", "konu": "Konu|Topic",
 "boyut": "Boyut|Dimension", "kategori": "Kategori|Category", "kategori_1": "Kategori 1|Category 1", "kategori_2": "Kategori 2|Category 2", "gozlenen": "Gözlenen|Observed", "beklenen": "Beklenen|Expected", "lift": "Lift|Lift", "yorum": "Yorum|Interpretation", "gosterge": "Gösterge|Indicator", "d1": "Dönem 1|Period 1", "d2": "Dönem 2|Period 2", "vt": "Veri tabanı|Database", "kaynak_n": "Kaynak sayısı|Sources",
 "oge_1": "Öğe 1|Item 1", "oge_2": "Öğe 2|Item 2", "ayar": "Ayar|Setting", "deger": "Değer|Value", "kaynagi": "Kaynağı|Set by", "ag": "Ağ|Network", "cozunurluk": "Çözünürlük|Resolution", "yontem": "Yöntem|Method", "kume_n": "Küme sayısı|Clusters", "modulerlik": "Modülerlik|Modularity", "ari": "ARI (ana çözüm)|ARI (main solution)"}.items()}
OND = {"ort": 2, "yillik_ort": 2, "pay": 1, "degisim": 1, "kesirli": 2, "m": 2, "oran": 3, "beklenen_2": 1, "beklenen_b": 1, "MCP_oran": 1, "TCy": 1, "yazar_ort": 2, "tek": 1, "mcp": 1, "aradalik": 3, "merkezilik": 2, "yogunluk": 2, "p1": 1, "p2": 1, "fark": 1, "agirlikli": 2, "kapsama": 2, "guc": 2, "beklenen": 1, "lift": 2, "medyan5": 1, "d1": 1, "d2": 1, "ort_yil": 1, "q1": 1, "q3": 1, "medyan": 1, "aralik": 1, "modulerlik": 3, "ari": 2, "cozunurluk": 2, "med": 1, "yakinlik": 3, "boyut_1": 3, "boyut_2": 3, "x": 3, "y": 3, "sapma": 1}
YIL = {"yil", "year", "ilk", "son", "bas", "bit"}


def kolon(c, dl, kod=""):
    if kod in ("tematik", "evrim_tema") and c == "bolge": return "Bölge" if dl == "tr" else "Quadrant"
    if kod in ("kaynak", "atif_yapilan", "ortak_atif") and c == "kaynak": return "Kaynak" if dl == "tr" else "Reference"
    if kod == "lotka" and c == "yazar": return "Yazar sayısı" if dl == "tr" else "Authors"
    return BASLIK[c][0 if dl == "tr" else 1] if c in BASLIK else str(c)


def hucre(v, c, dl):
    if v is None or (isinstance(v, float) and np.isnan(v)): return "–"
    if c in ("p", "q", "q_dolu", "p_dolu"): return pq(float(v), dl)
    if isinstance(v, (int, np.integer)) or (isinstance(v, (float, np.floating)) and c not in OND and float(v).is_integer()): return str(int(v)) if c in YIL else sayi(int(v), 0, dl)
    if isinstance(v, (float, np.floating)):
        m = sayi(float(v), OND.get(c, 1), dl); return m.replace("." if dl == "tr" else ",", "") if c in ("ort_yil", "medyan", "q1", "q3") else m
    return str(v)


def karar_tablosu(a, dl):
    k = set(a["_kullanici"]); r = []
    def gez(v, u, yol):
        for x, y in v.items():
            ad = yol + x
            if isinstance(y, dict) and x != "arastirma_sorulari": gez(y, u[x], ad + ".")
            else:
                d = u[x]; d = os.path.basename(d) if isinstance(d, str) and os.path.sep in d else d
                r.append({"ayar": ad, "deger": "–" if d in (None, [], {}) else json_metin(d, None) if isinstance(d, (list, dict)) else str(d), "kaynagi": (("kullanıcı", "user"), ("varsayılan", "default"))[ad not in k][0 if dl == "tr" else 1]})
    gez({x: y for x, y in VARSAYILAN.items() if x != "veri_kaynagi"}, a, ""); return pd.DataFrame(r)


def yaz(s, df, th, a, cikti, tanima):
    dl, m = a["dil"], s.m; TB, SK = ("Tablo", "Şekil") if dl == "tr" else ("Table", "Figure"); os.makedirs(cikti, exist_ok=True)
    for d in ("sekiller", "vosviewer", "veri"):
        shutil.rmtree(os.path.join(cikti, d), ignore_errors=True); os.makedirs(os.path.join(cikti, d))
    sira = [b[0] for b in BOLUM]; O = sorted(s.oge, key=lambda o: sira.index(o["bolum"])); nt = ns = 0; ony = "Tablo" if dl == "tr" else "Table"; onf = "Sekil" if dl == "tr" else "Figure"
    for o in O:
        if o["tur"] == "tablo": nt += 1; o["no"], o["et"], o["dosya"] = nt, f"{TB} {nt}", f"{ony}_{nt:02d}"
        else: ns += 1; o["no"], o["et"], o["dosya"] = ns, f"{SK} {ns}", f"{onf}_{ns:02d}_{re.sub('[^a-zA-Z0-9]+', '_', o['kod'])}.png"
    for o in O:
        if o["tur"] == "sekil": sekil.ciz(*o["ciz"], s, os.path.join(cikti, "sekiller", o["dosya"]))
    ad = {b[0]: b[1 if dl == "tr" else 2] for b in BOLUM}; on = a["proje"]
    liste = pd.DataFrame([{m("Etiket", "Label"): o["et"], m("Başlık", "Title"): o["baslik"], m("Bölüm", "Section"): ad[o["bolum"]], m("Dosya", "File"): o["dosya"] if o["tur"] == "tablo" else "sekiller/" + o["dosya"]} for o in O])
    karar = karar_tablosu(a, dl); atl = pd.DataFrame([{m("Bölüm", "Section"): ad[x["bolum"]], m("Analiz", "Analysis"): x["analiz"], m("Gerekçe", "Reason"): x["gerekce"]} for x in s.atlanan])
    xlsx(os.path.join(cikti, f"{on}_{m('tablolar', 'tables')}.xlsx"), O, liste, karar, atl, th, dl, m)
    docx(os.path.join(cikti, f"{on}_{m('bulgular', 'results')}.docx"), O, ad, liste, karar, atl, s, cikti, dl, m, tanima, a)
    # VOSviewer
    V = os.path.join(cikti, "vosviewer")
    for k, o in s.nesne.items():
        if not k.startswith("ag_"): continue
        C = np.array(o["C"]); t = pd.DataFrame({"id": range(1, len(C) + 1), "label": o["etiket"], "x": np.round(o["X"][:, 0], 4), "y": np.round(o["X"][:, 1], 4), "cluster": o["kume"], "weight<Weight>": np.asarray(o["agirlik"], float), "weight<Total link strength>": C.sum(1).astype(int)})
        if o.get("puan") is not None: t["score<Avg. pub. year>"] = np.round(np.asarray(o["puan"], float), 2)
        t.to_csv(os.path.join(V, k[3:] + "_map.txt"), sep="\t", index=False); i, j = np.where(np.triu(C, 1) > 0); pd.DataFrame({"a": i + 1, "b": j + 1, "w": C[i, j].astype(int)}).to_csv(os.path.join(V, k[3:] + "_network.txt"), sep="\t", index=False, header=False)
    th[["label", "replace by"]].drop_duplicates("label").to_csv(os.path.join(V, "thesaurus.txt"), sep="\t", index=False)
    # temiz veri
    d = df[["record_id", "source_db", "doi", "title", "year", "yil_durumu", "source", "tur", "TC", "TCy"] + (["LCS"] if "LCS" in df else []) + ["n_au", "CO1", "bolge", "MCP"]].copy()
    for x in ("AU", "CO", "INST", "DE"): d[x] = df[x].map("; ".join)
    if s.nesne.get("kod"):
        for k, (_, M, _) in s.nesne["kod"][0].items():
            for c in M: d[f"{k}:{c}"] = M[c].astype(int).values
    d.to_csv(os.path.join(cikti, "veri", f"{on}_temiz_veri.csv"), index=False, encoding="utf-8-sig"); th.to_csv(os.path.join(cikti, "veri", f"{on}_es_anlamlilar.csv"), index=False, encoding="utf-8-sig")
    if s.nesne.get("kaynakca"):
        q = s.nesne["kaynakca"]; pd.DataFrame([{**{x: b[x] for x in ("anahtar", "etiket", "baslik", "kaynak", "yil")}, "yerel_atif": q["say"][k]} for k, b in q["B"].items()]).sort_values(["yerel_atif", "anahtar"], ascending=[False, True]).to_csv(os.path.join(cikti, "veri", f"{on}_kaynak_anahtarlari.csv"), index=False, encoding="utf-8-sig")
    surum = {p: im.version(p) for p in ("pandas", "numpy", "scipy", "scikit-learn", "networkx", "igraph", "leidenalg", "matplotlib") if _var(p)}
    json_yaz(os.path.join(cikti, "sonuclar.json"), {"beceri": f"bibliometric-auto {SURUM}", "python": platform.python_version(), "paketler": surum, "girdi": tanima["dosyalar"], "ayarlar": {k: v for k, v in a.items() if k != "_kullanici"}, "gostergeler": s.gosterge, "atlanan": s.atlanan,
                                                  "ogeler": [{"etiket": o["et"], "baslik": o["baslik"], "kod": o["kod"], "dosya": o["dosya"], "gozlem": o["gozlem"]} for o in O]})
    return {"tablo": nt, "sekil": ns, "atlanan": len(s.atlanan), "liste": liste}


def _var(p):
    try: im.version(p); return True
    except im.PackageNotFoundError: return False


def xlsx(yol, O, liste, karar, atl, th, dl, m):
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Border, Font, Side
    from openpyxl.utils import get_column_letter
    wb = Workbook(); wb.remove(wb.active); ince = Side(style="thin"); K = Font(name="Arial", size=10, bold=True); N = Font(name="Arial", size=10); I = Font(name="Arial", size=10, italic=True); yas = re.compile("[\x00-\x08\x0b\x0c\x0e-\x1f]")
    def sayfa(ad, et, ba, t, no, kod=""):
        w = wb.create_sheet(ad); w["A1"], w["A2"] = et, ba; w["A1"].font, w["A2"].font = K, I
        for j, c in enumerate(t.columns, 1):
            h = w.cell(4, j, kolon(c, dl, kod)); h.font = K; h.border = Border(top=ince, bottom=ince); h.alignment = Alignment(wrap_text=True, vertical="top"); en = max([len(str(h.value))] + [len(str(x)) for x in t.iloc[:200, j - 1]]); w.column_dimensions[get_column_letter(j)].width = min(60, max(9, en * .95 + 2))
            f = "0.000" if c in ("p", "q", "q_dolu", "p_dolu") else "0" if c in YIL else ("0." + "0" * OND[c] if c in OND and OND[c] else None)
            for i, v in enumerate(t.iloc[:, j - 1], 5):
                v = v.item() if isinstance(v, np.generic) else v; v = None if isinstance(v, float) and np.isnan(v) else v; v = yas.sub("", v) if isinstance(v, str) else v
                h = w.cell(i, j, v); h.font = N
                if isinstance(v, str) and v[:1] in "=+-@": h.data_type = "s"
                if f and isinstance(v, (int, float)) and not isinstance(v, bool): h.number_format = f
        son = 4 + len(t)
        for j in range(1, len(t.columns) + 1): w.cell(son, j).border = Border(bottom=ince, top=ince if son == 4 else None)
        if no: w.cell(son + 2, 1, m("Not. ", "Note. ") + no).font = N
        w.freeze_panes = "A5"
    for o in O:
        if o["tur"] == "tablo": sayfa(o["dosya"], o["et"], o["baslik"], o["tam"], o["not"], o["kod"])
    sayfa(m("Liste", "List"), m("Liste", "List"), m("Tablo ve şekil listesi", "List of tables and figures"), liste, ""); sayfa(m("Kararlar", "Decisions"), m("Kararlar", "Decisions"), m("Ayarlar ve kaynağı", "Settings and who set them"), karar, "")
    if len(atl): sayfa(m("Atlanan", "Skipped"), m("Atlanan", "Skipped"), m("Yapılmayan analizler", "Analyses not performed"), atl, "")
    if len(th): sayfa(m("Es_anlamlilar", "Thesaurus"), m("Eş anlamlılar", "Thesaurus"), m("Anahtar kelime birleştirmeleri", "Keyword merges"), th, "")
    wb.save(yol)


def genislik(C, V, boy, top=16.6):
    """Önce her sütuna en uzun sözcüğünün sığacağı genişlik, kalan alan metin uzunluğuna göre."""
    k = boy * .0205; uz = lambda x: max([len(q) for q in re.split(r"[\s/–]+", x)] + [1]); n = range(len(C))
    en = [min(top / 3, max(uz(C[j]) * 1.1, max([uz(v[j]) for v in V] + [1])) * k + .42) for j in n]
    if sum(en) >= top: return [top * x / sum(en) for x in en]
    ist = [max(0, min(60, np.quantile([len(v[j]) for v in V], .8) if V else 4) * k + .4 - en[j]) for j in n]; kalan = top - sum(en)
    return [e + (kalan * i / sum(ist) if sum(ist) else kalan / len(C)) for e, i in zip(en, ist)]


def docx(yol, O, ad, liste, karar, atl, s, cikti, dl, m, tanima, a):
    from docx import Document
    from docx.enum.table import WD_TABLE_ALIGNMENT
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    from docx.shared import Cm, Pt
    D = Document(); y = D.sections[0]; y.page_width, y.page_height = Cm(21), Cm(29.7); y.left_margin = y.right_margin = Cm(2.2); y.top_margin = y.bottom_margin = Cm(2.2); st = D.styles["Normal"]; st.font.name = "Times New Roman"; st.element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman"); st.font.size = Pt(11); st.paragraph_format.space_after = Pt(6)
    for i in (1, 2):
        h = D.styles[f"Heading {i}"]; h.font.name = "Times New Roman"; h.font.size = Pt(14 - i); h.font.color.rgb = None
        rf = h.element.rPr.rFonts
        for k in ("w:asciiTheme", "w:hAnsiTheme", "w:eastAsiaTheme", "w:cstheme"): rf.attrib.pop(qn(k), None)
        rf.set(qn("w:ascii"), "Times New Roman"); rf.set(qn("w:hAnsi"), "Times New Roman")
    dil = OxmlElement("w:lang"); dil.set(qn("w:val"), "tr-TR" if dl == "tr" else "en-US"); st.element.rPr.append(dil)
    def par(x, kalin=False, egik=False, boy=None, sonra=None, bagli=False):
        p = D.add_paragraph(); r = p.add_run(x); r.bold, r.italic = kalin, egik; p.paragraph_format.keep_with_next = bagli
        if boy: r.font.size = Pt(boy)
        if sonra is not None: p.paragraph_format.space_after = Pt(sonra)
        return p
    def notu(x):
        p = D.add_paragraph(); r = p.add_run(m("Not. ", "Note. ")); r.italic = True; r.font.size = Pt(9); p.add_run(x).font.size = Pt(9)
    def kenar(h, **k):
        t = h._tc.get_or_add_tcPr(); b = OxmlElement("w:tcBorders")
        for x in ("top", "bottom"):
            if k.get(x): e = OxmlElement("w:" + x); e.set(qn("w:val"), "single"); e.set(qn("w:sz"), "6"); e.set(qn("w:color"), "000000"); b.append(e)
        t.append(b)
    def tablo(t, kod=""):
        C = [kolon(c, dl, kod) for c in t.columns]; V = [[hucre(v, c, dl) for v, c in zip(r, t.columns)] for r in t.itertuples(index=False)]; boy = 9 if len(C) <= 6 else 8 if len(C) <= 9 else 7
        W = genislik(C, V, boy); T = D.add_table(rows=1 + len(V), cols=len(C)); T.alignment = WD_TABLE_ALIGNMENT.CENTER; T.autofit = False
        for j, x in enumerate(W): T.columns[j].width = Cm(x)
        for i, R in enumerate([C] + V):
            for j, x in enumerate(R):
                h = T.rows[i].cells[j]; h.width = Cm(W[j]); p = h.paragraphs[0]; p.paragraph_format.space_before = Pt(1.5); p.paragraph_format.space_after = Pt(1); r = p.add_run(re.sub("[\x00-\x08\x0b\x0c\x0e-\x1f]", "", x)); r.font.size = Pt(boy); r.bold = i == 0; kenar(h, top=i == 0, bottom=i in (0, len(V)))
            pr = T.rows[i]._tr.get_or_add_trPr(); e = OxmlElement("w:cantSplit"); pr.append(e)
            if i == 0: pr.append(OxmlElement("w:tblHeader"))
        D.add_paragraph().paragraph_format.space_after = Pt(0)
    par(m("Bibliyometrik analiz bulguları", "Bibliometric analysis results"), True, boy=16)
    k = tanima["dosyalar"]; g = s.gosterge["genel"]; par(m(f"Proje: {a['proje']}. Analize alınan yayın: {g['n']}. Arama tarihi: {a['arama_tarihi']}. Girdi: {'; '.join(x['dosya'] for x in k)}.", f"Project: {a['proje']}. Documents analyzed: {g['n']}. Search date: {a['arama_tarihi']}. Input: {'; '.join(x['dosya'] for x in k)}."))
    if a.get("_altkume"): par(m(f"Alt küme: {a['_altkume']}. Bu sonuçlar veri setinin tamamına ait değildir.", f"Subset: {a['_altkume']}. These results do not describe the whole dataset."), True)
    for x in s.not_ek: par(x)
    for b, *_ in BOLUM:
        U = [o for o in O if o["bolum"] == b]; X = [x for x in s.atlanan if x["bolum"] == b]
        if not U and not X: continue
        D.add_heading(ad[b], 1)
        for o in U:
            par(o["et"], True, sonra=0, bagli=True); par(o["baslik"], egik=True, sonra=3, bagli=True)
            if o["tur"] == "tablo":
                tablo(o["df"], o["kod"]); fz = len(o["tam"]) - len(o["df"]); notu(o["not"] + (m(f" Tam tablo ({len(o['tam'])} satır) {o['dosya']} sayfasındadır.", f" The full table ({len(o['tam'])} rows) is in sheet {o['dosya']}.") if fz > 0 else ""))
            else:
                q = D.add_paragraph(); q.paragraph_format.keep_with_next = True
                from PIL import Image
                with Image.open(os.path.join(cikti, "sekiller", o["dosya"])) as im_: w, h = im_.size
                q.add_run().add_picture(os.path.join(cikti, "sekiller", o["dosya"]), width=Cm(min(16.4, 20.5 * w / h))); notu(o["not"])
            if o["gozlem"]: par(o["gozlem"], sonra=12)
        for x in X: par(m(f"Yapılmadı: {x['analiz']}. Gerekçe: {x['gerekce']}.", f"Not performed: {x['analiz']}. Reason: {x['gerekce']}."), egik=True)
    D.add_heading(m("Tablo ve şekil listesi", "List of tables and figures"), 1); tablo(liste); D.add_heading(m("Kararlar ve parametreler", "Decisions and parameters"), 1)
    par(m("'Varsayılan' satırlar araştırmacı tarafından ayrıca belirlenmemiştir.", "Rows marked 'default' were not set by the researcher.")); tablo(karar); D.save(yol)


def denetle(cikti, a):
    """Üretilen dosyaları açıp sayar: toplamlar, numara sürekliliği, sayfa–şekil–liste eşleşmesi."""
    from openpyxl import load_workbook
    r = json_oku(os.path.join(cikti, "sonuclar.json")); O = r["ogeler"]; tr = a["dil"] == "tr"; S = []; ek = lambda ad, ok, d="": S.append({"denetim": ad, "sonuc": "tamam" if ok else "SORUN", "ayrinti": str(d)}); N = r["gostergeler"]["genel"]["n"]
    wb = load_workbook(os.path.join(cikti, f"{a['proje']}_{'tablolar' if tr else 'tables'}.xlsx"), read_only=True); T = [o for o in O if not o["dosya"].endswith(".png")]; F = [o for o in O if o["dosya"].endswith(".png")]
    ek("Yıllık dağılım toplamı = n", sum(r["gostergeler"]["yillik"].values()) == N, N); ek("Belge türü toplamı = n", sum(r["gostergeler"]["genel"]["tur"].values()) == N)
    if r["gostergeler"]["genel"]["vt"]: ek("Veri tabanı toplamı = n", sum(r["gostergeler"]["genel"]["vt"].values()) == N)
    for ad, L in (("Tablo", T), ("Şekil", F)): ek(f"{ad} numaraları kesintisiz", [int(o["etiket"].split()[-1]) for o in L] == list(range(1, len(L) + 1)), len(L))
    ek("XLSX sayfaları etiketlerle eşleşiyor", all(o["dosya"] in wb.sheetnames and wb[o["dosya"]]["A1"].value == o["etiket"] and wb[o["dosya"]]["A2"].value == o["baslik"] for o in T))
    p = os.path.join(cikti, "sekiller"); ek("PNG dosyaları eksiksiz ve fazlasız", sorted(os.listdir(p)) == sorted(o["dosya"] for o in F))
    ek("Boş tablo yok", all(wb[o["dosya"]]["A5"].value not in (None, "") for o in T)); g = r["gostergeler"].get("kodlama")
    ek("Büyüme hesaplarında tamamlanmamış yıl yok", all(int(k.split("–")[1]) < a["arama_yili"] for k in r["gostergeler"].get("buyume", {}))); ek("Atlanan her analizin gerekçesi var", all(x["gerekce"] for x in r["atlanan"]), len(r["atlanan"]))
    if not r["gostergeler"].get("kaynakca"): ek("Kaynakça yokken entelektüel yapı üretilmedi", not any(o["kod"] in ("ortak_atif", "eslesme", "tarih_yazimi", "rpys") for o in O))
    from docx import Document
    d = {x.text for x in Document(os.path.join(cikti, f"{a['proje']}_{'bulgular' if tr else 'results'}.docx")).paragraphs}; ek("DOCX bütün etiket ve başlıkları içeriyor", all(o["etiket"] in d and o["baslik"] in d for o in O))
    return S
