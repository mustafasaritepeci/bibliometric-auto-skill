#!/usr/bin/env python3
"""sekil.py - şekiller (PNG, 300 dpi; renk körlüğüne duyarlı Okabe-Ito ve viridis renkleri)."""
import re, textwrap
import matplotlib
matplotlib.use("Agg")
import matplotlib.patheffects as pe
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.lines import Line2D
from matplotlib.patches import FancyArrowPatch, Patch, PathPatch
from matplotlib.path import Path

from kavramsal import BOLGE
from ortak import TOHUM, sayi

OKABE = ["#0072B2", "#D55E00", "#009E73", "#CC79A7", "#E69F00", "#56B4E9", "#B8A600", "#882255", "#44AA99", "#332288", "#999933", "#6B7280"]
GRI, KOYU, IZGARA, MAVI, TURUNCU = "#BFC5CD", "#1F2328", "#EEF0F3", "#0072B2", "#D55E00"
plt.rcParams.update({"font.family": "sans-serif", "font.sans-serif": ["Arial", "Liberation Sans", "DejaVu Sans"], "font.size": 9, "axes.edgecolor": "#D1D5DB", "axes.labelcolor": KOYU, "text.color": KOYU, "axes.spines.top": False,
                     "axes.spines.right": False, "axes.grid": True, "grid.color": IZGARA, "axes.axisbelow": True, "legend.frameon": False, "savefig.dpi": 300, "savefig.bbox": "tight", "xtick.major.size": 0, "ytick.major.size": 0})
HALE = [pe.withStroke(linewidth=2.2, foreground="white", alpha=.9)]
kes = lambda s, n=28: s if len(s) <= n else s[:n - 1].rstrip() + "…"


def _bicim(ax, dl, eksen="y"):
    f = matplotlib.ticker.FuncFormatter(lambda v, _: sayi(v, 0 if float(v).is_integer() else 1 if abs(v) >= .1 or v == 0 else 2, dl))
    (ax.yaxis if eksen == "y" else ax.xaxis).set_major_formatter(f)


def _ag(ax, o, P, renk, etiketli=60, fs=7.2):
    """Uç düğümler çerçeveye yaklaştırılır; düğüm başına en güçlü bağlar çizilir."""
    X = np.array(o["X"], float); C = np.array(o["C"]); n = len(X); w = np.array(o["agirlik"], float)
    c = np.median(X, 0); V = X - c if o.get("sikistir", True) else X * 0; r = np.sqrt((V ** 2).sum(1)) + 1e-12; r9 = np.quantile(r, .88); rn = np.where(r > r9, r9 * (1 + .18 * (r - r9) / (r.max() - r9 + 1e-12)), r); X = c + V * (rn / r)[:, None] if o.get("sikistir", True) else X
    bag = set()
    for i in range(n):
        for j in np.argsort(-C[i], kind="stable")[:P["sekil_bag"]]:
            if C[i, j] > 0: bag.add((min(i, j), max(i, j)))
    b = sorted(bag, key=lambda x: C[x]); m = max((C[x] for x in b), default=1)
    for i, j in b: ax.add_patch(FancyArrowPatch(X[i], X[j], connectionstyle="arc3,rad=0.16", arrowstyle="-", lw=.3 + 2.2 * C[i, j] / m, color="#5F6873" if renk[i] == GRI else renk[i], alpha=.12 + .2 * C[i, j] / m, zorder=1))
    p = ax.scatter(X[:, 0], X[:, 1], s=18 + 620 * (w - w.min()) / (w.max() - w.min() + 1e-9), c=renk, edgecolors="white", linewidths=.7, zorder=3)
    s = np.argsort(-w, kind="stable")[:etiketli]
    T = [ax.text(*X[i], kes(o["etiket"][i]), ha="center", va="center", fontsize=fs * (.85 + .5 * (w[i] - w.min()) / (w.max() - w.min() + 1e-9)), zorder=4, path_effects=HALE) for i in s]
    ax.set_xticks([]); ax.set_yticks([]); ax.grid(False); ax.set_aspect("equal", adjustable="datalim"); ax.margins(.07)
    for q in ax.spines.values(): q.set_visible(False)
    try:
        from adjustText import adjust_text
        np.random.seed(TOHUM); adjust_text(T, ax=ax, expand=(1.05, 1.2), force_text=(.25, .4), arrowprops=dict(arrowstyle="-", color="#9AA3AD", lw=.4), min_arrow_len=6)
    except ImportError: pass
    return p


