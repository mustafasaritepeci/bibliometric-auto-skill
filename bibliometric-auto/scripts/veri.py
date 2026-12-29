#!/usr/bin/env python3
"""veri.py - Aşama 1–2: dosya okuma, alan eşleştirme, analiz için ön işleme.

Kaynak dosyalar değiştirilmez. Kayıt silinmez; 'cikar' ya da 'birlestir' kararları ayar dosyasında kullanıcı tarafından verilir.
"""
import collections, difflib, hashlib, html, io, os, re, unicodedata
import numpy as np
import pandas as pd
from unidecode import unidecode

from ortak import dur
from ulkeler import bolge, ulke

# şema sütunu: (WoS etiketi, WoS Excel sütunu, Scopus sütunu, diğer adlar)
SEMA = {
    "record_id": ("", "", "", "kayit_no|record id"), "source_db": ("", "", "", "veritabani|database"),
    "scopus_eid": ("", "", "EID", ""), "wos_ut": ("UT", "UT (Unique WOS ID)", "", "UT (Unique ID)"),
    "doi": ("DI", "DOI", "DOI", ""), "title": ("TI", "Article Title", "Title", "başlık|makale adı|baslik"),
    "authors": ("AU", "Authors", "Authors", "yazarlar|yazar"), "authors_full": ("AF", "Author Full Names", "Author full names", ""),
    "author_ids_scopus": ("", "", "Author(s) ID", ""), "researcher_id_wos": ("RI", "Researcher Ids", "", ""), "orcid_wos": ("OI", "ORCIDs", "", ""),
    "year": ("PY", "Publication Year", "Year", "yıl|yayın yılı|yil"), "source": ("SO", "Source Title", "Source title", "dergi|kaynak|journal"),
    "volume": ("VL", "Volume", "Volume", "cilt"), "issue": ("IS", "Issue", "Issue", "sayı"), "page_start": ("BP", "Start Page", "Page start", ""),
    "page_end": ("EP", "End Page", "Page end", ""), "article_number": ("AR", "Article Number", "Art. No.", ""),
    "doc_type": ("DT", "Document Type", "Document Type", "belge türü|type"), "language": ("LA", "Language", "Language of Original Document", "dil"),
    "stage": ("", "", "Publication Stage", ""), "early_access_date": ("EA", "Early Access Date", "", ""),
    "open_access": ("OA", "Open Access Designations", "Open Access", "açık erişim"), "abstract": ("AB", "Abstract", "Abstract", "özet|ozet"),
    "author_keywords": ("DE", "Author Keywords", "Author Keywords", "anahtar kelimeler|yazar anahtar kelimeleri|keywords"),
    "index_keywords_scopus": ("", "", "Index Keywords", ""), "keywords_plus_wos": ("ID", "Keywords Plus", "", ""),
    "wos_categories": ("WC", "WoS Categories", "", ""), "research_areas": ("SC", "Research Areas", "", ""),
    "affiliations": ("C1", "Addresses", "Affiliations", "kurumlar|adresler"), "authors_with_affiliations": ("", "", "Authors with affiliations", ""),
    "organizations_wos": ("C3", "Affiliations", "", ""), "corresponding": ("RP", "Reprint Addresses", "Correspondence Address", ""),
    "cited_by_scopus": ("", "", "Cited by", "atıf sayısı|atıf|citations|citation count"), "cited_by_wos_core": ("TC", "Times Cited, WoS Core", "", ""), "cited_by_wos_all": ("Z9", "Times Cited, All Databases", "", ""),
    "references_scopus": ("", "", "References", "kaynakça"), "references_wos": ("CR", "Cited References", "", ""),
    "funding_details": ("FU", "Funding Orgs", "Funding Details", ""), "funding_text": ("FX", "Funding Text", "Funding Texts", ""),
    "inclusion_decision": ("", "", "", ""),
}
SUTUN = list(SEMA)
bosluk = lambda s: re.sub(r"\s+", " ", str(s)).strip()
dolu = lambda s: s.astype(str).str.strip().ne("")


# ------------------------------------------------------------ okuma
def _metin(ham):
    for k in ("utf-8-sig", "utf-16") if ham[:2] in (b"\xff\xfe", b"\xfe\xff") else ("utf-8-sig",):
        try: return ham.decode(k), k
        except UnicodeDecodeError: pass
    for k in ("cp1254", "latin-1"):
        try: return ham.decode(k), k
        except UnicodeDecodeError: pass


