# Recenzja wizualna raportu „Mieszkania Gdańsk” i nowy kierunek wyglądu (grudzień 2026)

To recenzja samego wyglądu (kolor, typografia, ikony, plakietki, rytm). Przepływy, struktura i funkcje zostają jak po
zmianach UX z commita `32d3550` ([`UX-RECENZJA-2026-12.md`](UX-RECENZJA-2026-12.md)). Kodu aplikacji (`app/`), bazy ani
Supabase nie zmieniałem. Raport `dane/raport.html` z 19.12.2026 obejrzałem w przeglądarce wbudowanej w aplikację Claude:
komputer 1440 px i telefon 375 px, tryb jasny i ciemny.

**Makiety** (otwórz w przeglądarce; przyciski „Jasny / Ciemny” u góry, a każda pokazuje komputer i telefon obok siebie):

> **Aktualizacja 19.12 wieczorem: obowiązuje kierunek D „Lekki” (sekcja 9) – wdrożony w `app/dashboard.py`.** Właściciel ocenił A, B i C jako
> nieczytelne, przeładowane i „od razu widać, że robiło AI”. Kierunek D powstał po przejrzeniu Funda, Hemnet, Airbnb
> i Otodom: [`ui-makiety/kierunek-D.html`](ui-makiety/kierunek-D.html). Sekcje 1–8 zostają jako zapis pierwszej rundy.

- [`ui-makiety/kierunek-A.html`](ui-makiety/kierunek-A.html) – „Bałtyk”, spokojny premium (odrzucony, patrz sekcja 9)
- [`ui-makiety/kierunek-B.html`](ui-makiety/kierunek-B.html) – „Gazeta”, ciepły editorial
- [`ui-makiety/kierunek-C.html`](ui-makiety/kierunek-C.html) – „Plan”, narzędziowy z mocną typografią

Makiety używają prawdziwych ofert z `dane/raport.json` (Kartuska/Siedlce, GreenLine A.2.1, Wielkopolska, Przytulna,
Królowej Jadwigi). Zdjęcia ładują się z portali tak samo jak w raporcie. Wszystkie trzy mają **ten sam HTML** i różnią
się tylko tokenami i CSS. To celowe: pokazuje, że zmianę da się zrobić w warstwie wyglądu, bez ruszania logiki.

Zrzuty: [`ui-makiety/zrzuty/`](ui-makiety/zrzuty/). Pliki `obecny-*` to stan dzisiejszy, a `kierunek-*` to makiety
(sekcja 8).

---

## 1. W skrócie

1. **Raport wygląda jak „szablon”, bo nic w nim nie jest wybrane: wszystko jest domyślne.** Jest systemowy krój
   w jednej grubości, tło `#f7f7f5`, biała karta z ramką 1 px i zaokrągleniem 10 px. Do tego bootstrapowe przyciski
   zakładek i natywne kontrolki formularzy. Takich stron są tysiące.
2. **Kolor nie znaczy niczego konkretnego.** W pliku jest 30 różnych kolorów zapisanych na sztywno. Zielony oznacza
   jednocześnie strefę A, atut, ocenę 75+, obniżkę ceny, TANIEJ i dobry dojazd. Bursztyn oznacza strefę C, ocenę
   45–59 i PKM. Na mapie PKM jest fioletowy. Pomarańczowoczerwony to NOWE, a ceglasty to uwagi. Oko nie ma się czego
   uczepić.
3. **Emoji udają ikony.** W raporcie jest 19 różnych emoji, a wśród nich 😍, 🔨, 👎, 🚋, 🅿 i 📦. Każde ma inny styl,
   wielkość i kolor, a na Androidzie i Windowsie wygląda jeszcze inaczej. 👎 i 😍 w szarości (`filter:grayscale(1)`)
   wyglądają jak zepsute. To najmocniejszy pojedynczy sygnał „AI slop”.
4. **W jednej karcie jest 7 rodzajów plakietek:** kwadrat oceny, litera strefy w obwódce, NOWE na pomarańczowym tle,
   zielone pigułki z obwódką, czerwone wypełnione pigułki, szare pigułki i plakietka werdyktu Claude. Konkurują ze sobą,
   więc żadna nie wybija się na pierwszy plan.
5. **Hierarchia jest płaska.** Adres i cena mają ten sam krój, grubość 700 i podobny rozmiar (16,5 i 18 px). Na
   telefonie cena trafia na **sam dół karty**, pod tekst Claude i transakcje RCN (`obecny-m2-oferta.jpg`).
6. **Proponuję kierunek A („Bałtyk”).** Ciepłe tło jak papier, granat jako jedyny kolor marki, adresy i ceny pismem
   szeryfowym (na iPhonie New York, bez pobierania fontów), spójny zestaw ikon liniowych w inline SVG i tylko trzy
   znaczenia koloru: **bursztyn = nowe, zieleń = dobre, cegła = uwaga**. Wdrożenie to 7 kroków w `app/dashboard.py`
   (sekcja 7), w większości w CSS. Do zmiany jest też tekst 4 atutów w Pythonie, bo emoji siedzi w danych.

---

## 2. Diagnoza: co konkretnie daje efekt „AI slop”

Odnośniki do linii według `app/dashboard.py` z commita `32d3550`.

### 2.1. Typografia

| Problem | Dowód | Skutek |
|---|---|---|
| Jeden krój, jedna „mocna” grubość | `font:14px/1.45 -apple-system,…` (l. 13), wszędzie `font-weight:700` | adres, cena, ocena, nagłówek i NOWE krzyczą jednakowo |
| **15 rozmiarów pisma** w CSS: 11, 11,5, 12, 12,5, 13, 13,5, 14, 15, 16, 16,5, 18, 19, 20, 21 i 22 px | l. 13–130 | sąsiednie stopnie różnią się o 0,5 px; oko widzi to jako przypadek, a nie skalę |
| Nagłówek strony to zwykły `h1` 22 px | l. 15, 136, `obecny-d1-nowe.jpg` | brak „marki” i nastroju, wygląda jak dokument testowy |
| Etykiety szczegółów wersalikami z rozstrzeleniem („DLACZEGO 60 PKT”, „KOSZT CAŁKOWITY”) | `.of .r h4` l. 101 | typowy znak gotowych dashboardów; w połączeniu z drobnym szarym tekstem daje „kokpit” |
| Cyfry tabelaryczne są tylko w części miejsc (`.facts`, `.pr`, `.kc`), a w nagłówku liczby, w RCN i w liczniku zakładek ich nie ma | l. 26, 64, 70–71 | kolumny cen w kartach K nie trzymają pionu |
| Cena „629 tys.” i „koszt 642 tys.” w jednej linii z metrażem, w wierszu K łamane w środku („· 40 / m²”) | `obecny-d1-nowe.jpg` | najważniejsza liczba nie ma własnego miejsca |

