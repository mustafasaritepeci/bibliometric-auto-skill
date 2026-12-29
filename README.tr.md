# bibliometric-auto

**Bibliyometrik analiz ve bilim haritalama için bir yapay zekâ becerisi.** [English](README.md)

`bibliometric-auto`, elemesi tamamlanmış bir veri setinden ya da ham Scopus ve Web of Science dosyalarından numaralı, başlıklı ve notlu tablo ve şekiller üretir. Hesapları Python betikleri yapar. Model analizi sizinle birlikte kurar, betikleri çalıştırır, çıktıyı denetler ve yorum katmadan gözlemleri aktarır.

Beceri şu çalışma kapsamında geliştirilmiştir:

> Sarıtepeci, M. (2026). Mapping research on artificial intelligence in blended learning: A bibliometric analysis. *Instructional Technology and Lifelong Learning, 7*, 108–152. https://doi.org/10.52911/itall.2098703

Eleme becerisi [`include-exclude`](https://github.com/mustafasaritepeci/include-exclude-skill) tarafından üretilen veri dosyasını doğrudan okur.

## Ne yapar?

| Bölüm | Analizler |
|---|---|
| Genel görünüm | Zaman aralığı, yayın, kaynak, yazar, atıf, belge türü, veri tabanı kapsamı |
| Performans | Yıllık üretim ve büyüme, yıllara göre atıf, kaynaklar ve Bradford, yazarlar ve Lotka, kurumlar, ülkeler/bölgeler (SCP/MCP), en çok atıf alan yayınlar |
| Entelektüel yapı | En çok atıf yapılan kaynaklar, ortak atıf, bibliyografik eşleşme, tarih yazımı, RPYS, patlamalar |
| Sosyal yapı | Yazar, kurum ve ülke/bölge iş birliği ağları |
| Kavramsal yapı | Terim sıklığı, eş kelime ağı, tematik harita, trend terimleri, tematik evrim, yükselen/azalan terimler, MCA, konu modeli |
| Konuya özel | Sözlükle kodlama, lift değerli çapraz tablolar, dönem karşılaştırması, sözlüğün kodlayıcılarla doğrulanması |
| Boşluk göstergeleri ve duyarlılık | Az temsil edilen terim ve kategori çiftleri, temalar, bölgeler; kümelerin kararlılığı |

Çıktılar: Word raporu, bütün tabloları içeren Excel dosyası, PNG şekiller (300 dpi), temiz veri, VOSviewer dosyaları, bütün gösterge ve ayarların kaydı.

Süreç üç kontrol noktasında durur: veri kararları, analiz planı, bulgular. Verinin desteklemediği analiz yapılmaz, gerekçesi yazılır.

## Kurulum

Beceri bir yönerge dosyasından (`SKILL.md`), başvuru belgelerinden ve Python betiklerinden oluşur. ChatGPT, Claude, Gemini ve dosya okuyup kod çalıştırabilen diğer dil modellerinde kullanılabilir.

1. [Son sürümden](../../releases/latest) `bibliometric-auto.skill` dosyasını indirin. Dosya bir ZIP arşividir; platformunuz `.zip` isterse uzantısını değiştirin.
2. Platform beceri (skill) yüklemeyi destekliyorsa dosyayı beceri olarak yükleyin. Desteklemiyorsa dosyayı sohbete ekleyin ve modelden `SKILL.md` içindeki yönergeleri izlemesini isteyin.

Kod çalıştırma açık olmalıdır. Gerekli Python paketleri `bibliometric-auto/requirements.txt` dosyasındadır. Betikler tek başına da çalıştırılabilir (Python 3.9+).

## Kullanım

> bibliometric-auto becerisini kullan. Ekteki dosya nihai veri setim, arama tarihi [tarih]. Araştırma sorularım aşağıda. Önce veri tanıma raporunu göster.

Yalnız arama tarihi zorunludur; diğer ayarların varsayılanı vardır ([ayarlar](bibliometric-auto/references/ayarlar.md)).

WoS kayıtlarını *Plain text – Full Record and Cited References*, Scopus kayıtlarını bütün alanlarıyla CSV olarak indirin. Kaynakça alanı yoksa entelektüel yapı analizleri yapılamaz.

## Lisans

MIT ([LICENSE](LICENSE)).
