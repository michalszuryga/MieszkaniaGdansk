# Recenzja projektu – grudzień 2026

Niezależna recenzja, 2026-12-17. Podstawa: dokumentacja, kod (bez plików RCN, nad którymi trwa praca w innym
czacie), lokalna baza `dane/mieszkania.db` i `dane/raport.json` z 17.12, historia uruchomień GitHub Actions
oraz rozmowa z właścicielem. Niczego nie zmieniałem w kodzie.

Analiza inwestycji deweloperskich z tego samego dnia (obniżki, kandydaci, nowe inwestycje przy Zaspie):
`docs/ANALIZA-INWESTYCJI-2026-12-17.md`.

## Co powiedział właściciel (to zmienia ocenę)

- **Oceny często nie trafiają.** Właściwe kryteria: najlepiej **600–700 tys.**, a 800 tys. tylko za naprawdę
  dobrą lokalizację: **Dolny Taras**, blisko tramwaju albo budowanego tramwaju na Morenę. PKM Południe to
  „naciągane” (zacznie działać za 3–4 lata). Nie chce płacić dużo za peryferia typu koniec Niepołomickiej.
- **Rynek wtórny:** tylko mieszkanie **ładnie urządzone** albo **wyraźnie tańsze**, żeby zostały pieniądze na
  generalny remont. Gustu nie oceni żaden automat, jeśli nikt go wcześniej nie opisze.
- **Wersji w chmurze nie używa, bo „działa średnio”.** Raport ogląda tylko na **służbowym MacBooku**.
  Po tygodniu urlopu nie widział niczego od piątku.
- Partnerka na razie nie korzysta.
- Zakup w 2027, bez presji, ale pieniądze są gotowe. Spodziewa się spadków cen i może tanich kredytów przed
  wyborami.
- Gotów skonfigurować **laptop domowy 24/7**. Nie chce płacić za GitHub Pro ani za API.

## Najważniejsze wnioski

1. **Ocena 0–100 premiuje to, czego właściciel nie chce.** W dzisiejszym raporcie 7 z 10 najlepszych ofert
   wtórnych to Orunia Górna, Łostowice i Niepołomicka, ok. 2 km od tramwaju i 6–7 km od SKM. Wysoko są tylko
   dzięki planowanej PKM. Claude dał im „warte obejrzenia”, bo jego instrukcja mówi to samo co kod.
   Dolny Taras (Wrzeszcz, Przymorze, Zaspa, Śródmieście) zaczyna się dopiero od 70 pkt. Nowe mieszkania w dobrych
   miejscach dostają 0 pkt za cenę, bo są porównywane z medianą transakcji w dzielnicy, w której są głównie stare
   mieszkania. **To jest problem nr 1 i nie wymaga dużo kodu:** wystarczy zmienić wagi i dodać strefy lokalizacji.
2. **Aplikacja w praktyce zależy od służbowego Maca.** Prywatny projekt na służbowym sprzęcie (launchd, prywatny
   Gmail SMTP, klucze Supabase) to ryzyko i od strony firmy, i od strony ciągłości. Gdy Mac jest wyłączony (urlop),
   nie ma trojmiasto.pl, a crony GitHuba odpalają się o 0:27, 4:25 albo 19:37 i czasem opuszczają dzień.
   **Laptop domowy plus używanie strony na telefonie to najważniejsza zmiana w infrastrukturze.**
3. **Jedna baza w chmurze nie ma blokady.** Przebieg pobiera cały plik SQLite, pracuje kilka minut i wysyła go
   z powrotem. Jeśli GitHub wystartuje w trakcie przebiegu Maca albo laptopa, któryś zapis przepadnie. Nie ma też
   kopii zapasowych.
4. **Krok z Claude w Actions ma lukę:** Claude czyta treść ogłoszeń z internetu i ma prawo `Write`/`Edit` do całego
   repo. Następne kroki uruchamiają kod z repo z `SUPABASE_SECRET_KEY` i budują publiczną stronę. Wstrzyknięte
   polecenie w ogłoszeniu może więc zmienić kod, który chwilę później działa z sekretem. Mało prawdopodobne,
   ale skutki byłyby poważne, a naprawa jest prosta.
5. **Sprzeczność z własnymi zasadami:** AGENTS.md mówi „bez udawania przeglądarki”, a wszystkie pobierania
   (`rynek_wtorny.py`, `zrodla_inne.py`, `zrodlo_deweloperuch.py`) wysyłają nagłówek User-Agent Chrome'a.