### 2.2. Kolor

- **Paleta nie ma ról.** Zmienne w `:root` (l. 11) to nazwy techniczne (`--down`, `--up`, `--warn`, `--chip`), a reszta
  kolorów jest wpisana na sztywno w CSS i JS: `#c2410c` (NOWE, licznik), `#1f7a4d`/`#3c7d6e`/`#8a6a1f`/`#77776f`
  (ocena, `scColor` l. 241), `#d9a400` (gwiazdka), `#7a3fb3` (PKM na mapie, l. 672), `#2f5d8a` (SKM na mapie),
  `ZYC` (4 kolory okolicy, l. 561). Razem 30 kolorów.
- **Ta sama barwa ma kilka znaczeń.** Zielony: strefa A, atut, ocena 75+, „-8% vs dzielnica”, TANIEJ, dojazd ≤ 15 min,
  „okolica: żywo”, Claude „warte obejrzenia”. Bursztyn: strefa C, ocena 45–59, PKM „plan.”, „okolica: spokojnie”.
  W karcie Królowej Jadwigi (`obecny-d3-oferty.jpg`) jest 5 zielonych elementów o 4 różnych znaczeniach.
- **Panel nowości ma ramkę 2 px w kolorze alarmu i różowe tło** (l. 48). Coś, co powinno cieszyć („są nowe oferty”),
  wygląda jak komunikat o błędzie.
- **Niebieski akcent jest „domyślnym linkowym” granatem** (`#2f5d8a`, a w ciemnym motywie `#7fb0e0`). Aktywna zakładka
  w ciemnym motywie to jasnoniebieski klocek z ciemnym tekstem (`obecny-d6-oferty-ciemny.jpg`), który najbardziej
  świeci na całym ekranie.
- Kontrast jest w większości poprawny (wyciszony `#6b6b66` na tle: 5,0:1; białe na ocenie 60–74: 4,8:1).
  Problemem nie jest czytelność, tylko brak znaczenia.

### 2.3. Odstępy, siatka, zaokrąglenia, cienie

- **Wszystko jest pudełkiem w pudełku.** Panel nowości (ramka) → lista K (ramka) → wiersz (linia), a w Wszystkich
  ofertach: pasek filtrów (ramka) → pasek sortowania (osobna ramka) → karta (ramka). Na jednym ekranie jest 6–8
  prostokątów z tą samą szarą linią `#e4e3de`.
- **11 różnych zaokrągleń:** 3, 4, 5, 6, 7, 8, 9, 10, 12, 14 i 20 px. Do tego plakietki strefy mają 6 px, NOWE 3 px,
  pigułki 14 px, a ocena 6 px. Nic do siebie nie pasuje.
- **Odstępy są dobierane na oko:** `gap:4px 12px`, `6px 16px`, `padding:8px 10px`, `12px 14px`, `9px 14px`. Nie ma
  bazowej jednostki (np. 4 px) ani rytmu w pionie. Sekcje (`h2` 26 px nad i 10 px pod) leżą za blisko kart.
- **Nie ma cieni ani głębi.** Karta i tło różnią się tylko linią, więc w trybie jasnym karty zlewają się z tłem
  `#f7f7f5`.

### 2.4. Ikony

- 19 różnych emoji: 🚋 🚆 🚧 🏋 ☀ 🅿 📦 💰 ⚠ 😍 😐 🔨 👎 ★ ☆ ✓ ✕ 🔗 🏗. Część pochodzi z danych w Pythonie
  (`app/rynek_wtorny.py:632–713`, `app/ocena.py:210`: „☀ taras 36 m²”, „🅿 parking”, „📦 komórka”, „💰 czynsz…”,
  „🏋 siłownia…”), część z szablonu (`ofStops` l. 308–311, `ofAkcje` l. 344, `WNI` l. 465).
- Emoji są wielokolorowe, mają własne proporcje i nie dają się zabarwić. Dlatego „🚋 6 min” ma ikonę w kolorze
  pociągu, a tekst w zieleni. 🅿 to niebieski kwadrat, a 📦 to brązowy karton.
- ★ znaczy „Moja lista” w kartach i „planowana PKM” na mapie (l. 672).
- Nieaktywne 👎 i 😍 są wyszarzone filtrem (`filter:grayscale(1)`, l. 44 i 74). Wyglądają jak zablokowane, a nie
  jak dostępne.
- ✓ i ✕ są znakami tekstowymi o innej grubości kreski niż emoji obok.

### 2.5. Plakietki, chipy i stany

- **Za dużo form.** Ocena to wypełniony kwadrat w jednym z 4 kolorów. Strefa to litera w obwódce w kolorze strefy.
  NOWE to wersaliki na pomarańczu, TANIEJ to wersaliki na zieleni. Atut to zielona obwódka z emoji, uwaga to czerwone
  wypełnienie z ⚠, a „+3” to szara pigułka. Werdykt Claude to zielona plakietka z pogrubieniem.
- **Stany nie mają jednego języka:** NOWE ma pomarańczową belkę z lewej (`box-shadow:inset 4px 0`), plakietkę i tło
  różu w panelu. „Ponad limitem” i „zniknęło” mają inne tło i szary adres, a 👎 to `opacity:.55` na całej karcie
  (l. 79–80), co psuje zdjęcia i kontrast tekstu.
- **TANIEJ nie mówi, o ile.** Kwota obniżki siedzi tylko w `title` (podpowiedź po najechaniu).

### 2.6. Zdjęcia w kartach

- Miniatura K ma 64×48 px (proporcja 4:3, ale bardzo mała), a karta P ma układ 2+1 o wysokości 160 px. Przy braku
  zdjęcia (deweloperzy) jest szary prostokąt z napisem „🏗 Nazwa inwestycji” albo „brak zdjęć”.
- Przy wolnym ładowaniu cały panel nowości to rząd pustych szarych kafelków (`obecny-d1-nowe.jpg`, pierwsze ładowanie).
- Na telefonie przewijane zdjęcia są dobre (zostają), ale karta zaczyna się od zdjęcia 210 px bez żadnej informacji
  nad nim.

