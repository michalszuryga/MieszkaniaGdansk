# Instrukcje dla agentów AI (Claude, Gemini, …)

Najpierw przeczytaj `README.md` (architektura, pliki, uruchamianie), potem **`docs/STAN.md`** (co gdzie działa,
ostatnie zmiany, znane pułapki, otwarte sprawy). Na laptopie domowym – `docs/LAPTOP.md`.

## Kontekst

Właściciel (Michał) kupuje mieszkanie w Gdańsku razem z partnerką. Aplikacja jest jego prywatnym narzędziem:
codziennie zbiera oferty, a on przegląda raport na telefonie i komputerze. **Rozmawiaj z nim po polsku**,
prosto i konkretnie. Przy każdej ofercie, o której mówisz, podawaj **adres i link** do ogłoszenia.

## Kryteria użytkownika (stan na 2026-12-28; aktualne liczby w `app/config.json`)

- Budżet zależy od **strefy** (`config.json` → `strefy`), koszt całkowity: najlepiej 600–700 tys.; 800 tys. tylko
  na **Dolnym Tarasie** (strefa A: Wrzeszcz, Oliwa, Przymorze, Zaspa, Żabianka, Strzyża, Śródmieście, Aniołki,
  Siedlce); do ok. 720 tys. do 10 min pieszo od tramwaju/SKM oraz w całej Letnicy i Brzeźnie (B); reszta do ok. 650 tys. (C). Do ok. 17 000 zł/m²;
  wyjątek (rynek wtórny, od 2026-12-23): na Dolnym Tarasie do 19 000 zł/m² za naprawdę ładne mieszkanie, od 1. piętra,
  przy koszcie całkowitym do 800 tys. (`rynek_wtorny.wyjatek_zl_m2`).
- Rynek wtórny tylko **ładnie urządzony** albo **wyraźnie tańszy** (zostają pieniądze na generalny remont).
- Od 38 m², 2 pokoje (3 jeśli mieszkanie naprawdę dobre; większy metraż to plus).
- Najlepiej od 1. piętra; **parter tylko z pełną prywatnością** (wysoki parter, osłonięty ogród) – od 2026-12-21
  zwykły parter jest w bazie z karą i poza limitem, decyzja „Parter OK / nie” w raporcie. Budynek od 2000 r.
  (im nowszy, tym lepiej).
- **Dojazd:** do ~15 min pieszo do tramwaju albo SKM albo budowanej linii tramwajowej Rakoczego/Jaśkowa
  Dolina–Wrzeszcz. Planowana PKM Południe (Chełm, Orunia Górna, Maćkowy, Łostowice) to „naciągane” – zacznie
  jeździć za 3–4 lata, w ocenie mniej punktów niż tramwaj (18/14/9) i nie spełnia warunku dojazdu
  (sama PKM → ocena najwyżej 65; tanie oferty przy PKM mogą być OK, drogie peryferia odcina budżet strefy C). Bez dojazdu tramwajem/SKM oferta
  nie może dostać werdyktu „warte obejrzenia”.
- Woli okolice z życiem (sklepy, lokale) niż „sypialnie”.
- **Mocno chce halę garażową / garaż** (zima), ale nie skreśla ofert bez niej – miejsce można dokupić albo użyć
  w negocjacjach. **Premiowane atuty:** siłownia/fitness na osiedlu, wyjątkowo duży taras/balkon/loggia, niski
  czynsz (albo bez czynszu). Na plus też komórka, winda. Liczy się wygląd wnętrza.
- Kupuje z kredytem (wkład 200 tys., 25 lat) – liczy się pełna własność z księgą wieczystą.
- Koszt całkowity = cena + PCC 2% (wtórny) + prowizja 2% (gdy sprzedaje biuro) + wykończenie ok. 1600 zł/m²
  (stan deweloperski; realnie 2000–3000 zł/m²).
- Sygnały ostrzegawcze: spółdzielcze bez KW, do remontu, wysoki czynsz, ruchliwa ulica, trwający najem, cesja
  umowy deweloperskiej, „lokal inwestycyjny” (cena netto + 23% VAT).

## Zasady pracy (ważne)

1. **Nie obchodź blokad i zakazów stron.** trojmiasto.pl blokuje serwery – pobieramy tylko z domowego laptopa,
   bez proxy, VPN-ów i udawania przeglądarki. Szanuj robots.txt: nie wołaj `/api/` rynekpierwotny.pl ani API
   Allcon (`panel.allcon.pl`). Zapytania do OpenStreetMap z limitem i pamięcią w bazie.
