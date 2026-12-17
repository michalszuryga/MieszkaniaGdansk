# Analiza inwestycji deweloperskich – 2026-12-17

Jednorazowa analiza z czatu „Recenzja”. Dane: lokalna baza `dane/mieszkania.db` (ostatni przebieg 17.12),
`dane/raport.json`, strony deweloperów i deweloperuch.pl (17.12). Wszystko sprawdził niezależny agent
(weryfikacja), a liczby pokoi porównano ze stronami deweloperów. Ceny to **ceny lokali**. Koszt całkowity
= cena + wykończenie ok. 1600 zł/m², tak jak w aplikacji. Odległości: „pieszo” = trasa OSM z raportu,
„prosto” = linia prosta (pieszo zwykle o 20–40% więcej).

## Ważne zastrzeżenia (lekcje z tej analizy)

1. **Liczba pokoi z deweloperuch.pl jest niewiarygodna.** Zaniża ją o 1 (Robyg, Euro Styl, Spravia, Domesta)
   albo raz zaniża, a raz podaje dobrze (Atal, Inpro). Nasza baza (`app/pokoje.json`) zgadzała się
   z deweloperami w 100% sprawdzonych lokali: Zaspa Wysoko 173/173, GreenLine 66/66. Przed obejrzeniem
   zawsze sprawdzić rzut na stronie dewelopera. Szczegóły: `docs/RECENZJA-2026-12.md`, punkt K7.
2. **Trasy piesze z OSM bywają zawyżone ok. 2×.** Zaspa Wysoko: SKM 624 m pieszo, 287 m prosto,
   trojmiasto.pl podaje ok. 150 m. Punkt K8 w recenzji.
3. Osiedle Warszawska ma tramwaj ok. 160–210 m od budynków. Pierwsza wersja analizy błędnie wrzuciła je
   do „peryferii z planowaną PKM”.
4. „% sprzedanych” liczony z `investments.total` to przybliżenie. Zaspa Wysoko ma w bazie 248 lokali,
   a portale podają 288. Przy Zamojskiej Vicie liczba wszystkich lokali równa się liczbie wolnych,
   więc „0% sprzedanych” nic nie znaczy.

## Obniżki cen (śledzone inwestycje)

Od 17.09 we wszystkich inwestycjach razem: ok. 52 obniżki i ok. 120 podwyżek. **Szerokich spadków brak.**

| Inwestycja | Co się działo | Trwałe? |
|---|---|---|
| Zaspa Wysoko | 10.12: −4% na 3 lokalach (A2_149 671→644 tys., A1_13 696→668 tys.), były też 2 podwyżki | tak |
| Żywiecka Vita (Wrzeszcz) | 18.09, 29.11, 9.12: 10 lokali, do −5,4%, 2 wróciły | w większości tak |
| Zamojska Vita | 10.12: −1,3…−2,2% na 4 lokalach (parter, 835 tys., 1,26 mln, 1,29 mln), nic w budżecie | tak |
| Osiedle Pastelowe VI | 17.34: 765→710 tys. (−7,2%) | tak |
| Osiedle Pastelowe V | 8.11 promocja −5…−8%; większość wróciła, 14.38 (652→616,5 tys.) nie wróciło | częściowo |
| Kusocińskiego bud. B | 22.11 (Black Friday): 9 lokali −1,8…−7,1%, wszystkie wróciły | nie, promocja |
| 3 lipy | ceny „pływają”; 24.10 trwałe −6…−7% na lokalach < 38 m² lub na wysokich piętrach | częściowo |
| Wzgórze Oruni | 3.11: 10 lokali ok. −0,3%; jedno −6,5%, które wróciło | kosmetyka |
| Srebrniki VII | B41: 810→780 tys. (−3,7%) | tak |
| Murapol Stoczniova bud. 2 | 3.12: −20…−24% na 10 lokalach; historia od 15.11, apartamenty inwestycyjne (ceny netto) | niejasne |
| GreenLine, Rakoczego 17, Platynowe, Warszawska | bez obniżek, ceny rosną (GreenLine 104 podwyżki w historii, Platynowe +4,5% w rok) | — |

## Kandydaci ze śledzonych inwestycji (2 pokoje, od 38 m², od 1. piętra)

Liczba pokoi z naszej bazy; w Zaspie Wysoko i GreenLine potwierdzona u dewelopera, w pozostałych
niesprawdzona.

**Blisko tramwaju lub SKM:**