def _wos_etiketli(m):
    kayit, k, et = [], collections.defaultdict(list), None
    for s in m.splitlines():
        if s[:2] == "ER": kayit.append(k); k, et = collections.defaultdict(list), None
        elif s[:2] in ("FN", "VR", "EF"): et = None
        elif re.match(r"^[A-Z][A-Z0-9] ", s) or re.match(r"^[A-Z][A-Z0-9]$", s): et = s[:2]; k[et].append(s[3:])
        elif s.startswith("   ") and et: k[et].append(s[3:])
    cok = {"AU", "AF", "CR", "C1", "C3"}
    return pd.DataFrame([{e: ("; " if e in cok else " ").join(x.strip() for x in v if x.strip()) for e, v in r.items()} for r in kayit])


def _wos_adres(s):
    return bosluk(re.sub(r"\[[^\]]*\]\s*", "", s)).replace(".; ", "; ").rstrip(".")


def _esle(ham, vt):
    """Dış sütunları şemaya eşler. Dönüş: şema tablosu, eşleştirme raporu."""
    sut = {c: str(c).strip().lstrip("\ufeff") for c in ham.columns}; ters = {}
    for c, a in sut.items(): ters.setdefault(a.lower(), c)
    s, rapor, kullanilan = pd.DataFrame(index=ham.index), [], set()
    for ad, (w, wx, sc, es) in SEMA.items():
        aday = {"sema": [ad], "wos": [w, wx], "scopus": [sc], "diger": [ad, sc, wx, w]}[vt] + es.split("|")
        c = next((ters[x.lower()] for x in aday if x and x.lower() in ters), None); g, n = "yüksek", "bilinen sütun adı"
        if c is None and vt == "diger":
            y = difflib.get_close_matches(ad.replace("_", " "), [k for k, v in ters.items() if v not in kullanilan], 1, 0.85)
            if y: c, g, n = ters[y[0]], "düşük", "ad benzerliği"
        if c is not None and c not in kullanilan:
            s[ad] = ham[c].astype(str); kullanilan.add(c); rapor.append({"sutun": sut[c], "alan": ad, "guven": g, "gerekce": n})
        else: s[ad] = ""
    for c, a in sut.items():
        if c not in kullanilan:
            v = ham[c].astype(str)[dolu(ham[c])].head(200)
            if vt == "diger" and len(v) and not dolu(s["doi"]).any() and v.str.contains(r"^(?:https?://(?:dx\.)?doi\.org/)?10\.\d{4,9}/", regex=True).mean() > .8:
                s["doi"] = ham[c].astype(str); rapor.append({"sutun": a, "alan": "doi", "guven": "orta", "gerekce": "içerik: DOI deseni"})
            else: rapor.append({"sutun": a, "alan": "", "guven": "", "gerekce": "eşleşmedi"})
    return s, rapor


def dosya_oku(yol):
    ham = open(yol, "rb").read(); uz = os.path.splitext(yol)[1].lower(); kod = ayrac = "–"
    if uz in (".xlsx", ".xlsm", ".xls"):
        d = pd.read_excel(io.BytesIO(ham), dtype=str, keep_default_na=False); kod = "Excel"
    else:
        m, kod = _metin(ham)
        if re.match(r"^\s*FN ", m) or re.search(r"^PT [A-Z]$", m[:3000], re.M): d = _wos_etiketli(m); ayrac = "WoS etiketli metin"
        else:
            bas = m.split("\n", 1)[0]; ayrac = max(("\t", ",", ";"), key=bas.count)
            d = pd.read_csv(io.StringIO(m), sep=ayrac, dtype=str, keep_default_na=False, engine="c", quoting=3 if ayrac == "\t" and bas.count('"') == 0 else 0, index_col=False)
    ad = {str(c).strip().lstrip("\ufeff").lower() for c in d.columns}
    if {"record_id", "title", "year"} <= ad: vt = "sema"
    elif "eid" in ad and "source title" in ad: vt = "scopus"
    elif {"ti", "so", "py"} <= ad or "ut (unique wos id)" in ad or "ut (unique id)" in ad: vt = "wos"
    else: vt = "diger"
    s, rapor = _esle(d, vt)
    if vt == "wos":
        s["source_db"] = "WoS"; s["authors_with_affiliations"] = s["affiliations"]; s["affiliations"] = s["affiliations"].map(_wos_adres)
    if vt == "scopus":
        s["source_db"] = "Scopus"; s["authors_full"] = s["authors_full"].str.replace(r"\s*\(\d+\)", "", regex=True)
    bilgi = {"dosya": os.path.basename(yol), "kaynak": {"sema": "birleşik veri şeması", "scopus": "Scopus", "wos": "Web of Science", "diger": "tanınmadı"}[vt],
             "kodlama": kod, "ayrac": {"\t": "sekme"}.get(ayrac, ayrac), "satir": len(d), "sutun": d.shape[1], "sha256": hashlib.sha256(ham).hexdigest()}
    return s, rapor, bilgi