6. Dokumentacja dla agentów jest **bardzo dobra** (AGENTS/README/STAN/LAPTOP), kod jest prosty i bez zależności.
   Brakuje jednak **jakichkolwiek testów**. Przy każdej zmianie kryteriów nie da się sprawdzić, czy ranking
   się nie rozjechał.

---

## Problemy według wagi

### Krytyczne (wpływają na sens aplikacji)

**K1. Planowana PKM liczy się prawie jak tramwaj.** `app/ocena.py:109`: do 500 m od planowanego przystanku PKM
oferta dostaje 27 z 30 pkt za dojazd. `app/ocena.py:113`: bliskość PKM spełnia „warunek dojazdu” tak samo jak
tramwaj, więc taka oferta nie dostaje limitu oceny. Przykład z bazy: 669 tys., Niepołomicka, tramwaj 1,9 km,
SKM 6 km, wynik **88**.
→ PKM Południe: najwyżej ok. 10 pkt i **nie** spełnia warunku dojazdu (oferta z samym PKM ma limit np. 50 pkt).

**K2. Brak stref lokalizacji i budowanej linii tramwajowej.** `app/przystanki.json` ma 248 przystanków
tramwajowych, 25 kolejowych i 6 planowanych PKM. Nie ma w nim budowanej linii na Morenę (Rakoczego, Jaśkowa
Dolina–Wrzeszcz). AGENTS.md o niej wspomina, ale wie o tym tylko Claude, nie ocena punktowa. Nie ma też pojęcia
„Dolny Taras”, czyli tego, co właściciel ceni najbardziej.
→ Dodać typ `tramwaj_budowa` (przystanki podaje właściciel) i strefy w `config.json`, np.:

```json
"strefy": {
  "A": {"opis": "Dolny Taras", "dzielnice": ["Wrzeszcz Górny", "Wrzeszcz Dolny", "Oliwa", "Przymorze Wielkie",
        "Przymorze Małe", "Zaspa-Młyniec", "Zaspa-Rozstaje", "Żabianka-Wejhera-Jelitkowo-Tysiąclecia",
        "Strzyża", "Śródmieście", "Aniołki", "Siedlce"], "pkt": 10, "cena_max": 800000},
  "B": {"opis": "do 10 min do tramwaju/SKM albo budowanego tramwaju", "pkt": 5, "cena_max": 720000},
  "C": {"opis": "reszta, w tym tylko planowana PKM", "pkt": 0, "cena_max": 650000}
}
```
Listę dzielnic musi potwierdzić właściciel. Ocena: strefa daje punkty, a `cena_max` strefy zastępuje jeden
`BUDZET` (`app/ocena.py:57`, `app/ocena.py:71`). Wtedy 790 tys. we Wrzeszczu może być OK, a 790 tys. w Łostowicach nie.

**K3. Cena liczona tylko względem mediany dzielnicy.** `app/ocena.py:143` porównuje koszt za m² z medianą
transakcji w dzielnicy (`config.json` → `mediany_dzielnic`). To porównuje nowe mieszkania z całym rynkiem
(głównie starym). Skutek: Kartuska/Siedlce 2026 r. dostaje 0/35 pkt za cenę, a Łostowice wypadają „okazyjnie”.
Kwota (650 tys. czy 790 tys.) w ogóle nie wpływa na punkty, tylko na limit przy 800 tys.
→ Podzielić 35 pkt na dwie części: (a) **kwota całkowita** (pełne punkty do 650 tys., zero przy `cena_max` strefy)
i (b) zł/m² względem mediany **ofert z budynków od 2000 r.** w tej dzielnicy z własnej bazy albo z RCN, gdy
druga sesja skończy import.

**K4. Stan wnętrza prawie się nie liczy.** „Do remontu” to tylko −5 pkt (`app/rynek_wtorny.py:571`), a
„ładnie urządzone” nie daje nic. Raport nie pokazuje zdjęć, więc trzeba otwierać każde ogłoszenie.
→ Patrz propozycje F1–F3 (zdjęcia w raporcie, ocena wnętrza przez właściciela, koszt remontu w koszcie całkowitym).

**K5. Instrukcja dla Claude powtarza stare kryteria.** `app/ocena_claude.md` mówi „budżet do 800 tys.”, a PKM
traktuje na równi z tramwajem. Do oceny trafia 5 ofert o najwyższej punktacji (`app/rynek_wtorny.py:679`),
więc Claude ocenia głównie oferty z K1. Werdykt Claude wpływa na wynik: „warte” daje +5, „odpuść” ogranicza
do 40 (`app/rynek_wtorny.py:653-656`). Błąd się więc wzmacnia.
→ Zmienić razem z K1–K3. Dopisać do instrukcji opis gustu (F2).

