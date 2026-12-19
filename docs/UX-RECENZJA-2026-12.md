# Recenzja UX/UI raportu „Mieszkania Gdańsk” (grudzień 2026)

To recenzja tylko do czytania: kod, baza i Supabase pozostały bez zmian. Obejrzałem `dane/raport.html` z 19.12.2026
(stan po przebiegu 17:31) w Chrome w dwóch rozmiarach: komputer 1440 px i telefon 375 px (iPhone, skala 2×).
Przejrzałem też szablon w `app/dashboard.py` (`TEMPLATE`, wersja z logowaniem przez `write_web`). Numery linii
podaję według stanu z commita `48a334c`.

Zrzuty są w [`docs/ux-zrzuty/`](ux-zrzuty/): `d…` to komputer, `m…` to telefon, `makieta-…` to propozycja.
Makieta karty: [`docs/ux-makieta-karty.html`](ux-makieta-karty.html) (otwórz w przeglądarce, a „Szczegóły” rozwija kartę).

---

## 1. Najważniejsze w skrócie

1. **Jedna oferta ma co najmniej 11 różnych szablonów.** Każde miejsce składa wiersz od zera
   (`li` w `renderNews`, `renderToday`, `renderBest`, `flatRow`, `renderWt`, `renderFav`, popup mapy, trzy listy
   zmian/zniknięć). Dlatego panel nowości nie pokazuje strefy ani dojazdu, deweloperzy nie mają atutów (choć dane
   są), a Moja lista nie ma notki Claude ani piętra. Nie da się tego naprawić łataniem pojedynczych miejsc. Potrzebna
   jest jedna funkcja `oferta(x, poziom)`.
2. **Na telefonie raport jest praktycznie nieużywalny.** Zakładki zaczynają się dopiero **3 375 px od góry**
   (ok. 4 ekrany przewijania przez nagłówek, panel nowości i „Od wczoraj”). Tabele mają `min-width:960px`. Na ekranie
   375 px widać gwiazdkę, ocenę i pół tytułu, a cena, metraż i dojazd są poza ekranem (zrzuty `m04`, `m05`, `m07`).
3. **Najważniejsze dla właściciela liczby są schowane.** Koszt całkowity (od niego zależy budżet strefy) i rozbicie
   oceny są tylko w podpowiedzi po najechaniu myszą, a tego na telefonie nie ma. Strefa i dojazd są w szarym,
   drobnym tekście w kolumnie, która na 1440 px już wypada poza ekran (`d08`, `d10`).
4. **Za dużo szumu, za mało hierarchii.** Pełny tekst Claude (do 12 linii) robi z każdego wiersza blok
   o wysokości ok. 400 px, więc na ekranie mieszczą się 3–4 oferty (`d04`). „Od wczoraj” powtarza te same oferty co
   panel nowości (`d01`). Opis raty to akapit nad każdą zakładką. Domyślnie renderuje się 705 ofert, a strona ma
   **117 000 px** wysokości.
5. **Dobre fundamenty warto zachować.** Tryb ciemny, nowości trwające do „✓ przejrzane”, uczciwe daty RCN, spójne
   kolory oceny, wyszukiwarka po linku i wspólny stan pary w Supabase są w porządku. Zmiana dotyczy prezentacji, nie
   logiki ani danych. Wszystko da się zrobić w obecnym pliku, bez frameworka.

---

## 2. Inwentaryzacja: które pola oferty są widoczne w którym miejscu

Legenda: ✓ widać · ◐ częściowo albo tylko w podpowiedzi (hover, czyli nie na telefonie) · ✗ brak · n/d nie dotyczy.