# ------------------------------------------------------------ temizlik
def metin_temiz(s):
    s = unicodedata.normalize("NFC", html.unescape(str(s)))
    return bosluk(re.sub(r"</?(?:i|b|sub|sup|em|strong|p|inf|jats:\w+)\b[^>]*>", " ", re.sub("[\u200b-\u200f\ufeff\u00ad]", "", s)))


def ozet_temiz(s):
    s = metin_temiz(s)
    if re.match(r"^\[?no abstract available", s, re.I): return ""
    return bosluk(re.sub(r"\s*(?:©|\(c\)|copyright ©?)\s*(?:the author\(?s?\)?[ ,]*)?\d{4}.{0,250}$", "", s, flags=re.I) if re.search(r"(?:©|\(c\)|copyright)[^.]{0,40}\d{4}", s[-260:], re.I) else s)


def doi_norm(s):
    s = re.sub(r"^(?:https?://(?:dx\.)?doi\.org/|doi:\s*)", "", str(s).strip().lower()).rstrip(".")
    return s, bool(re.match(r"^10\.\d{4,9}/\S+$", s))


def baslik_anahtar(s):
    return re.sub(r"[^a-z0-9]", "", unidecode(re.sub(r"\s*\[[^\]]*\]\s*$", "", str(s))).lower())


TUR = [("retract", "Retracted"), ("erratum|correction", "Erratum"), ("review", "Review"), ("proceedings|conference", "Conference paper"),
       ("book chapter", "Book chapter"), ("^book", "Book"), ("editorial", "Editorial"), ("letter", "Letter"), ("note", "Note"), ("data paper", "Data paper"), ("article|short survey", "Article")]


def tur(s):
    s = s.lower()
    if "article" in s and "proceedings paper" in s: return "Article"
    return next((v for d, v in TUR if re.search(d, s)), s.capitalize() or "–")


# ------------------------------------------------------------ yazar, kurum, adres
def yazar_anahtar(a, basharf=False):
    a = unidecode(a).strip().strip("."); sur, _, ad = a.partition(",")
    if not ad:                                                     # Scopus 'Soyad A.B.'
        m = re.match(r"^(.*?)\s+((?:[A-Z]\.?[\- ]?){1,4})$", a)
        if m: sur, ad = m.groups()
    sur = bosluk(sur).upper(); ad = [t.upper() for t in re.sub(r"[.\-]", " ", ad).split()]
    return (sur + ", " + (ad[0][:1] if basharf and ad else " ".join(ad))).strip(", ")


def yazar_liste(s):
    return list(dict.fromkeys(yazar_anahtar(a) for a in s.split(";") if a.strip() and a.strip().lower() not in ("[anonymous]", "anonymous")))


KIS = dict(x.split(":") for x in """univ:university coll:college inst:institute technol:technology natl:national sci:science educ:education polytech:polytechnic acad:academy med:medical
engn:engineering informat:information int:international tech:technical hlth:health agr:agricultural commun:communication econ:economics elect:electronic ctr:center res:research st:state sch:school
dept:department fac:faculty lab:laboratory mil:military appl:applied aeronaut:aeronautics astronaut:astronautics telecommun:telecommunications politecn:politecnico nacl:nacional fed:federal cent:central
teknol:technology teknologi:technology universiti:university universitas:university universidad:university universidade:university universita:university universitat:university universite:university
univ.:university tecnol:tecnologico polit:politecnica pedag:pedagogical stud:studies ind:industrial chem:chemical coll.:college""".split())
KURUM = re.compile(r"\b(univ|university|universit\w*|universid\w*|college|coll|institut\w*|inst|polytechnic|polytech|academy|acad|politecn\w*|hochschule|school of medicine|hospital|hosp)\b", re.I)
BIRIM = re.compile(r"^(dept|department|school|sch|fac|faculty|coll of|college of|lab|laboratory|key lab|ctr|center|centre|grad sch|div|program|res ctr|inst of)\b", re.I)