**K6. Atuty, które właściciel chce premiować, prawie się nie liczą (dopisane 17.12 na prośbę właściciela).**
Ma być premiowane: **siłownia lub sala fitness** w budynku albo na osiedlu, **wyjątkowo duży taras, balkon
lub loggia** oraz **podkreślony niski czynsz** albo brak czynszu. Wszystko to ma być widać w raporcie.
Stan obecny (baza z 17.12, 451 aktywnych ofert wtórnych):

| Atut | Co jest dziś | Dane w bazie |
|---|---|---|
| Siłownia / fitness | tylko u deweloperów, ręcznie w `config.json` → `udogodnienia` (+3 pkt, `app/ocena.py:165`). Na rynku wtórnym nic | 65 opisów wspomina siłownię lub fitness |
| Duży taras / balkon / loggia | każdy balkon lub taras daje tyle samo: +2 pkt (`app/rynek_wtorny.py:565`). Wielkość się nie liczy | 60 opisów wspomina taras lub loggię, metraż zwykle tylko w opisie |
| Niski czynsz | czynsz (`wt_listings.rent`) jest zapisywany, ale **nie wpływa na ocenę** ani nie pojawia się w uwagach | czynsz znany dla 249 z 451 ofert, typowo 11–15 zł/m², a 21 opisów podkreśla „niski czynsz” lub „bezczynszowe” |

Propozycja (wysiłek S–M, jeden czat razem z K1–K3):
- **Siłownia:** wzorzec w opisie, np. `siłowni\w*|sala? fitness|strefa fitness|gym`, ale tylko gdy w pobliżu jest
  `na osiedlu|w budynku|dla mieszkańców|na terenie`. Inaczej „siłownia 5 min pieszo” też by się liczyła.
  „Siłownia plenerowa” daje mniej punktów. Wewnętrzna +4 pkt, plenerowa +1.
- **Duży taras / balkon / loggia:** wyciągnąć metraż z opisu (`(taras|balkon|loggi\w*)[^.|]{0,30}?(\d+[,.]?\d*)\s*m`)
  albo z pól Otodomu, jeśli `__NEXT_DATA__` je podaje (sprawdzić). Np. ≥ 8 m² +3 pkt, ≥ 15 m² +5 pkt,
  a ogródek na wyższym piętrze (taras na dachu) jak taras.
- **Czynsz:** liczyć zł/m² z `rent / area`. ≤ 8 zł/m² albo „bezczynszowe” daje +4 pkt, ≤ 10 zł/m² daje +2 pkt.
  ≥ 17 zł/m² daje −3 pkt i uwagę „wysoki czynsz” (to i tak jest sygnał ostrzegawczy z AGENTS.md). Hasło
  „niski czynsz” w opisie bez kwoty: +1 pkt i atut „niski czynsz (wg opisu)”.
- Obecny limit „dodatków” (`max(-5, min(10, …))`, `app/rynek_wtorny.py:567`) trzeba podnieść, np. do 15.
  Inaczej nowe atuty utoną w obecnych 10 punktach. Albo osobna część „atuty” (0–10) w `parts`.
- To samo dla deweloperów: siłownia już jest. Wielkość tarasu można wziąć ze stron deweloperów, jeśli ją podają.
  Czynsz w nowych budynkach zwykle nie jest znany.

**Gdzie to pokazać:** osobna kolumna **„Atuty”** w tabeli rynku wtórnego, w „Najlepszych” i w karcie na
telefonie (F4), obok obecnych uwag, ale oddzielnie. Dziś `app/dashboard.py` miesza plusy i minusy w jednym
miejscu: parking i siłownia jako szare etykiety obok czerwonych uwag. Propozycja:
- **Atuty** (zielone etykiety, z liczbami): `🏋 siłownia na osiedlu` · `☀ taras 18 m²` · `💰 czynsz 7 zł/m²` ·
  `🅿 hala w cenie` · `📦 komórka` · `🛗 winda`. Kolumna sortowalna po sumie punktów za atuty.
- **Uwagi** (czerwone, bez zmian): do remontu, spółdzielcze, wysoki czynsz, prowizja, położenie niepewne…
- W szczegółach oferty (rozwinięcie) rozbicie punktów: „atuty +9: siłownia +4, taras +3, czynsz +2”.
  Wtedy od razu widać, dlaczego oferta ma tyle punktów.
