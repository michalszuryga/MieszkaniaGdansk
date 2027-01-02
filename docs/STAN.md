# Stan projektu i dziennik decyzji

Dokument przekazania dla nowych czatów i agentów. Czytaj po `AGENTS.md` i `README.md`. Aktualizuj go
(sekcje „Co gdzie działa” i „Otwarte sprawy”) po każdej większej zmianie. Ostatnia aktualizacja: 2026-12-28 (Letnica w strefie B; laptop domowy, Linea, Platynowe).

## Co gdzie działa

| Element | Gdzie | Kiedy | Uwagi |
|---|---|---|---|
| Pobieranie ofert (z trojmiasto.pl) | Mac właściciela, launchd `pl.mieszkania-gdansk.monitor` → `monitor.py --chmura` | 8:00, tylko gdy Mac włączony | kopia plist sprzed zmiany: `dane/kopie/` |
| Pobieranie ofert (bez trojmiasto.pl) | GitHub Actions `pobieranie.yml` | cron 8:00 i 15:00 UTC (GitHub spóźnia się o godziny) | `--pomin-jesli-zrobione`: pomija, jeśli dziś już było jakiekolwiek pobranie |
| Ocena opisów przez Claude | GitHub Actions (ten sam workflow) | po pobraniu | **czeka na sekret `CLAUDE_CODE_OAUTH_TOKEN`** (bez niego krok się pomija) |
| Ocena opisów przez Claude (stara) | zadanie zaplanowane w aplikacji Claude na Macu: „rynek-wtorny-ocena-opisow” | 8:45 | pobiera/odsyła pliki przez `app/chmura.py`; wstrzymać po pierwszym udanym przebiegu w Actions |
| Pobieranie na żądanie | Mac: dwuklik `Uruchom teraz.command` (poza repo, `--chmura`) albo GitHub → Actions → „Run workflow” (bez trojmiasto.pl; „Tylko odśwież raport” = sam raport) | kiedy chcesz | Mac odświeża **dane** strony online (`web/raport.json`), nie jej wygląd; przy trwającym przebiegu czeka (blokada) |
| Strona | GitHub Pages https://michalszuryga.github.io/MieszkaniaGdansk/ | wygląd: tylko po przebiegu GitHuba (job „strona”) | logowanie kodem z maila; dane z Supabase Storage `web/raport.json`. **Zmiana w `app/dashboard.py` trafia online dopiero po „Run workflow”** (właściciel klika sam) |
| Baza i stan | Supabase, projekt `mieszkania-gdansk`, bucket `mieszkania` (`db/…`) | — | Mac i GitHub pracują na **jednej** bazie w chmurze |
| Ulubione, „nie interesuje”, ukryte | Supabase, tabela `mieszkania_stan`, scope `wspolne` | — | wgrane 2026-12-17 z kopii `~/Downloads/moja-lista-2026-11-29.json` (lokalnie u właściciela) |
| Ceny transakcyjne (RCN) | w każdym przebiegu pobierania (Mac, GitHub) – `app/rcn.py` | do 60 zapytań WFS na przebieg; co 7 dni 1 zapytanie o nowe dane (`rcn_stan`) | czy geoportal wpuszcza serwery GitHuba – nie sprawdzone; błąd trafia do „Problemy”, Mac i tak dociąga |
| Mail z nowościami | tylko z GitHub Actions (SMTP jest w GitHub Secrets, nie w `.env` na Macu – właściciel dopisze sam); GitHub pomija przebieg, gdy Mac już pobrał → dziś zwykle **bez maila** | gdy są nowości w limicie | tabela HTML, każda oferta raz (`db/wyslane_mailem.json`, w chmurze od 20.12); zwykły parter nie idzie mailem |
| Parter (rynek wtórny) | pobieranie (Otodom `GROUND`, trojmiasto bez filtra), ocena `rynek_wtorny.score`, raport | od 2026-12-21 | zwykły parter −15 pkt i poza limitem; „wysoki parter” (opis / Claude) bez kary; decyzja „Parter OK / nie” – wspólny klucz `parter` w `mieszkania_stan` |
| Laptop domowy 24/7 | Ubuntu (WSL), `/home/michal/MieszkaniaGdansk`, cron użytkownika `michal` → `monitor.py --chmura` | 7:00, od 2026-12-29 | próba 28.12 udana (13 min, z trojmiasto.pl); log `dane/cron.log`; wysyła też maile (SMTP w `.env`) |

## Dziennik ważnych zmian

- **2026-11-29** – przeniesienie do chmury (Supabase + GitHub Actions + Pages); osobny projekt Supabase (nie JOffers).
- **2026-11-30** – zapasowe źródło dane.gov.pl nie dodaje już sprzedanych lokali jako nowych (fałszywe „nowe” w K48).
  K48: termin oddania poprawiony na II kw. 2028.