| Pole | Nowości (panel) | Od wczoraj | Wszystkie oferty | Od deweloperów / Apartamenty | Rynek wtórny | Moja lista | Mapa (popup) | Zmiany cen / Zniknęły |
|---|---|---|---|---|---|---|---|---|
| Ocena (liczba) | ✓ | ◐ tylko „Nowe – wtórny” | ✓ | ✓ | ✓ | ✓ | ◐ tekst „ocena 90” | ✗ |
| Rozbicie oceny | ◐ hover | ◐ hover | ◐ hover | ◐ hover | ◐ hover | ◐ hover | ✗ | ✗ |
| Cena | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| zł/m² | ✗ | ✗ | ✗ | ✓ | ✓ | ✓ | ✗ | ✗ |
| % vs dzielnica | ✗ | ✗ | ✗ | ◐ chip w Uwagach | ✓ | ✗ | ✗ | ✗ |
| **Koszt całkowity** | ✗ | ✗ | ◐ hover na racie | ◐ hover | ◐ hover | ◐ hover | ✗ | ✗ |
| Rata | ✗ | ✗ | ✓ | ✓ | ✓ | ✓ | ✓ | ✗ |
| Metraż | ✓ | ◐ (wtórny bez m²) | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Pokoje | ✗ | ✗ | ✓ | ✓ | ✓ | ✓ | ✓ | ✗ |
| Piętro | ✗ | ✗ | ✓ | ✓ | ✓ (z liczbą pięter) | ✗ | ✗ | ✗ |
| Rok budowy | ✗ | ✗ | ◐ szary dopisek | ✗ (brak terminu oddania) | ✓ | ✗ | ✗ | ✗ |
| Adres (ulica) | ✓ | ✓ | ✓ | ◐ inwestycja + lokal | ✓ | ✗ (tytuł ogłoszenia) | ✓ | ◐ tytuł |
| Dzielnica | ✓ | ✓ | ✓ | ✗ (dane są) | ✓ | ✓ | ✓ | ✗ |
| **Strefa A/B/C** | ✗ | ✗ | ✓ | ✓ | ✓ | ✓ | ◐ tylko inwestycje | ✗ |
| **Dojazd** (+ życie okolicy) | ✗ | ✗ | ✓ | ✓ | ✓ | ✓ | ◐ tylko inwestycje | ✗ |
| **Atuty** (taras, siłownia, czynsz) | ✗ | ✗ | ✓ | ✗ (dane w 147 lokalach, widać tylko chip „siłownia”) | ✓ | ◐ zmieszane z uwagami | ✗ | ✗ |
| Uwagi (ostrzeżenia) | ✗ | ✗ | ✓ | ✓ (inny zestaw: `uwagiDev`) | ✓ (+ obniżka, „nowe”) | ◐ zmieszane z atutami | ◐ tylko wtórny | ✗ |
| Zdjęcia | ✗ | ✗ | ✓ | ✗ (brak danych) | ✓ | ✓ | ✗ | ✗ |
| RCN (transakcje) | ✗ | ✗ | ✓ | ✗ (dane `rcnInw` są) | ✓ | ✓ + „sprzedane za” | ✗ | ◐ „sprzedane” w Zniknęły |
| Ocena wnętrza 😍/🔨 | ✗ | ✗ | ✓ | n/d | ✓ | ✓ | ✗ | ✗ |
| Notka Claude | ✗ | ◐ sam werdykt (osobny kafelek) | ✓ pełna | ✗ | ✓ pełna | ✗ | ✗ | ✗ |
| NOWE / TANIEJ | ✓ | ✗ | ✓ | ✓ | ✓ + osobny chip „nowe” (3 dni) | ✓ | ✗ | ✗ |
| ☆ Moja lista | ✓ (osobny przycisk `star`) | ✗ | ✓ | ✓ | ✓ | ✓ | ✗ | ✗ |
| 👎 nie podoba się | ✓ | ✗ | ✓ | ✓ | ✓ | ✓ | ✗ | ✗ |
| ✕ ukryj | ✗ | ✗ | ✗ | ✗ | ✓ | ✗ | ✗ | ✗ |
| W ofercie od | ✗ | ✗ | ✓ | ✓ | ✓ | ◐ „Dodane” (inne pojęcie) | ✗ | ◐ data zmiany |
| Historia ceny | ◐ „było X” przy TANIEJ | ◐ zmiana z wczoraj | ✗ | ✓ wykres, od 1. ceny | ◐ chip obniżki | ◐ zmiana od dodania | ✗ | ✓ |
| Źródło / portal | ◐ „rynek wtórny” | ✗ | ✓ | ◐ link „historia” | ✓ z cenami i sprzedawcą | ◐ | ✗ | ✗ |
| Notatka pary | ✗ | ✗ | ✗ | ✗ | ✗ | ✓ (ostatnia kolumna) | ✗ | ✗ |

Gdzie jest każdy szablon w `app/dashboard.py`:

| Miejsce | Szablon | Linie |
|---|---|---|
| Panel nowości | `const li=` w `renderNews` + własny `star` | 236–237 |
| Od wczoraj | 6 osobnych `map(...)` w `renderToday` | 313–323 |
| Wszystkie oferty | `renderBest` | 383–384 |
| Od deweloperów i Apartamenty | `flatRow` (dwie gałęzie) + `uwagiDev` | 388–401 |
| Rynek wtórny | `renderWt` | 443–449 |
| Moja lista – mieszkania / inwestycje | `renderFav` | 473–486 |
| Mapa | `pop` (wtórny) i popup inwestycji | 501, 509–511 |
| Zmiany cen / Zniknęły | `dChanges`, `dGone`, `wGone` | 419, 421, 451 |

Wniosek: na 30 pól oferty tylko 2 (cena, ocena) wyglądają tak samo wszędzie. Panel nowości, czyli pierwsze, co
widzi para, pokazuje 6 z nich. Z jego wiersza nie wynika, dlaczego „Wielkopolska” ma 60 pkt (strefa C, tylko
planowana PKM, położenie niepewne). Trzeba to sprawdzać w innej zakładce.