- Filtr „tylko z siłownią” i „tylko z dużym tarasem”, jak obecny filtr limitu.
- W instrukcji Claude (`app/ocena_claude.md`) dopisać: sprawdzić w opisie siłownię, wielkość tarasu i czynsz,
  a w tekście oceny wymienić je jako plus, gdy są.

**K7. Nie brać liczby pokoi z deweloperucha (dopisane 17.12, poprawione po sprawdzeniu).**
`app/monitor.py:98` (`room_hints`) bierze liczbę pokoi z `app/pokoje.json`, a nie z deweloperucha. Najpierw
uznałem to za błąd, bo deweloperuch.pl podaje przy lokalach „1 pokój / 2 pokoje”. Porównanie z oficjalnymi
stronami deweloperów pokazało jednak odwrotnie:

| Inwestycja | Lokali na stronie dewelopera | Nasza baza zgodna | Deweloperuch zaniża o 1 pokój |
|---|---|---|---|
| Zaspa Wysoko (zaspawysoko.pl) | 194 | 173 ze 173 | 92 ze 131 |
| GreenLine (domesta.com.pl) | 112 | 66 z 66 | 65 z 69 |

Deweloperuch zaniża liczbę pokoi (np. GreenLine B.2.5 41,3 m² to według Domesty 2 pokoje, a według
deweloperucha 1). Nie robi tego jednak konsekwentnie: u Robyga i Euro Stylu zawsze o 1, u Atala i Inpro
raz o 1, a raz wcale. Wygląda to na zgadywanie z metrażu, więc nie da się tego poprawić przez „+1”. → **Nie przełączać się na pokoje z deweloperucha.** Obecne `pokoje.json` w tych dwóch
inwestycjach jest poprawne. W pozostałych nie sprawdzałem. Gdyby kiedyś trzeba było pewniejszego źródła,
lepsze są dane ze stron deweloperów (np. JSON na zaspawysoko.pl czy domesta.com.pl), ale to dodatkowe parsery
i nie warto ich dziś dokładać.

**K8. Odległości do przystanków bywają mylące (dopisane 17.12, po weryfikacji).**
- Trasy piesze z OSRM bywają zawyżone ok. 2× przez objazdy. Zaspa Wysoko: SKM Zaspa ma 624 m w raporcie,
  287 m w linii prostej, a trojmiasto.pl podaje ok. 150 m. Lawendowe Wzgórza C12: 632 m wobec 219 m.
  → Gdy trasa piesza jest ponad 1,8× dłuższa od linii prostej, oznaczyć ją jako „do sprawdzenia”
  i nie obniżać oceny na jej podstawie.
- `RZADKIE_STACJE` (`app/ocena.py:7`) całkowicie ukrywa stacje Gdańsk Orunia i Lipce. Przy Wzgórzu Oruni
  (stacja ok. 570 m) raport nie pokazuje nawet, że stacja istnieje. → Pokazywać ją z dopiskiem
  „rzadkie pociągi”, bez punktów.
- Kod obsługuje typ `tramwaj_budowa`, ale `app/przystanki.json` nie ma ani jednego takiego przystanku.
  Budowanej linii Nowa Politechniczna (Rakoczego/Jaśkowa Dolina–Wrzeszcz, oddanie planowane 2028–29)
  ocena więc nie widzi.
- W `investments.total` Zaspa Wysoko ma 248 lokali, a trojmiasto.pl i rynekpierwotny podają 288.
  „% sprzedanych” to tylko przybliżenie, a gdy `total` równa się liczbie wolnych lokali (Zamojska Vita),
  w ogóle nic nie mówi.

### Wysokie (niezawodność i bezpieczeństwo)

**W1. Zależność od służbowego Maca.** Według `docs/STAN.md` pobieranie z trojmiasto.pl robi tylko Mac
(launchd 8:00). Historia Actions: przebiegi 13.12 o 0:27, 16.12 o 4:25 i 19:37, a 14.12 bez przebiegu.
Na trojmiasto.pl jest 146 aktywnych ogłoszeń, a 836 już zniknęło, więc to ważne źródło z szybką rotacją.
→ Laptop domowy według `docs/LAPTOP.md` (priorytet 1). Potem **wyłączyć launchd na służbowym Macu**, wyjąć z niego
`.env` i przestać traktować służbowy Mac jako miejsce, gdzie się przegląda raport.