- **2026-12-17**:
  - Mac przestawiony na `--chmura`; dzisiejsza baza z Maca wgrana do chmury (kopie obu baz: `dane/kopie/`).
  - Mail przerobiony: tylko oferty w limicie, HTML z klikalnymi tytułami, bez błędów technicznych, bez duplikatów.
  - `--pomin-jesli-zrobione` pomija przy *każdym* dzisiejszym przebiegu (wcześniej GitHub nigdy nie pomijał, bo
    zawsze miał błąd 403 z trojmiasto.pl → dwa przebiegi i zdublowane maile).
  - Rynek wtórny: tytuł i link ogłoszenia odświeżane przy każdym pobraniu z listy wyników (wcześniej tylko
    przy pierwszym – po zmianie tytułu przez biuro oferty nie dało się znaleźć w wyszukiwarce raportu).
  - Wyszukiwarka raportu (Wszystkie oferty, Rynek wtórny) znajduje ofertę także po wklejonym linku albo numerze
    ogłoszenia (trojmiasto `ogl…`, Otodom `ID…`) – pasuje do każdej połączonej kopii, nawet przy starym tytule.
  - Ogłoszenia z nierealną ceną (< 7 000 zł/m² albo < 250 tys.) → ocena 0 i notka „podejrzana cena”.
  - **Błąd „znikających” ogłoszeń:** ogłoszenie, którego nie było na przeglądanych stronach wyników, było od razu
    oznaczane jako zniknięte – a starsze ogłoszenia po prostu spadają poza limit stron. Teraz `still_live()`
    otwiera ogłoszenie i oznacza je dopiero przy 404/410/„zablokowane”. Naprawa wsteczna przywróciła 168 ogłoszeń
    (log: `dane/naprawa_znikniete.log`).
  - Ocena Claude przeniesiona do GitHub Actions (`app/ocena_claude.md`, model Sonnet, krok bez dostępu do sekretów).
  - **Ceny transakcyjne z RCN** (`app/rcn.py`): przy ofertach rynku wtórnego „Transakcje w budynku” (szczegóły po
    kliknięciu), przy lokalach deweloperów – najbliższy budynek z transakcjami (zwykle brak, bo budynki nowe);
    w „Moja lista” przy zniknętych ulubionych „sprzedane za X (akt RRRR-MM)”. Pobierane w zwykłym przebiegu: do 60
    zapytań WFS (odstęp 1,5 s), obszar odświeżany co 30 dni (od 17.12 inaczej – patrz niżej); kolejność: aktywne w limicie wg oceny → zniknięte z oceną
    50+ → inwestycje → reszta. Tabele `rcn_lokale`, `rcn_zapytania` w tej samej bazie. Błąd RCN nie przerywa przebiegu.
  - RCN: zamiast odświeżania obszarów co 30 dni – raz w tygodniu jedno zapytanie (`rcn.sprawdz_stan`, ok. 0,5 s) o
    najnowsze `TRAN_WERSJA_ID` (data wgrania) dla TERYT 2261. Gdy się zmieni, wszystkie obszary w `rcn_zapytania`
    są oznaczane do ponownego pobrania (60 na przebieg); bez zmian – tylko nowe obszary, zapas co 180 dni. Stan w
    tabeli `rcn_stan`. Jednorazowa analiza „ile można urwać” (`Analiza RCN 2026-12.html`, poza repo).
  - **Poprawki z recenzji** (`docs/RECENZJA-2026-12.md`, szybkie wygrane + K1–K3, K5, K6, S1):
    - Nowe kryteria oceny: strefy A/B/C (`config.json` → `strefy`: Dolny Taras / do 850 m do tramwaju-SKM /
      reszta) z premią i własnym budżetem (800 / 720 / 650 tys.); planowana PKM najwyżej 10 pkt i nie spełnia
      warunku dojazdu (sama PKM → ocena max 50); cena = kwota (20, pełne do 650 tys.) + zł/m² na tle mediany
      **ofert z budynków od 2000 r.** w dzielnicy z własnej bazy (15; `rynek_wtorny.mediany_ofert`), zamiast
      mediany transakcji z `mediany_dzielnic` (ta została tylko do kafelków w raporcie).
    - Atuty (część „atuty” −3…10): siłownia na osiedlu +4 / plenerowa +1, taras-balkon-loggia ≥ 8 m² +3,
      ≥ 15 m² +5 (metraż z opisu), czynsz ≤ 8 zł/m² +4, ≤ 10 +2, ≥ 17 −3 („wysoki czynsz”). Raport: kolumna
      „Atuty” (zielone, sortowalna, w podpowiedzi rozbicie punktów) w Rynku wtórnym i Najlepszych, filtry
      „z siłownią” i „z dużym tarasem”, strefa nad dojazdem. Instrukcja Claude zaktualizowana.
    - Typ przystanku `tramwaj_budowa` (budowany tramwaj liczy się prawie jak tramwaj): Nowa Politechniczna
      (Morena–Wrzeszcz, budowa od XI 2026, otwarcie planowane jesienią 2029, 7 przystanków). Miasto nie podało
      lokalizacji przystanków – 7 punktów w `przystanki.json` to **przybliżenie** (skrzyżowania na trasie z OSM:
      Jaśkowa Dolina/Rakoczego, Jaśkowa Dolina/Wileńska, Wileńska/Morenowa, Wileńska–Dolina Królewska,
      Dolina Królewska/Sobieskiego, Sobieskiego/Traugutta, Bohaterów Getta Warszawskiego). Poprawić, gdy będą
      oficjalne.
    - Parametry PKM w `config.json` → `ocena.pkm_pkt` i `ocena.pkm_limit`. Na prośbę właściciela złagodzone
      z 10/8/5 pkt i limitu 50 do **18/14/9 pkt i limitu 65** (tanie oferty przy PKM wracają na ok. 60–70 pkt,
      drogie peryferia nadal nisko przez budżet strefy C).
    - Moja lista: kolumny „Dojazd” (ze strefą) oraz „Atuty i uwagi”.
  - **trojmiasto.pl: od ok. 7.12 nie pobierało się nic** – portal zmienił listę wyników (zniknął JSON-LD
    „Product”), a parser przy pustej stronie po cichu kończył. Teraz czyta HTML (`<article id="ogl-…">`,
    `_trm_articles`), a pusta 1. strona to błąd w „Problemach”. Opis ogłoszenia: z `<div class="ogl__description">`.
    Ogłoszenia z 7–17.12 dociągną się tylko, jeśli są jeszcze na przeglądanych stronach (10 stron).
  - **F1 – zdjęcia:** kolumna `wt_listings.photos` (JSON, do 4 adresów; Otodom z wyników i strony ogłoszenia, bez
    rzutów; trojmiasto z listy i strony). Starsze ogłoszenia uzupełniane po 40 na przebieg
    (`rynek_wtorny.zdjecia_uzupelnij_max`). Raport: 3 miniatury przy ofercie (Rynek wtórny, Najlepsze, Moja lista),
    ładowane wprost z portalu (`referrerpolicy=no-referrer`, Otodom w małym rozmiarze `;s=276x200`).
  - **F2 – ocena wnętrza:** przycisk przy ☆ (rynek wtórny), klikanie: 😍 ładne → 😐 może być → 🔨 do remontu → bez.
    Wspólny klucz `wnetrze` w `mieszkania_stan`. Działa w przeglądarce: 😍 +8 pkt, 🔨 dolicza 2 500 zł/m² do kosztu
    całkowitego (rata, punkty za kwotę, budżet strefy) – `config.json` → `wnetrze`. Skrypt w Pythonie tych ocen
    nie czyta (mail, ranking dla Claude ich nie uwzględniają).
    - Ranking przed zmianą: 7 z 10 najlepszych to Orunia Górna/Łostowice/Niepołomicka z planowaną PKM (79–89 pkt);
      po zmianie spadły na 35–55, a górę zajmują oferty do 650 tys. przy tramwaju i Siedlce/Wrzeszcz.
    - Bezpieczeństwo Actions: odcisk plików przed/po kroku z Claude i walidacja ocen (`app/sprawdz_oceny.py`);
      job z Pages ze świeżym checkoutem i jedynym prawem `pages: write`.
    - Kopia dzienna bazy w Storage `db/kopie/mieszkania-RRRR-MM-DD.db` (zostaje 14).
    - Fałszywe zniknięcia: Otodom tylko przy jawnym statusie/przekierowaniu; deweloperzy – bez zniknięć, gdy źródło
      zwróciło < 60% wczorajszych lokali (błąd w „Problemach”). Obserwowane 404/410 = zniknięte, nie błąd.
    - Błędy OSM nie są już kasowane; `integrity` dla skryptów z CDN; linki z ogłoszeń tylko http(s).
    - Testy: `python3 -I -m unittest discover -s tests`.