def ciz(tur, v, s, yol):
    dl, P, m = s.dil, s.a["parametreler"], s.m; f = globals()["c_" + tur](v, s, dl, P, m); f.savefig(yol, facecolor="white"); plt.close(f)


def c_yillik(t, s, dl, P, m):
    f, a = plt.subplots(figsize=(8, 4)); y = s.a["arama_yili"]; a.bar(t.yil, t.n, color=[MAVI if x < y else "#9CC9E3" for x in t.yil], width=.75)
    for x, n in zip(t.yil, t.n):
        if n: a.text(x, n, sayi(n, 0, dl), ha="center", va="bottom", fontsize=7)
    b = a.twinx(); b.plot(t.yil, t.kumulatif, color=TURUNCU, lw=1.6, marker="o", ms=3); b.grid(False); b.spines["right"].set_visible(True); b.set_ylim(0); a.set_ylabel(m("Yayın", "Documents")); b.set_ylabel(m("Kümülatif yayın", "Cumulative documents")); a.set_xlabel(m("Yayın yılı", "Publication year"))
    a.xaxis.set_major_locator(matplotlib.ticker.MaxNLocator(integer=True, nbins=14)); _bicim(a, dl); _bicim(b, dl); a.legend(handles=[Patch(color=MAVI, label=m("Yıllık", "Annual")), Patch(color="#9CC9E3", label=m("Tamamlanmamış / gelecek tarihli", "Incomplete / early view")), Line2D([], [], color=TURUNCU, marker="o", ms=3, label=m("Kümülatif", "Cumulative"))], loc="upper left", fontsize=8)
    return f


def c_yillik_atif(t, s, dl, P, m):
    f, a = plt.subplots(figsize=(8, 3.4)); a.plot(t.yil, t.yillik_ort, color=MAVI, marker="o", ms=4); a.set_ylim(0); a.set_xlabel(m("Yayın yılı", "Publication year")); a.set_ylabel(m("Yıllık ortalama atıf", "Mean citations per year")); a.xaxis.set_major_locator(matplotlib.ticker.MaxNLocator(integer=True, nbins=14)); _bicim(a, dl); return f


def c_bradford(t, s, dl, P, m):
    f, a = plt.subplots(figsize=(7.4, 4)); x = np.arange(1, len(t) + 1); a.plot(x, t.kum, color=KOYU, lw=1.6); a.set_xscale("log"); b = 1
    for z, r in zip((1, 2, 3), (MAVI, "#56B4E9", GRI)):
        e = int((t.bolge <= z).sum()); a.axvspan(b, max(e, b), color=r, alpha=.18, lw=0); a.text(np.sqrt(b * max(e, b)), t.kum.iloc[-1] * 1.03, m(f"Bölge {z}", f"Zone {z}"), ha="center", fontsize=8); b = e
    a.set_xlabel(m("Kaynak sırası (log)", "Source rank (log)")); a.set_ylabel(m("Kümülatif yayın", "Cumulative documents")); _bicim(a, dl); return f


def c_lotka(t, s, dl, P, m):
    f, a = plt.subplots(figsize=(6, 4)); G = s.gosterge["lotka"]; a.plot(t.yayin, t.yazar, "o", color=MAVI, label=m("Gözlenen", "Observed")); a.plot(t.yayin, t.beklenen_2, "--", color=TURUNCU, label="β = 2"); a.plot(t.yayin, t.beklenen_b, "-", color="#009E73", label=f"β̂ = {sayi(G['beta'], 2, dl)}")
    a.set_xscale("log"); a.set_yscale("log"); a.set_xticks(t.yayin); a.xaxis.set_major_formatter(matplotlib.ticker.FormatStrFormatter("%d")); a.xaxis.set_minor_formatter(matplotlib.ticker.NullFormatter()); a.set_xlabel(m("Yayın sayısı", "Number of documents")); a.set_ylabel(m("Yazar sayısı", "Number of authors")); a.legend(); return f