### 2.7. Nagłówek, nawigacja, ciemny motyw, mapa

- **Nagłówek to tytuł plus akapit szarego tekstu** („Stan na 2026-12-19 · ostatnie pobranie 2026-12-19 17:31:03 ·
  411 mieszkań…”). Na telefonie zajmuje 4 linie, zanim pojawią się zakładki (`obecny-m1-nowe.jpg`). Data jest
  w formacie ISO z sekundami.
- **Zakładki to rząd obrysowanych przycisków** z aktywnym wypełnionym na niebiesko. To domyślny „btn-group”.
  Licznik nowości to pomarańczowa kropka.
- **Ciemny motyw to odwrócone kolory, a nie motyw.** Tło jest grafitowe, ale plakietki ocen, NOWE i atuty mają te same
  nasycone kolory co w jasnym. Na ciemnym tle zielone obwódki i pomarańcz NOWE świecą (`obecny-m3-oferta-ciemny.jpg`).
- **Mapa** ma kolorowe kafelki Esri World Street Map (beżowe i pomarańczowe drogi), które konkurują z markerami.
  Markery to kolorowe kółka i prostokąty z liczbą, a legenda składa się z 8 pozycji w 4 systemach znaków
  (● ■ ★ ◆) (`obecny-d5-mapa.jpg`).
- **Formularze są natywne obok stylizowanych:** checkboxy, suwak i przyciski „Zapisz kopię listy / Wczytaj kopię…”
  (`obecny-d4-moja-lista.jpg`) wyglądają jak z innej aplikacji.

### 2.8. Co jest dobre (nie psuć)

Jedna karta oferty wszędzie, sensowna kolejność informacji na komputerze, przyklejone zakładki, ciemny motyw oparty na
zmiennych CSS, rozbicie oceny paskami, cyfry tabelaryczne w faktach. Te fundamenty z UX zostają. Nowy wygląd na nich
stoi.

---

## 3. Zasady wspólne dla każdego kierunku

Niezależnie od wybranego kierunku te zasady usuwają „slop”:

1. **Kolor tylko z rolą.** Jeden kolor marki (zakładka, przycisk główny, ocena, linki) i trzy kolory znaczeń:
   **nowe**, **dobre** (taniej, atut, dojazd tramwajem/SKM, Claude „warte obejrzenia”) i **uwaga** (uwagi, ponad
   budżetem, podwyżka). PKM „plan.” ma osobny, przygaszony kolor. Wszystko inne jest neutralne. Strefa A/B/C nie
   dostaje koloru, tylko kształt: A wypełniona, B obwódka, C przerywana obwódka.
2. **Ocena w jednym odcieniu.** Rampa jasności koloru marki (75+ / 60–74 / 45–59 / < 45) zamiast sygnalizacji
   świetlnej zielony–morski–bursztyn–szary. Niska ocena jest po prostu bledsza, a nie „ostrzegawcza”.
3. **Ikony liniowe z jednego zestawu**, inline SVG (`<symbol>` + `<use>`), siatka 24 px, kreska 1,7, `currentColor`.
   Zestaw z makiet ma 31 ikon i waży ok. 6 KB. Narysowałem go sam, więc nie ma biblioteki ani licencji do pilnowania.
   Słownik: tramwaj, SKM, PKM (przerywana kreska = „planowana”), pieszo, taras/balkon (słońce), parking, komórka,
   czynsz (monety), siłownia, uwaga, zakładka (Moja lista zamiast ★), „nie dla nas” (kciuk w dół), wnętrze (dom
   z sercem), remont (młotek), przejrzane, link, szczegóły, budynek (deweloper bez zdjęć), sklep (okolica), Claude
   (iskra), dokument (RCN), kalendarz, szukaj, filtry, mapa.
4. **Plakietki: maksymalnie 3 formy w karcie.** (a) ocena, (b) stan (Nowe / „30 tys. taniej” z kwotą / zniknęło)
   jako tekst z kropką lub strzałką, bez wypełnionego klocka, (c) jedna forma chipa: neutralne tło i kolorowa tylko
   ikona. Uwagi mają tło w kolorze „uwaga”, bo to jedyna rzecz, którą trzeba zauważyć.
5. **Bez przezroczystości dla stanów.** 👎 (dziś `opacity:.55`) jak „ponad limitem”: wyciszony kolor tekstu i tło
   `--surface2`.
6. **Skala typograficzna 6 stopni** (12 / 13,5 / 14,5 / 17 / 20 / 27 px) i najwyżej 3 grubości. Cyfry tabelaryczne
   na całej stronie (`font-variant-numeric: tabular-nums` na `body`).
7. **Rytm 4 px**, 3 zaokrąglenia (chip, zdjęcie, karta) i jeden cień karty. Bez ramek w ramkach: sekcję wydziela
   nagłówek i odstęp, a nie obrys.
8. **Na telefonie cena zaraz pod adresem** (w makietach przez `order` przy tym samym HTML).

---

## 4. Trzy kierunki

### A – „Bałtyk”: spokojny, nieruchomościowy premium (polecany)

Zrzuty: [`kierunek-A-gora.jpg`](ui-makiety/zrzuty/kierunek-A-gora.jpg),
[komputer jasny](ui-makiety/zrzuty/kierunek-A-jasny-komputer.jpg), [telefon jasny](ui-makiety/zrzuty/kierunek-A-jasny-telefon.jpg),
[komputer ciemny](ui-makiety/zrzuty/kierunek-A-ciemny-komputer.jpg), [telefon ciemny](ui-makiety/zrzuty/kierunek-A-ciemny-telefon.jpg).

- **Nastrój:** katalog dobrego biura nieruchomości albo hotelu nad morzem: dużo powietrza, ciepły papier, granat.
- **Paleta (jasny):** tło `#F4F2ED`, karta `#FFFFFF`, tło pomocnicze `#EEEAE2`, tekst `#18212C` / `#46505C`,
  wyciszony `#5F6975`, linia `#E4DFD5`. Marka: granat `#1F3B5C`. Nowe: bursztyn `#A15C0A`. Dobre: szałwia `#2F6B4E`.
  Uwaga: cegła `#A8412F`. PKM: `#8A6A1F`. Ocena: `#1F3B5C` → `#4C7299` → `#D3DDE7` → `#ECE8E0`.
- **Paleta (ciemny):** tło `#0E1318`, karta `#151C24` z linią `#212B36` zamiast cienia, tekst `#E8ECF0`, granat
  rozjaśniony do `#9DBCE0`, bursztyn `#E3A65A`, zieleń `#7FC6A2`, cegła `#EE8F7D`. Kolory znaczeń mają pastelowe
  wersje, a nie te same nasycone co w jasnym.