- **2026-12-19** – przebieg na Macu padał („database disk image is malformed”): po wybudzeniu Maca launchd
  (pełny przebieg) i zadanie ocen Claude (`--tylko-raport`) ruszały naraz, a drugie pobierało bazę z chmury
  i nadpisywało plik otwarty przez pierwsze. Skutek: od 18.12 tylko przebiegi GitHuba (403 z trojmiasto.pl) –
  trojmiasto.pl nie pobierane od 7.12. Naprawa: blokada jednego przebiegu na komputerze
  (`monitor.zablokuj`, `dane/.przebieg.lock` – drugi czeka do 45 min) i pobieranie z chmury przez plik
  tymczasowy + `os.replace` (`chmura.pobierz`). Testy: `tests/test_przebieg.py`. Nie chroni przed
  równoczesnym przebiegiem Maca i GitHuba (to dalej W2).

- **2026-12-19 (UX, scalone do `main`)** – recenzja UX (`docs/UX-RECENZJA-2026-12.md`, makieta `docs/ux-makieta-karty.html`)
  i pierwszy etap zmian w raporcie (`app/dashboard.py`, tylko szablon – Python i dane bez zmian):
  - **Jedna karta oferty** `oferta(x,'K'|'P')` zamiast osobnych szablonów: nowości, „Inne zmiany od wczoraj”, Wszystkie
    oferty, Rynek wtórny, Od deweloperów, Apartamenty, Moja lista, popup mapy. Wszędzie: ocena, adres + strefa A/B/C,
    cena + **koszt całkowity** + rata, m²/pokoje/piętro/rok/czynsz, dojazd w minutach (PKM zawsze „plan.”), atuty
    (zielone) i uwagi (czerwone), werdykt Claude, RCN, ☆ 👎 😍 ✓ ✕. „Szczegóły” rozwija rozbicie oceny (paski), koszt,
    pełny tekst Claude, historię ceny, źródła i notatkę; „link do tej oferty” (`#o=<id>`).
  - Tabele ofert zastąpione kartami (na telefonie w pionie, bez przewijania w bok), sortowanie listą „Sortuj”,
    stronicowanie po 40. Zakładka **„Nowe”** z licznikiem (domyślna, gdy są nieprzejrzane); zakładki przyklejone u góry.
    „Od wczoraj” zwinięte, bez dublowania nowości. Kropka „źródła OK / problemy” w nagłówku.
  - Kolory: ocena < 45 szara (czerwony tylko dla ostrzeżeń), ciemniejsze NOWE i ocena 45–59 (kontrast).
  - Wersja online i lokalna mają ten sam szablon; różnią się tylko tekstem „gdzie zapisuje się lista” (`ONLINE`).
  - **Powrót do poprzedniego wyglądu:** tag `przed-ux-2026-12` (commit `48a334c`). Na `main` po scaleniu:
    `git revert <commity UX>` albo `git checkout przed-ux-2026-12 -- app/dashboard.py` + commit + push.
- **2026-12-19 (wygląd D „Lekki”)** – nowa warstwa wyglądu raportu po recenzji wizualnej
  (`docs/UI-RECENZJA-2026-12.md`, sekcja 9; makieta `docs/ui-makiety/kierunek-D.html`). Tylko `app/dashboard.py`
  (CSS i rysowanie kart), dane i ocena bez zmian:
  - Białe tło, systemowe pismo, bez cieni i ramek kart; kolor tylko dla dobrego (zielony) i złego (czerwony).
  - Karta = zdjęcie 4:3 z plakietką „Nowe”/„… taniej” i ikoną zakładki + cena (koszt), adres, m²/pokoje/piętro,
    strefa i dojazd, najwyżej jedna linia uwagi. Listy ofert i „Nowe” jako siatka kart.
  - **Szczegóły w panelu** `#det`: na komputerze z prawej, na telefonie pełny ekran (Esc/✕ zamyka). Tam przyciski
    z podpisami (Na listę, Nie dla nas, Wnętrze, Przejrzane, Ukryj, Ogłoszenie ↗), Pieniądze, Ocena, Dojazd, Uwagi
    i plusy, Claude, Historia/RCN, Źródła, Notatka. Link `#o=<id>` otwiera panel.
  - Emoji zastąpione ikonami SVG; emoji z atutów (Python) zdejmowane przy rysowaniu (`plain()`).
  - Nie sprawdzone przez `monitor.py --tylko-raport` (sprawdzone na kopii danych z `dane/raport.html`); po pierwszym
    przebiegu obejrzeć raport. Powrót: `git revert` tego commita.

- **2026-12-20** – raport: karta bez zdjęcia (lokale deweloperów) to wąski pasek z nazwą inwestycji zamiast
  pustego pola 4:3 (na telefonie ok. 5 lokali na ekran zamiast 1); zmiana końcówki adresu (`#wt`, `#o=…`) i
  Wstecz/Dalej przełączają zakładkę lub szczegóły bez przeładowania (`hashchange`). Do zrobienia z recenzji UX:
  zakładki 8 → 5 (S5), statusy w Mojej liście (S6); brak liczby pokoi w 167 lokalach (Platynowe, Pastelowe IV–VI,
  Puenta Morena, Sky Point i in.) – uzupełnić `app/pokoje.json`.

- **2026-12-20 (zdjęcia inwestycji, favicon, Nowe)** – lokale deweloperów mają zdjęcie inwestycji
  (`app/foto_inwestycji.py`, tabela `inv_foto`): `og:image` strony inwestycji albo pierwsze zdjęcie JPG/WebP, bez
  logotypów, sprawdzane co 30 dni, obrazki ładowane wprost od dewelopera. Ręczne nadpisanie w `config.json` →
  `inwestycje_info` → `foto` (adres albo `""` = bez zdjęcia): Eurostyl (Warszawska II–IV) blokuje wyświetlanie
  zdjęć na innych stronach, Kusocińskiego i Quercus mają na stronie tylko rzuty/logo, K48 i Pastelowe – ręcznie
  wybrane wizualizacje. Ikona strony (SVG w `<head>`). Zakładka Nowe: nagłówek „N do przejrzenia” liczy to samo co
  licznik na zakładce (oferty w limicie, nieprzejrzane); osobno „Dziś nie doszło nic nowego” i liczba poza limitem.

