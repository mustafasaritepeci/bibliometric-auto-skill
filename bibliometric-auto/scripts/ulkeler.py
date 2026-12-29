#!/usr/bin/env python3
"""ulkeler.py - ülke/bölge adlarının uyumlaştırılması ve Dünya Bankası bölgeleri.

Hong Kong, Makao ve Tayvan ayrı raporlanır. Listede olmayan ad ülke sayılmaz, 'çözülemeyen adres' olarak bildirilir.
"""
import re
from unidecode import unidecode

BOLGE_AD = {"EAP": ("Doğu Asya ve Pasifik", "East Asia & Pacific"), "ECA": ("Avrupa ve Orta Asya", "Europe & Central Asia"),
            "NAC": ("Kuzey Amerika", "North America"), "MNA": ("Orta Doğu ve Kuzey Afrika", "Middle East & North Africa"),
            "SAS": ("Güney Asya", "South Asia"), "LCN": ("Latin Amerika ve Karayipler", "Latin America & Caribbean"),
            "SSF": ("Sahra Altı Afrika", "Sub-Saharan Africa")}
_B = {
 "EAP": "Australia|Brunei|Cambodia|China|Fiji|Hong Kong|Indonesia|Japan|Laos|Macao|Malaysia|Mongolia|Myanmar|New Zealand|North Korea|Papua New Guinea|Philippines|Samoa|Singapore|Solomon Islands|South Korea|Taiwan|Thailand|Timor-Leste|Tonga|Vanuatu|Vietnam",
 "ECA": "Albania|Andorra|Armenia|Austria|Azerbaijan|Belarus|Belgium|Bosnia and Herzegovina|Bulgaria|Croatia|Cyprus|Czechia|Denmark|Estonia|Faroe Islands|Finland|France|Georgia|Germany|Gibraltar|Greece|Greenland|Hungary|Iceland|Ireland|Italy|Kazakhstan|Kosovo|Kyrgyzstan|Latvia|Liechtenstein|Lithuania|Luxembourg|Moldova|Monaco|Montenegro|Netherlands|North Macedonia|Norway|Poland|Portugal|Romania|Russia|San Marino|Serbia|Slovakia|Slovenia|Spain|Sweden|Switzerland|Tajikistan|Turkmenistan|Türkiye|Ukraine|United Kingdom|Uzbekistan",
 "NAC": "Bermuda|Canada|USA",
 "MNA": "Algeria|Bahrain|Djibouti|Egypt|Iran|Iraq|Israel|Jordan|Kuwait|Lebanon|Libya|Malta|Morocco|Oman|Palestine|Qatar|Saudi Arabia|Syria|Tunisia|United Arab Emirates|Yemen",
 "SAS": "Afghanistan|Bangladesh|Bhutan|India|Maldives|Nepal|Pakistan|Sri Lanka",
 "LCN": "Argentina|Bahamas|Barbados|Belize|Bolivia|Brazil|Chile|Colombia|Costa Rica|Cuba|Dominican Republic|Ecuador|El Salvador|Grenada|Guatemala|Guyana|Haiti|Honduras|Jamaica|Mexico|Nicaragua|Panama|Paraguay|Peru|Puerto Rico|Suriname|Trinidad and Tobago|Uruguay|Venezuela",
 "SSF": "Angola|Benin|Botswana|Burkina Faso|Burundi|Cameroon|Cape Verde|Central African Republic|Chad|Comoros|Congo|Côte d'Ivoire|Democratic Republic of the Congo|Equatorial Guinea|Eritrea|Eswatini|Ethiopia|Gabon|Gambia|Ghana|Guinea|Guinea-Bissau|Kenya|Lesotho|Liberia|Madagascar|Malawi|Mali|Mauritania|Mauritius|Mozambique|Namibia|Niger|Nigeria|Rwanda|Senegal|Seychelles|Sierra Leone|Somalia|South Africa|South Sudan|Sudan|Tanzania|Togo|Uganda|Zambia|Zimbabwe",
}
BOLGE = {u: b for b, s in _B.items() for u in s.split("|")}
_ES = {"China": "peoples r china|pr china|p r china|people's republic of china|mainland china", "USA": "united states|united states of america|u s a|us",
       "United Kingdom": "england|scotland|wales|north ireland|northern ireland|uk|great britain", "Türkiye": "turkey", "South Korea": "korea|republic of korea|korea republic of|korea south",
       "North Korea": "dem peoples r korea|democratic people's republic of korea", "United Arab Emirates": "u arab emirates|uae", "Russia": "russian federation", "Vietnam": "viet nam",
       "Bosnia and Herzegovina": "bosnia & herceg|bosnia herceg|bosnia-herzegovina", "Macao": "macau", "Hong Kong": "hongkong", "Czechia": "czech republic", "Palestine": "state of palestine|palestinian territory|palestinian territories",
       "Iran": "islamic republic of iran|iran islamic republic of", "Syria": "syrian arab republic", "Brunei": "brunei darussalam", "Laos": "lao people's democratic republic|lao pdr", "Moldova": "republic of moldova",
       "North Macedonia": "macedonia|republic of north macedonia", "Tanzania": "united republic of tanzania", "Côte d'Ivoire": "cote ivoire|cote d'ivoire|ivory coast", "Eswatini": "swaziland", "Netherlands": "the netherlands|holland",
       "Democratic Republic of the Congo": "dem rep congo|dr congo|congo democratic republic of the|democratic republic congo", "Congo": "rep congo|republic of the congo", "Venezuela": "bolivarian republic of venezuela", "Bolivia": "plurinational state of bolivia",
       "Cape Verde": "cabo verde", "Timor-Leste": "timor leste|east timor", "Trinidad and Tobago": "trinid & tobago|trinidad tobago", "Kyrgyzstan": "kyrgyz republic", "Slovakia": "slovak republic", "Philippines": "the philippines", "Gambia": "the gambia",
       "Dominican Republic": "dominican rep", "Central African Republic": "cent afr republ", "Saudi Arabia": "kingdom of saudi arabia", "Myanmar": "burma", "Guinea-Bissau": "guinea bissau", "Taiwan": "taiwan r o c|taiwan roc"}
AD = {unidecode(u).lower(): u for u in BOLGE}
AD.update({e: u for u, s in _ES.items() for e in s.split("|")})


def _n(s):
    return re.sub(r"\s+", " ", re.sub(r"[\d\-]+", "" if re.search(r"\d", s) else "-", unidecode(s).lower().replace(".", " "))).strip(" -")


def ulke(adres):
    """Adresin son bölümünden, bulunamazsa sondan başa doğru ilk tanınan bölümden ülke/bölge adı; yoksa None."""
    adres = adres.strip().rstrip("."); par = adres.split(",")
    if re.search(r"\busa$", unidecode(par[-1]).lower().strip()): return "USA"
    u = next((AD[x] for x in map(_n, reversed(par)) if x in AD), None)
    if u == "China":                                   # WoS: '..., Hong Kong, Peoples R China'
        if re.search(r"hong\s?kong", adres, re.I): return "Hong Kong"
        if re.search(r"\bmaca[ou]\b", adres, re.I): return "Macao"
    return u


def bolge(u):
    return BOLGE.get(u)