---

## 3. Propozycja standardu: jedna karta oferty w trzech poziomach

Makieta: [`ux-makieta-karty.html`](ux-makieta-karty.html), zrzuty [`makieta-1-komputer.jpg`](ux-zrzuty/makieta-1-komputer.jpg)
i [`makieta-2-telefon.jpg`](ux-zrzuty/makieta-2-telefon.jpg).

### 3.1. Zasady

- **Jedna funkcja, jedna kolejność.** `oferta(x, poziom)` składa kartę z małych, wspólnych kawałków:
  `fOcena`, `fAdres` (z dzielnicą i strefą), `fCena` (cena, zł/m², vs dzielnica, koszt, rata), `fFakty`
  (m², pokoje, piętro, rok, czynsz), `fDojazd`, `fChipy` (atuty + uwagi), `fClaude`, `fRcn`, `fAkcje`. Poziom decyduje
  tylko o tym, ile z tego pokazać.
- **Deweloper i wtórny w tym samym układzie.** Wcześniej normalizacja do wspólnych nazw pól (`area`, `adr`,
  `photos`, `uwagi`, `rok`). Częściowo robią to już linie 171–176 (`P`, `W`). Brakujące pole zostaje w karcie jako
  „?”/szare pole, żeby karty się nie rozjeżdżały.
- **Kolejność od najważniejszego (kryteria z AGENTS.md):** ocena → adres + **strefa** → cena + **koszt całkowity** →
  metraż/pokoje/piętro/rok → **dojazd w minutach** → atuty (zielone) i uwagi (czerwone, pierwsza uwaga przed atutami)
  → werdykt Claude → RCN.
- **Akcje zawsze w tym samym miejscu i kolejności:** ☆ · 👎 · 😍 (tylko wtórny) · ✓ przejrzane. Na telefonie mają
  44 px i podpis.
- **Nic ważnego tylko w podpowiedzi.** Treść z `title=` (rozbicie oceny, koszt, punkty atutów) przechodzi do poziomu R.

### 3.2. Poziomy

| Poziom | Co pokazuje | Gdzie |
|---|---|---|
| **K – kompaktowy** (1 wiersz na komputerze, 4 linie na telefonie) | miniatura · ocena · NOWE/TANIEJ · adres, dzielnica, strefa · cena + koszt · m², pokoje, piętro · najbliższy dojazd (ikona + min) · 1 chip (najpierw najgorsza uwaga) + „+N” · akcje | panel/zakładka „Nowe”, listy zmian cen i zniknięć, popup mapy, rozwinięcie inwestycji w „Inwestycje” i Mojej liście |
| **P – pełny** (karta) | jak K, a do tego 3 zdjęcia, tytuł ogłoszenia, rok i czynsz, do 2 przystanków i okolica, wszystkie chipy, werdykt Claude + początek tekstu, 1 linia RCN, zł/m² vs dzielnica, rata, „w ofercie od” | Oferty (dawne „Wszystkie”), Rynek wtórny, Od deweloperów, Moja lista |
| **R – rozwinięty** (szczegóły) | rozbicie oceny paskami, rozbicie kosztu, pełny Claude, tabela aktów RCN, historia ceny (wykres), źródła i sprzedawcy, wspólna notatka, później opis ogłoszenia | po kliknięciu „Szczegóły” w K lub P; na komputerze rozwinięcie w miejscu, na telefonie pełny ekran z `#o=<id>` (link do wysłania partnerce) |

### 3.3. Telefon

- Ten sam HTML, inny CSS (`@media (max-width:700px)`). Karta P to pionowy stos: przewijane zdjęcia (`scroll-snap`),
  nagłówek, wiersz ceny, fakty, dojazd, chipy i pasek akcji 44 px na dole karty. K to miniatura po lewej i 4 krótkie
  linie po prawej.
- Zakładki przyklejone u góry (`position:sticky`), licznik nowości jako plakietka na zakładce „Nowe”. Panel nowości
  przestaje spychać treść.
- Filtry jako przewijane „pigułki” (Strefa A+B, Dojazd ≤ 15 min, Od 60 pkt, 2+ pok.) i przycisk „⚙ Filtry (N)”,
  który otwiera resztę. Sortowanie przez `<select>` zamiast klikania w nagłówki tabeli.
- Zostaje tryb ciemny (już działa).

### 3.4. Dlaczego karta zamiast tabeli (i dlaczego bez frameworka)