**W2. Wyścig przy zapisie bazy.** `app/monitor.py:477` sprawdza „czy dziś już było pobranie” tylko na starcie,
a `app/chmura.py:57` wysyła cały plik z `x-upsert`. Przykład: Mac startuje o 8:00, GitHub (cron „8:00 UTC”
z opóźnieniem) o 8:05. GitHub nie widzi dzisiejszego przebiegu, bo Mac jeszcze nie skończył. Kto wyśle bazę
później, nadpisze dane drugiego, np. cały dzień z trojmiasto.pl. `concurrency` w workflow chroni tylko GitHub przed GitHubem.
→ Prosta blokada w Storage: `db/blokada.json` z nazwą maszyny i czasem startu, ważna 60 min. Przebieg, który
zastanie aktualną blokadę, kończy się. Dodatkowo przed wysłaniem bazy sprawdzić, czy `updated_at` pliku
w Storage jest taki sam jak przy pobraniu (endpoint `object/info`). Jeśli nie, nie nadpisywać, tylko zapisać
`db/konflikt-<data>.db` i zgłosić błąd.

**W3. Brak kopii bazy.** Jedna kopia `db/mieszkania.db` (9 MB) w Storage. Błąd w kodzie albo zepsuty przebieg
nadpisze jedyny egzemplarz historii cen.
→ Przy wysyłaniu robić kopię `db/kopie/mieszkania-RRRR-MM-DD.db` i zostawiać ostatnie 7–14 (ok. 130 MB,
mieści się w darmowym planie).

**W4. Claude w Actions może zmienić kod, który potem działa z sekretem.**
`.github/workflows/pobieranie.yml:72` daje `Read,Write,Edit,WebFetch` na całym repo. Kolejny krok
(`monitor.py --tylko-raport`) działa z `SUPABASE_SECRET_KEY`, a ostatni buduje stronę publikowaną w Pages.
Do tego `permissions` są ustawione na poziomie całego workflow (`pages: write`, `id-token: write`, wiersze 19–22),
a krok z Claude dostaje `github_token`.
→ Najprościej: zaraz po kroku z Claude sprawdzić `git status --porcelain`. Jeśli zmieniło się cokolwiek poza
`dane/oceny_claude.json`, przerwać. Przed wysłaniem zweryfikować JSON: klucze tylko z `do_oceny.json`, werdykt
z trzech dozwolonych, tekst do ok. 600 znaków. Lepiej: Claude w osobnym jobie z `permissions: {}`, bez
`github_token`, przekazujący tylko plik JSON jako artefakt.

**W5. Fałszywe „zniknięcia” mogą wrócić z dwóch stron.**
- `app/rynek_wtorny.py:482`: Otodom uznaje się za „zdjęte”, gdy w odpowiedzi 200 nie ma `"status":"active"`.
  Zmiana wyglądu strony, strona zgody na cookies albo antybot oznaczy wtedy wszystkie sprawdzane ogłoszenia
  jako zniknięte, do 150 na przebieg. To ten sam rodzaj błędu, który naprawiono w grudniu.
  → `False` tylko przy 404/410 albo jawnym statusie nieaktywnym, a w każdym innym przypadku `None`.
- `app/monitor.py:138`: dla deweloperów wszystko, czego dziś nie było, a źródło „zadziałało”, idzie do zniknięć.
  Jeśli parser strony dewelopera zwróci połowę lokali (zmiana HTML), połowa zniknie.
  → Bezpiecznik: jeśli źródło zwróciło mniej niż ok. 60% wczorajszych aktywnych lokali, nie oznaczać zniknięć
  i dopisać błąd.

**W6. Crony GitHuba w publicznym repo wyłączają się po 60 dniach bez commitów.** Gdy rozwój się uspokoi
(np. w 2027), zapasowe pobieranie po cichu przestanie działać. → Dopisać to w `docs/STAN.md` („Znane pułapki”).
Laptop domowy i tak jest głównym źródłem. Można też dodać do maila ostrzeżenie „od N dni nie było pobrania z X”.

### Średnie

**S1. Brak testów.** Nie ma żadnego. → Jeden plik `tests/test_ocena.py` (`unittest`, biblioteka standardowa)
z 10–15 prawdziwymi ofertami zapisanymi jako dane i oczekiwanym **porządkiem**, np. „Wrzeszcz 2015, 640 tys.,
tramwaj 400 m” > „Niepołomicka 2020, 669 tys., tylko PKM” > „Łostowice 790 tys.”. Do tego test `still_live`
na zapisanych odpowiedziach. Dopisać do punktu 8 w AGENTS.md: `python3 -I -m unittest`.