def kurum_anahtar(ad):
    return " ".join(sorted(KIS.get(x, x) for x in re.sub(r"[^a-z0-9 ]", " ", unidecode(ad).lower()).split() if x not in {"the", "of", "and", "de", "la", "del", "di", "for", "in", "at"}))


def kurum(adres):
    p = [x.strip() for x in adres.split(",")]
    a = [x for x in p if KURUM.search(x) and not BIRIM.search(x)] or [x for x in p if KURUM.search(x)]
    return next((x for x in a if re.search(r"univ", x, re.I)), a[0]) if a else None


def sorumlu_ulke(s, ilk):
    if s.strip():
        if "corresponding author" in s: u = ulke(s.split("(corresponding author)", 1)[-1].strip(", ").split("; ")[0])
        else:
            p = [x for x in s.split("; ") if not x.lower().startswith("email")]; u = ulke(p[1]) if len(p) >= 2 else ulke(p[0]) if p else None
        if u: return u
    return ilk


# ------------------------------------------------------------ anahtar kelime
YAZIM = [(r"isation\b", "ization"), (r"isations\b", "izations"), (r"\b(personal|organ|general|visual|digital|normal|optim|character|summar|gamif|real|util|recogn|custom|local|internal)is(e|ed|ing)\b", r"\1iz\2"),
         (r"\bbehaviour", "behavior"), (r"\bmodelling\b", "modeling"), (r"\blabelling\b", "labeling"), (r"\blabour", "labor"), (r"\bcolour", "color"), (r"\bcentred\b", "centered"), (r"\bcentre", "center"), (r"\bprogramme\b", "program"), (r"\bpaediatr", "pediatr"), (r"\banalyse", "analyze"), (r"\bdefence\b", "defense")]


def tekil(k):
    if re.search(r"(ss|is|us|ics|ies|as)$", k) or re.search(r"\b(chaos|ethos|pathos|logos|kudos)$", k): return k[:-3] + "y" if k.endswith("ies") and len(k) > 5 and not re.search(r"\b(series|species)$", k) else k
    if k.endswith("crises"): return k[:-2] + "is"
    if k.endswith("analyses"): return k[:-2] + "is"
    if re.search(r"(ches|shes|sses|xes)$", k) and not re.search(r"(niches|caches|headaches|avalanches)$", k): return k[:-2]
    return re.sub(r"(?<=[a-z]{3})s$", "", k)


ARA = {"a", "an", "the", "of", "and", "as", "in", "for", "on", "to", "with", "based"}
KORU = re.compile(r"\b(things|arts|sports|news|sciences|humanities)$")


def kisaltmalar(metinler):
    """'Uzun Biçim (UB)' tanımlarını sayar; bir kısaltmanın tanımlarının en az %80'i aynı uzun biçimse kullanılır."""
    say = collections.defaultdict(collections.Counter)
    for m in metinler:
        for on, k in re.findall(r"((?:[A-Za-z][\w\-]*[ \-]){1,8})\(([A-Za-z]{2,8})\)", m):
            harf = re.sub(r"s$", "", k).lower(); par = re.split(r"([ \-]+)", on.strip())
            if not re.sub(r"s$", "", k).isupper(): continue
            i, h = len(par) - 1, len(harf) - 1                   # sondan başa: her harf bir sözcüğün baş harfi; yalnız ara sözcükler atlanabilir
            while i >= 0 and h >= 0:
                if par[i][:1].lower() == harf[h]: h -= 1
                elif par[i].lower() not in ARA: break
                i -= 2
            if h < 0: say[harf][tekil("".join(par[i + 2:]).lower())] += 1
    return {k: c.most_common(1)[0][0] for k, c in say.items() if c.most_common(1)[0][1] >= 2 and c.most_common(1)[0][1] / sum(c.values()) >= .8}