- **2026-12-20 (łączenie z lokalami deweloperów)** – `monitor.pasuje_do_lokalu`: ogłoszenie przejmuje ocenę lokalu
  od dewelopera tylko przy tym samym metrażu (±0,05 m²), cenie (±3%), położeniu (≤1,5 km) **i piętrze**; gdy
  inwestycja jest w budowie (`inwestycje_info.oddanie` w przyszłości), nie łączy ogłoszeń z budynkiem z wcześniejszych
  lat ani „gotowych do odbioru/zamieszkania”. Wcześniej 6 z 8 połączeń było błędnych (np. Kiedrowskiego 46,67 m²,
  2. p., gotowe → „Puenta Morena C.1.1”, 1. p., oddanie 2027). Teraz 4 połączenia (Pastelowe VI, odsprzedaże).
  Testy: `tests/test_laczenie.py`.

- **2026-12-20 (Otodom: numery tymczasowe, mail)** – na każdej stronie wyników Otodom jest jedna wstawka z numerem
  9000… i datą „1999-02-29”; ten numer dostają kolejno różne ogłoszenia. Był kluczem, więc tytuł/link nadpisywały
  się innym ogłoszeniem, a opis/położenie zostawały stare (mail z 20.12: link do innej oferty). Teraz
  `otodom_prawdziwe_id` ustala prawdziwy numer (z bazy po kodzie `-ID…` w adresie albo ze strony), a stare wiersze
  9000… naprawiono raz (`napraw_tymczasowe_otodom`, klucze zostały – ulubione bez zmian). Przy okazji: plik
  `wyslane_mailem.json` powstawał po wysłaniu stanu do chmury i nigdy tam nie trafiał – teraz wysyłany po mailu.
  Testy: `tests/test_otodom_id.py`.

- **2026-12-21 (parter na rynku wtórnym)** – wcześniej parter odpadał już przy pobieraniu (Otodom: filtr pięter bez
  `GROUND`; wszędzie `rynek_wtorny.pietro_min: 1`), więc np. Otodom ID4EtME (Migowskie Tarasy, ul. Myśliwska,
  „wysoki parter” w opisie) z alertu Otodom nie trafił do raportu. Teraz:
  - Otodom pobiera też parter; `pietro_min: 0` (suterena −1 nadal odpada). trojmiasto.pl i tak pobierało parter
    (było w bazie, odpadało w widoku). `kryteria.pietro_min` deweloperów – bez zmian (nadal od 1. piętra).
  - `rynek_wtorny.parter_sygnal`: słowa w opisie („wysoki/podwyższony/wyniesiony parter”, „nad poziomem terenu”,
    „kilka stopni”, „żywopłot”, „ogród osłonięty/niewidoczny”, „taras na podwyższeniu”, „chroni przed spojrzeniami”);
    „niski parter”, „bez schodów/stopni”, „wejście z poziomu gruntu” znoszą sygnały wysokości (nie znoszą jawnego
    „wysoki parter” ani żywopłotu). Zwykły parter: kara `rynek_wtorny.parter.kara_pkt` (15), uwaga „parter – sprawdź
    prywatność”, poza limitem (bez maila, bez licznika Nowe). Wysoki parter: bez kary, w limicie, atut „wysoki parter”.
  - Claude: do `do_oceny.json` dochodzi do 3 parterów dziennie (`parter.claude_max`), które po „OK” byłyby w limicie;
    w wyniku pole `"parter": "prywatny" | "widoczny" | "nie wiadomo"` (sprawdza `app/sprawdz_oceny.py`), zapisywane
    w osobnej tabeli `wt_reviews_parter` (nie jako kolumna `wt_reviews` – starszy kod czyta ją przez `SELECT *`
    i by się wywrócił). „prywatny” zdejmuje karę, „widoczny” ją nakłada, także przy sygnale z opisu.
  - Raport: w szczegółach parteru przyciski „Parter OK / Parter nie” (wspólne, klucz `parter` w `mieszkania_stan`):
    OK = +kara z powrotem i w limicie (`in_limit_parter_ok`), nie = ukryte jak „Ukryj”. Filtr „parter do sprawdzenia”
    w Rynku wtórnym (partery bez decyzji, od najlepszej oceny). Python decyzji z raportu nie czyta (jak `wnetrze`).
  - Ranking było/jest (baza lokalna 21.12): oferty od 1. piętra bez zmian; doszło 10 aktywnych parterów, 1 wysoki
    (Nieborowska, Chełm, 79 pkt – 9. miejsce w limicie), 9 zwykłych 10–59 pkt (poza limitem). ID4EtME po pobraniu
    będzie „wysokim parterem” (sprawdzone na opisie). Testy: `tests/test_parter.py`.

- **2026-12-23 (wyjątek zł/m²)** – rynek wtórny, strefa A: limit 19 000 zamiast 17 000 zł/m², od 1. piętra (piętro
  musi być znane) i przy koszcie całkowitym do 800 tys. (`config.json` → `rynek_wtorny.wyjatek_zl_m2`,
  `rynek_wtorny.wyjatek_zl_m2()`). Punktacja bez zmian; „ładne wnętrze” ocenia Claude i właściciel, nie filtr.
  Lokale deweloperów bez zmian (17 000). Testy: `tests/test_wyjatek.py`.

- **2026-12-24 (obsługa raportu, zapis online)** – tylko `app/dashboard.py`; kryteria, punktacja i dane bez zmian:
  - **Naprawa zapisu online** (`LOGIN` → `zapisz`): druga zmiana w tej samej sesji kasowała na serwerze wpisy, które
    w międzyczasie dodała druga osoba (też ulubione). `BASE` trzyma teraz stan tej strony, nie wynik scalenia; zapisy idą
    po kolei; błąd odczytu z serwera przerywa zapis zamiast nadpisać mapę.
  - Karta: „Claude: warte obejrzenia” zawsze widoczne (wcześniej zasłaniała je każda uwaga – 37 z 37 ofert), „odpuść”
    na czerwono; drobne uwagi (prowizja, położenie, termin oddania) szare; bez ulicy najpierw dzielnica.
  - Szczegóły: poprzednia/następna oferta (też ← →), „wstecz” w telefonie zamyka szczegóły (wpis w historii), 4 zdjęcia,
    wyjaśnienie, dlaczego ocena jest niższa niż suma składników.
  - „Cofnij” przez 8 s po oznaczeniu, ukryciu, usunięciu z listy (`zCofnij`); powód „nie dla nas” w okienku z gotowymi powodami.
  - Listy: „po jednym lokalu z inwestycji” (domyślnie włączone), filtr strefy, „Wyczyść filtry”; na telefonie filtry
    zwinięte, bez kafelków ze statystykami, Inwestycje jako bloki zamiast tabeli. Moja lista jako druga zakładka.