**S2. Udawanie przeglądarki.** `app/rynek_wtorny.py:20`, `app/zrodla_inne.py:28`, `app/zrodlo_deweloperuch.py:8`
używają UA Chrome. To przeczy AGENTS.md („bez udawania przeglądarki”). robots.txt Otodomu, trojmiasto.pl
i deweloperucha nie zabrania stron, których używamy (sprawdzone 17.12). Regulaminy portali zwykle zabraniają
jednak automatycznego pobierania. Przy tej skali (prywatnie, raz dziennie) ryzyko jest małe, ale uczciwy UA
(`MieszkaniaGdansk-monitor/1.0 (uzytek prywatny)`, jak przy OSM) jest zgodny z zasadami projektu.
Sprawdzić z laptopa domowego, czy portale nadal odpowiadają. Jeśli nie, to decyzja właściciela, a nie obejście.

**S3. Nadpisana lista błędów.** `app/monitor.py:492` dopisuje błąd „życie okolicy”, a `app/monitor.py:496`
(`flats, ok, errors = collect(cfg)`) go kasuje. Drobiazg, ale błąd OSM nigdy nie trafi do raportu.

**S4. Codzienny błąd „obserwowane … 410 Gone”.** Ręcznie obserwowane ogłoszenie z `config.json` od 3.12 zwraca
410 i codziennie wpada do błędów (tabela `runs`), więc prawdziwe błędy giną w szumie. → W `fetch_pinned`
(`app/rynek_wtorny.py:185`) przy 404/410 oznaczać ogłoszenie jako zniknięte, a nie zgłaszać błąd. Właściciel
może też usunąć ten link z `obserwowane`.

**S5. Szum po stronie deweloperów.** 488 lokali „w limicie”: Sky Point (apartamenty inwestycyjne) 95,
Stoczniova 73. → Domyślnie ukrywać apartamenty inwestycyjne. Pokazywać inwestycję jako jeden wiersz
z najlepszymi 2–3 lokalami zamiast setek wierszy.

**S6. Ciężka strona na telefonie.** `raport.json` ma ok. 2 MB, `raport.html` 2,2 MB. Na telefonie przez LTE
to kilka sekund i dużo pamięci. → Do strony wysyłać tylko aktywne oferty i zniknięte z 30 dni, z obciętą
historią cen. Opisy (do 1200 znaków na ofertę) dociągać po kliknięciu albo skrócić.

**S7. Skrypty z CDN bez `integrity`.** `app/dashboard.py:544` (supabase-js z jsDelivr) i `app/dashboard.py:148` (Leaflet z cdnjs).
Podmiana pliku na CDN = dostęp do sesji zalogowanego. → Dodać atrybuty `integrity` i `crossorigin`. To dwie linijki.

**S8. Linki z ogłoszeń wstawiane bez escapowania.** Np. `app/dashboard.py:412` `href="${s.url}"`. Adresy
pochodzą z portali, więc ryzyko jest niskie. → `esc()` także dla `href`.

### Niskie

- **N1.** Publiczne repo zawiera budżet, wkład własny i parametry kredytu (`app/config.json` → `kredyt`) oraz imię
  właściciela w AGENTS.md. Autor commitów to prywatny Gmail. Nie ma tu sekretów (historię gita przeszukałem pod
  kątem kluczy i haseł, nic nie znalazłem), ale to dane o finansach. Bez GitHub Pro: albo to akceptować, albo
  przenieść `kredyt` i kwoty do `mieszkania_stan` w Supabase lub do `.env`. Moim zdaniem można to zaakceptować.
- **N2.** `docs/LAPTOP.md`: cron robi `git pull` i od razu uruchamia kod z `main` z kluczami. Przy jednym
  właścicielu repo to w porządku. Warto tylko pamiętać, że push do `main` = kod uruchomiony z sekretami następnego ranka.
- **N3.** README opisuje laptop domowy jako działający, a STAN.md mówi „jeszcze nie skonfigurowany”. Komentarze
  w `pobieranie.yml` też zakładają laptop. Ujednolicić po konfiguracji laptopa.
- **N4.** RLS w Supabase (`db/supabase.sql`) jest poprawny: członkostwo sprawdzane funkcją `security definer`,
  wspólne lub prywatne `scope`, Storage `web/` tylko dla członków, `db/` tylko dla klucza sekretnego. Jedyny
  drobiazg: `updated_by` może ustawić klient. Bez znaczenia przy dwóch osobach.
