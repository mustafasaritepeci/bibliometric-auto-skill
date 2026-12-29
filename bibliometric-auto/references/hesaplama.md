# Hesaplama standartları

## Formüller

- **CAGR:** ilk (t₀) ve son (t₁) tamamlanmış yıllar arasında; (N_t₁ / N_t₀)^(1/(t₁ − t₀)) − 1. Aralık `buyume_araliklari` ile verilir; arama yılı aralığa giremez.
- **Log-doğrusal büyüme:** ln(N_t) = a + b·t; g = e^b − 1; R² ile. Yayınsız yıllar logaritma alınamadığı için dışarıda kalır ve `sonuclar.json` dosyasında listelenir.
- **Yıllık ortalama atıf:** atıf / (arama yılı − yayın yılı + 1).
- **h-, g-, m-indeksi (veri seti içi):** yalnız veri setindeki yayınlarla; "yazarın h-indeksi" diye sunulmaz.
- **Kesirli sayım:** her yayın 1 / yazar sayısı kadar; tam sayımla birlikte.
- **SCP/MCP:** sorumlu (yoksa ilk) yazar ülkesine göre; MCP oranı = MCP / (SCP + MCP).
- **Uluslararası ortak yazarlık:** en az iki farklı ülkeden/bölgeden yazar içeren yayınların oranı.
- **Bradford:** kaynaklar yayın sayısına göre sıralanır, kümülatif yayın üç eşit parçaya bölünür; sınırdaki kaynak önceki bölgeye yazılır.
- **Lotka:** log-log en küçük karelerle β̂; β = 2 beklentisine karşı Kolmogorov–Smirnov sınaması (α = 0,01; kritik değer 1,63/√N). Üretkenlik düzeyi azsa tahmin yazar ayrıştırma kuralına duyarlıdır; soyadı + baş harf eşleştirmesiyle ikinci tahmin verilir.
- **Kaynak anahtarı:** ilk yazarın soyadı | baş harfi | yıl | cilt. Cildi eksik kayıt, aynı yazar ve yılda tek cilt varsa ona bağlanır. Yayın içinde yinelenen anahtar bir kez sayılır.
- **Veri seti içi atıf:** Scopus kaynağında başlığın ilk 8 sözcüğü + yıl ± 1; WoS kaynağında DOI ya da soyadı + yıl + cilt + sayfa.
- **Birliktelik gücü:** s_ij = 2m · c_ij / (w_i · w_j); w_i = i'nin toplam bağ gücü, m = toplam bağ gücünün yarısı (van Eck ve Waltman, 2009).
- **Yerleşim:** VOS haritalama, çekim = 2, itme = 1 (van Eck ve Waltman, 2010). Eksenlerin yönü anlam taşımaz.
- **Kümeleme:** Leiden (RBConfiguration); modülerlik, algoritmanın kullandığı ağırlıklı ağda hesaplanır. Düğümlerin %80'inden fazlası tek kümede toplanırsa çözünürlük 0,25 adımlarla artırılır ve kullanılan değer nota yazılır.
- **Callon:** e_ij = c_ij² / (c_i · c_j); merkezilik = 10 Σ e_ij (tema dışı bağlar); yoğunluk = 100 Σ e_ij (tema içi bağlar) / terim sayısı; bölgeler medyana göre (Cobo vd., 2011).
- **Tematik evrim:** kapsama = ortak terim / küçük temanın terim sayısı; ağırlıklı kapsama = ortak terimlerin iki dönemdeki küçük sıklıklarının toplamı / küçük temanın toplam sıklığı.
- **Yükselen/azalan terimler ve kategoriler:** Fisher kesin testi + Benjamini–Hochberg. Payda önce bütün yayınlar, sonra yalnız terimi ya da kategorisi olan yayınlardır.
- **RPYS:** atıf yapılan kaynak sayısının beş yıllık medyandan sapması; tepeler arama yılından 12 yıl öncesine kadar aranır (`rpys_tepe_son_yil`).
- **Patlama:** iki durumlu Kleinberg algoritması, yıllık yığınlar.
- **MCA:** en sık 50 terim, var/yok kodlaması; Benzécri düzeltmesi; k-ortalamalar, k = 3–6 arasında en yüksek siluet.
- **Konu modeli:** TF-IDF + NMF; k = 3–8 arasında en yüksek NPMI tutarlılığı. Yalnız İngilizce özetlerle çalışır.
- **Lift:** n_ab · N / (n_a · n_b).

## Asgari koşullar

`plan` komutu bu koşulları denetler; karşılanmayan analiz yapılmaz ve gerekçesi rapora yazılır. 30'dan az yayında yalnız tanımlayıcı analizler yapılır.

## Başka yazılımlarda karşılıkları

| Bu beceri | VOSviewer | bibliometrix (R) |
|---|---|---|
| Birliktelik gücü | Normalization: Association strength | `networkPlot(normalize = "association")` |
| Leiden, çözünürlük 1,0 | Clustering resolution 1.00 (VOSviewer kendi algoritmasını kullanır; kümeler birebir aynı olmaz) | `cluster = "leiden"` |
| Çekim 2, itme 1 | Attraction 2, Repulsion 1 | – |
| Tam sayım | Counting method: Full counting | varsayılan |
| Eş anlamlılar | Thesaurus file (`vosviewer/thesaurus.txt`) | `synonyms` bağımsız değişkeni |
| Tematik harita | – | `thematicMap(n, minfreq)` |

`vosviewer/` klasöründeki `*_map.txt` ve `*_network.txt` dosyaları VOSviewer'da *Open a map* ile açılır.

## Dayanak

Callon vd. (1991); Cobo vd. (2011); Kleinberg (2003); Marx vd. (2014); Pao (1985); Traag vd. (2019); van Eck ve Waltman (2009, 2010). Bu dosya yöntem tanımıdır; kullanıcının metnine bu kaynakları ancak kendisi doğruladıysa ekle.
