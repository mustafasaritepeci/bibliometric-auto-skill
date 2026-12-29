#!/usr/bin/env python3
"""ag.py - birliktelik matrisi, normalleştirme, Leiden kümeleme, VOS yerleşimi, Callon ölçüleri."""
import collections, itertools
import numpy as np
import igraph as ig
import leidenalg as la

from ortak import TOHUM


def birliktelik(listeler, ogeler):
    """Her listede birlikte bulunan öğeleri sayar. Dönüş: görülme vektörü, birliktelik matrisi."""
    d = {t: i for i, t in enumerate(ogeler)}; n = len(ogeler)
    C = np.zeros((n, n)); g = np.zeros(n)
    for l in listeler:
        ids = sorted({d[t] for t in l if t in d})
        for i in ids: g[i] += 1
        for a, b in itertools.combinations(ids, 2):
            C[a, b] += 1; C[b, a] += 1
    return g, C


def birliktelik_gucu(C):
    """Association strength (van Eck ve Waltman, 2009): s_ij = 2m·c_ij / (w_i·w_j)."""
    w = C.sum(1); m = C.sum() / 2
    with np.errstate(divide="ignore", invalid="ignore"):
        S = np.where(C > 0, 2 * m * C / np.outer(w, w), 0.0)
    S[~np.isfinite(S)] = 0; np.fill_diagonal(S, 0)
    return S


def _graf(S):
    n = S.shape[0]; bag = [(i, j) for i in range(n) for j in range(i + 1, n) if S[i, j] > 0]
    g = ig.Graph(n=n, edges=bag); g.es["weight"] = [float(S[i, j]) for i, j in bag]
    return g


def _sirala(uyelik):
    """Kümeleri büyüklüğe göre 1'den başlayarak numaralar."""
    yeni = {c: i + 1 for i, (c, _) in enumerate(collections.Counter(uyelik).most_common())}
    return np.array([yeni[c] for c in uyelik])


def leiden(S, cozunurluk=1.0, tohum=TOHUM):
    """Dönüş: küme numaraları, ağırlıklı modülerlik."""
    g = _graf(S)
    p = la.find_partition(g, la.RBConfigurationVertexPartition, weights="weight", resolution_parameter=cozunurluk, seed=tohum, n_iterations=-1)
    return _sirala(np.array(p.membership)), (g.modularity(p.membership, weights="weight") if g.ecount() else 0.0)


def louvain(S):
    import random
    random.seed(TOHUM); ig.set_random_number_generator(random)
    g = _graf(S); p = g.community_multilevel(weights="weight")
    return _sirala(np.array(p.membership)), g.modularity(p.membership, weights="weight") if g.ecount() else 0.0


def kumele(S, P):
    """Leiden; düğümlerin büyük bölümü tek kümede toplanırsa çözünürlük kademeli artırılır. Dönüş: kümeler, modülerlik, çözünürlük."""
    c = P["cozunurluk"]; k, m = leiden(S, c)
    while len(k) >= 10 and (k == 1).mean() > P["tek_dev_kume_orani"] and c < P["cozunurluk"] + 4 * P["cozunurluk_adimi"]:
        c = round(c + P["cozunurluk_adimi"], 4); k, m = leiden(S, c)
    return k, m, c


def yerlesim(S, baslangic=8, tohum=TOHUM):
    """VOS haritalama (van Eck ve Waltman, 2010): çekim = 2, itme = 1; en iyi başlangıç seçilir."""
    from scipy.optimize import minimize
    n = S.shape[0]
    if n == 1: return np.zeros((1, 2))
    rng = np.random.default_rng(tohum); Sm = S / S[np.triu_indices(n, 1)].mean() + 1e-3
    np.fill_diagonal(Sm, 0)

    def f(z):
        X = z.reshape(n, 2); D = X[:, None, :] - X[None, :, :]; d = np.sqrt((D ** 2).sum(-1) + 1e-12)
        return 0.5 * (Sm * d ** 2).sum() - 0.5 * d.sum(), (2 * Sm[:, :, None] * D - D / d[:, :, None]).sum(1).ravel()
    iyi, v = None, np.inf
    for _ in range(baslangic):
        r = minimize(f, rng.normal(size=n * 2), jac=True, method="L-BFGS-B", options={"maxiter": 3000})
        if r.fun < v: iyi, v = r.x.reshape(n, 2), r.fun
    X = iyi - iyi.mean(0); X = X @ np.linalg.svd(X, full_matrices=False)[2].T
    return X / np.abs(X).max()