- **Typografia:** adresy, ceny, nagłówki i cytat Claude pismem szeryfowym
  `ui-serif, "New York", "Iowan Old Style", Charter, Georgia`. Na iPhonie i Macu to New York, czyli szeryf Apple
  zaprojektowany do ekranów. Na Windowsie i Androidzie jest Georgia albo Noto Serif, gorzej, ale poprawnie. Reszta
  systemowym bezszeryfowym. Bez fontów z CDN (zero zapytań, zero `integrity` do pilnowania).
- **Ikony:** liniowe 1,7 px. Ikona dojazdu w kolorze „dobre” (albo PKM), ikona atutu w kolorze „dobre”, a tekst chipa
  neutralny.
- **Plakietki:** ocena w kółku 42 px z cyfrą szeryfową. Strefa: A wypełniona granatem, B granatowa obwódka,
  C przerywana szara. Nowe: bursztynowa kropka i słowo „Nowe”, plus kropka na rogu miniatury. Taniej: strzałka i kwota
  („↓ 30 tys. taniej”). Chipy to pigułki na `#EEEAE2`, a uwagi na `#F8E8E3`.
- **Kształty:** karty bez ramki z miękkim cieniem i zaokrągleniem 18 px, zdjęcia 12 px, przyciski i filtry jako
  pigułki. Zakładki są podkreślane (2 px granatu), a nie wypełniane.
- **Plusy:** najprzyjemniejszy dla oka i najbardziej „mieszkaniowy”. Dobrze wygląda na telefonie i w ciemnym motywie.
  Cała zmiana to tokeny + CSS, a szeryf daje charakter bez żadnego pobierania.
- **Minusy:** szeryf na Windowsie (Georgia) jest mniej elegancki niż New York. Przy gęstych listach (Wszystkie oferty,
  705 pozycji) karty z cieniem zajmują trochę więcej miejsca niż w C.

### B – „Gazeta”: ciepły editorial

Zrzuty: [`kierunek-B-gora.jpg`](ui-makiety/zrzuty/kierunek-B-gora.jpg),
[komputer jasny](ui-makiety/zrzuty/kierunek-B-jasny-komputer.jpg), [telefon jasny](ui-makiety/zrzuty/kierunek-B-jasny-telefon.jpg),
[komputer ciemny](ui-makiety/zrzuty/kierunek-B-ciemny-komputer.jpg), [telefon ciemny](ui-makiety/zrzuty/kierunek-B-ciemny-telefon.jpg).

- **Nastrój:** codzienne wydanie gazety o mieszkaniach. Winieta „Mieszkania *Gdańsk*”, pod nią data między
  podwójną regułą, a dział „Nowe” otwiera gruba reguła jak w łamaniu gazety.
- **Paleta:** krem `#FAF6EE`, tekst i reguły `#1B1712`, wyciszony `#6F665A`, linia `#E3DACB`. Czerwień z herbu Gdańska
  `#B3261E` tylko dla „nowe”, aktywnej zakładki i linków. Dobre: oliwka `#2F6B3A`. Uwaga: rdza `#94511A`.
  Ciemny: `#15120E` / `#F2EBDF`, czerwień `#E8675C`.
- **Typografia:** cały tekst szeryfowy (`"Iowan Old Style", Charter, Georgia`), etykiety, przyciski i zakładki
  systemowym bezszeryfowym wersalikami. Ocena to duża cyfra „87/100” w tekście, a nie plakietka.
- **Ikony:** te same liniowe, ale rzadziej, bo większość robi tekst.
- **Plakietki:** prawie ich nie ma. Atuty i uwagi to słowa w linii (uwagi kursywą w kolorze rdzy), stan „NOWE” to
  czerwony „kicker” nad adresem, a strefa to „STREFA A” kapitalikami.
- **Kształty:** zero zaokrągleń i zero cieni. Oferty oddzielają linie, zdjęcia mają ostre rogi.
- **Plusy:** najwięcej charakteru, nic nie przypomina dashboardu. Świetnie czyta się długie oceny Claude.
- **Minusy:** szeryfowy tekst w gęstych danych (metraż, piętro, minuty) na telefonie jest mniej czytelny niż
  bezszeryfowy. Bez kart granice ofert są słabsze, gdy lista ma 40 pozycji. Najwięcej pracy przy wdrożeniu, bo
  winieta i reguły zmieniają też nagłówek i układ sekcji.

### C – „Plan”: czysty, narzędziowy, mocna typografia

Zrzuty: [`kierunek-C-gora.jpg`](ui-makiety/zrzuty/kierunek-C-gora.jpg),
[komputer jasny](ui-makiety/zrzuty/kierunek-C-jasny-komputer.jpg), [telefon jasny](ui-makiety/zrzuty/kierunek-C-jasny-telefon.jpg),
[komputer ciemny](ui-makiety/zrzuty/kierunek-C-ciemny-komputer.jpg), [telefon ciemny](ui-makiety/zrzuty/kierunek-C-ciemny-telefon.jpg).

- **Nastrój:** narzędzie analityka, w stylu Linear albo terminala z cenami. Grafitowy pasek nagłówka, jeden akcent
  i duże liczby.
- **Paleta:** tło `#F3F4F6`, karta `#FFFFFF`, tekst `#0B0D12`, wyciszony `#676D7C`, linia `#E1E3E8`. Akcent: ultramaryna
  `#2F4BE0` (też „nowe”). Dobre: `#0E7C55`. Uwaga: `#C2410C`. Ocena: `#2F4BE0` → `#4E63DC` → `#DCE1FB` → `#ECEDF1`.
  Ciemny: `#0A0B0E` / `#ECEEF2`, akcent `#8297FF`, nagłówek czarny.
- **Typografia:** Inter, jeśli jest w systemie, inaczej `-apple-system` / Segoe UI Variable. Grubości 550–750 i ciasne
  odstępy liter w nagłówkach. Metadane (minuty, koszt, daty, kod lokalu) pismem o stałej szerokości `ui-monospace`
  (SF Mono / Cascadia).
- **Plakietki:** kwadratowe (4–5 px), „NOWE” jako mała etykieta monospace na akcencie. Strefa: litera w kwadracie
  (A czarna, B obwódka, C przerywana).