Tabela z 13–16 kolumnami nie mieści się nawet na 1440 px (`d08`: ucięte Dojazd, Atuty, Uwagi, „W ofercie od”), a na
telefonie nie działa wcale. Karta w CSS grid na komputerze nadal wygląda jak „wiersz” (zdjęcia | treść | cena), więc
nie traci porównywalności, a na telefonie składa się w pion bez osobnego szablonu. Framework nie jest potrzebny.
Szablony to już template literals, a do dwóch kart po stronie pary wystarczy jedna funkcja i `innerHTML` jak dziś.
Wersja z logowaniem (`write_web`) nie wymaga żadnych zmian, bo podmienia tylko `D` i `LS`.

---

## 4. Ocena UX/UI – problemy z dowodami

### 4.1. Nawigacja i struktura

- **N1. Zakładki zakopane pod nowościami.** Kolejność w HTML: tytuł → meta → Kryteria → `#news` → `#today` → `#tabs`
  (`app/dashboard.py:57–68`). Na telefonie zakładki są na 3 375 px (`m01`), na komputerze ok. 1 500 px (`d01`).
  → Zakładki przyklejone pod tytułem; nowości jako zakładka „Nowe (13)” i domyślny widok, gdy są nieprzejrzane.
- **N2. Siedem zakładek, w tym dwie mało przydatne.** „Apartamenty inwestycyjne” właściciel uważa za sygnał
  ostrzegawczy (AGENTS.md), a „Wszystkie oferty” / „Od deweloperów” / „Rynek wtórny” to ta sama lista z innym filtrem
  i innym zestawem kolumn. → 5 zakładek: **Nowe · Oferty** (filtr rynku: oba / deweloper / wtórny; apartamenty jako
  przełącznik) **· Inwestycje · Mapa · Moja lista**. „Zmiany cen” i „Zniknęły” jako zwinięte sekcje pod Ofertami.
- **N3. Duplikat „Od wczoraj”.** Sześć kafelków (`renderToday`, 313–323) powtarza 9 ofert z panelu nowości w trzecim,
  jeszcze uboższym formacie. Kafelki „nic” zajmują ekran (`d01`, `m03`). → Usunąć. To, czego nowości nie mają
  (zmiany cen deweloperów, zniknięcia), dać jako sekcje w zakładce „Nowe”.
- **N4. Stan źródeł na samym dole strony** (`#health`, 541), po 117 000 px. Właściciel nie zobaczy, że trojmiasto.pl nie
  pobiera się od 10 dni (sytuacja z 7–17.12). → Kropka w nagłówku „● źródła OK / ● 2 problemy” z rozwinięciem.
- **N5. Akapit „Kolumna Rata” nad każdą zakładką** (`#rataInfo`, 69 i 530–535). → Przenieść do „Kryteria i założenia”.
  W karcie zostaje rozbicie kosztu w poziomie R.

### 4.2. Hierarchia informacji

- **H1. Najważniejsze kryteria są drugorzędne wizualnie.** Strefa to szara pigułka 12 px, dojazd ma 11,5 px
  (`.src`), a koszt całkowity jest tylko w `title` komórki raty (`rataCell`, 373). Rok budowy jest w szarym dopisku
  (`renderBest`, 383). → Koszt całkowity pod ceną, strefa jako litera w obramowaniu przy adresie, dojazd w minutach
  z ikoną i kolorem (zielony tramwaj/SKM, bursztynowy PKM „plan.”).
- **H2. Tekst Claude dominuje.** Pełny `x.review.text` w kolumnie oferty (383, 446) daje wiersz o wysokości ok. 400 px
  (`d04`, `d08`). → Werdykt jako kolorowa plakietka + 120 znaków, całość w poziomie R.
- **H3. Kolory oceny sugerują alarm.** Nowości „w Twoim limicie” mają oceny 22–40, więc panel jest na czerwono (`d02`).
  Czerwony `#b3412e` jest też kolorem uwag i podwyżek. → Poniżej 45 pkt szary, a czerwony tylko dla ostrzeżeń.
- **H4. „W limicie” to nie „w budżecie”.** Przykład: GreenLine A.5.6 ma `in_limit: true` i jednocześnie notkę „ponad
  budżet strefy B (720 tys.)”. Nagłówek nowości mówi „w Twoim limicie: 9”, a linia „Pobranie” niżej mówi „w Twoim
  limicie: 7” (246 vs 229, różne zbiory). → Jedno słowo i jedna definicja. Proponuję „w kryteriach” (metraż,
  piętro, rok, zł/m²) i osobno „w budżecie strefy” jako chip. Obie liczby liczyć z tego samego zbioru.
- **H6. Mapa w większości czerwona** (`d11`): ogłoszenia w kryteriach z oceną < 45 zasłaniają te kilka dobrych,
  a granic stref A/B nie widać. → Domyślnie suwak „od 50 pkt” na mapie, szare kropki dla < 45, półprzezroczysty
  obrys Dolnego Tarasu (strefa A) i okręgi 850 m wokół tramwaju/SKM (strefa B). Popup jako karta K.