def bilesen_yerlesimi(C, sutun_orani=1.5):
    """Çok bileşenli ağ: her bileşen kendi içinde yerleştirilir, bileşenler büyükten küçüğe satırlara dizilir."""
    import networkx as nx
    G = nx.from_numpy_array((C > 0).astype(int)); B = sorted((sorted(b) for b in nx.connected_components(G)), key=lambda b: (-len(b), b[0])); X = np.zeros((len(C), 2)); K = []
    for b in B:
        r = .55 * np.sqrt(len(b)); q = nx.kamada_kawai_layout(G.subgraph(b)) if len(b) > 2 else {b[0]: (-1, 0), b[-1]: (1, 0)} if len(b) == 2 else {b[0]: (0, 0)}
        Y = np.array([q[i] for i in b], float); Y -= (Y.max(0) + Y.min(0)) / 2; Y *= r / max(np.abs(Y).max(), 1e-9); K.append((b, Y, r + .55))
    en = max(np.sqrt(sum((2 * r) ** 2 for *_, r in K) * sutun_orani), 2 * K[0][2]); x = y = 0; satir = K[0][2]
    for b, Y, r in K:
        if x + 2 * r > en + 1e-9: y -= 2 * satir; x = 0; satir = r
        X[b] = Y + [x + r, y - satir]; x += 2 * r
    return X


def callon(C, g, kume):
    """Merkezilik = 10·Σ e_ij (dış), yoğunluk = 100·Σ e_ij (iç) / n; e_ij = c_ij² / (c_i·c_j)."""
    with np.errstate(divide="ignore", invalid="ignore"):
        E = np.where(C > 0, C ** 2 / np.outer(g, g), 0.0)
    np.fill_diagonal(E, 0); son = {}
    for k in sorted(set(kume)):
        ic, dis = np.where(kume == k)[0], np.where(kume != k)[0]
        son[k] = (10 * E[np.ix_(ic, dis)].sum(), 100 * E[np.ix_(ic, ic)].sum() / 2 / len(ic))
    return son


def dugum_olculeri(C):
    """Aradalık ve yakınlık (uzaklık = 1 / bağ gücü)."""
    import networkx as nx
    G = nx.Graph(); n = len(C); G.add_nodes_from(range(n))
    G.add_edges_from((i, j, {"d": 1 / C[i, j]}) for i in range(n) for j in range(i + 1, n) if C[i, j] > 0)
    a = nx.betweenness_centrality(G, weight="d", normalized=True); y = nx.closeness_centrality(G, distance="d")
    return [a[i] for i in range(n)], [y[i] for i in range(n)]


def ozet(C):
    import networkx as nx
    G = nx.from_numpy_array((C > 0).astype(int)); b = sorted((len(x) for x in nx.connected_components(G)), reverse=True)
    return {"dugum": len(C), "bag": G.number_of_edges(), "yogunluk": round(nx.density(G), 4) if len(C) > 1 else 0,
            "bilesen": len(b), "en_buyuk_bilesen": b[0] if b else 0, "bagsiz": sum(x == 1 for x in b)}


def bagli_alt_kume(C, sira, n):
    """Verilen sırayla en çok n düğüm seçer; seçilen alt ağda bağı olmayan düğüm kalmaz."""
    haric = set(); sira = [i for i in sira if C[i].sum() > 0]
    while True:
        s = [i for i in sira if i not in haric][:n]
        yalniz = {s[k] for k in range(len(s)) if C[np.ix_(s, s)][k].sum() == 0}
        if not yalniz: return s
        haric |= yalniz