def c_scp_mcp(t, s, dl, P, m):
    t = t.iloc[::-1]; f, a = plt.subplots(figsize=(7.4, .27 * len(t) + 1)); a.barh(t.ulke, t.SCP, color=MAVI, label="SCP"); a.barh(t.ulke, t.MCP, left=t.SCP, color=TURUNCU, label="MCP"); a.grid(axis="y", visible=False); a.set_xlabel(m("Yayın", "Documents")); a.legend(loc="lower right"); _bicim(a, dl, "x"); return f


def _kume_adi(o, k, n=2):
    i = np.where(o["kume"] == k)[0]; w = np.array(o["agirlik"])[i]; return ", ".join(kes(o["etiket"][j], 24) for j in i[np.argsort(-w, kind="stable")][:n])


def c_ag(ad, s, dl, P, m):
    o = s.nesne[ad]; k = np.array(o["kume"]); b = [c for c in range(1, k.max() + 1) if (k == c).sum() >= 3][:len(OKABE) - 1]; r = [OKABE[b.index(c)] if c in b else GRI for c in k]; f, a = plt.subplots(figsize=(9.5, 7)); _ag(a, o, P, r, 60 if len(k) <= 60 else 32)
    h = [Patch(color=OKABE[i], label=f"{c} (n = {(k == c).sum()}): {_kume_adi(o, c)}") for i, c in enumerate(b)] + ([Patch(color=GRI, label=m("3'ten az üyeli ya da diğer kümeler", "Clusters with fewer than 3 members or other"))] if GRI in r else [])
    a.legend(handles=h, loc="upper center", bbox_to_anchor=(.5, 0), ncol=2, fontsize=7.2); return f


def c_ag_puan(ad, s, dl, P, m):
    o = s.nesne[ad]; v = np.array(o["puan"]); f, a = plt.subplots(figsize=(9.5, 6.6)); g = (np.quantile(v, .05), np.quantile(v, .95)); cm = plt.get_cmap("viridis"); nr = plt.Normalize(*g if g[1] > g[0] else (g[0] - .5, g[0] + .5)); _ag(a, o, P, [cm(nr(x)) for x in v], 60)
    c = f.colorbar(plt.cm.ScalarMappable(nr, cm), ax=a, shrink=.5, pad=.06, label=m("Ortalama yayın yılı", "Mean publication year")); c.ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda x, _: sayi(x, 1, dl).replace("." if dl == "tr" else ",", ""))); return f


def c_tarih(v, s, dl, P, m):
    h, E = v; f, a = plt.subplots(figsize=(11, 6)); yer = {}; yillar = sorted(h.yil.unique()); sx = {y: i for i, y in enumerate(yillar)}
    for y, g in h.sort_values(["yil", "LCS"], ascending=[True, False]).groupby("yil"):
        for q, i in zip(np.linspace(-(len(g) - 1) / 2, (len(g) - 1) / 2, len(g)), g.index): yer[i] = (sx[y], q * 1.1 + .18 * (sx[y] % 2))
    for i, j in E: a.annotate("", xy=yer[j], xytext=yer[i], arrowprops=dict(arrowstyle="-|>", color="#9CA3AF", lw=.7, alpha=.65, shrinkA=6, shrinkB=6, connectionstyle="arc3,rad=0.15", mutation_scale=7))
    for i, r in h.iterrows(): a.scatter(*yer[i], s=30 + 420 * r.LCS / h.LCS.max(), color=MAVI, edgecolors="white", zorder=3, alpha=.9); a.text(yer[i][0], yer[i][1] - .16 - .012 * 20 * r.LCS / h.LCS.max(), f"{kes(r.kisa, 30)} · {r.LCS}", fontsize=6.6, ha="center", va="top", path_effects=HALE, zorder=4)
    a.set_yticks([]); a.set_xticks(range(len(yillar))); a.set_xticklabels(yillar); a.margins(.07); a.grid(axis="y", visible=False); a.spines["left"].set_visible(False); a.set_xlabel(m("Yayın yılı", "Publication year")); return f