- **2026-12-26 (trojmiasto.pl: zdjęcia i położenie)** – trzy błędy w `app/rynek_wtorny.py`, testy `tests/test_trojmiasto.py`:
  - zdjęcia brane były z całej strony ogłoszenia, także z ramki „podobne oferty”; teraz z danych strukturalnych albo
    z galerii nad opisem (`_trm_foto`). Inny numer w adresie zdjęcia nie znaczy, że zdjęcie jest cudze (ponowne wystawienie);
  - portal pomija puste pola adresu: bez dzielnicy „ul. Hermesa | 40” dawało dzielnicę „ul. Hermesa” i ulicę „40”
    (punkt we Wrzeszczu zamiast w Osowej); teraz `_trm_adres` i lista dzielnic `_TRM_DZIELNICE`;
  - długa ulica bez punktu z portalu: odcinek najbliżej środka dzielnicy, a nie pierwszy z listy (al. Grunwaldzka
    w Oliwie lądowała przy Politechnice). Środek dzielnicy liczony też z krótkich ulic, gdy brak pewnych punktów.

- **2026-12-27 (zajęte lokale znikają z oferty)** – deweloperuch.pl trzyma na liście lokale sprzedane i zarezerwowane
  (61 z 517 pokazywanych):
  - `app/dostepnosc.py` przy każdym pobraniu czyta strony 12 inwestycji (GreenLine, Zaspa Wysoko, Platynowe, Park Migowo,
    Srebrniki VII, Kusocińskiego, 3 lipy, Wzgórze Oruni, Javorova II, Sky Point, Pas Startowy, Lawendowe Wzgórza) i pomija
    zajęte. Klucze, ceny i historia zostają z deweloperucha. Gdy strony nie da się odczytać: błąd w raporcie, a inwestycja
    zostaje bez zmian z poprzedniego dnia. Robyg: tylko zwykłe podstrony list, nie `/webpages/modules` (robots.txt).
  - Pozostałe zajęte: ręczna lista `config.json` → `zajete` (patrz Otwarte sprawy, pkt 9).
  - Javorova II: do kosztu całkowitego doliczane 50 tys. zł za obowiązkowe miejsce postojowe i komórkę
    (`inwestycje_info` → `obowiazkowe`); cena i zł/m² bez zmian. Testy: `tests/test_dostepnosc.py`.

- **2026-12-28 (laptop domowy, Linea, Platynowe)**
  - Laptop domowy skonfigurowany wg `docs/LAPTOP.md` (cron 7:00). Mac (8:00) zostaje do kilku udanych poranków laptopa.
  - **Linea bud. A:** w cenniku dewelopera (dane.gov.pl) od połowy grudnia nie ma już żadnego mieszkania z budynku A, a pusty
    wynik był błędem i lokal A.0.9 wisiał jako dostępny. Teraz, gdy cennik działa, ale nie ma w nim mieszkań
    (`zrodla_inne.linea_bez_mieszkan`, `BEZ_OFERTY`), znane lokale znikają bez błędu. Pusty plik albo inne numery: nadal błąd.
  - **Osiedle Platynowe:** serwer budlex.pl nie wysyła certyfikatu pośredniego i Python na laptopie odrzucał połączenie.
    Certyfikat Certum jest w `app/certyfikaty_posrednie.pem` (`dostepnosc.tls`); sprawdzanie certyfikatów zostaje włączone.
  - Testy: `tests/test_linea_certyfikat.py`.

- **2026-12-29 (Otodom: ogłoszenia bez roku budowy)** – filtr `buildYearMin` po cichu gubi ogłoszenia, w których sprzedający nie podał
  roku. `rynek_wtorny.otodom_dodatkowe` porównuje listę bez filtra z listami „od 2000” i „do 1999” i dobiera resztę oraz prywatne
  oferty wystawione jako rynek pierwotny. Codziennie po 2 najnowsze strony, co 7 dni wszystkie (`wt_stan.bez_roku_pelne`).
  - Rok bierze się wtedy z opisu, jeśli jest tam wprost (`rok_z_opisu`). Gdy opis zdradza stary blok („wielka płyta”, „z lat 70.”),
    oferta odpada (`stary_bez_roku`, dla obu portali). Reszta ma uwagę „rok budowy nieznany – sprawdź”,
    a przy kamienicy „pewnie stary budynek” (nie odpada, bo bywają nowe).
  - Próba 29.12 na kopii bazy: 57 nowych ogłoszeń, 38 w raporcie, 21 w limicie, bez błędów. Z dotychczasowych 532 reguła starego
    bloku usuwa jedno (blok z lat 50.).
  - Testy: `tests/test_otodom_bez_roku.py`.

- **2026-12-29 (link prowadził do zdjętego ogłoszenia)** – zgłoszenie właściciela: `#o=w:trojmiasto|66587574`. Karta łączy kilka
  ogłoszeń tego samego mieszkania, a `sources` były ułożone tylko według ceny, więc link karty (`sources[0]`) mógł prowadzić do
  zdjętego. Teraz aktywne są pierwsze, a w „Źródłach” zdjęte mają dopisek zamiast linku. Identyfikator karty bez zmian.
  - trojmiasto.pl odsyła ze zdjętych ogłoszeń także na stronę główną (`/?liczby`), co `still_live` brało za „nadal wystawione”.
    Teraz to „zdjęte”, a nieznany adres po przekierowaniu to „nie wiadomo”. Testy: `tests/test_link_oferty.py`.
  - Skala 29.12: 54 z 404 aktywnych kart miało zły link (34 w limicie; 31 z Otodom, 23 z trojmiasto.pl); po poprawce 0.
    Z 225 aktywnych ogłoszeń trojmiasto.pl spoza listy wyników 9 było już zdjętych.
  - **Resztka starego błędu:** 5 z 45 sprawdzonych kart „zniknęło” w limicie jest nadal wystawionych. Wszystkie oznaczono przed 9.12, czyli
    to resztka starego błędu, której nie objęła tamta naprawa. Naprawione 29.12 za zgodą właściciela:
    z 1143 ogłoszeń zdjętych od 2026-11-16 przywrócono 347 nadal wystawionych (343 trojmiasto.pl, 4 Otodom). W raporcie to 9 nowych
    aktywnych kart, 7 w limicie; reszta nie spełnia kryteriów albo była już na aktywnych kartach. Kopia bazy sprzed naprawy: na laptopie
    `dane/kopie/mieszkania-przed-przywroceniem-2026-12-29.db`.
  - Aktywnych ogłoszeń jest teraz ok. 1200 (było 850), więc zdjęte wykrywamy z opóźnieniem (patrz wpis z 31.12).