| Inwestycja | Lokal | Cena / koszt | Dojazd | Oddanie | Uwagi |
|---|---|---|---|---|---|
| Osiedle Warszawska IV (Euro Styl, ul. Warszawska) | [A39](https://deweloperuch.pl/ceny-ofertowe/gdansk/deweloperzy/euro-styl/osiedle-warszawska-etap-iv-gdansk#lokal-A39) 38,4 m², p. 1 | 571 / 633 tys. | tramwaj Częstochowska 207 m pieszo | 11/2027 | 12 lokali z kosztem ≤ 720 tys.; 37% sprzedane; ceny bez zmian od 08/2026 |
| Zamojska Vita (Develia, ul. Zamojska) | C.0.15 / C.1.02 40,5 m², p. 1 | 600 / 665 tys. | tramwaj Płocka 710 m pieszo | 12/2028 | 19 lokali ≤ 720 tys. |
| GreenLine (Domesta, Rakoczego 1, Piecki-Migowo) | [B.2.5](https://deweloperuch.pl/ceny-ofertowe/gdansk/deweloperzy/domesta/greenline-gdansk#lokal-B.2.5) 41,3 m², p. 1 | 628 / 694 tys. | tramwaj Kolumba 358 m, PKM Brętowo 391 m | 12/2027 | siłownia; 42% sprzedane; ceny rosną |
| Kusocińskiego bud. B (Unidevelopment) | F/95 41,4 m², p. 1; [F/92](https://deweloperuch.pl/ceny-ofertowe/gdansk/deweloperzy/unidevelopment/kusocinskiego-budynek-b#lokal-F/92) 46 m² | 645 / 711 tys.; 661 / 734 tys. | tramwaj Budapesztańska 265 m | 12/2027 | „balance room” bez sprzętu; promocje sezonowe |
| Rakoczego 17 (YIT) | [A.3.3](https://deweloperuch.pl/ceny-ofertowe/gdansk/deweloperzy/yit-development/rakoczego-17-gdansk#lokal-A.3.3) 43,3 m², p. 2 | 668 / 737 tys. | tramwaj Warneńska 180 m | 02/2027 | najwcześniejsze oddanie; 8 podwyżek od 17.09 |
| Zaspa Wysoko (Spravia, Dolny Taras) | [A2_149](https://deweloperuch.pl/ceny-ofertowe/gdansk/deweloperzy/spravia/zaspa-wysoko-gdansk#lokal-A2_149) 38,1 m², p. 1 | 644 / 705 tys. | SKM Zaspa ok. 290 m prosto, tramwaj ok. 440 m prosto | IV kw. 2028 – II kw. 2029 | świeża obniżka −4%; wolna sprzedaż |
| 3 lipy (Suchanino) | [A.02.11](https://deweloperuch.pl/ceny-ofertowe/gdansk/deweloperzy/tree-development-group/3-lipy#lokal-A.02.11) 46,1 m², p. 2 | 661 / 735 tys. | tramwaj Belgradzka ok. 380–620 m | 06/2026 (gotowe?) | zostały 2 takie lokale |
| Osiedle Platynowe (Budlex) | A.21 38,2 m², p. 1 | 580 / 641 tys. | tramwaj 814 m pieszo, PKM (plan.) 735 m | 05/2027 | siłownia; liczba pokoi nieznana; ceny +4,5% w rok |
| Żywiecka Vita (Develia, Wrzeszcz) | B.1.3 42,5 m², p. 1 | 799 / 867 tys. | tramwaj Mickiewicza ok. 230 m prosto | 06/2028 | ponad budżet; obserwować obniżki |

**Tramwaj dalej, za to PKM lub kolej blisko** (tańsze i większe, „do mocnego zastanowienia”):

| Inwestycja | Lokal | Cena | Dojazd |
|---|---|---|---|
| Madalińskiego | M19 41,9 m², p. 3 | 609 tys. | PKM Chełm (plan.) 128 m, tramwaj Chełm Witosa 1,16 km pieszo |
| Wzgórze Oruni (Atal, ul. Emilii Hoene) | B.1.06 41,9 m², p. 1 | 601 tys. | PKM (plan.) 505 m, stacja Gdańsk Orunia ok. 570 m prosto (rzadkie pociągi), tramwaj 1,8 km |
| Quercus bud. C | C.68.C 39,1 m², p. 1 | 518 tys. | PKM Łostowice (plan.) 580 m, tramwaj 2,2 km |
| Dualis II | B10 44,2 m², p. 1 | 535 tys. | PKM (plan.) 1,1 km, tramwaj 2,5 km |
| Skandinavia (gotowa, 2022) | E.4.39 52,3 m², 3 pok., p. 4 | 597 tys. | PKM (plan.) 376 m; ceny niezmienione od 09/2025 |
| Osiedle Pastelowe V / VI | 14.38 52,7 m²; 16.15 54,7 m² | 616 / 619 tys. | PKM Maćkowy (plan.) 1,1 km, tramwaj 1,7 km |

## Nowe inwestycje (jeszcze nieśledzone)

Liczba pokoi i ceny **ze stron deweloperów** (17.12). Kryterium jak wyżej.

| Inwestycja | Najtańsze pasujące | ≤ 700 tys. | ≤ 800 tys. | Dojazd (prosto) | Uwagi |
|---|---|---|---|---|---|
| **Leśna Góra** (Euro Styl, Brętowo) | [B1.10](https://www.eurostyl.com.pl/pl-pl/trojmiasto/mieszkanie?id=lesna%20gora_1_1_b1_mk_10) 40,44 m², „2 pokoje z aneksem”, p. 1, 657 150 zł; B1.21 660 790 zł; B1.30 675 348 zł | 8 | 14 | PKM Niedźwiednik ok. 790 m | oddanie II kw. 2027; w 07–08/2026 promocja do 604 578 zł. Najciekawsze nowe znalezisko |
| **Murapol Panorama** (ul. Czerska, Orunia Górna) | 1.A.1.07 39,9 m², p. 1, ok. 562 tys. (14 080 zł/m²); 1.A.2.01 48,94 m², 3 pok., ok. 648 tys. | 8 | 12 | stacja Lipce ok. 1,06 km, tramwaj ok. 2,5 km | oddanie II kw. 2028; promocja „bez wkładu własnego” ok. −24% na 10 lokalach; Murapol liczy dużo pokoi na małym metrażu |
| **Osiedle Przyjemne IV** (Atal, ul. Flisykowskiego, Jasień) | 7.2.13 58,59 m², **3 pok.**, p. 1, 659 916 zł; 7.3.13 660 700 zł | 2 | 5 | tramwaj Lawendowe Wzgórze ok. 600 m | jedyne 2-pokojowe (9.2.11, 49,47 m², 577 572 zł) wstępnie zarezerwowane; Przyjemne II i III: wolne tylko parter |
| **Pas Startowy** (Robyg, al. Jana Pawła II, Zaspa) | bud. C: C.1M16 39,59 m², p. 1, 700 743 zł; C.1M17 702 264 zł; bud. A/B: A.1M04 38,9 m², 742 212 zł | 0 | 14 | tramwaj ok. 330 m, SKM Zaspa ok. 540 m | Dolny Taras; I kw. 2028; miejsce w hali ok. 50–59 tys. |
| **Zaspa Wygodnie** (Spravia, Zaspa) | B.207 40,09 m², p. 1, 725 629 zł | 0 | 1 | SKM ok. 410 m, tramwaj ok. 470 m | zostało 14 wolnych lokali |
| **City Park G/H** (Inpro, Zaspa-Rozstaje) | G.1.6.5 44,62 m², p. 6, 819 223 zł; H.1.3.9 47,55 m², p. 3, 821 664 zł | 0 | 0 | tramwaj Jana Pawła II ok. 100 m | III kw. 2026 (gotowe?); od startu −10…−17%; niższe piętra wyprzedane |
| Zaspa Wysoko – nowe wieże (Spravia) | 2 budynki po 17 pięter, 288 lokali | — | — | jw. | II kw. 2029; od 16 400 zł/m²; hala garażowa; nowy etap śledzonej inwestycji |
| Museo (GH Development, Śródmieście) | od 832 tys. | 0 | 0 | tramwaj i SKM ok. 400 m | **apartamenty usługowe z VAT 23%**, nie mieszkania – odpada |
| Aalto (Spravia, Wrzeszcz Górny) | tylko 76–93 m², od 1,17 mln | 0 | 0 | PKM Brętowo ok. 530 m | odpada |

Za drogie albo niepasujące (z przeglądu ok. 140 inwestycji na deweloperuch.pl): Leszczyńskich 2, Bulvar
Apartments II, Hallera 122/140, Jesionowa Vita, Letnicka Vita, Przystań Brzeźno 1.2, Nadmotławie I, Zajezdnia
Motława, Meri, Olivia Pulse, ORO Oliwa, Toruńska 16, Pilotów 21. Murapol Scarpa (Siedlce, tramwaj ok. 190 m):
61 m² za 852 tys. po −26,6%, zostały 4 lokale. Murapol Stoczniova II: kawalerki inwestycyjne. ATAL
Malachitowe (Kokoszki): poza lokalizacją. Uwaga: przy tych odrzuconych liczba pokoi pochodziła
z deweloperucha, więc część „za drogich 2-pokojowych” mogła mieć tańsze lokale 2-pokojowe.

## Wnioski

- Za 600–700 tys. z 2 pokojami przy tramwaju lub SKM: **Warszawska IV, Zamojska Vita, GreenLine, Kusocińskiego,
  Rakoczego 17, Zaspa Wysoko** i nowa **Leśna Góra**. Z wykończeniem to zwykle 630–740 tys.
- Na Zaspie (Dolny Taras) najtaniej: Zaspa Wysoko od 644 tys., Pas Startowy bud. C od 701 tys.,
  Zaspa Wygodnie od 726 tys.
- Negocjacje: najlepiej tam, gdzie sprzedaż idzie wolno i są świeże obniżki (Zaspa Wysoko, City Park,
  Żywiecka Vita). W Piecki-Migowo (Kusocińskiego) czekać na promocje sezonowe. GreenLine i Rakoczego 17
  podnoszą ceny.
- Do rozważenia przez właściciela: dodać do śledzenia (`config.json` → `deweloperuch` / `inwestycje_info`)
  Leśną Górę, Pas Startowy (A/B i C), Zaspę Wygodnie, City Park G/H, Osiedle Przyjemne IV i ewentualnie
  Murapol Panorama.

Surowe dane robocze (strony, JSON-y deweloperów) były w katalogu tymczasowym czatu i mogą zniknąć.
Liczby powyżej są ich podsumowaniem.