def c_rpys(t, s, dl, P, m):
    t = t[t.yil <= s.nesne["rpys_son"]]
    f, a = plt.subplots(figsize=(9, 3.8)); a.bar(t.yil, t.n, color=GRI, width=.8, label=m("Atıf yapılan kaynak", "Cited references")); b = a.twinx(); b.plot(t.yil, t.sapma, color=TURUNCU, lw=1.2, label=m("Medyandan sapma", "Deviation from median")); b.grid(False); b.axhline(0, color=TURUNCU, lw=.5, ls=":"); a.set_xlabel(m("Referans yayın yılı", "Reference publication year")); a.set_ylabel(m("Atıf yapılan kaynak", "Cited references")); b.set_ylabel(m("Sapma", "Deviation")); _bicim(a, dl); _bicim(b, dl); f.legend(loc="upper left", bbox_to_anchor=(.12, .88)); return f


def c_patlama(v, s, dl, P, m):
    t, ys = v; g = [(k, t[t.tur == k].head(12).iloc[::-1]) for k in "KT" if (t.tur == k).any()]; f, A = plt.subplots(len(g), 1, figsize=(9, sum(.3 * len(u) + .9 for _, u in g)), squeeze=False, gridspec_kw={"height_ratios": [len(u) + 1 for _, u in g], "hspace": .45})
    for a, (k, u) in zip(A[:, 0], g):
        for i, r in enumerate(u.itertuples()): a.plot([ys[0] - .4, ys[-1] + .4], [i, i], color=IZGARA, lw=6, solid_capstyle="butt"); a.plot([r.bas - .4, r.bit + .4], [i, i], color=TURUNCU, lw=6, solid_capstyle="butt"); a.text(ys[-1] + .7, i, sayi(r.guc, 2, dl), va="center", fontsize=7.5)
        a.set_yticks(range(len(u))); a.set_yticklabels([kes(x, 38) for x in u.oge], fontsize=8); a.set_xticks(ys); a.set_xlim(ys[0] - .6, ys[-1] + 1.8); a.grid(False); a.spines["left"].set_visible(False); a.set_title(m(*{"K": ("Atıf yapılan kaynaklar", "Cited references"), "T": ("Yazar anahtar kelimeleri", "Author keywords")}[k]) + m(" (sağda güç)", " (strength on the right)"), loc="left", fontsize=9, fontweight="bold")
    return f


def c_tematik(t, s, dl, P, m):
    f, a = plt.subplots(figsize=(8.6, 6.4)); x, y = t.merkezilik, t.yogunluk; a.set_xscale("symlog", linthresh=max(x[x > 0].min(), 1e-3) if (x > 0).any() else 1); a.set_yscale("symlog", linthresh=max(y[y > 0].min(), 1e-3)); r = {"motor": OKABE[0], "temel": OKABE[2], "nis": OKABE[4], "gelisen": OKABE[3]}
    a.scatter(x, y, s=90 + 1500 * t.gorulme / t.gorulme.max(), c=[r[b] for b in t.bolge], alpha=.55, edgecolors="white", zorder=3); a.axvline(x.median(), color="#6B7280", ls=":", lw=1); a.axhline(y.median(), color="#6B7280", ls=":", lw=1); a.margins(.18)
    T = [a.text(u, v, textwrap.fill(k, 26), ha="center", va="center", fontsize=7.4, zorder=4, path_effects=HALE) for u, v, k in zip(x, y, t.tema)]
    try:
        from adjustText import adjust_text
        np.random.seed(TOHUM); adjust_text(T, ax=a, only_move={"text": "y"}, arrowprops=dict(arrowstyle="-", color="#9AA3AD", lw=.4))
    except ImportError: pass
    for k, (u, v, h, w) in {"motor": (.99, .99, "right", "top"), "nis": (.01, .99, "left", "top"), "temel": (.99, .01, "right", "bottom"), "gelisen": (.01, .01, "left", "bottom")}.items(): a.text(u, v, m(*BOLGE[k]), transform=a.transAxes, ha=h, va=w, color=r[k], fontweight="bold", fontsize=9)
    a.set_xlabel(m("Callon merkeziliği (ilgililik, log)", "Callon centrality (relevance, log)")); a.set_ylabel(m("Callon yoğunluğu (gelişmişlik, log)", "Callon density (development, log)")); a.minorticks_off(); a.set_xticklabels([]); a.set_yticklabels([]); return f