- **2027-01-02 (próg obniżki, najniższa cena z 30 dni)** – na prośbę właściciela:
  - Obniżka (zakładka Nowe, KPI, powiadomienia, mail) liczy się od 0,5% (`dashboard.PROG_OBNIZKI`, na stronie `D.progObn`). Listy zmian
    cen i „Moja lista” pomijają też tak małe podwyżki. Powód: 8 lokali Sky Point „0 tys. taniej” (−162 zł, najpewniej korekta metrażu
    o 0,01 m²). Pełna historia zostaje w bazie i w szczegółach oferty.
  - Apartamenty inwestycyjne: „było…” i kwoty zmian na kartach są netto, jak cena (wcześniej brutto). Mail zostaje brutto.
  - Murapol Stoczniova: z karty promocji czytamy „najniższą cenę z 30 dni przed obniżką” (tabela `flats_min30`, pole `min30`) i pokazujemy
    przy obniżce, w szczegółach i w mailu. Cena „przed” jest katalogowa: w styczniu −20% w bud. 3, a w ostatnich 30 dniach było
    o 29–59 tys. taniej. Nasza historia tych niższych cen nie ma; przyczyna nieustalona.
- **2026-12-31 (Alfa w zapowiedziach)** – na prośbę właściciela do `config.json` → `czekamy_na_sprzedaz` doszła **Alfa**
  (Euro Styl, ul. Kołobrzeska, Przymorze Małe, ok. 700 mieszkań w miejscu Alfa Centrum). Fraza: „Inwestycja w przygotowaniu”
  (stron inwestycji Euro Stylu w sprzedaży nie ma). Cen i terminu sprzedaży brak, pozwolenie na budowę w toku.

- **2026-12-31 (nieaktualne ceny, zmiany cen w Mojej liście)** – ogłoszenia, które spadły z listy wyników, miały cenę z dnia, w którym
  były na niej ostatnio (przykład: 749 tys. zamiast 949 tys.). Codzienne sprawdzanie (`stan_ogloszenia`) czyta teraz także cenę ze strony
  i zapisuje ją w historii (`zapisz_cene`; zmianę ponad dwukrotną pomija jako błąd odczytu, inną walutę też).
  - Limit sprawdzania podniesiony ze 150 do 250 dziennie. 4/5 limitu dostają oferty widoczne w raporcie (`kolejka_sprawdzenia`), więc
    ich ceny odświeżają się co ok. 2 dni.
  - Data zmiany to dzień, w którym ją zauważyliśmy. Sprzedający mógł zmienić cenę wcześniej.
  - Oferta, która podrożała ponad próg obserwacji, zostaje w raporcie poza limitem, żeby nie znikała z Mojej listy.
  - Moja lista: rubryka „Zmiany cen” (`favZmiany`) – cena z dnia dodania → obecna, różnica w zł i %, daty kolejnych zmian. Karta oferty
    pokazuje też różnicę w zł. Testy: `tests/test_odswiezanie_cen.py`.

## Znane pułapki

- deweloperuch.pl zaniża liczbę pokoi (zgaduje z metrażu, niekonsekwentnie) – nie używać jej; patrz K7 w `docs/RECENZJA-2026-12.md`.

- trojmiasto.pl zwraca 403 serwerom GitHuba – **nie obchodzić** (bez proxy/VPN/udawania przeglądarki).
- **Otodom:** jedna pozycja na każdej stronie wyników ma numer tymczasowy 9000… (data „1999-02-29”), przydzielany
  kolejno różnym ogłoszeniom – nigdy nie używać go jako klucza (`rynek_wtorny.otodom_prawdziwe_id`). Stałe są:
  numer z `ad.id` na stronie ogłoszenia i kod `-ID…` na końcu adresu.
- Ogłoszenie z portalu może „udawać” lokal dewelopera (ten sam metraż i podobna cena) – łączenie tylko przy zgodnym
  piętrze i stanie budowy (`monitor.pasuje_do_lokalu`). Przy podawaniu linku do oferty z wieloma źródłami
  (`sources`) sprawdź, czy to ten sam lokal.
- **SQLite:** nie podmieniać pliku `dane/mieszkania.db` pod otwartym połączeniem (skutek: „database disk image is
  malformed”); pobieranie z chmury tylko przez `chmura.pobierz` (plik tymczasowy + `os.replace`), a cały przebieg
  pod blokadą `monitor.zablokuj`. Skrypty jednorazowe na bazie w chmurze: też pod tą blokadą, potem `chmura.wyslij`.
- Podgląd lokalnego raportu w przeglądarce agenta: `dane/raport.html` ma kilka MB i bywa za duży jako `file://` –
  serwować `cd dane && python3 -I -m http.server 8775 --bind 127.0.0.1` (na Macu w `~/Documents` serwer bez `cd`
  pada na uprawnieniach macOS).
- Crony GitHuba potrafią się spóźnić o kilka–kilkanaście godzin i opuścić dzień. W publicznym repo GitHub
  **wyłącza crony po 60 dniach bez commitów** – wtedy zapasowe pobieranie po cichu staje (włączyć w zakładce Actions).
- Jeśli krok „Ocena – kontrola wyniku Claude” przerwie przebieg, sprawdź w logu listę zmienionych plików: może to
  być wstrzyknięte polecenie z ogłoszenia albo nowy plik, który tworzy sama akcja Claude (wtedy dopisać wyjątek).
- `gh` na Macu jest zalogowane na konto **służbowe** – workflow uruchamia ręcznie właściciel (przycisk „Run workflow”).
- Murapol Stoczniova często skacze cenami ±20–25% (promocje) – nie traktować jako trwałej obniżki.
- dane.gov.pl (rejestr cen ofertowych deweloperów) zawiera też sprzedane lokale bez statusu – tylko aktualizacja cen
  znanych lokali.
