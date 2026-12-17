# Stan projektu i dziennik decyzji

Dokument przekazania dla nowych czatów i agentów. Czytaj po `AGENTS.md` i `README.md`. Aktualizuj go
(sekcje „Co gdzie działa” i „Otwarte sprawy”) po każdej większej zmianie. Ostatnia aktualizacja: 2026-12-17.

## Co gdzie działa

| Element | Gdzie | Kiedy | Uwagi |
|---|---|---|---|
| Pobieranie ofert (z trojmiasto.pl) | Mac właściciela, launchd `pl.mieszkania-gdansk.monitor` → `monitor.py --chmura` | 8:00, tylko gdy Mac włączony | kopia plist sprzed zmiany: `dane/kopie/` |
| Pobieranie ofert (bez trojmiasto.pl) | GitHub Actions `pobieranie.yml` | cron 8:00 i 15:00 UTC (GitHub spóźnia się o godziny) | `--pomin-jesli-zrobione`: pomija, jeśli dziś już było jakiekolwiek pobranie |
| Ocena opisów przez Claude | GitHub Actions (ten sam workflow) | po pobraniu | **czeka na sekret `CLAUDE_CODE_OAUTH_TOKEN`** (bez niego krok się pomija) |
| Ocena opisów przez Claude (stara) | zadanie zaplanowane w aplikacji Claude na Macu: „rynek-wtorny-ocena-opisow” | 8:45 | pobiera/odsyła pliki przez `app/chmura.py`; wstrzymać po pierwszym udanym przebiegu w Actions |
| Strona | GitHub Pages https://michalszuryga.github.io/MieszkaniaGdansk/ | — | logowanie kodem z maila; dane z Supabase Storage `web/raport.json` |
| Baza i stan | Supabase, projekt `mieszkania-gdansk`, bucket `mieszkania` (`db/…`) | — | Mac i GitHub pracują na **jednej** bazie w chmurze |
| Ulubione, „nie interesuje”, ukryte | Supabase, tabela `mieszkania_stan`, scope `wspolne` | — | wgrane 2026-12-17 z kopii `~/Downloads/moja-lista-2026-11-29.json` (lokalnie u właściciela) |
| Mail z nowościami | z przebiegu w chmurze (`mail_podsumowanie`) | gdy są nowości w limicie | tabela HTML, każda oferta raz (`db/wyslane_mailem.json`) |
| Laptop domowy 24/7 | jeszcze nie skonfigurowany | — | ma przejąć pobieranie z trojmiasto.pl (`docs/LAPTOP.md`) |

## Dziennik ważnych zmian

- **2026-11-29** – przeniesienie do chmury (Supabase + GitHub Actions + Pages); osobny projekt Supabase (nie JOffers).
- **2026-11-30** – zapasowe źródło dane.gov.pl nie dodaje już sprzedanych lokali jako nowych (fałszywe „nowe” w K48).
  K48: termin oddania poprawiony na II kw. 2028.
- **2026-12-17**:
  - Mac przestawiony na `--chmura`; dzisiejsza baza z Maca wgrana do chmury (kopie obu baz: `dane/kopie/`).
  - Mail przerobiony: tylko oferty w limicie, HTML z klikalnymi tytułami, bez błędów technicznych, bez duplikatów.
  - `--pomin-jesli-zrobione` pomija przy *każdym* dzisiejszym przebiegu (wcześniej GitHub nigdy nie pomijał, bo
    zawsze miał błąd 403 z trojmiasto.pl → dwa przebiegi i zdublowane maile).
  - Ogłoszenia z nierealną ceną (< 7 000 zł/m² albo < 250 tys.) → ocena 0 i notka „podejrzana cena”.
  - **Błąd „znikających” ogłoszeń:** ogłoszenie, którego nie było na przeglądanych stronach wyników, było od razu
    oznaczane jako zniknięte – a starsze ogłoszenia po prostu spadają poza limit stron. Teraz `still_live()`
    otwiera ogłoszenie i oznacza je dopiero przy 404/410/„zablokowane”. Naprawa wsteczna przywróciła 168 ogłoszeń
    (log: `dane/naprawa_znikniete.log`).
  - Ocena Claude przeniesiona do GitHub Actions (`app/ocena_claude.md`, model Sonnet, krok bez dostępu do sekretów).