- **N5.** `app/dashboard.py`: szablon HTML/JS to bardzo długie linie. Agentom trudno robić w nim małe zmiany
  i łatwo o konflikty. Na razie nie przerabiać (patrz „Czego nie robić”). Przy następnej większej zmianie
  można wydzielić JS do osobnego pliku `app/raport.js` wklejanego przy generowaniu.

---

## Szybkie wygrane (do 1–2 godzin każda)

| # | Co | Plik | Efekt |
|---|---|---|---|
| 1 | Planowana PKM: maks. ok. 10 pkt, nie spełnia warunku dojazdu | `app/ocena.py:109-116` | Niepołomicka i Łostowice spadają z czołówki |
| 2 | Kwota całkowita w punktach za cenę (600–700 tys. = pełne punkty) | `app/ocena.py:143` | ranking zgodny z budżetem |
| 3 | Instrukcja Claude: nowe kryteria i strefy | `app/ocena_claude.md` | koniec „warte obejrzenia” dla peryferii |
| 4 | Kontrola `git status` i walidacja JSON po kroku z Claude | `pobieranie.yml` | zamyka W4 |
| 5 | Kopia dzienna bazy w Storage | `app/chmura.py` | zamyka W3 |
| 6 | Otodom `still_live`: brak pewności = `None` | `app/rynek_wtorny.py:482` | zamyka połowę W5 |
| 7 | Bezpiecznik ≥60% dla zniknięć u deweloperów | `app/monitor.py:137` | zamyka drugą połowę W5 |
| 8 | 410 dla obserwowanego = zniknięte, nie błąd | `app/rynek_wtorny.py:185` | mniej szumu w błędach |
| 9 | `errors +=` zamiast nadpisania | `app/monitor.py:496` | błędy OSM widoczne |
| 10 | `integrity` dla skryptów z CDN | `app/dashboard.py:544` | bezpieczniejsze logowanie |

Punkty 1–3 warto zrobić **razem**, w jednym czacie, a przed zmianą zapisać obecny ranking. Wtedy łatwo pokazać
właścicielowi „było/jest” dla 20 ofert i dostroić wagi.

## Propozycje nowych funkcji

Wysiłek: S (pół dnia), M (1–2 dni), L (więcej).

**F1. Zdjęcia w raporcie (S–M).** Otodom w `__NEXT_DATA__` i trojmiasto.pl na stronie ogłoszenia podają adresy
zdjęć. Szczegóły i tak są pobierane raz na ogłoszenie, więc wystarczy zapisać 3–4 pierwsze adresy (kolumna
`photos`). Raport pokazuje miniatury, które przeglądarka ładuje bezpośrednio z portalu. Dzięki temu na telefonie
w 2 sekundy widać, czy wnętrze jest „ładne” czy „bez gustu”. Największy zysk przy najmniejszym wysiłku.

**F2. Ocena wnętrza przez właściciela i nauka gustu (M).** Przy każdej ofercie trzy przyciski:
😍 ładne / 😐 może być / 🔨 do remontu (wspólny stan w `mieszkania_stan`, jak 👎).
- 🔨 dolicza do kosztu całkowitego remont (np. 2 500 zł/m², w `config.json`). Mieszkanie „bez gustu” musi wtedy
  być wyraźnie tańsze, żeby utrzymać ocenę. To dokładnie zasada właściciela.
- 😍 daje bonus (np. +8 pkt).
- Po zebraniu ok. 20 ocen agent (Claude) przygotowuje plik `docs/gust.md`: co się podoba (jasne podłogi,
  zabudowa, kolory…) i czego unikać, z linkami do przykładów. Właściciel go poprawia.

**F3. Claude ocenia zdjęcia (M, po F1 i F2).** W Actions pobrać 4–6 zdjęć dla 5 najlepszych ofert do katalogu
roboczego. Narzędzie `Read` w Claude Code czyta obrazy. Do instrukcji dodać `docs/gust.md`. Wynik to pole
„wnętrze: pasuje / do remontu / nie wiem” z jednym zdaniem uzasadnienia. Mieści się w subskrypcji (5 ofert dziennie).
Nie zastąpi oka właściciela, ale odsieje oczywiste „do remontu” bez słowa „remont” w opisie.