- **Kształty:** lista nowości jako jeden blok z liniami między wierszami i 3 px paskiem akcentu przy nowych. Ramki
  1 px, bez cieni, zaokrąglenie 10 px.
- **Plusy:** najgęstszy i najszybszy do skanowania, najlepszy przy 705 ofertach. Najbliższy obecnej strukturze.
- **Minusy:** najmniej „przyjemny dla oka” w sensie, o który prosi właściciel. Źle zrobiony łatwo wraca do
  generycznego wyglądu. Monospace na telefonie bywa szeroki (w makiecie pilnuję zawijania).

### Porównanie

| | A „Bałtyk” | B „Gazeta” | C „Plan” |
|---|---|---|---|
| Przyjemność dla oka / charakter | ★★★ / ★★☆ | ★★☆ / ★★★ | ★☆☆ / ★★☆ |
| Czytelność danych na telefonie | ★★★ | ★★☆ | ★★★ |
| Gęstość długiej listy | ★★☆ | ★★☆ | ★★★ |
| Ciemny motyw | ★★★ | ★★☆ | ★★★ |
| Koszt wdrożenia | niski (tokeny + CSS) | średni (nagłówek, reguły) | niski |
| Ryzyko „znowu generycznie” | małe | najmniejsze | największe |

---

## 5. Rekomendacja: kierunek A „Bałtyk”, z dwiema rzeczami z C

Raport oglądają dwie osoby, głównie na telefonie i często wieczorem, przy kupnie mieszkania, czyli decyzji
emocjonalnej. A najlepiej trafia w prośbę „przyjemniej dla oka”. Daje charakter (szeryf w adresach i cenach, granat,
ciepły papier) bez utraty czytelności liczb. Ciemny motyw jest w nim od razu dopracowany. Wdrożenie to głównie nowe
tokeny i CSS na tym samym HTML. B jest piękniejszy na zrzucie, ale gorzej znosi gęste dane na telefonie. C jest
najwygodniejszy przy długiej liście, ale z trzech kierunków najbliżej mu do tego, co właściciel nazywa „AI slopem”.

Z C warto wziąć:

1. **Listę nowości jako jeden blok z liniami** (`.klist` bez odstępów między wierszami) w zakładkach z długą listą
   (Wszystkie oferty, Rynek wtórny, Od deweloperów). Karty z cieniem zostają w „Nowe” i Mojej liście, gdzie ofert jest
   kilka.
2. **Cyfry tabelaryczne wszędzie**, a cena i koszt zawsze w tej samej kolumnie karty K.

---

## 6. Tokeny projektowe kierunku A (do wklejenia)

Zastępują linie 11–12 `app/dashboard.py`. Stare nazwy (`--card`, `--acc`, `--down`, `--up`, `--chip`, `--warn`)
zostawiłem jako aliasy, żeby obecny CSS działał od pierwszego commitu i dało się go przepisywać stopniowo.

```css
:root{
 /* powierzchnie i tekst */
 --bg:#F4F2ED;--surface:#FFFFFF;--surface2:#EEEAE2;--line:#E4DFD5;
 --ink:#18212C;--ink2:#46505C;--mut:#5F6975;
 /* marka i role */
 --brand:#1F3B5C;--brand-ink:#FFFFFF;--brand-soft:#E7EDF4;--link:#1F3B5C;
 --new:#A15C0A;--new-soft:#F8EBDA;          /* nowe, licznik, Moja lista (zakładka) */
 --pos:#2F6B4E;--pos-soft:#E4F0E9;          /* taniej, atut, dojazd tramwaj/SKM, Claude „warte” */
 --neg:#A8412F;--neg-soft:#F8E8E3;          /* uwagi, ponad budżetem, podwyżka */
 --plan:#8A6A1F;                            /* PKM planowana, tramwaj w budowie */
 --fav:var(--new);
 /* ocena: jeden odcień, rampa jasności */
 --s4:#1F3B5C;--s4i:#FFFFFF;--s3:#4C7299;--s3i:#FFFFFF;--s2:#D3DDE7;--s2i:#1F3B5C;--s1:#ECE8E0;--s1i:#5F6975;
 /* typografia */
 --f-sans:-apple-system,BlinkMacSystemFont,"Segoe UI Variable Text","Segoe UI",Roboto,"Helvetica Neue",sans-serif;
 --f-head:ui-serif,"New York","Iowan Old Style","Charter","Source Serif Pro",Georgia,serif;
 --t-xs:12px;--t-s:13.5px;--t-m:14.5px;--t-l:17px;--t-xl:20px;--t-2xl:27px;
 --w-r:400;--w-m:500;--w-b:600;
 /* kształt i głębia */
 --sp:4px;                                   /* rytm: odstępy jako wielokrotności 4 px */
 --r-chip:999px;--r-ph:12px;--r-card:18px;
 --shadow:0 1px 2px rgba(24,33,44,.05),0 12px 32px -18px rgba(24,33,44,.22);--card-border:0;
 /* aliasy starych nazw – do usunięcia po kroku 4 */
 --card:var(--surface);--acc:var(--brand);--down:var(--pos);--up:var(--neg);--chip:var(--surface2);--warn:var(--plan);
}
@media (prefers-color-scheme:dark){:root{
 --bg:#0E1318;--surface:#151C24;--surface2:#1E2731;--line:#25303B;
 --ink:#E8ECF0;--ink2:#B9C2CC;--mut:#8692A0;
 --brand:#9DBCE0;--brand-ink:#0E1318;--brand-soft:rgba(157,188,224,.12);--link:#9DBCE0;
 --new:#E3A65A;--new-soft:rgba(227,166,90,.13);
 --pos:#7FC6A2;--pos-soft:rgba(127,198,162,.13);
 --neg:#EE8F7D;--neg-soft:rgba(238,143,125,.13);
 --plan:#D6B56A;
 --s4:#9DBCE0;--s4i:#0E1318;--s3:#4F7092;--s3i:#FFFFFF;--s2:#2B3A4B;--s2i:#C9D6E4;--s1:#222B35;--s1i:#8692A0;
 --shadow:none;--card-border:1px solid #212B36;
}}
body{font-variant-numeric:tabular-nums}
```

Kontrast (WCAG, policzony): tekst na tle 14,5:1, wyciszony `#5F6975` na tle 5,0:1 i na karcie 5,6:1. Białe na
granacie 11,4:1, na ocenie 60–74 5,0:1. Bursztyn na karcie 5,2:1. Zieleń na `--pos-soft` 5,4:1, cegła na `--neg-soft`
5,1:1. W ciemnym motywie: tekst 15,7:1, wyciszony 5,4:1, bursztyn 8,1:1. W makietach przyciemniłem też dwa kolory
kierunków B i C, które były poniżej 4,5:1.

