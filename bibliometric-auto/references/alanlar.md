# Standart alanlar

Birleşik veri şemasının sütunları ile Scopus ve WoS dışa aktarımlarının karşılığı. `tani` komutu eşlemeyi yapar ve raporlar.

| Standart alan | Şema sütunu | Scopus | WoS | Kullanıldığı analizler |
|---|---|---|---|---|
| title | `title` | Title | TI | Tümü |
| authors | `authors`, `authors_full` | Authors, Author full names | AU, AF | Yazarlar, Lotka, ortak yazarlık |
| author_ids | `author_ids_scopus`, `researcher_id_wos`, `orcid_wos` | Author(s) ID | RI, OI | Yazar ayrıştırma |
| year | `year` | Year | PY | Yıllık üretim, dönemler |
| source | `source` | Source title | SO | Kaynaklar, Bradford |
| doc_type | `doc_type` | Document Type | DT | Genel görünüm |
| language | `language` | Language of Original Document | LA | Genel görünüm, konu modeli |
| abstract | `abstract` | Abstract | AB | Konu modeli, türetilmiş terimler, kodlama |
| author_keywords | `author_keywords` | Author Keywords | DE | Kavramsal yapı |
| index_keywords | `index_keywords_scopus`, `keywords_plus_wos` | Index Keywords | ID | Kavramsal yapı (ayrı raporlanır) |
| doi / db_id | `doi`, `scopus_eid`, `wos_ut` | DOI, EID | DI, UT | Eşleştirme, iç atıf |
| cited_by | `cited_by_scopus`, `cited_by_wos_core`, `cited_by_wos_all` | Cited by | TC, Z9 | Atıf göstergeleri |
| references | `references_scopus`, `references_wos` | References | CR | Entelektüel yapı |
| affiliations | `affiliations`, `authors_with_affiliations`, `organizations_wos` | Affiliations | C1, C3 | Kurum, ülke, iş birliği |
| corresponding | `corresponding` | Correspondence Address | RP | SCP/MCP |
| subject | `wos_categories`, `research_areas` | — | WC, SC | Konu alanı dağılımı (isteğe bağlı) |
| open_access, stage | `open_access`, `stage`, `early_access_date` | Open Access, Publication Stage | OA, EA | Genel görünüm, gelecek tarihli kayıtlar |
| funding | `funding_details`, `funding_text` | Funding Details | FU, FX | Fon analizi (isteğe bağlı) |
| coverage | `source_db` | — | — | Veri tabanı kapsam karşılaştırması |

## Dışa aktarım önerileri

- **WoS:** *Plain text* ya da *Tab delimited*, içerik: *Full Record and Cited References*. Excel çıktısında `Cited References` alanı bulunmayabilir.
- **Scopus:** CSV; bütün alan grupları seçili (References, Affiliations, Author keywords, Index keywords dahil).
- Dosyayı Excel'de açıp yeniden kaydetmeyin: DOI ve kimlik alanları bozulabilir.

## Kaynakça biçimleri

- Scopus: `Soyad A.; Soyad B., Başlık, Kaynak, cilt, sayı, s. x-y, (yıl)`; kaynaklar yıl ayracından sonra gelen `; ` ile ayrılır.
- WoS: `Soyad A, yıl, KAYNAK, Vcilt, Psayfa, DOI …`; başlık içermez.
- Yazarı ya da yılı olmayan kaynak (web sayfası, rapor) ayrıştırılamaz ve sayısı bildirilir.