class Kelime:
    def __init__(self, ayar):
        self.a = ayar["anahtar_kelime"]; self.es = {}; self.gel = {}; self.koru = set(); self.iz = collections.Counter()
        if self.a["esanlamlilar"]:
            m, _ = _metin(open(self.a["esanlamlilar"], "rb").read()); bas = m.split("\n", 1)[0]
            t = pd.read_csv(io.StringIO(m), sep="\t" if "\t" in bas else ("," if bas.count(",") >= bas.count(";") else ";"), dtype=str, keep_default_na=False)
            if not {"label", "replace by"} <= set(t.columns): dur("Eş anlamlılar dosyasında 'label' ve 'replace by' sütunları olmalı")
            self.es = {self.sade(k): self.sade(v) for k, v in zip(t["label"], t["replace by"]) if k.strip() and v.strip()}

    @staticmethod
    def sade(k):
        return re.sub(r"\s+", " ", unidecode(k).strip().lower()).strip(" .;:\"'").replace("–", "-").replace("—", "-")

    def temel(self, k):
        ham = bosluk(k); k = self.sade(k)
        if k in self.es: return self.es[k]
        t = k if self.a["duzey"] == "gelismis" and (KORU.search(k) or ham in self.koru) else tekil(k)
        return self.es.get(t, t)

    def ogren(self, listeler, metinler):
        """Gelişmiş düzey: yazım, ayraç ve kısaltma birleştirmelerini veriden çıkarır."""
        ham = {bosluk(k) for l in listeler for k in l}
        self.koru = {k for k in ham if re.fullmatch(r"[A-Z]{3,}S", k) and k[:-1] not in ham and k[:-1] + "s" not in ham}       # sonu S ile biten kısaltma çoğul sayılmaz (ör. BOPPPS)
        say = collections.Counter(t for l in listeler for t in {self.temel(k) for k in l})
        def yaz(t):
            for d, y in YAZIM: t = re.sub(d, y, t)
            return t
        for t in list(say):
            y = yaz(t)
            if y != t and t not in self.es.values(): self.gel[t] = (self.es.get(y, y), "yazım")
        kis = kisaltmalar(metinler)
        for t in say:
            m = re.match(r"^(.+?) \(([a-z]{2,8})\)$", t)
            if m and "".join(w[:1] for w in re.split(r"[ \-]+", m[1])).endswith(re.sub(r"s$", "", m[2])[-2:]): self.gel[t] = (self.temel(m[1]), "kısaltma")
            elif t in kis and t not in self.es.values(): self.gel[t] = (self.temel(kis[t]), "kısaltma")
        grup = collections.defaultdict(collections.Counter)
        for t, n in say.items():
            h = self.gel.get(t, (t,))[0]; grup[re.sub(r"[ \-/]", "", h)][h] += n
        for g in grup.values():
            if len(g) > 1:
                esas = max(g, key=lambda x: (x in self.es.values(), g[x], len(re.findall(r"[ \-]", x)), x))
                for t in g:
                    if t != esas: self.gel[t] = (esas, "ayraç")

    def norm(self, k):
        t = self.temel(k); tur_ = "sözlük" if self.sade(k) in self.es or tekil(self.sade(k)) in self.es else "tekil"
        for _ in range(3):
            if t not in self.gel or self.gel[t][0] == t: break
            t, tur_ = self.gel[t]
        return t, tur_

    def liste(self, s, say=True):
        son = []
        for k in s.split(";"):
            if not k.strip(): continue
            t, n = self.norm(k)
            if t:
                son.append(t); o = unidecode(k).strip().lower()
                if say and o != t: self.iz[(o, t, n)] += 1
        return sorted(set(son))


