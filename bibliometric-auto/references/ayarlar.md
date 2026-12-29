# Ayar dosyası

JSON. Yazılmayan alan varsayılanı alır; tanınmayan alan hata verir. Dosya yolları ayar dosyasının klasörüne göredir.

| Alan | Varsayılan | Açıklama |
|---|---|---|
| `proje` | `analiz` | Çıktı dosyalarının ön eki (boşluksuz) |
| `dil` | `tr` | Tablo, şekil ve rapor dili: `tr`, `en` |
| `arama_tarihi` | **zorunlu** | `YYYY-AA-GG` |
| `veri_kaynagi` | veriden | Notlarda geçen kaynak adı |
| `arastirma_sorulari` | `{}` | `{"AS1": ["performans"], …}`; aileler: `performans`, `entelektuel`, `sosyal`, `kavramsal`, `konuya_ozel` |
| `kayit.atif_olcusu` | `buyuk` | `buyuk` (iki veri tabanındaki sayının büyüğü), `scopus`, `wos`, `wos_tum` |
| `kayit.yazar_anahtari` | `otomatik` | `otomatik`, `kimlik`, `tam_ad`, `soyad_basharf` |
| `kayit.mukerrer` | `sor` | Yinelenen varsa: `birlestir`, `koru`. `sor` iken analiz durur |
| `kayit.dahil_disi` | `sor` | "Dahil" dışındaki satırlar: `cikar`, `koru` |
| `donemler` | otomatik | `[[null, 2022], [2023, 2024], [2025, null]]`; ardışık ve boşluksuz. Boşsa yaklaşık eşit yayınlı 3 dönem |
| `karsilastirma_yili` | son dönemin ilk yılı | İki dönemli sınamalarda ikinci dönemin ilk yılı |
| `buyume_araliklari` | ilk yıl – son tamamlanmış yıl | `[[2015, 2025]]` |
| `anahtar_kelime.duzey` | `gelismis` | `temel`: küçük harf + tekil + sözlük; `gelismis`: ek olarak yazım, ayraç ve kısaltma birleştirmeleri |
| `anahtar_kelime.esanlamlilar` | – | CSV: `label`, `replace by` |
| `anahtar_kelime.genel_terimler` | `[]` | Eşleşme kümelerinin terimlerinde gösterilmeyecek genel terimler |
| `anahtar_kelime.arama_terimleri` | – | Arama bloğu terimleri (düzenli ifade); F1 göstergelerinde ayrılır |
| `kurum_adlari` | – | JSON: `{"kurum anahtarı": "Gösterilecek ad"}` |
| `ek_kaynakca` | – | JSON: `{"record_id": {"references_scopus": "…"}}`; dışa aktarımda kaynakçası boş yayınlar için |
| `kodlama_sozlugu` | – | JSON; biçimi `kodlama_sozlugu.md` |

## `parametreler`

| Alan | Varsayılan | Açıklama |
|---|---|---|
| `tablo_satir` | 20 | Rapordaki tablo satırı (tam tablo XLSX'te) |
| `asgari_terim` | n < 200 → 3; ≤ 1.000 → 5; > 1.000 → 10 | Ağlarda asgari terim sıklığı |
| `es_kelime_dugum`, `ortak_yazarlik_dugum`, `kurum_dugum`, `ulke_dugum`, `ortak_atif_dugum` | 50, 50, 50, 40, 50 | Ağdaki düğüm sayısı |
| `ortaklik_asgari_yayin` | 2 | İş birliği ağlarına girmek için asgari yayın |
| `eslesme_asgari_ortak`, `eslesme_asgari_atif`, `eslesme_asgari_kaynakca`, `eslesme_azami_belge` | 2, 0, 5, 500 | Bibliyografik eşleşme eşikleri |
| `tarih_yazimi_dugum` | 30 | Tarih yazımındaki yayın sayısı |
| `rpys_baslangic`, `rpys_tepe_son_yil` | 1950, arama yılı − 12 | RPYS aralığı |
| `patlama_s`, `patlama_gama`, `patlama_asgari`, `patlama_baslangic` | 2, 1, 6, arama yılı − 11 | Kleinberg parametreleri |
| `cozunurluk`, `cozunurluk_adimi`, `tek_dev_kume_orani` | 1,0; 0,25; 0,8 | Leiden |
| `tematik_asgari`, `tematik_azami_terim`, `tema_asgari_terim` | `asgari_terim` − 1 (en az 3), 250, 3 | Tematik harita |
| `evrim_asgari` | dönem büyüklüğüne göre | Dönem başına asgari terim sıklığı, ör. `[3, 3, 5]` |
| `yukselen_asgari`, `q_esigi` | 5, 0,10 | Dönem sınamaları |
| `mca_terim`, `mca_k` | 50, `[3, 6]` | MCA |
| `konu_k`, `konu_terim` | `[3, 8]`, 10 | Konu modeli |
| `bosluk_terim`, `bosluk_beklenen`, `bosluk_kategori_beklenen`, `bosluk_oran` | 40, 3, 5, 0,5 | Boşluk göstergeleri |
| `sekil_bag` | 10 | Düğüm başına çizilen en güçlü bağ (hesaplamayı etkilemez) |