- Rejestr Cen Nieruchomości (RCN, ceny transakcyjne): bezpłatny od 13.02.2026, usługa WFS
  `https://mapy.geoportal.gov.pl/wss/service/rcn` (warstwa `ms:lokale`: `LOK_ADRES`, `LOK_POW_UZYT`, `LOK_NR_KOND`,
  `LOK_LICZBA_IZB`, `TRAN_CENA_BRUTTO`, `DOK_DATA`, `TRAN_RODZAJ_RYNKU`; BBOX w `urn:ogc:def:crs:EPSG::4326`
  kolejność lat,lon; działa `SORTBY=DOK_DATA DESC`). Stan na 2026-12: najnowsze akty dla Gdańska ze stycznia–lutego
  2026 – dane nie są na bieżąco (dokładnie: najnowszy akt 2026-02-05, ostatnie wgranie 2026-02-27; sąsiednie gminy
  mają już akty z IX 2026 – opóźnia się Gdańsk). Szczegóły z wdrożenia (`app/rcn.py`):
  - `TRAN_WERSJA_ID` = data wgrania rekordu; do wykrywania nowych danych lepsza niż `DOK_DATA` (urząd dogrywa też
    starsze akty). Filtr `TERYT=2261` odcina okoliczne gminy. Stronicowanie: `STARTINDEX` + `SORTBY=gid ASC`.
  - Odpowiedź ma punkty w **EPSG:2180** (`<gml:pos>północ wschód</gml:pos>`); `SRSNAME=…4326` zwraca 0 wyników.
    Filtr `FILTER` (FES 2.0: BBOX + `LOK_FUNKCJA=mieszkalna` + `DOK_DATA>=` + `LOK_ADRES` LIKE) działa tylko z kopertą
    w EPSG:2180 – stąd własne przeliczenie WGS84 → 2180 (`rcn.do_2180`).
  - `LOK_NR_KOND` to numer kondygnacji od **1 = parter** → piętro = kondygnacja − 1 (sprawdzone: w Gdańsku ok. 1900
    lokali na kond. 1, kilkanaście na 0; oferta „ostatnie, 4. piętro” przy Wielkopolskiej 70 = kond. 5 w RCN).
  - `LOK_ID_LOKALU` = `<id budynku>_BUD.<nr lokalu>_LOK` – numer lokalu jest, ale ogłoszenia go nie podają.
  - `TRAN_CENA_BRUTTO` obejmuje cały akt (np. lokal + miejsce w garażu), `LOK_CENA_BRUTTO` sam lokal; zł/m² liczymy
    z ceny lokalu. Pomijamy udziały (≠ 1/1), sprzedaże nie-`wolnyRynek` i ceny < 3 000 zł/m².
- Raport „Co mnie ominęło” (`Co mnie ominelo *.html`, poza repo) generował jednorazowy skrypt w scratchpadzie
  czatu – nie jest częścią aplikacji.

- **2026-12-26 (Przystań Brzeźno)** – nowa śledzona inwestycja (Euro Styl, ul. Uczniowska), źródło `brzezno_web`
  w `app/zrodla_inne.py`: lista lokali ze strony inwestycji (`/iapi/search/single`, robots.txt nie zabrania) + ceny
  z pliku XLSX Euro Stylu na dane.gov.pl (instytucja 829; `xlsx_na_csv` → `parse_dane_csv`). Nie z deweloperucha,
  bo pokazuje ceny sprzed promocji i nie ma budynku D. Przegląd z 17.12 odrzucił ją jako „za drogą” (ceny przed
  promocją z 4.12). `oddanie` dotyczy budynków B–D; bud. A (został A 55) – III kw. 2027. Test: `tests/test_eurostyl.py`.
  Aplikacja nie szuka nowych inwestycji sama – lista jest ręczna (`config.json` → `deweloperuch`, `zrodla_inne.SOURCES`).

- **2026-12-26 (nowe inwestycje, Warszawska, Orunia Park)** – decyzje właściciela:
  - **Brzeźno liczone jako Dolny Taras** (strefa A, 800 tys.); dotyczy też rynku wtórnego. B 13: 50 → 64 pkt.
  - Nowe z deweloperucha: **Javorova II** (Bravo), **Wiszące Ogrody** (Hossa), **Pas Startowy bud. C** (Robyg).
    Położenie z deweloperucha (Wiszące Ogrody to duże osiedle – przybliżone).
  - **Osiedle Warszawska II–IV:** o dostępności, pokojach i cenie decyduje strona Euro Stylu (`zrodla_inne.potwierdz`),
    klucze i historia zostają z deweloperucha (ulubione, notatki). Gdy strona Euro Stylu nie działa, lokale zostają bez
    zmian i jest wpis w „Stan źródeł”. Dla potwierdzonych list bezpiecznik zniknięć (60%) nie działa (`monitor.POTWIERDZONE`).
  - **Czekamy na start sprzedaży:** `config.json` → `czekamy_na_sprzedaz` (frazy ze strony), tabela `zapowiedzi`,
    ramka w zakładce Inwestycje; gdy fraza zniknie – jednorazowe powiadomienie na Macu
    (mail tylko, gdy zmianę wykryje komputer z SMTP) i stały napis w nagłówku raportu. Test: `tests/test_zapowiedzi.py`.

- **2026-12-26 (zakładka Promocje)** – „Obniżki cen”: oferty (deweloperzy bez apartamentów inwestycyjnych + wtórny),
  których ostatnia zmiana ceny to spadek ≥ 1% w ostatnich 60 dniach; liczone w przeglądarce (`obnizka` w `dashboard.py`),
  z ostrzeżeniem, gdy przed obniżką cena wzrosła. „Akcje deweloperów”: ręczna lista `config.json` → `promocje`,
  po terminie znika sama.

- **2026-12-26 (koszt ofert dewelopera z Otodom/trojmiasto.pl)** – `ocena.od_dewelopera`, `ocena.stan_deweloperski(…, pierwotny)`:
  - sprzedaje deweloper, a opis nie mówi, że mieszkanie jest wykończone → doliczane wykończenie (1600 zł/m²) i uwaga
    „wykończenie doliczone szacunkowo – sprawdź stan w ogłoszeniu”;
  - samo „0% prowizji” nie oznacza już dewelopera (tak reklamują się agencje z rynku wtórnego) → doliczane PCC 2%;
  - „Development” w nazwie sprzedawcy liczy się tylko przy budynku z ostatnich dwóch lat. Testy: `tests/test_ocena.py`.

## Otwarte sprawy (kolejność = priorytet)

0. **Parter (21.12):** zmiana w raporcie (przyciski, filtr) trafi online dopiero po „Run workflow” na GitHubie
   (właściciel). Po kilku dniach przejrzeć partery z karą i ocenę Claude (czy słowa z opisu nie dają fałszywych
   „wysokich parterów”). Mail z Maca wymaga SMTP w `.env` (właściciel dopisze).

1. **Właściciel:** dodać sekret `CLAUDE_CODE_OAUTH_TOKEN` (z `claude setup-token`, najlepiej prywatne konto
   Claude) i uruchomić workflow z „Tylko odśwież raport”. Potem wstrzymać zadanie „rynek-wtorny-ocena-opisow” na Macu.
2. **Ceny transakcyjne z RCN** – zrobione 2026-12-17. Do obserwacji: pierwsze przebiegi w chmurze (czas +1,5–2,5 min,
   baza rośnie o ok. 2 MB na 60 obszarów); pełne pokrycie ofert zajmie ok. tygodnia. „Sprzedane za…” pojawi się dopiero,
   gdy RCN dogoni daty zniknięć (ogłoszenia śledzimy od 2026-11, a rejestr kończy się na akcie z 05.02.2026, ostatnie wgranie 27.02.2026). Do rozważenia:
   lepsze dopasowanie budynku dla ogłoszeń bez numeru (np. numer z opisu), ograniczenie listy aktów, jeśli raport.json
   urośnie za bardzo.
