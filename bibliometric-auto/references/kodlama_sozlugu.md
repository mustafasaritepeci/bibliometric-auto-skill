# Kodlama sözlüğü

Boyut → kategori → düzenli ifade. Desenler başlık + özet + yazar anahtar kelimelerinde aranır; bir yayın birden çok kategoriye girebilir.

```json
{"boyutlar": [
  {"kod": "OR", "ad": {"tr": "Öğrenme ortamı", "en": "Learning environment"},
   "kategoriler": [
     {"ad": {"tr": "Ters yüz", "en": "Flipped"}, "desen": "flipped|inverted (classroom|learning)"},
     {"ad": {"tr": "Genel", "en": "General"}, "desen": "blended|hybrid", "yalniz_diger_yoksa": true}],
   "kalan": {"tr": "Belirtilmemiş", "en": "Unspecified"}},
  {"kod": "YN", "ad": "Yöntem",
   "kategoriler": [{"ad": "Derleme", "desen": "systematic review|meta-?analysis", "belge_turu": ["Review"]}]}],
 "eslesmeler": [["OR", "YN"]]}
```

| Alan | Açıklama |
|---|---|
| `kod` | Kısa boyut kodu; alt küme ifadesinde ve temiz veri sütunlarında kullanılır |
| `ad` | Metin ya da `{"tr": …, "en": …}` |
| `desen` | Küçük harfe çevrilmiş metinde aranan düzenli ifade |
| `desen_harf_duyarli` | Özgün metinde büyük/küçük harfe duyarlı ek desen (ör. `\\bITSs?\\b`) |
| `belge_turu` | Bu türdeki yayınlar desenden bağımsız kategoriye girer |
| `yalniz_diger_yoksa` | Aynı boyutta başka kategori yoksa verilir (genel kategori) |
| `kalan` | Hiçbir kategoriye girmeyen yayınların etiketi |
| `eslesmeler` | Çapraz tablolar; satır boyutu, sütun boyutu |

## Desen yazımı

- Kısa sözcüklere sözcük sınırı koy: `\\bart (education|course)`; `art education` deseni "sm**art education**" ile de eşleşir.
- Yöntem kategorilerinde bildirim fiilini nesnesiyle ara: `this study presents` hemen her özette geçer.
- Her kategori için rastgele 10 eşleşmeyi ve eşleşmesi beklenen 5 yayını okuyarak dene; desenleri sonuçlara değil tanıma göre düzelt.
- Sözlüğü kesinleştirdikten sonra `kodlama_dogrula.py` ile insan kodlamasına karşı sına. Sınamadan sonra değiştirilen sözlük yeni bir örneklemle yeniden sınanır.
