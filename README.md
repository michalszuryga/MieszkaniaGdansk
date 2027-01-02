# Mieszkania Gdańsk

Prywatny monitor ofert mieszkań w Gdańsku. Raz dziennie zbiera oferty od deweloperów i z rynku wtórnego,
liczy koszt całkowity, ratę kredytu i ocenę 0–100, i pokazuje wszystko w raporcie z logowaniem
(telefon i komputer). Właściciel szuka mieszkania do kupna razem z partnerką; oboje mają dostęp do raportu.

**Raport:** https://michalszuryga.github.io/MieszkaniaGdansk/ (logowanie kodem z e-maila).

## Jak to działa

Pobieranie: laptop domowy albo Mac właściciela (launchd 8:00, `--chmura`) – tylko te maszyny pobierają
trojmiasto.pl. **Od 2026-12-29 pobiera laptop domowy (cron 7:00), Mac zostaje na czas próby** (aktualny stan: `docs/STAN.md`). GitHub Actions to zapas: `--pomin-jesli-zrobione` pomija przebieg, jeśli dziś było już
jakiekolwiek pobranie (crony GitHuba spóźniają się o wiele godzin i potrafią odpalić dwa razy).
Ocena opisów ogłoszeń: w tym samym workflow, Claude Code (`anthropics/claude-code-action`, model Sonnet)
z sekretem `CLAUDE_CODE_OAUTH_TOKEN` (token z `claude setup-token`, subskrypcja właściciela – nie płatne API);
instrukcja w `app/ocena_claude.md`. Krok z Claude nie widzi kluczy Supabase ani SMTP. Bez sekretu krok się pomija.
Po kroku z Claude workflow sprawdza, że zmienił się tylko `dane/oceny_claude.json`, a same oceny mają poprawny
format (`app/sprawdz_oceny.py`); inaczej przerywa przebieg. Strona Pages jest budowana w osobnym jobie ze świeżego checkoutu.
Zniknięcie ogłoszenia: brak w przejrzanych stronach wyników nie wystarcza (starsze ogłoszenia spadają poza
limit stron) – skrypt otwiera ogłoszenie i oznacza je jako zniknięte dopiero przy 404/410/„zablokowane”
(`rynek_wtorny.stan_ogloszenia`, limit `sprawdz_znikniete_max` na przebieg). Przy okazji odświeża jego cenę.
Mail: krótka tabela HTML, tylko oferty w limicie (nowe i obniżki), każda wysłana raz. Parter: pobierany, ale
zwykły parter ma karę (`config.json` → `rynek_wtorny.parter.kara_pkt`) i jest poza limitem (bez maila); „wysoki
parter” (sygnał w opisie albo ocena Claude) – bez kary. W raporcie przycisk „Parter OK / nie” (wspólny klucz `parter`)
i filtr „parter do sprawdzenia”. Ogłoszenia
z nierealną ceną (< 7 000 zł/m² albo < 250 tys.) dostają ocenę 0 i notkę „podejrzana cena”.

```
laptop domowy 24/7 (główne pobieranie, ok. 7:00)        GitHub Actions (zapas, ok. 9:00/10:00)
   python3 -I app/monitor.py --chmura                     python -I app/monitor.py --pomin-jesli-zrobione
          │   pobiera stan z Supabase Storage, zbiera oferty, liczy oceny, odsyła stan   │
          └──────────────────────────────┬──────────────────────────────────────────────┘
                                         ▼
                    Supabase (projekt „mieszkania-gdansk”)
                      Storage, bucket „mieszkania” (prywatny):
                        db/mieszkania.db      – baza SQLite (oferty, historia cen, trasy piesze)
                        db/poi_osm.json       – punkty OpenStreetMap do „życia okolicy”
                        db/oceny_claude.json  – oceny opisów ogłoszeń (agent AI)
                        db/do_oceny.json      – kandydaci do oceny przez agenta
                        db/wyslane_mailem.json – oferty już wysłane mailem (każda idzie raz)
                        db/zmiany.md          – dziennik zmian
                        web/raport.json       – dane raportu (czytają tylko zalogowani członkowie)
                      Tabele: mieszkania_members (kto ma dostęp), mieszkania_stan (ulubione, notatki, 👎…)
                                         ▲
              GitHub Pages: sama strona z logowaniem (bez danych); po zalogowaniu pobiera web/raport.json
```