3. **UX raportu** (`docs/UX-RECENZJA-2026-12.md`): zrobione Q1–Q12, S1–S3 (karta, telefon, szczegóły). 24.12: filtr
   strefy, zwijane filtry i Inwestycje na telefonie. Dalej: 5 zakładek zamiast 8 (S5), Moja lista ze statusami (S6),
   lżejszy `raport.json` (L1).
4. **Recenzja projektu** (`docs/RECENZJA-2026-12.md`): zrobione szybkie wygrane i nowe kryteria (K1–K3, K5, K6, S1).
   K7: liczba pokoi w naszej bazie (`app/pokoje.json`) jest dobra (Zaspa Wysoko 173/173, GreenLine 66/66 zgodne
   ze stronami deweloperów). **Nie brać liczby pokoi z deweloperucha** – zaniża ją. Przed obejrzeniem sprawdzać rzut u dewelopera.
   K8: odległości do przystanków bywają mylące (położenie przybliżone). Wyniki przeglądu inwestycji z 17.12
   (m.in. Leśna Góra, Pas Startowy, Przyjemne IV): `docs/ANALIZA-INWESTYCJI-2026-12-17.md`.
   Do zrobienia: oficjalne lokalizacje przystanków Nowej Politechnicznej (teraz przybliżone), dostrojenie wag po tygodniu oglądania („było/jest”),
   blokada zapisu bazy (W2, razem z laptopem domowym), uczciwy User-Agent (S2), szum deweloperów (S5),
   lżejsza strona na telefon (S6), funkcje F3–F8. Po ok. 20 ocenach wnętrza (😍/🔨) agent przygotowuje
   `docs/gust.md` (co się podoba, czego unikać, z linkami) – czytać oceny z Supabase (`mieszkania_stan`, klucz `wnetrze`). Analiza RCN: `Analiza RCN 2026-12.html` poza repo.
5. **Do decyzji właściciela: pełna chmura.** Dziś trojmiasto.pl pobiera tylko Mac (19.12: 57 z 294 aktywnych
   ogłoszeń i 6 z 33 z oceną 60+ było tylko na trojmiasto.pl). Opcje: laptop domowy wg `docs/LAPTOP.md` (zalecane)
   albo sama chmura bez trojmiasto.pl. Do tego czasu Mac (launchd 8:00) zostaje; gdy Mac śpi o 8:00, przebieg
   pada na braku sieci – trzeba „Uruchom teraz.command”. Mac i GitHub nadal mogą pobierać jednocześnie (W2).
6. Do sprawdzenia przez właściciela: logowanie partnerki na stronie; czy lista ulubionych w chmurze zgadza się
   z lokalną (ew. nowsza kopia przez „Moja lista → Wczytaj kopię”). Uwaga: lokalny `dane/raport.html` trzyma
   ulubione w `localStorage` przeglądarki (osobno, bez synchronizacji); strona w chmurze – w `mieszkania_stan`
   (19.12: 34 ulubione, 17 inwestycji, 1 „nie interesuje”; tego dnia dopisano 9 brakujących z kopii
   `moja-lista-2026-12-19.json` → 43 ulubione, zgodne z kopią).
7. Do decyzji: repo prywatne? (GitHub Pages dla prywatnego repo wymaga GitHub Pro albo innego hostingu).
8. Kiedyś: przegląd ofert w Alicante (kryteria do ustalenia z właścicielem).

9. **Lista ręczna zajętych lokali** (`config.json` → `zajete`; ostatnio 2026-12-27): Wiszące Ogrody, Pastelowe IV–VI,
   Zamojska Vita, Dualis. Listy tych deweloperów działają tylko w przeglądarce, więc co 2–4 tygodnie porównać je z raportem:
   dopisać nowe zajęte, usunąć te, które wróciły, zmienić datę. Bez żadnego sprawdzania (27.12 wszystko się zgadzało):
   Rakoczego 17, Mäki, Skandinavia, Remedium, Żywiecka Vita, Dualis II.
10. **Orunia Park:** gdy ruszy sprzedaż (napis w nagłówku raportu, „sprawdź” w zakładce Inwestycje) – dodać
   do śledzonych i usunąć z `czekamy_na_sprzedaz`.
11. **Maile z OLX i z grup na Facebooku** (29.12, zgoda właściciela na budowę) – `docs/OCENA-GRUPY-FACEBOOK-2026-12.md`.
   Czekamy, aż właściciel włączy powiadomienia mailowe i przyjdą pierwsze maile. Dopiero na prawdziwych mailach widać, czy są w nich
   oferty (stare maile OLX z 2018–2019 miały sam licznik nowych ogłoszeń). Stron Facebooka i OLX automat nie czyta.

## Podział czatów (od 2026-12-17)

Projekt ma własny folder `~/MieszkaniaGdansk` – nowe czaty Claude otwieraj w nim (wtedy `CLAUDE.md` → `AGENTS.md`
ładuje się sam). Jeden czat = jedna sprawa:
- **Szukanie mieszkania** – ocena ofert, porównania, negocjacje (bez zmian w kodzie).
- **Rozwój aplikacji** – jedna funkcja na czat (np. RCN), na końcu aktualizacja tego pliku.
- **Recenzja** – tylko czytanie i raport, bez zmian w kodzie.
- **Laptop domowy** – konfiguracja wg `docs/LAPTOP.md`.

Wyniki analiz (poza kodem): `Analiza RCN 2026-12.html` (poza repo; ile można urwać z ceny: typowo 1–3%,
przy ofertach ≥10% ponad akty z ulicy 7–12%; hala w aktach ok. 30–40 tys.; u deweloperów cena aktu ≈ cennik),
`docs/ANALIZA-INWESTYCJI-2026-12-17.md` (inwestycje w budżecie, m.in. Leśna Góra, Warszawska IV, Pas Startowy).

- **2026-12-28 (Letnica = strefa B)** – decyzja właściciela: cała Letnica jest w strefie B (720 tys., +5 pkt), bez względu
  na odległość od tramwaju. `config.json` → `strefy.B.dzielnice`, `ocena.strefa` sprawdza teraz listy dzielnic A i B.
  Wcześniej Letnica była w C (882–1252 m do przystanku Polsat Plus Arena). Oceny: Sucha (otodom 68342775) 35 → 40, reszta bez zmian.
  - Brzeźno było tego dnia przez chwilę w B (commit 5b711a5), ale właściciel cofnął je do A (800 tys.), bo Przystań Brzeźno
    spadała do 35–50 pkt.