# ------------------------------------------------------------ ön işleme
def yukle(yollar, ayar):
    """Dosyaları okur, birleştirir, kararları uygular. Dönüş: şema tablosu, tanıma raporu."""
    parca, esleme, dosya = [], [], []
    for y in yollar:
        s, r, b = dosya_oku(y); s["_dosya"] = b["dosya"]; parca.append(s); dosya.append(b); esleme += [{"dosya": b["dosya"], **x} for x in r]
    d = pd.concat(parca, ignore_index=True)
    if not len(d): dur("Dosyada kayıt yok")
    for c in ("title", "authors", "year"):
        if not dolu(d[c]).any() and not (c == "authors" and dolu(d["authors_full"]).any()):
            dur(f"'{c}' alanı bulunamadı; kayıt düzeyinde analiz yapılamaz. Bulunan sütunlar: " + ", ".join(x["sutun"] for x in esleme)[:800])
    sorun = {}
    if not dolu(d["record_id"]).all(): d["record_id"] = [f"K{i:05d}" for i in range(1, len(d) + 1)] if not dolu(d["record_id"]).any() else [x or f"K{i:05d}" for i, x in enumerate(d["record_id"], 1)]
    c = d["record_id"].value_counts(); sorun["yinelenen_record_id"] = c[c > 1].index.tolist()
    if sorun["yinelenen_record_id"]: dur(f"record_id tekil değil: {sorun['yinelenen_record_id'][:10]}")
    d["source_db"] = d["source_db"].where(dolu(d["source_db"]), "–")
    di = d["inclusion_decision"].str.strip().str.lower(); dis = dolu(d["inclusion_decision"]) & ~di.isin(["dahil", "included", "include"])
    sorun["dahil_disi_satir"] = d.loc[dis, "record_id"].tolist()
    if dis.any() and ayar["kayit"]["dahil_disi"] == "cikar": d = d[~dis].reset_index(drop=True)
    for k in ("title", "source"): d[k] = d[k].map(metin_temiz)
    ham_oz = dolu(d["abstract"]); d["abstract"] = d["abstract"].map(ozet_temiz); sorun["ozet_yer_tutucu"] = int((ham_oz & ~dolu(d["abstract"])).sum())
    dn = d["doi"].map(doi_norm); d["doi"] = [x if g else "" for x, g in dn]; sorun["gecersiz_doi"] = [f"{r}: {x}" for r, (x, g) in zip(d["record_id"], dn) if x and not g]
    sorun["bilimsel_gosterime_donmus"] = int(d[["doi", "scopus_eid", "wos_ut", "author_ids_scopus"]].apply(lambda s: s.str.contains(r"^\d[.,]\d+E\+\d+$", regex=True)).any(axis=1).sum())
    y = pd.to_numeric(d["year"].str.strip().str.replace(r"\.0$", "", regex=True), errors="coerce"); kot = ~y.between(1500, ayar["arama_yili"] + 3)
    sorun["gecersiz_yil"] = d.loc[kot, "record_id"].tolist()
    if kot.any(): dur(f"Yılı geçersiz ya da boş {int(kot.sum())} kayıt var: {sorun['gecersiz_yil'][:15]}. Dosyada düzeltin; betik yıl tahmin etmez.")
    d["year"] = y.astype(int)
    # yinelenenler: yalnız raporlanır; karar kullanıcınındır
    grup = {}; ata = {}
    def kok(i):
        while ata.get(i, i) != i: i = ata[i]
        return i
    for i, r in d.iterrows():
        bk = baslik_anahtar(r["title"])
        for a in ([("doi", r["doi"])] if r["doi"] else []) + ([("baslik", bk, r["year"])] if len(bk) > 15 else []):
            if a in grup:
                j = kok(grup[a])
                if a[0] == "baslik" and r["doi"] and d.at[j, "doi"] and r["doi"] != d.at[j, "doi"]: continue
                ata[kok(i)] = j
            else: grup[a] = i
    kume = collections.defaultdict(list)
    for i in d.index: kume[kok(i)].append(i)
    kume = [k for k in kume.values() if len(k) > 1]
    sorun["yinelenen_gruplar"] = [d.loc[k, "record_id"].tolist() for k in kume]
    if kume and ayar["kayit"]["mukerrer"] == "birlestir":
        at = []
        for k in kume:
            esas = min(k, key=lambda i: (not str(d.at[i, "source_db"]).startswith("WoS"), i)); vt = {x for i in k for x in str(d.at[i, "source_db"]).split("+")} - {"–"}
            for i in k:
                if i == esas: continue
                for c_ in SUTUN:
                    if c_ != "record_id" and not str(d.at[esas, c_]).strip() and str(d.at[i, c_]).strip(): d.at[esas, c_] = d.at[i, c_]
                at.append(i)
            if vt: d.at[esas, "source_db"] = "+".join(sorted(vt, reverse=True))
        d = d.drop(index=at).reset_index(drop=True); sorun["birlestirilen_satir"] = len(at)
    if ayar["ek_kaynakca"]:
        from ortak import json_oku
        ek = json_oku(ayar["ek_kaynakca"]); n = 0
        for rid, v in ek.items():
            ix = d.index[d["record_id"] == rid]
            if len(ix):
                n += 1
                for c_ in ("references_scopus", "references_wos"):
                    if v.get(c_): d.loc[ix, c_] = v[c_]
        sorun["ek_kaynakca_eklenen"] = n
    doluluk = {c_: round(100 * dolu(d[c_].astype(str)).mean(), 1) for c_ in SUTUN if c_ != "record_id"}
    return d, {"dosyalar": dosya, "alan_eslestirme": esleme, "kayit": len(d), "doluluk": doluluk, "sorunlar": sorun}