def _isi(a, H, dl, on, renk="viridis", yazi=7):
    v = H.values.astype(float); i = a.imshow(v, aspect="auto", cmap=renk); a.set_xticks(range(H.shape[1])); a.set_xticklabels([kes(str(c), 26) for c in H.columns], fontsize=8, rotation=0 if H.shape[1] > 6 and max(map(len, map(str, H.columns))) < 6 else 25, ha="center" if max(map(len, map(str, H.columns))) < 6 else "right"); a.set_yticks(range(len(H))); a.set_yticklabels([kes(str(c), 40) for c in H.index], fontsize=8); a.grid(False)
    for x in range(v.shape[0]):
        for y in range(v.shape[1]):
            if v[x, y]: a.text(y, x, sayi(v[x, y], on, dl), ha="center", va="center", fontsize=yazi, color="white" if i.norm(v[x, y]) < .6 else KOYU)
    for q in a.spines.values(): q.set_visible(False)
    return i


def c_isi(v, s, dl, P, m):
    H, ad, on = v; f, a = plt.subplots(figsize=(1.6 + .62 * H.shape[1] + 1.5, .3 * len(H) + 1)); f.colorbar(_isi(a, H, dl, on), ax=a, shrink=.6, label=ad); return f


def c_lift(v, s, dl, P, m):
    F, C, E, Q, kb = v; f, a = plt.subplots(figsize=(2.8 + 1.25 * F.shape[1], .42 * len(F) + 1.4)); Z = np.log2(F.astype(float).clip(lower=.125).fillna(1)); L = 3; a.imshow(Z, cmap="RdBu_r", vmin=-L, vmax=L, aspect="auto", alpha=.85); a.grid(False)
    for i in range(F.shape[0]):
        for j in range(F.shape[1]):
            u = E.iloc[i, j] < kb
            if u: a.add_patch(plt.Rectangle((j - .5, i - .5), 1, 1, color="white", alpha=.72, lw=0))
            elif Q.iloc[i, j] < .05: a.add_patch(plt.Rectangle((j - .47, i - .45), .94, .9, fill=False, ec=KOYU, lw=1.5, zorder=5))
            a.text(j, i, f"{int(C.iloc[i, j])}\n{sayi(F.iloc[i, j], 2, dl)}", ha="center", va="center", fontsize=7, color="#6B7280" if u else ("white" if abs(Z.iloc[i, j]) > 2.1 else KOYU))
    a.set_xticks(range(F.shape[1])); a.set_xticklabels([textwrap.fill(str(c), 16) for c in F.columns], fontsize=8); a.set_yticks(range(len(F))); a.set_yticklabels([kes(str(c), 44) for c in F.index], fontsize=8)
    for q in a.spines.values(): q.set_visible(False)
    c = f.colorbar(plt.cm.ScalarMappable(plt.Normalize(-L, L), "RdBu_r"), ax=a, shrink=.7, label="Lift (log₂)"); c.set_ticks([-3, -1, 0, 1, 3]); c.set_ticklabels(["≤ " + sayi(.125, 3, dl), sayi(.5, 1, dl), "1", "2", "≥ 8"]); return f


def c_paylar(H, s, dl, P, m):
    n, k = H.shape; f, a = plt.subplots(figsize=(8.4, (.17 * k + .16) * n + .9)); h = .8 / k
    for j, c in enumerate(H.columns):
        y = np.arange(n)[::-1] - (j - (k - 1) / 2) * h; a.barh(y, H[c], height=h * .92, color=[OKABE[0], OKABE[1], OKABE[2], OKABE[4], OKABE[3]][j % 5] if k > 1 else MAVI, label=str(c).replace(" (%)", ""))
        for q, w in zip(y, H[c]): a.text(w, q, " " + sayi(w, 1, dl), va="center", fontsize=6.8)
    a.set_yticks(np.arange(n)[::-1]); a.set_yticklabels([kes(str(x), 46) for x in H.index], fontsize=8); a.grid(axis="y", visible=False); a.set_xlabel(m("Yayın payı (%)", "Share of documents (%)")); a.margins(x=.08); a.legend(loc="lower center", bbox_to_anchor=(.5, 1), ncol=5) if k > 1 else None; _bicim(a, dl, "x"); return f