- **H5. Dwa różne „nowe”.** Plakietka NOWE (od Twojej wizyty, `newBadge`, 222) i szary chip „nowe” (3 dni od
  pobrania, `renderWt`, 445). → Zostawić tylko NOWE/TANIEJ.

### 4.3. Tabele na telefonie i gęstość

- **T1. Tabele 960+ px na ekranie 375 px.** `table{min-width:960px}` (27). Pierwszy wiersz „Wszystkich” ma 1 908 × 425 px
  (pomiar w Chrome). Kolumna akcji zajmuje 1/3 szerokości ekranu, a reszta wymaga przewijania w bok (`m04`, `m05`,
  `m06`, `m07`). Notatka w Mojej liście, czyli jedyne pole edycji pary, jest w ostatniej kolumnie, czyli najdalej.
  → Karty (sekcja 3).
- **T2. Wtórny nie mieści się nawet na komputerze.** 16 kolumn w `renderWt` (`d08`), 14 w Mojej liście (`d10`).
  Atuty i Uwagi są za przewijaniem w bok.
- **T3. Wszystko renderowane naraz.** Domyślnie „Top: Wszystkie” (`bN`, 77) → 705 ofert w „Wszystkich”, 3 356 wierszy
  `tr` łącznie z tabelkami RCN, strona ma 117 088 px, a DOM ok. 7,9 MB HTML. Każde ☆ wywołuje `renderAll()` i przerysowuje
  6 widoków (537). Na telefonie to czuć. → Domyślnie Top 50 i „Pokaż kolejne 50”. Renderować tylko widoczną zakładkę.
- **T4. Brak jednego miejsca ze wszystkim o ofercie.** Każdy widok próbuje pokazać wszystko w wierszu, bo nie ma
  widoku szczegółów. → Poziom R z adresem `#o=…`.

### 4.4. Filtry i suwaki

- **F1. Każda zakładka ma inny zestaw filtrów.** Wszystkie: rynek, pokoje, dodane, Top N, dojazd, w limicie, suwak,
  apartamenty. Wtórny: dodane, dzielnica, suwak, dojazd, limit, siłownia, taras, odrzucone, bez pokoi. Deweloperzy:
  inwestycja, pokoje, limit, siłownia, bez dojazdu i suwaka (74–81, 89–91, 117–120). **Nigdzie nie ma filtra strefy**,
  choć to główne kryterium budżetu. → Jeden pasek: szukaj · strefa A/B/C · dojazd · pokoje · koszt do · od X pkt ·
  nowe · z siłownią · z tarasem · ukryj 👎. Na telefonie pigułki + „Filtry (N)”.
- **F2. Pamiętane są tylko suwaki** (522). Pozostałe filtry wracają do domyślnych po odświeżeniu. → `LS` dla całego
  paska (klucze lokalne, nie w `SH`/`ME`).
- **F3. Placeholder wyszukiwarki ucięty** („Szukaj: ulica, dzielnic…”, `d04`, `d08`). Suwak 140 × 16 px z wartością
  w osobnym `<b>` trudno przesunąć palcem o 5 pkt. → Na telefonie `select` „od 0/50/60/70/80 pkt” albo pigułki.

### 4.5. Kolory, typografia, ikony i etykiety

- **K1. Brak skali typografii.** Treść 14 px, `h2` 16 px (prawie jak treść), wiele elementów 10–12,5 px: `.newb` 10 px,
  `.src` 11,5 px, `.rcn` 12 px, `.why` 11 px (13–51). Na telefonie to najczęściej czytane informacje. → Skala
  12 / 13,5 / 15 / 17 / 20, treść 15 px na telefonie, nic ważnego poniżej 12 px.
- **K2. Ikony z różnych porządków.** Atuty mają emoji (☀ 🅿 📦 🏋), siłownia u deweloperów jest zielonym chipem tekstowym
  („siłownia”, 395), na mapie ★ oznacza PKM, a w tabelach ★ oznacza Moją listę. 😍 bez oceny wygląda jak
  wyłączony (`filter:grayscale(1);opacity:.35`, 45), podobnie 👎 (44). → Słownik `IKONY` w jednym miejscu: PKM na mapie
  innym znakiem niż ★, nieaktywne akcje w kolorze tekstu wyciszonego zamiast przezroczystości.
- **K3. Nazwy kolumn i pojęć się różnią:** „Oferta” / „Ogłoszenie” / „Lokal”, „Gdzie”, „W ofercie od” / „Dodane”,
  „Atuty i uwagi” (razem) vs osobne kolumny, „Uwagi” u deweloperów zawierają też atuty i ceny.