---

## 7. Plan wdrożenia w `app/dashboard.py` (kierunek A)

Każdy krok to osobny commit, a na końcu każdego to, co zawsze (AGENTS.md, zasada 8): `unittest`,
`monitor.py --tylko-raport`, `node --check` na skrypcie oraz dodatkowo zrzut 375 i 1440 px w obu motywach. Kolejność
jest taka, żeby po każdym kroku raport był spójny.

| # | Krok | Gdzie | Praca |
|---|---|---|---|
| 1 | **Tokeny.** Wkleić blok z sekcji 6 w miejsce l. 11–12 (aliasy zachowują obecny wygląd), `tabular-nums` na `body`. W `LOGIN_CSS` (l. 821) `#b3412e` → `var(--neg)`, a przycisk na `var(--brand)`. | l. 11–13, 821 | S |
| 2 | **Ikony SVG.** Dodać `<svg style="display:none">` z symbolami (skopiować z dowolnej makiety, ok. 6 KB) zaraz po `<body>` oraz funkcję `const I=n=>'<svg class="i"><use href="#i-'+n+'"/></svg>'` i klasę `.i`. Zamienić: `ofStops` (l. 308–311: 🚋 🚆 🚧 → `tram`, `train`, `train-plan`), `ofAkcje`/`disBtn`/`wnBtn`/`favBtn` (l. 344, 467, 480–481: ☆★ → `bookmark` wypełniony, 👎 → `thumb-down`, ✓ → `check`, ✕ → `x`), `ofChip` (⚠ → `alert`), 🔗 → `link`, 🏗 → `building`. Usunąć `filter:grayscale` (l. 44, 74). Ocena wnętrza: dom z sercem / dom / młotek zamiast 😍/😐/🔨, z podpisem. | l. 308–311, 330–346, 465–481, CSS 44, 74 | M |
| 3 | **Atuty bez emoji w danych.** W `rynek_wtorny.py:632–713` i `ocena.py:210` emoji na początku tekstu („☀ taras 36 m²”) zostaje dla zgodności ze starą bazą, a w raporcie mapować pierwszy znak na ikonę (`{'☀':'sun','🅿':'parking','📦':'box','💰':'coins','🏋':'dumbbell'}`, jak w makiecie) i obcinać go z tekstu. Uwaga: filtr „z dużym tarasem” sprawdza `a.t.startsWith('☀')` (l. 621), więc tekstu w danych nie zmieniać. Opcjonalnie później pole `ik` w danych. | `ofAtuty` l. 330, `atutyHtml` l. 253 | S |
| 4 | **Plakietki i stany.** Ocena: `scColor` (l. 241) → klasy `s4…s1` z tokenów, kółko 42 px z cyfrą `--f-head`. Strefa: `.z.A` wypełniona, `.z.B` obwódka, `.z.C` przerywana (l. 60–61). NOWE/TANIEJ (`newBadge` w JS, CSS `.newb` l. 46–47): tekst z kropką, a przy TANIEJ kwota „↓ 30 tys. taniej” (z `SEEN[x.id]-x.price`). Kropka na rogu miniatury zamiast różowego tła i belki. Chipy: jedna forma `.c` (neutralne tło, kolorowa ikona), uwagi `--neg-soft`. `.of.disl` (l. 80): bez `opacity`, za to `--surface2` i `--mut`. Usunąć kolory na sztywno: `#c2410c`, `#d9480f`, `#1f7a4d`, `#d9a400`, `ZYC` (l. 561 → `--pos` / `--mut` / `--neg`). | CSS 26–30, 38, 46–48, 60–80; JS 241–242, 561 | M |
| 5 | **Typografia i rytm.** Skala `--t-*` zamiast 15 rozmiarów. Adres `.adr`, cena `.pr`, nagłówki `h1/h2` i cytat Claude w R w `--f-head`, grubość 600. Odstępy jako wielokrotności 4 px. Karty bez ramek z `--shadow` i `--r-card`, zdjęcia `--r-ph`. Pasek filtrów i sortowania w jeden wiersz pigułek (bez dwóch osobnych ramek). Etykiety R bez wersalików albo z mniejszym rozstrzeleniem. | CSS 13–130 | M |
| 6 | **Nagłówek i zakładki.** Znak (dom z falą) + „Mieszkania *Gdańsk*” (szeryf, „Gdańsk” kursywą w granacie), pod spodem jedna linia: „sobota, 19 grudnia · pobrano 17:31 · ● 1 problem ze źródłami”. Liczby ofert przenieść do „Kryteria i założenia”. Zakładki tekstowe z podkreśleniem 2 px, licznik nowości jako bursztynowa okrągła liczba. Na telefonie meta w jednej linii, „Kryteria” jako ikona. | HTML l. 136–146, `meta` (render), CSS 35–36 | S–M |
| 7 | **Telefon, mapa i formularze.** Na telefonie w karcie P cena zaraz po nagłówku (`order` albo przeniesienie `.side` w szablonie). Akcje z podpisem pod ikoną, 46 px wysokości. Mapa: spokojniejsze kafelki (np. Esri World Light Gray Canvas albo CARTO Positron, po sprawdzeniu warunków użycia), markery ofert w rampie oceny z białą obwódką, PKM ikoną `train-plan` zamiast fioletowej ★, legenda w 1 linii. Checkboxy i suwak: `accent-color:var(--brand)`. Przyciski „Zapisz kopię listy” w stylu `.btn`. | CSS `@media` l. 114–130, mapa l. 667–686, Moja lista | M |

Razem ok. 2–3 dni pracy agenta. Kroki 1–4 dają ok. 80% efektu i można je zrobić w jeden dzień.

Wskazówka: makiety mają ten sam podział na kawałki co `oferta(x, poziom)` (`ofAdr`, `ofFakty`, `ofDj`, `ofChips`,
`ofAkcje`, `ofSzczegoly`), więc CSS z `kierunek-A.html` (bloki „struktura wspólna” i „Kierunek A”) można przenosić
prawie wprost. Nazwy klas trzeba tylko dopasować (`.of.k`, `.of.p`, `.r` są te same; `.tag` w makiecie = `.c`
w raporcie, `.sc` = `.wsc`, `.st` = `.newb`).

---

## 8. Zrzuty