**F4. Widok „Dziś” na telefon (M).** Zamiast pełnego raportu: najwyżej 10 kart (zdjęcie, cena, koszt całkowity,
minuty do tramwaju/SKM, strefa, werdykt Claude) i przyciski ☆ / 👎 / 😍🔨 / ✓ przejrzane. Właściciel przegląda
na służbowym Macu, bo pełna strona jest wygodna tylko na dużym ekranie. Ten widok rozwiązuje to razem z laptopem
domowym. Obok kafelek „ostatnie pobranie: dziś 7:02, wszystkie źródła OK”, żeby było widać, czy dane są świeże.

**F5. Puls rynku pod decyzję „kupić teraz czy w 2027” (S–M).** Dane już są w bazie (`wt_prices`, `prices`,
`first_seen`, `listed`). Tydzień po tygodniu dla segmentu właściciela: mediana ceny ofertowej zł/m² (wtórny,
budynki od 2000 r., strefy A/B), liczba obniżek, średni czas na rynku, liczba nowych ofert. Później różnica
oferta–transakcja z RCN (druga sesja). Wtedy hipotezę „ceny spadają” sprawdza się liczbami, a nie wrażeniem.

**F6. Pomocnik negocjacji (S, po RCN).** Na karcie oferty: ile dni na rynku, historia obniżek, ponowne
wystawienia (już łączone w grupy), transakcje w budynku z RCN i proponowana cena startowa. AGENTS.md opisuje to
jako zadanie dla agenta. Warto mieć to w raporcie dla ulubionych.

**F7. Alert tylko na „perełki” (S).** Zamiast maila z każdą nową ofertą w limicie: mail (albo powiadomienie)
tylko gdy oferta ma ≥80 pkt w strefie A/B albo ulubiona potaniała. Pieniądze są gotowe, więc liczy się szybka
reakcja na naprawdę dobrą ofertę, a nie codzienna lista.

**F8. Kalkulator „tani kredyt” (S).** W ustawieniach kredytu dodać scenariusz „program rządowy” (np. 2% przez
10 lat) i pokazać ratę obok obecnej. Można też przyjąć mniejszą obniżkę. Pomaga przy decyzji „czekać na 2027?”.
Sam program jest niewiadomą, więc to tylko scenariusz.

## Czego lepiej NIE robić

- **Nie przenosić bazy do tabel Postgresa w Supabase.** Jeden plik SQLite plus blokada (W2) w zupełności
  wystarczy dla jednej osoby i jednego przebiegu dziennie.
- **Nie obchodzić blokady trojmiasto.pl** (proxy, VPN, rotacja nagłówków). Laptop domowy rozwiązuje to uczciwie.
- **Nie dokładać źródeł** (OLX, Gratka, Morizon, Nieruchomosci-online). To głównie duplikaty tych samych ofert,
  więcej parserów do utrzymania i więcej regulaminów. Najpierw trafność oceny, potem ewentualnie jedno źródło.
- **Nie budować „uczenia maszynowego” na ocenach.** Przy kilkudziesięciu ocenach wystarczą jawne wagi, plik
  `gust.md` i Claude. Tak też łatwiej zrozumieć, dlaczego oferta ma tyle punktów.
- **Nie rozwijać teraz funkcji dla dwóch osób** (scalanie, uprawnienia). Partnerka nie korzysta. Wystarczy,
  że może się zalogować, a link do pojedynczej oferty można wysłać.
- **Nie przepisywać `dashboard.py` na framework** (React itp.). Wbrew zasadom projektu i bez zysku dla właściciela.
- **Nie płacić za GitHub Pro tylko po to, by ukryć repo.** Sekretów w nim nie ma, a dane osobowe są w Supabase (patrz N1).
- **Nie przyspieszać pobierania kosztem grzeczności** (więcej stron, krótsze przerwy). Oferty z ostatnich
  24 godzin w zupełności wystarczą do zakupu w 2027.

## Proponowana kolejność

1. Laptop domowy (W1) i blokada z kopią bazy (W2, W3), w jednym czacie „Laptop domowy”.
2. Nowe kryteria: strefy, PKM, kwota, atuty (siłownia, taras, czynsz) z kolumną „Atuty”, instrukcja Claude (K1–K3, K5, K6) i testy rankingu (S1). Zacząć od rozmowy
   z właścicielem o liście dzielnic Dolnego Tarasu i przebiegu budowanego tramwaju.
3. Bezpieczeństwo kroku z Claude (W4) i fałszywe zniknięcia (W5). Razem ok. 1–2 godziny.
4. Zdjęcia i ocena wnętrza (F1, F2), potem widok „Dziś” na telefon (F4).
5. Puls rynku i negocjacje (F5, F6), gdy RCN będzie gotowe.