def onisle(d, ayar):
    """Analiz sütunlarını ekler. Dönüş: veri, bilgi sözlüğü (etkilenen kayıt sayıları, eş anlamlılar, çözülemeyen adresler)."""
    d = d.copy(); K = ayar["kayit"]; Y = ayar["arama_yili"]; b = {}
    d["yil_durumu"] = np.where(d.year > Y, "gelecek", np.where(d.year == Y, "tamamlanmamis", "tamam"))
    d["yil"] = d.year.clip(upper=Y)
    b["tamamlanmamis_yil"] = int((d.year == Y).sum()); b["gelecek_tarihli"] = int((d.year > Y).sum())
    S, W, Z = (pd.to_numeric(d[c].astype(str).str.replace(",", ""), errors="coerce") for c in ("cited_by_scopus", "cited_by_wos_core", "cited_by_wos_all"))
    if K["atif_olcusu"] == "buyuk": tc = np.fmax(S, W)
    else: tc = {"scopus": S, "wos": W, "wos_tum": Z}[K["atif_olcusu"]]
    b["atif_bos_sayilan_sifir"] = int(tc.isna().sum()); b["atif_dolu"] = round(100 * float(tc.notna().mean()), 1)
    d["TC"] = tc.fillna(0).clip(lower=0); d["yas"] = Y - d.yil + 1; d["TCy"] = d.TC / d.yas
    d["tur"] = d["doc_type"].map(tur)
    # kaynak adı: harf düzeni, noktalama ve "&"/"and" farkları birleştirilir; en sık yazım gösterilir
    ka = d["source"].map(lambda s: " ".join(re.sub(r"[^a-z0-9]+", " ", unidecode(s).lower().replace("&", " and ")).split()) or s); yz = collections.defaultdict(collections.Counter)
    for k, x in zip(ka, d["source"]): yz[k][x] += 1
    ad = {k: max(sorted(c), key=lambda x: (c[x], not x.isupper())) for k, c in yz.items()}
    b["birlesen_kaynak_yazimi"] = sum(len(c) - 1 for c in yz.values()); d["source"] = ka.map(ad)
    # yazar
    ad = d["authors_full"].where(dolu(d["authors_full"]), d["authors"]); L = ad.map(yazar_liste)
    kim = d["author_ids_scopus"].map(lambda s: [x.strip() for x in s.split(";") if x.strip()])
    uyum = np.mean([len(a) == len(k) > 0 for a, k in zip(L, kim)]); sec = K["yazar_anahtari"]
    if sec == "otomatik": sec = "kimlik" if uyum >= .95 else ("tam_ad" if dolu(d["authors_full"]).mean() >= .5 else "soyad_basharf")
    if sec == "kimlik":
        gor = collections.defaultdict(collections.Counter)
        for a, k in zip(L, kim):
            if len(a) == len(k):
                for x, y in zip(a, k): gor[y][x] += 1
        esas = {k: max(c, key=lambda x: (c[x], len(x), x)) for k, c in gor.items()}; tek = collections.Counter(esas.values())
        L = pd.Series([[f"{esas[y]} [{y}]" if tek[esas[y]] > 1 else esas[y] for y in k] if len(a) == len(k) else a for a, k in zip(L, kim)], index=d.index)
    elif sec == "soyad_basharf": L = ad.map(lambda s: list(dict.fromkeys(yazar_anahtar(a, True) for a in s.split(";") if a.strip())))
    d["AU"] = L; d["n_au"] = d.AU.map(len); b["yazar_anahtari"] = sec; b["yazar_kimligi_uyumu"] = round(100 * float(uyum), 1)
    b["yazari_bos"] = int((d.n_au == 0).sum())
    d["AU1"] = ad.map(lambda s: s.split(";")[0].strip())
    # ülke/bölge, kurum
    bilinmeyen, gorunum = collections.Counter(), collections.defaultdict(collections.Counter); U, I = [], []
    for s in d["affiliations"]:
        u, k = [], set()
        for x in (y for y in s.split("; ") if y.strip()):
            c = ulke(x)
            if c: u.append(c)
            else: bilinmeyen[x[-60:]] += 1
            n = kurum(x)
            if n and len(kurum_anahtar(n)) >= 4: k.add(kurum_anahtar(n)); gorunum[kurum_anahtar(n)][n] += 1
        U.append(u); I.append(sorted(k))
    d["CO"] = [sorted(set(u)) for u in U]; d["INST"] = I
    d["CO1"] = [sorumlu_ulke(s, u[0] if u else None) for s, u in zip(d["corresponding"], U)]
    d["MCP"] = d.CO.map(len) > 1; d["bolge"] = d.CO1.map(lambda u: bolge(u) or "")
    b["cozulemeyen_adres"] = {"n": sum(bilinmeyen.values()), "ornek": [k for k, _ in bilinmeyen.most_common(15)]}
    b["sorumlu_ulkesi_bos"] = int(d.CO1.isna().sum())

    def gor_ad(k):
        c = gorunum[k]; tam = [(n, x) for n, x in c.items() if not re.search(r"\b(Univ|Inst|Coll|Technol|Natl)\b", n)]
        n = sorted(tam or list(c.items()), key=lambda x: (-x[1], len(x[0])))[0][0]
        if not tam: n = " ".join(KIS[w.lower()].title() if w.lower() in KIS else w for w in n.split())
        return re.sub(r"^The ", "", n)
    kurum_ad = {k: gor_ad(k) for k in gorunum}
    if ayar["kurum_adlari"]:
        from ortak import json_oku
        kurum_ad.update({k: v for k, v in json_oku(ayar["kurum_adlari"]).items() if not k.startswith("_")})
    # anahtar kelime
    kel = Kelime(ayar)
    if ayar["anahtar_kelime"]["duzey"] == "gelismis":
        kel.ogren([[k for k in s.split(";") if k.strip()] for s in d["author_keywords"]], d["abstract"] + " " + d["author_keywords"])
    d["DE"] = d["author_keywords"].map(kel.liste)
    d["ID_s"] = d["index_keywords_scopus"].map(lambda s: kel.liste(s, False)); d["ID_w"] = d["keywords_plus_wos"].map(lambda s: kel.liste(s, False))
    b["birlesen_yazim"] = len(kel.iz); b["birlesme_turleri"] = dict(collections.Counter(k[2] for k in kel.iz)); b["tekil_anahtar_kelime"] = len({k for l in d.DE for k in l})
    th = pd.DataFrame([(a, y, n, t) for (a, y, t), n in kel.iz.items()], columns=["label", "replace by", "freq", "type"]).sort_values(["freq", "label"], ascending=[False, True])
    e, s = ("vd.", "ve") if ayar["dil"] == "tr" else ("et al.", "&")
    def kisa(r):
        so = [bosluk(a.split(",")[0]).title() for a in r.AU] or ["Anonim" if ayar["dil"] == "tr" else "Anonymous"]
        return f"{so[0]}{' ' + e if len(so) > 2 else f' {s} {so[1]}' if len(so) == 2 else ''} ({r.year})"
    d["kisa"] = d.apply(kisa, axis=1)
    b["kurum_ad"] = kurum_ad
    return d, b, th


def donem_belirle(d, ayar):
    """[(başlangıç, bitiş, etiket)]; tanımlı değilse yaklaşık eşit yayınlı 3 dönem."""
    don = ayar["donemler"]; oto = not don
    if oto:
        c = d.yil.value_counts().sort_index(); k = c.cumsum() / c.sum(); s = []
        for h in (1 / 3, 2 / 3):
            y = int((k - h).abs().idxmin())
            if y < c.index.max() and (not s or y > s[-1]): s.append(y)
        don = [[None if not i else s[i - 1] + 1, s[i] if i < len(s) else None] for i in range(len(s) + 1)]
    ilk, son = int(d.yil.min()), int(d.yil.max()); L = []
    for i, (a, b) in enumerate(don, 1):
        a, b = ilk if a is None else a, son if b is None else b
        L.append((a, b, f"P{i} {a}–{b}" if a != b else f"P{i} {a}"))
    return L, oto