Stan obecny (przeglądarka wbudowana, 1440 × 900 i 375 × 812, profil tymczasowy z 1 ofertą na Mojej liście):

| Plik | Co pokazuje |
|---|---|
| [obecny-d1-nowe](ui-makiety/zrzuty/obecny-d1-nowe.jpg) | zakładka Nowe: różowy panel z ramką alarmową, puste miniatury przy ładowaniu, czerwone/szare oceny |
| [obecny-d2-szczegoly](ui-makiety/zrzuty/obecny-d2-szczegoly.jpg) | rozwinięte szczegóły: wersalikowe etykiety, paski, emoji |
| [obecny-d3-oferty](ui-makiety/zrzuty/obecny-d3-oferty.jpg) | Wszystkie oferty: 7 rodzajów plakietek w jednej karcie, 5 zielonych znaczeń |
| [obecny-d4-moja-lista](ui-makiety/zrzuty/obecny-d4-moja-lista.jpg) | Moja lista: natywne przyciski, czerwone „brak kopii” |
| [obecny-d5-mapa](ui-makiety/zrzuty/obecny-d5-mapa.jpg) | mapa: kolorowe kafelki, 4 systemy znaków w legendzie |
| [obecny-d6-oferty-ciemny](ui-makiety/zrzuty/obecny-d6-oferty-ciemny.jpg) | ciemny motyw: świecąca zakładka i nasycone plakietki |
| [obecny-m1-nowe](ui-makiety/zrzuty/obecny-m1-nowe.jpg) | telefon: 4 linie meta nad zakładkami |
| [obecny-m2-oferta](ui-makiety/zrzuty/obecny-m2-oferta.jpg) | telefon: cena na samym dole karty |
| [obecny-m3-oferta-ciemny](ui-makiety/zrzuty/obecny-m3-oferta-ciemny.jpg) | telefon, ciemny motyw |
| [obecny-m4-mapa](ui-makiety/zrzuty/obecny-m4-mapa.jpg) | telefon: legenda mapy zajmuje pół ekranu |
| [obecny-m5-moja-lista](ui-makiety/zrzuty/obecny-m5-moja-lista.jpg) | telefon: Moja lista |

Makiety (Chrome bez okna, jasny i ciemny):

| Plik | Co pokazuje |
|---|---|
| `kierunek-X-gora.jpg` | pierwszy ekran makiety na 1600 px: opis kierunku, paleta, słownik plakietek, początek komputera i telefonu |
| `kierunek-X-jasny-komputer.jpg`, `kierunek-X-ciemny-komputer.jpg` | widok komputera: nagłówek, zakładki, Nowe z 4 kartami (Kartuska rozwinięta), Wszystkie oferty z kartą P |
| `kierunek-X-jasny-telefon.jpg`, `kierunek-X-ciemny-telefon.jpg` | to samo na 375 px |

Uwagi do zrzutów: miniatury ofert to zdjęcia z portali (otodom, trojmiasto.pl). Jeśli zrzuty mają trafić do
publicznego repo, można je zostawić jak w `docs/ux-zrzuty/` albo podmienić. Makiety w HTML nie zawierają kopii zdjęć,
tylko adresy, jak raport. Generator makiet (jeden szkielet + trzy pliki CSS) był w katalogu roboczym sesji, a do repo
trafiają tylko gotowe, samodzielne pliki HTML.

---

## 9. Druga runda: kierunek D „Lekki” (polecany)

### 9.1. Dlaczego A, B i C nie wyszły

Uwaga właściciela była trafna. Wszystkie trzy kierunki miały cechy, które w 2026 r. od razu kojarzą się z interfejsem
wygenerowanym przez model:

- **Kremowe tło i szeryfowe nagłówki** (A i B). To dosłownie estetyka marki Claude, a poradniki „anti-AI-slop” wymieniają
  „ciepłą kość słoniową z oliwką i terakotą na narzędziu” jako typowy znak.
- **Kapitaliki nad sekcjami, pastelowe pigułki i chip na każdą cechę.** W jednej karcie było 6–10 etykiet. Nic nie było
  ważniejsze od reszty.
- **Wszystko w ramce, z cieniem i zaokrągleniem.** Karta w karcie, sekcja w karcie.
- **Za dużo tekstu na liście.** Werdykt Claude, atuty, uwagi, dojazd z trzema przystankami, koszty: to wszystko jest
  potrzebne, ale w szczegółach, nie w przeglądaniu.

### 9.2. Co robią serwisy, które to robią dobrze