def c_yigin(H, s, dl, P, m):
    f, a = plt.subplots(figsize=(8, 3.8)); alt = np.zeros(len(H))
    for c, r in zip(sorted(H.columns, key=lambda q: (-q.count("+"), q)), OKABE): a.bar(H.index, H[c], bottom=alt, color=r, label=c, width=.75); alt += H[c].values
    a.set_xlabel(m("Yayın yılı", "Publication year")); a.set_ylabel(m("Yayın", "Documents")); a.xaxis.set_major_locator(matplotlib.ticker.MaxNLocator(integer=True, nbins=14)); _bicim(a, dl); a.legend(loc="upper left"); return f


def c_mca(v, s, dl, P, m):
    t, b = v; f, a = plt.subplots(figsize=(9, 6.6)); a.axhline(0, color=GRI, lw=.7); a.axvline(0, color=GRI, lw=.7); a.scatter(t.boyut_1, t.boyut_2, s=20 + 300 * t.gorulme / t.gorulme.max(), c=[OKABE[(k - 1) % 12] for k in t.kume], alpha=.75, edgecolors="white", zorder=3)
    T = [a.text(r.boyut_1, r.boyut_2, r.terim, fontsize=7, zorder=4, path_effects=HALE) for r in t.itertuples()]
    try:
        from adjustText import adjust_text
        np.random.seed(TOHUM); adjust_text(T, ax=a, arrowprops=dict(arrowstyle="-", color="#9AA3AD", lw=.4))
    except ImportError: pass
    a.legend(handles=[Patch(color=OKABE[k - 1], label=m(f"Küme {k}", f"Cluster {k}")) for k in sorted(set(t.kume))]); y = lambda x: f"%{sayi(x, 1, dl)}" if dl == "tr" else f"{x:.1f}%"; a.set_xlabel(m("Boyut 1", "Dimension 1") + f" ({y(b[0])})"); a.set_ylabel(m("Boyut 2", "Dimension 2") + f" ({y(b[1])})"); _bicim(a, dl); _bicim(a, dl, "x"); return f


def c_evrim(ad, s, dl, P, m):
    t, l, D = s.nesne[ad]; f, a = plt.subplots(figsize=(3.1 * len(D) + 2.4, max(4.5, .42 * t.donem.value_counts().max()))); yer = {}; w = .055
    for x, d in enumerate(D):
        u = t[t.donem == d].sort_values(["gorulme", "etiket"], ascending=[False, True]).head(14); H = u.gorulme.values / max(1, u.gorulme.sum()); H = np.maximum(H, .035); bos = .02; top = H.sum() + bos * (len(u) - 1); y = .5 + .5
        for i, (r, h) in enumerate(zip(u.itertuples(), H / top)):
            yer[x, r.etiket] = [y - h, h, y - h, OKABE[i % 12]]; a.add_patch(plt.Rectangle((x - w, y - h), 2 * w, h, color=OKABE[i % 12], lw=0, zorder=3)); a.text(x + w * 1.3 if x < len(D) - 1 or len(D) == 1 else x + w * 1.3, y - h / 2, kes(r.etiket, 26), va="center", fontsize=7.4, zorder=5, path_effects=HALE); y -= h + bos / top
        a.text(x, 1.03, d, ha="center", fontweight="bold")
    for r in l[l.agirlikli >= .1].itertuples():
        i = D.index(r.donem_1); p, q = yer.get((i, r.tema_1)), yer.get((i + 1, r.tema_2))
        if p and q:
            h = min(p[1], q[1]) * r.agirlikli; y1, y2 = p[0] + p[1] / 2, q[0] + q[1] / 2; x1, x2 = i + w, i + 1 - w; o = (x1 + x2) / 2
            a.add_patch(PathPatch(Path([(x1, y1 - h / 2), (o, y1 - h / 2), (o, y2 - h / 2), (x2, y2 - h / 2), (x2, y2 + h / 2), (o, y2 + h / 2), (o, y1 + h / 2), (x1, y1 + h / 2), (x1, y1 - h / 2)], [1, 4, 4, 4, 2, 4, 4, 4, 79]), color=p[3], alpha=.35, lw=0))
    a.set_xlim(-.2, len(D) - 1 + .75); a.set_ylim(-.02, 1.08); a.axis("off"); return f