- **trojmiasto.pl blokuje serwery (GitHub i inne centra danych)** – dlatego główne pobieranie robi laptop
  w domu (zwykły domowy internet, jak przeglądarka użytkownika). Blokady nie obchodzimy (patrz AGENTS.md).
- GitHub Actions uruchamia się codziennie jako zapas: jeśli laptop dziś już pobrał wszystko, kończy od razu.
  Gdy laptop nie działał, GitHub pobiera wszystko poza trojmiasto.pl.
- Jeden przebieg trwa kilka minut. Dwa przebiegi nie mogą iść jednocześnie (obie maszyny nadpisują ten sam
  plik bazy) – dlatego godziny są rozstawione.

## Źródła danych

| Źródło | Co daje | Uwagi |
|---|---|---|
| deweloperuch.pl | lokale deweloperów z historią cen | `app/zrodlo_deweloperuch.py` |
| strony 12 inwestycji z deweloperucha | które lokale są już zajęte (deweloperuch ich nie usuwa) | `app/dostepnosc.py`; pozostałe inwestycje: ręczna lista `config.json` → `zajete` |
| strony deweloperów + dane.gov.pl | inwestycje spoza deweloperucha (Quercus, Linea, Puenta Morena, K48, Madalińskiego…) | `app/zrodla_inne.py`; API Allcon zablokowane w robots.txt – nie używać |
| Otodom | rynek wtórny, także ogłoszenia bez podanego roku budowy | dane z `__NEXT_DATA__` na stronach ogłoszeń |
| trojmiasto.pl | rynek wtórny (sporo ofert prywatnych, często tylko tam) | **tylko z domowego internetu** |
| OpenStreetMap | przystanki, trasy piesze (routing.openstreetmap.de), Nominatim, Overpass | z pamięcią w bazie, z limitem zapytań |
| Rejestr Cen Nieruchomości (RCN, geoportal) | ceny transakcyjne z aktów: transakcje w budynku oferty, cena sprzedaży zniknętych ogłoszeń | `app/rcn.py`; WFS, do 60 zapytań na przebieg; raz w tygodniu 1 zapytanie o ostatnie wgranie danych dla Gdańska – obszary pobierane ponownie dopiero, gdy urząd coś dograł (zapas: co 180 dni); **dane opóźnione** (2026-12: najnowszy akt 05.02.2026, ostatnie wgranie 27.02.2026) |

Duplikaty tego samego mieszkania z kilku portali są łączone w jedną ofertę (`rynek_wtorny.build_view`).

## Pliki

| Plik | Rola |
|---|---|
| `app/monitor.py` | punkt wejścia: pobieranie, zapis, raport, powiadomienia/mail |
| `app/rynek_wtorny.py` | Otodom + trojmiasto.pl, łączenie duplikatów, statystyki przebiegu |
| `app/ocena.py` | ocena 0–100 (strefa A/B/C, cena = kwota + zł/m², dojazd, wielkość, wiek, dodatki, atuty, okolica), koszt całkowity, rata; strefy i budżety w `config.json` → `strefy` |
| `app/sprawdz_oceny.py` | walidacja wyniku Claude w Actions |
| `tests/` | testy: ocena i bezpieczniki, parter (`test_parter.py`), próg obniżki (`test_obnizki.py`), blokada przebiegu i pobieranie bazy, zdjęcia inwestycji, łączenie z lokalami deweloperów, numery Otodom – `python3 -I -m unittest discover -s tests` |
| `app/rcn.py` | ceny transakcyjne z RCN: pobieranie (tabele `rcn_lokale`, `rcn_zapytania`), dopasowanie budynku i sprzedaży |
| `app/foto_inwestycji.py` | zdjęcie inwestycji do kart lokali deweloperów (`og:image` strony inwestycji, tabela `inv_foto`, ręczne nadpisanie `inwestycje_info.foto`) |
| `app/zycie.py` | „życie okolicy” z OpenStreetMap (sypialnia / spokojnie / żywo / tętniąco) |
| `app/dashboard.py` | raport HTML (`write` – plik lokalny, `write_web` – strona z logowaniem Supabase) |
| `app/chmura.py` | wymiana plików z Supabase Storage (sama biblioteka standardowa) |
| `app/config.json` | **kryteria użytkownika** (metraż, piętro, budżet, zł/m², kredyt, mediany dzielnic) |
| `app/przystanki.json`, `app/pokoje.json` | przystanki tramwaj/SKM/PKM (też planowane: `pkm_planowana`; budowany tramwaj: typ `tramwaj_budowa`), dane pomocnicze |
| `db/supabase.sql` | tabele, uprawnienia (RLS) i bucket w Supabase |
| `.github/workflows/pobieranie.yml` | zapasowe pobieranie + publikacja strony |
| `docs/LAPTOP.md` | **konfiguracja laptopa domowego** (instrukcja dla agenta na tamtej maszynie) |