- **K4. Nieprawdziwe teksty w wersji online:** „Lista i notatki zapisują się w tej przeglądarce” (110, 138), choć
  online są w Supabase i wspólne dla pary. Przyciski „Zapisz kopię listy” z czerwonym „brak kopii – zapisz ją” (`d10`)
  online niepotrzebnie straszą. → W `write_web` podmienić te teksty albo czytać `window.__LS` i dobrać tekst.
- **K5. Moja lista pokazuje tytuł ogłoszenia zamiast adresu** (`renderFav`, 484), w przeciwieństwie do innych zakładek
  (`tlink`). Po zmianie tytułu przez biuro ofertę trudno rozpoznać.

### 4.6. Dostępność

- **D1. Cele dotyku za małe.** Zmierzone na 375 px: ☆ 19 × 22 px, checkboxy 13 × 13, suwak 16 px wysokości,
  przycisk „✓ przejrzane” ok. 22 px. Zalecenie Apple/WCAG 2.5.8 to min. 24 px, a wygodnie 44 px. → `.ib` min. 40 × 40
  na telefonie, większe checkboxy (`accent-color` + `transform:scale(1.3)` albo pigułki).
- **D2. Kontrast jest w większości dobry:** tekst wyciszony 5,0–5,4:1, linki 6,9:1, chipy uwag 5,0:1. Słabe miejsca:
  biały na `#a07a2c` (ocena 45–59) 3,95:1 i biały na `#d9480f` (NOWE, 10 px) 4,3:1. Oba są za niskie dla tak małego
  tekstu. Wiersze ponad limitem mają `opacity:.5` (33), wiersze z 👎 `.45` (44), więc tekst spada poniżej 3:1. → Ciemniejsze
  tło NOWE (`#c2410c`) i oceny 45–59 (`#8a6a1f`), wyszarzanie kolorem tła zamiast przezroczystości.
- **D3. Informacje tylko w `title`** (rozbicie oceny, koszt, punkty atutów, powód 👎) są niedostępne dotykiem
  i z czytnika ekranu. → Poziom R.
- **D4. Kolor jako jedyny nośnik:** obniżka/podwyżka (`.down`/`.up`) ma znak ±, więc jest OK. Strefa C jest tylko
  czerwonawym tekstem. → Litera A/B/C zawsze widoczna (jest już w etykiecie, zostawić).

### 4.7. Co działa dobrze (nie psuć)

Nowości zostają do „✓ przejrzane” i są pogrupowane po dniach, a przyciski działają per dzień. Plakietki NOWE/TANIEJ
działają we wszystkich tabelach. Tryb ciemny jest dopracowany (13 zmiennych CSS). RCN ma uczciwą datę „dane do
02.2026” i „przybl.”. Wyszukiwarka znajduje ofertę po wklejonym linku. 👎 z powodem trafia na koniec listy.
Wspólny stan pary ma 3-stronne scalanie.

---

## 5. Lista zmian z priorytetami

Szacunki: **S** = do 2 h, **M** = pół dnia do dnia, **L** = 2–3 dni pracy agenta z testami (`node --check`,
`--tylko-raport`, zrzut na 375 px). Linie w `app/dashboard.py`.

### Szybkie wygrane (można od razu, każda osobno)

| # | Zmiana | Gdzie | Praca |
|---|---|---|---|
| Q1 | Panel nowości: do `li` dopisać strefę, najbliższy dojazd (min), pierwszą uwagę i 1–2 atuty, koszt całkowity, piętro i werdykt Claude (ikona). Łata do czasu karty z S1, ale właściciel zobaczy różnicę od razu. | 236–237 | S |
| Q2 | Usunąć „Od wczoraj” albo zwinąć je do `<details>` z samymi zmianami cen deweloperów i zniknięciami | 67, 313–323 | S |
| Q3 | Zakładki pod tytułem i przyklejone (`position:sticky;top:0`), panel nowości pod zakładkami | 66–68, CSS 35–36 | S |
| Q4 | Koszt całkowity widoczny pod ceną (`<span class="net">koszt 624 tys.</span>`) we wszystkich tabelach | `rataCell` 373 + komórki ceny | S |
| Q5 | Claude: werdykt jako plakietka + 120 znaków, reszta w `<details>` | 383, 446 | S |
| Q6 | Akapit o racie do „Kryteriów” | 69, 530–536 | S |
| Q7 | Cele dotyku i czcionki na telefonie: `@media(max-width:700px){.ib{min-width:40px;min-height:40px}…}`, `.newb` 11 px, `.src` 12,5 px | CSS 13–51 | S |
| Q8 | Domyślnie Top 50 w „Wszystkich”, rysować tylko widoczną zakładkę w `renderAll` | 77, 537 | S |
| Q9 | Deweloperzy: kolumna Atuty (`atutyHtml`) i dzielnica, `rcnBox` w nazwie lokalu (dane już są) | `flatRow` 397–401 | S |
| Q10 | Jedna definicja „w limicie” w panelu nowości i linii pobrania (te same liczby), usunąć szary chip „nowe” | 229, 246, 445 | S |
| Q11 | Teksty „zapisują się w tej przeglądarce” i „brak kopii” zależne od wersji (lokalna / online) | 110, 138, 458, `write_web` | S |
| Q12 | Kolory: ocena < 45 szara, ciemniejsze NOWE i ocena 45–59, wyszarzanie bez `opacity` | 33, 44, 46, 158 | S |