Przejrzałem listy wyników na żywo (19.12.2026): [Funda](https://www.funda.nl) (Amsterdam), [Hemnet](https://www.hemnet.se)
(Sztokholm), [Airbnb](https://www.airbnb.com) (Gdańsk) i [Otodom](https://www.otodom.pl) (Gdańsk). Wnioski są
zaskakująco zgodne:

1. **Zdjęcie robi połowę karty.** Proporcja około 4:3, zaokrąglone rogi, bez ramki wokół całej karty (Airbnb i Hemnet
   w ogóle nie rysują ramki karty).
2. **Pod zdjęciem są 3–4 linie tekstu i nic więcej.** Funda: cena, adres, kod i miasto, jedna linia „62 m² · 3 · C”.
   Hemnet: adres, szara dzielnica, „cena · pokoje”. Airbnb: typ, nazwa, daty, cena.
3. **Dwie wielkości pisma, dwa kolory.** Cena i adres są czarne, reszta szara. Pogrubiona jest tylko cena.
4. **Jedna plakietka, na zdjęciu.** Funda ma „Nieuw”, Hemnet „Betald placering”, Otodom „Dodane 5 dni temu”. Nigdy kilka.
5. **Ulubione to sama ikona na zdjęciu** (serce albo zakładka w prawym górnym rogu). Bez napisu i bez tła przycisku.
6. **Białe tło, pismo bezszeryfowe, jeden kolor marki** używany oszczędnie (Funda: niebieski dla linków, Hemnet: zielony
   dla aktywnego filtra).
7. **Szczegóły są osobnym widokiem.** Z karty nic się nie rozwija w miejscu: na komputerze jest panel albo strona, na
   telefonie pełny ekran.

Te same rzeczy powtarzają poradniki o „AI-looku” ([lista Refero](https://raw.githubusercontent.com/referodesign/refero_skill/f78b4eccf112d7a179b92afeafdd7e8684560ac2/references/anti-ai-slop.md),
[ban-lista ux-skill](https://github.com/Laith0003/ux-skill/wiki/Anti-AI-slop-ban-list.md),
[SaaSUI](https://www.saasui.design/blog/saas-ui-looks-ai-generated),
[Anthropic o skillu frontend-design](https://claude.com/blog/improving-frontend-design-through-skills)):
- Przeprowadź test karty: jeśli po zdjęciu ramki, cienia i tła nic nie tracisz, usuń kartę.
- Emoji zamień na jeden zestaw ikon liniowych.
- Kolor ma mieć znaczenie, a nie zdobić.
- Pokaż jedną liczbę jako główną, resztę zmniejsz.
- Jeśli wycięcie 30% tekstu poprawia stronę, tnij dalej.

### 9.3. Kierunek D w konkretach

Makieta: [`ui-makiety/kierunek-D.html`](ui-makiety/kierunek-D.html), z tymi samymi prawdziwymi ofertami.

**Lista (karta).** Zdjęcie 4:3 (na telefonie 3:2). Na nim są tylko: plakietka „Nowe” albo „30 tys. taniej” po lewej
i zakładka „Moja lista” po prawej. Pod zdjęciem:

```
678 tys. zł  koszt 755 tys.                 87 pkt
Kartuska, Siedlce
39,9 m² · 2 pok. · 5. piętro
Strefa A · tramwaj 2 min pieszo
Długa ulica – położenie niepewne      ← tylko gdy jest uwaga (czerwony) albo „warte obejrzenia” (zielony)
```

Ocena to zwykła liczba „87 pkt”. Jest zielona od 75 pkt, szara poniżej 45, a w przedziale między nimi czarna. Bez kółka
i bez paska. Na liście nie ma atutów, chipów, werdyktu Claude, przycisków ani trzech przystanków.

**Szczegóły.** Na komputerze otwierają się w panelu po prawej (lista zostaje widoczna, wybrana karta ma obwódkę), a na
telefonie na pełnym ekranie. Kolejno:
1. Galeria.
2. Cena, adres, jedna linia faktów.
3. Przyciski (Na listę, Nie dla nas, Wnętrze, Przejrzane, Ogłoszenie ↗).
4. Sekcje rozdzielone cienką linią: Pieniądze (cztery liczby), Ocena (paski bez kolorów, ujemne na czerwono), Dojazd
   i okolica, Plusy i uwagi, Ocena Claude, Historia i źródła, Nasza notatka.

Każda sekcja ma zwykły pogrubiony nagłówek bez kapitalików.

**Nagłówek.** Jedna linia: nazwa, data i „● 1 problem”, a po prawej „Kryteria”. Pod spodem zakładki jako tekst
z podkreśleniem aktywnej, bez pigułek i bez tła. Filtry szybkie to obrysowane pigułki, a aktywny jest wypełniony
czernią.

### 9.4. Tokeny D

```css
:root{
  --bg:#FFFFFF; --bg2:#F5F5F5;            /* tło, tło zastępcze zdjęcia, hover */
  --ink:#141414; --ink2:#474747; --mut:#6E6E6E; --line:#EAEAEA;
  --good:#0B7A4B;  /* taniej, ocena ≥75, „warte obejrzenia”, poniżej średniej dzielnicy */
  --warn:#BF3A2B;  /* uwagi, problem pobierania, ujemne punkty */
  --f:system-ui,-apple-system,BlinkMacSystemFont,"Segoe UI Variable Text","Segoe UI",Roboto,"Helvetica Neue",sans-serif;
}
@media (prefers-color-scheme:dark){:root{
  --bg:#121212; --bg2:#1D1D1D; --ink:#F1F1F1; --ink2:#C9C9C9; --mut:#9B9B9B; --line:#2A2A2A;
  --good:#45C486; --warn:#F07A6C;
}}
```

**Zasady stałe:**
- Kolorów jest sześć, bez żadnego akcentu: wybór pokazuje czerń i obwódka.
- Pismo ma 3 wielkości na liście (17 cena, 15 adres, 14 reszta) i 2 grubości (400 i 650). Cyfry mają `tabular-nums`.
- Zaokrąglenia: 12 px zdjęcia, 8 px przyciski, 999 px pigułki filtrów. Nic więcej.
- Cieni nie ma w ogóle (poza kółkami przycisków na zdjęciu w telefonie). Ramek kart nie ma.
- Ikony to cienkie linie 1,6 px, 18 px, tylko w przyciskach i w szczegółach. W atutach z Pythona emoji usuwa się przy
  renderowaniu (`plain()` w makiecie zdejmuje pierwszy znak; filtr tarasu zostaje na danych, bez zmian).
- Odstępy: 20 px między kolumnami, 28 px między wierszami kart, 4 px wewnątrz tekstu karty. Ciasno w grupie, luźno
  między grupami.

Kontrast liczony na białym/ciemnym tle przekracza 4,5:1 dla wszystkich kolorów tekstu: mut 5,1:1, good 5,4:1,
warn 5,4:1, a w ciemnym motywie 6,7–8,5:1.

### 9.5. Wdrożenie w `app/dashboard.py`

Kolejność jest jak w sekcji 7, ale prostsza, bo D niczego nie dodaje, tylko zdejmuje:

1. Podmienić `:root` i ciemny motyw na tokeny z 9.4. Usunąć wszystkie cienie i ramki `.of`.
2. Karta `oferta(x,'K'/'P')`:
   - zostawić `ofAdr`, `ofFakty` i jedną frazę dojazdu;
   - plakietkę i zakładkę przenieść na zdjęcie;
   - z `ofChips` zostawić tylko pierwszą uwagę jako tekst;
   - `ofClaude`, `ofAtuty`, `ofStops` i `ofAkcje` przenieść do poziomu R (szczegóły).
3. Poziom R na komputerze zrobić jako panel po prawej (`position:sticky`, szer. 440 px), a na telefonie jako pełny
   ekran z przyciskiem „wstecz”. Logika otwierania zostaje, zmienia się tylko miejsce.
4. Zakładki jako tekst z podkreśleniem, a nagłówek w jednej linii.
5. Emoji w atutach zdejmować przy renderowaniu.

Zrzuty D: `kierunek-D-jasny-komputer.jpg`, `kierunek-D-ciemny-komputer.jpg`, `kierunek-D-jasny-telefon.jpg`,
`kierunek-D-ciemny-telefon.jpg`, `kierunek-D-telefon-szczegoly.jpg` w [`ui-makiety/zrzuty/`](ui-makiety/zrzuty/).