2. **Bez nadmiernego kombinowania.** Żadnych stałych serwerów w tle, frameworków ani zależności z `pip`/`npm`.
   Python tylko z biblioteki standardowej, uruchamiany z `-I`. Strona to jeden plik HTML generowany przez
   `app/dashboard.py`.
3. **Oferty nie znikają same** z panelu nowości – zostają, dopóki użytkownik nie kliknie „przejrzane”
   (stare nieprzejrzane są opisane jako „Zaległe”). Nie wprowadzaj automatycznego wygaszania.
4. **Sekrety:** klucze Supabase i hasła tylko w `.env` (lokalnie) i w GitHub Secrets. Nigdy w repo (repo jest
   publiczne), w logach ani w odpowiedziach. Nie wpisuj haseł za użytkownika – logowania robi on sam.
5. **Dane osobowe:** w repo nie zapisuj e-maili, ulubionych ani notatek użytkownika (to jest w Supabase).
6. **Jedna baza, jeden pisarz naraz:** `--chmura` pobiera i nadpisuje `db/mieszkania.db` w Storage. Nie
   uruchamiaj przebiegu, gdy inny trwa (laptop ok. 7:00, Mac 8:00, GitHub od 9:00/16:00 z opóźnieniami).
   Na jednym komputerze pilnuje tego blokada `monitor.zablokuj` (`dane/.przebieg.lock`) – własne skrypty na bazie
   też uruchamiaj pod nią.
7. **Nie zmieniaj kryteriów ani `config.json` bez prośby użytkownika.**
8. Zanim zgłosisz „gotowe”: `python3 -I -m unittest discover -s tests` przechodzi, `python3 -I app/monitor.py
   --tylko-raport` (tryb lokalny) przechodzi, a skrypty strony mają poprawną składnię (wyciągnij `<script>`
   z wygenerowanego HTML i `node --check`). Przy zmianie oceny pokaż właścicielowi ranking „było/jest”.
9. Po większej zmianie zaktualizuj `docs/STAN.md` (co gdzie działa, dziennik, otwarte sprawy).
10. **Git:** commity po polsku, krótko i rzeczowo. Push do `main` tylko na prośbę użytkownika. Na Macu właściciela
   repo ma lokalną tożsamość (`michalszuryga`) i remote przez alias SSH `github-personal` – nie zmieniaj globalnej
   konfiguracji gita (to służbowy laptop).

## Najczęstsze zadania

- „Oceń ofertę <link>”: pobierz stronę ogłoszenia (tylko do odczytu), sprawdź w bazie (`wt_listings`, `wt_prices`)
  historię ceny, porównaj z medianą dzielnicy (`config.json` → `mediany_dzielnic`) i podobnymi ofertami, policz
  koszt całkowity i ratę, wypunktuj plusy/minusy wg kryteriów, zaproponuj cenę do negocjacji.
- „Dodaj inwestycję dewelopera”: zwykle wystarczy deweloperuch.pl; inaczej nowa funkcja w `app/zrodla_inne.py`
  (najpierw robots.txt strony, potem publiczne dane strony lub dane.gov.pl).
- „Dodaj promocję <reklama/link>”: sprawdź warunki i termin na stronie dewelopera, wpisz do `config.json` → `promocje`
  (zakładka Promocje). Obniżek cen nie wpisuj – raport liczy je sam z historii cen.
- Zmiany w raporcie: `app/dashboard.py` (szablon HTML/JS w `TEMPLATE`; `LS` to warstwa zapisu – w wersji online
  podmieniana na Supabase w `write_web`). Klucze wspólne/prywatne: zbiory `SH`/`ME` w `LOGIN`.
  Wygląd strony online zmienia się dopiero po przebiegu GitHuba (job „strona”) – po zmianie szablonu poproś
  właściciela o „Run workflow” z „Tylko odśwież raport” (`gh` na Macu to konto służbowe – nie używać).
- „Link prowadzi do innej oferty”: sprawdź `sources` i `keys` oferty w `dane/raport.json` oraz wiersze
  `wt_listings` (tytuł, adres, metraż, piętro) z treścią strony ogłoszenia – patrz „Znane pułapki” w `docs/STAN.md`.