### Średnie

| # | Zmiana | Gdzie | Praca |
|---|---|---|---|
| S1 | **Wspólny komponent `oferta(x, poziom)`** z kawałkami `fAdres`, `fCena`, `fFakty`, `fDojazd`, `fChipy`, `fClaude`, `fRcn`, `fAkcje` i jednym CSS `.of-k`/`.of-p`. Najpierw podłączyć Nowe i Rynek wtórny, potem Wszystkie, Deweloperów, Moją listę, popup mapy i listy zmian. Normalizacja pól dewelopera/wtórnego w jednym miejscu (rozszerzyć 171–176). Usunąć `li`, `flatRow`, szablony w `renderBest`/`renderWt`/`renderFav`. | nowa sekcja po `fotki` (~181); zastępuje 237, 316–321, 383, 397–401, 446, 484, 501 | L |
| S2 | **Układ na telefon**: karty P/K w CSS grid, `@media(max-width:700px)` składa je w pion; sortowanie przez `<select>` (`sortState` zostaje) | CSS + `sorter` 370 | M (razem z S1) |
| S3 | **Poziom R / szczegóły** z `#o=<id>`: rozbicie oceny paskami (`x.parts`, maksima z `config.json`), rozbicie kosztu (`kosztTip` 165), pełny Claude, `rcnBox`, `spark`, źródła, notatka | nowa funkcja; obsługa hash w `show` 518 | M |
| S4 | **Wspólny pasek filtrów** z filtrem strefy, pamiętany w `LS`; na telefonie pigułki + „Filtry (N)” | 74–81, 89–91, 117–120, 376–382, 408–412, 440–441 | M |
| S5 | **Zakładki 7 → 5** (Nowe · Oferty z filtrem rynku · Inwestycje · Mapa · Moja lista); Apartamenty jako przełącznik, Zmiany/Zniknęły jako zwinięte sekcje | `TABS` 516, widoki 71–144 | M |
| S6 | **Moja lista ze statusem procesu**: do obejrzenia / umówione / obejrzane / odpada (wspólny klucz `status` w `SH`, 582), notatka widoczna w karcie P | `renderFav` 472–487, `LOGIN` 582 | M |
| S7 | Stan źródeł w nagłówku (kropka + rozwinięcie problemów) | `meta` 306, `health` 541 | S–M |

### Duże

| # | Zmiana | Gdzie | Praca |
|---|---|---|---|
| L1 | **Lżejsza strona** (S6 z poprzedniej recenzji): stronicowanie po 50, opisy i listy aktów RCN dociągane przy rozwinięciu, mniejszy `raport.json` (tylko aktywne + zniknięte 30 dni) | `write`/`write_web` + Python generujący `wt` | L |
| L2 | **Widok „Dziś” na telefon** (F4 z recenzji) – po S1–S3 to głównie zakładka „Nowe” z kartami P, max 10, z przyciskami 44 px | po S1 | M |
| L3 | **Wydzielenie JS do `app/raport.js`** (N5 z recenzji), wklejanego w `write` jak dziś `__DATA__`. Zrobić w pierwszym commicie S1, bo nowy komponent to dużo nowych linii | `TEMPLATE` 149–543 | M |
| L4 | **Porównanie 2–3 ofert obok siebie** (z Mojej listy) – karty R w kolumnach; przydatne przy decyzji we dwoje | nowy widok | M–L |

### Czego nie robić

- Nie przepisywać na React/Vue/Svelte. Szablony to już template literals, a problemem jest liczba szablonów, nie brak
  frameworka. Do tego zasady projektu zabraniają zależności z `npm` i budowania.
- Nie dodawać biblioteki CSS (Tailwind, Bootstrap). Wystarczy ok. 120 linii własnego CSS.
- Nie wprowadzać automatycznego wygaszania nowości (AGENTS.md, zasada 3). Zakładka „Nowe” ma zachować zachowanie
  panelu.

---

## 6. Proponowana kolejność wdrożenia

1. **Dzień 1 – szybkie wygrane** Q3, Q2, Q4, Q5, Q6, Q7, Q8, Q1 (jeden czat, jeden commit na zmianę). Po nich
   raport na telefonie jest czytelny, a nowości pokazują strefę i dojazd.