## Znane pułapki

- trojmiasto.pl zwraca 403 serwerom GitHuba – **nie obchodzić** (bez proxy/VPN/udawania przeglądarki).
- Crony GitHuba potrafią się spóźnić o kilka–kilkanaście godzin i opuścić dzień.
- `gh` na Macu jest zalogowane na konto **służbowe** – workflow uruchamia ręcznie właściciel (przycisk „Run workflow”).
- Murapol Stoczniova często skacze cenami ±20–25% (promocje) – nie traktować jako trwałej obniżki.
- dane.gov.pl (rejestr cen ofertowych deweloperów) zawiera też sprzedane lokale bez statusu – tylko aktualizacja cen
  znanych lokali.
- Rejestr Cen Nieruchomości (RCN, ceny transakcyjne): bezpłatny od 13.02.2026, usługa WFS
  `https://mapy.geoportal.gov.pl/wss/service/rcn` (warstwa `ms:lokale`: `LOK_ADRES`, `LOK_POW_UZYT`, `LOK_NR_KOND`,
  `LOK_LICZBA_IZB`, `TRAN_CENA_BRUTTO`, `DOK_DATA`, `TRAN_RODZAJ_RYNKU`; BBOX w `urn:ogc:def:crs:EPSG::4326`
  kolejność lat,lon; działa `SORTBY=DOK_DATA DESC`). Stan na 2026-12: najnowsze akty dla Gdańska ze stycznia–lutego
  2026 – dane nie są na bieżąco. Brak numeru lokalu – dopasowanie po budynku + metrażu + piętrze.
- Raport „Co mnie ominęło” (`Co mnie ominelo *.html`, poza repo) generował jednorazowy skrypt w scratchpadzie
  czatu – nie jest częścią aplikacji.

## Otwarte sprawy (kolejność = priorytet)

1. **Właściciel:** dodać sekret `CLAUDE_CODE_OAUTH_TOKEN` (z `claude setup-token`, najlepiej prywatne konto
   Claude) i uruchomić workflow z „Tylko odśwież raport”. Potem wstrzymać zadanie „rynek-wtorny-ocena-opisow” na Macu.
2. **Ceny transakcyjne z RCN** (zlecone 2026-12-17, osobny czat): transakcje w tym samym budynku przy ofercie oraz
   comiesięczne wyszukiwanie transakcji dla zniknięłych ulubionych.
3. **Recenzja projektu** (osobny czat): ocena całości, porady, propozycje zmian.
4. Laptop domowy wg `docs/LAPTOP.md` – wtedy chmura nie zależy od Maca.
5. Do sprawdzenia przez właściciela: logowanie partnerki na stronie; czy lista ulubionych w chmurze zgadza się
   z lokalną (ew. nowsza kopia przez „Moja lista → Wczytaj kopię”).
6. Do decyzji: repo prywatne? (GitHub Pages dla prywatnego repo wymaga GitHub Pro albo innego hostingu).
7. Kiedyś: przegląd ofert w Alicante (kryteria do ustalenia z właścicielem).

## Podział czatów (od 2026-12-17)

Projekt ma własny folder `~/MieszkaniaGdansk` – nowe czaty Claude otwieraj w nim (wtedy `CLAUDE.md` → `AGENTS.md`
ładuje się sam). Jeden czat = jedna sprawa:
- **Szukanie mieszkania** – ocena ofert, porównania, negocjacje (bez zmian w kodzie).
- **Rozwój aplikacji** – jedna funkcja na czat (np. RCN), na końcu aktualizacja tego pliku.
- **Recenzja** – tylko czytanie i raport, bez zmian w kodzie.
- **Laptop domowy** – konfiguracja wg `docs/LAPTOP.md`.