Wymagania: Python 3.9+ (tylko biblioteka standardowa, uruchamiać z `-I`), `curl`, internet. Bez `pip install`.

## Uruchamianie

```bash
python3 -I app/monitor.py --chmura                 # pełny przebieg ze stanem w Supabase (laptop domowy)
python3 -I app/monitor.py --chmura --tylko-raport  # bez pobierania: przelicz raport (np. po nowych ocenach)
python3 -I app/monitor.py                          # tryb lokalny (bez Supabase): dane/mieszkania.db, dane/raport.html
python3 -I app/monitor.py --tylko-raport --rcn     # lokalnie: dociągnij porcję cen transakcyjnych z RCN bez pobierania ofert
python3 -I app/chmura.py pobierz db/mieszkania.db /tmp/kopia.db   # kopia bazy z chmury do podglądu
```

`--chmura` czyta klucze z pliku `.env` (nie trafia do repo):

```
SUPABASE_URL=https://<projekt>.supabase.co
SUPABASE_SECRET_KEY=sb_secret_...
SUPABASE_PUBLISHABLE_KEY=sb_publishable_...   # opcjonalnie
SMTP_USER=...@gmail.com                       # opcjonalnie: mail z nowymi ofertami
SMTP_PASSWORD=...                             # hasło aplikacji Gmaila
SUMMARY_TO=...                                # adres odbiorcy
```

## Raport (strona)

- Logowanie kodem z maila (Supabase Auth, rejestracja wyłączona). Dostęp: konta w Authentication → Users
  **i** wpis w `mieszkania_members` (patrz koniec `db/supabase.sql`).
- Wspólne dla pary: ulubione (`fav`, `favInv`), notatki (`invNote`), 👎 (`dislike`), ukryte (`wtHidden`).
  Prywatne dla osoby: co przejrzała (`seen`, `lastVisit`), ustawienia kredytu. Zakładka i suwaki – w przeglądarce.
- Zapis wspólnych map scala zmiany drugiej osoby (3-stronnie), więc równoległa edycja nic nie gubi.
- Oferty **nie znikają same** z panelu nowości – zostają, dopóki ktoś nie kliknie „✓ przejrzane”.
- Ceny transakcyjne (RCN): przy ofercie linia „Transakcje w budynku: N w 5 lat, ostatnia MM.RRRR: …”, po kliknięciu
  lista aktów (data, m², piętro, cena, zł/m² samego lokalu). Budynek po adresie (ulica + numer); gdy ogłoszenie nie
  podaje numeru – najbliższy budynek przy tej ulicy, oznaczony „przybl.”. W „Moja lista” przy zniknętym ogłoszeniu:
  „sprzedane za X (akt RRRR-MM)” – akt w tym budynku, metraż ±1,5 m², to samo piętro, nie wcześniej niż 14 dni przed
  zniknięciem. Zawsze widać datę aktu i „dane do MM.RRRR” – rejestr jest opóźniony o wiele miesięcy.

## Konfiguracja od zera

1. Supabase: nowy projekt → SQL Editor → `db/supabase.sql`; Authentication: wyłączyć rejestrację, własny SMTP
   (Gmail, hasło aplikacji), szablon „Magic Link” z `{{ .Token }}`; dodać użytkowników i wpisać ich do
   `mieszkania_members`.
2. GitHub → Settings → Secrets: `SUPABASE_SECRET_KEY`, `SMTP_USER`, `SMTP_PASSWORD`;
   Variables: `SUPABASE_URL`, `SUPABASE_PUBLISHABLE_KEY`, `SUMMARY_TO`; Pages → Source: GitHub Actions.
3. Laptop domowy: `docs/LAPTOP.md`.