2. **L3 + S1 + S2 – komponent karty i układ na telefon** (osobny czat). Najpierw Nowe i Rynek wtórny, porównanie
   zrzutów 375/1440 px, potem pozostałe miejsca. Q9, Q10 i Q12 wchodzą tu same.
3. **S3 – szczegóły oferty** z linkiem `#o=…`.
4. **S4 + S5 – filtry i zakładki.**
5. **S6, S7, L1, L2** według potrzeb (Moja lista ze statusami przyda się, gdy zaczną się oglądania).

Każdy krok kończy się jak zwykle: `unittest`, `monitor.py --tylko-raport`, `node --check` na wyciągniętym skrypcie
i dodatkowo zrzut `dane/raport.html` na 375 px i 1440 px (np. Chrome headless, jak przy tej recenzji).

---

## 7. Zrzuty

| Plik | Co pokazuje |
|---|---|
| [d01-gora-strony](ux-zrzuty/d01-gora-strony.jpg) | nagłówek, panel nowości i „Od wczoraj” (duplikat), zakładki dopiero niżej |
| [d02-panel-nowosci](ux-zrzuty/d02-panel-nowosci.jpg) | skrócony wiersz nowości: bez strefy, dojazdu i atutów; czerwone oceny |
| [d03-od-wczoraj](ux-zrzuty/d03-od-wczoraj.jpg) | sześć kafelków, trzy puste |
| [d04-zakladka-wszystkie](ux-zrzuty/d04-zakladka-wszystkie.jpg) | wiersze o wysokości ok. 400 px przez tekst Claude; brak zł/m² |
| [d05-zakladka-deweloperzy](ux-zrzuty/d05-zakladka-deweloperzy.jpg) | brak atutów, dzielnicy i RCN; Dojazd ucięty |
| [d06-zakladka-apartamenty](ux-zrzuty/d06-zakladka-apartamenty.jpg) | osobna zakładka dla kategorii odradzanej |
| [d07-zakladka-inwestycje](ux-zrzuty/d07-zakladka-inwestycje.jpg) | tabela inwestycji |
| [d08-zakladka-wtorny](ux-zrzuty/d08-zakladka-wtorny.jpg) | 16 kolumn: Atuty i Uwagi poza ekranem 1440 px |
| [d09-rcn-rozwiniete](ux-zrzuty/d09-rcn-rozwiniete.jpg) | rozwinięte transakcje RCN w wierszu |
| [d10-moja-lista](ux-zrzuty/d10-moja-lista.jpg) | tytuł zamiast adresu, atuty z uwagami w jednej kolumnie, notatka poza ekranem |
| [d11-mapa](ux-zrzuty/d11-mapa.jpg) | mapa i legenda |
| [d12-kryteria-kredyt](ux-zrzuty/d12-kryteria-kredyt.jpg) | rozwinięte „Kryteria i założenia” |
| [d13-stopka-stan-zrodel](ux-zrzuty/d13-stopka-stan-zrodel.jpg) | stan źródeł na samym dole |
| [m01-gora-strony](ux-zrzuty/m01-gora-strony.jpg) | telefon: 4 ekrany nowości przed zakładkami |
| [m02-panel-nowosci](ux-zrzuty/m02-panel-nowosci.jpg) | telefon: panel nowości |
| [m03-od-wczoraj](ux-zrzuty/m03-od-wczoraj.jpg) | telefon: kafelki „nic” jeden pod drugim |
| [m04-wszystkie](ux-zrzuty/m04-wszystkie.jpg) | telefon: tabela ucięta po tytule, bez ceny |
| [m05-wtorny](ux-zrzuty/m05-wtorny.jpg) | telefon: to samo w Rynku wtórnym |
| [m06-deweloperzy](ux-zrzuty/m06-deweloperzy.jpg) | telefon: deweloperzy |
| [m07-moja-lista](ux-zrzuty/m07-moja-lista.jpg) | telefon: Moja lista, notatka niewidoczna |
| [m08-mapa](ux-zrzuty/m08-mapa.jpg) | telefon: mapa |
| [m09-inwestycje](ux-zrzuty/m09-inwestycje.jpg) | telefon: inwestycje |
| [makieta-1-komputer](ux-zrzuty/makieta-1-komputer.jpg) | propozycja: poziomy K, P i R na komputerze |
| [makieta-2-telefon](ux-zrzuty/makieta-2-telefon.jpg) | propozycja: zakładka „Nowe” (K) i „Oferty” (P) na 375 px |

Uwaga do zrzutów: zrobione w świeżym profilu przeglądarki (wersja lokalna, `localStorage`). Do Mojej listy dodałem
na potrzeby zrzutu 7 ofert i 2 inwestycje oraz jedno 👎. To dane tylko w profilu tymczasowym. Ani `dane/`, ani
Supabase nie zostały zmienione.
