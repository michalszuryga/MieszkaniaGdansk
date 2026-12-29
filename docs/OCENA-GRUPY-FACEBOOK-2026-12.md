# Pomysł: grupy na Facebooku jako źródło ofert (ocena z 2026-12-28)

Pomysł właściciela. Przy ocenie nikt nie logował się na Facebooka, nie dołączał do grup
i nie otwierał ich stron. Stan na 29.12: poprawka Otodom zrobiona, czytanie maili czeka na pierwsze maile.

## Rekomendacja (zmieniona 2026-12-29)

Właściciel odrzucił ręczne przeglądanie i wklejanie: ma się to dziać samo. Miał też rację, że coś nam ucieka. Sprawdzenie
z 29.12 pokazało dwie dziury, które da się zamknąć automatycznie i zgodnie z zasadami, bez Facebooka:

1. **Otodom, ogłoszenia bez podanego roku budowy.** Szukamy z filtrem `buildYearMin=2000`, a on po cichu pomija ogłoszenia bez
   roku. 29.12 było ich 45 na rynku wtórnym (do 800 tys. zł, od 38 m²). Pomijamy też prywatne oferty wystawione jako rynek pierwotny.
2. **OLX, ogłoszenia prywatne.** Są tam oferty, których nie ma na Otodom ani na trojmiasto.pl.

Plan: (1) Otodom: dodatkowo pobierać najnowsze ogłoszenia bez filtra roku, a rok sprawdzać na stronie ogłoszenia; bez roku = oznaczyć
„rok nieznany”, nie wyrzucać. (2) OLX: codzienny mail z obserwowanego wyszukiwania, czytany przez program z Gmaila.
Stron Facebooka automat nie czyta.

**Stan 29.12:** właściciel zgodził się na budowę i zaproponował maile z grup. Punkt 1 zrobiony. Punkt 2 rozszerzony o maile
z Facebooka (`facebookmail.com`, „wszystkie posty” w grupie) i czeka na pierwsze prawdziwe maile. Właściciel należy już do jednej
takiej grupy. Maile z OLX z lat 2018–2019 nie zawierały ofert, tylko licznik i link;
jeśli dziś jest tak samo, ta droga dla OLX odpada.

## Co znaleziono 2026-12-29

OLX, Gdańsk, oferty prywatne, od 38 m², do 800 tys. zł: 80 ogłoszeń, z tego 47 to ogłoszenia z Otodom, a 33 są tylko na OLX.

- Z 47 ogłoszeń z Otodom w naszej bazie jest 19. Z 28 brakujących 21 to budynki sprzed 2000 r. (pominięte słusznie),
  3 nie mają roku, a 4 to rynek pierwotny (w tym jedna cesja za 149 tys. zł).
- Z 33 ogłoszeń tylko z OLX sprawdzono opisy 22 (reszta wyglądała na stare budownictwo, dwa były już w bazie). Co najmniej **4 pasują
  do roku, metrażu i ceny, a nie ma ich w bazie**; oceny strefy, parteru i kosztu całkowitego nie robiono:
  - [Niepołomicka, 51,08 m², 659 tys., blok z 2023 r., z ogrodem](https://www.olx.pl/d/oferta/3-pokojowe-mieszkanie-na-sprzedaz-51-08m-z-duzym-ogrodem-2-miejsca-postojowe-komorka-lokatorska-ul-niepolomicka-gdansk-CID3-ID1dS88C.html)
  - [Jasień, 43,56 m², 629 tys., 2016 r.](https://www.olx.pl/d/oferta/2-pokoje-43-56-m-otwarty-widok-i-duzy-balkon-gdansk-jasien-CID3-ID1dRLKC.html)
  - [Orunia, 40,5 m², 609 tys., 2021 r.](https://www.olx.pl/d/oferta/komfortowe-mieszkanie-w-spokojnej-dzielnicy-gdanska-CID3-ID1dRcn9.html)
  - [Karczemki, 46,6 m² i garaż, 719 tys., 2000/2001 r.](https://www.olx.pl/d/oferta/mieszkanie-CID3-ID1dD46j.html)
- Kilka kolejnych nie podaje roku w opisie, więc nie wiadomo, czy pasują.

**Zasady tych źródeł.** [Regulamin OLX](https://pomoc.olx.pl/olxplhelp/s/article/aktualny-regulamin-V32-olx) (pkt 2.3) zabrania
wykorzystywania treści ogłoszeń bez zgody, dlatego nie pobieramy stron OLX codziennie, tylko czytamy oficjalne maile. OLX wysyła
[jeden zbiorczy mail dziennie](https://pomoc.olx.pl/olxplhelp/s/article/obserwowanie-wyszukiwa%C5%84-V27-olx) z maksymalnie
5 obserwowanych wyszukiwań. Wyszukiwanie znika, jeśli przez 60 dni nikt w nie nie kliknie. Recenzja z lipca 2026 narzeka na trafność
tych maili, więc nasze filtry muszą działać i na nich. Adresowo.pl wprost zakazuje botów (regulamin, § 3): nie pobierać.

## Na co pozwala Facebook (oficjalne strony Mety)

| Pytanie | Odpowiedź | Źródło |
|---|---|---|
| Automatyczne czytanie grup | Zabronione bez zgody Mety, także po zalogowaniu na własne konto. Dotyczy to też agenta sterującego przeglądarką (nasz wniosek z zakazu skryptów). | [Regulamin, 3.2](https://www.facebook.com/legal/terms), [Automated Data Collection](https://developers.facebook.com/docs/development/terms-and-policies/automated-data-collection/) |
| API | Groups API usunięte ze wszystkich wersji 22.04.2024. | [Graph API v19](https://developers.facebook.com/docs/graph-api/changelog/version19.0/) |
| Ryzyko dla konta | Meta może zawiesić albo trwale wyłączyć konto za wyraźne, poważne lub powtarzające się naruszenia. Nie wiadomo, jak często robi to za samo czytanie. | [Regulamin, 4.2](https://www.facebook.com/legal/terms) |
| Kto widzi posty | Grupa publiczna: każdy, także bez konta. Prywatna: tylko członkowie. Czy bez logowania da się wygodnie czytać, nie sprawdzano. | [Pomoc: rodzaje grup](https://www.facebook.com/help/220336891328465) |
| Powiadomienia o każdym poście | Są, w aplikacji: „All Posts”, osobno dla każdej grupy. Bez filtra ceny, miasta czy metrażu w opisie pomocy. | [Pomoc: powiadomienia grup](https://www.facebook.com/help/187225274663021) |
| Powiadomienia mailem | Można wybrać tematykę i częstotliwość maili. Pomoc nie obiecuje maila o każdym poście ani jego treści. | [Pomoc: maile](https://www.facebook.com/help/154884887910599) |
| Alert z zapisanego wyszukiwania (Marketplace) | Według asystenta w Centrum pomocy nie ma go dla wszystkich. Artykułu, który to potwierdza, nie znaleziono. | wyszukiwarka Centrum pomocy |

**Dane osób z postów.** RODO nie obejmuje czynności czysto osobistych, a szukanie mieszkania dla siebie raczej się w tym mieści
(nasza ocena, nie porada prawna). Wyjątek nie działa, gdy dane trafiają do nieograniczonego grona w internecie
([TSUE, Lindqvist](https://www.thomashelbing.com/en/wissen/dsgvo-hub/rechtsprechung/1.4.43-eugh-lindqvist)), a to repo jest publiczne.
Zapisywać więc najwyżej: link, cenę, metraż, piętro, rok, dzielnicę. Bez nazwisk, telefonów, zdjęć i profili. Nic z tego do repo.

## Jakie grupy istnieją

Nazwy i podział „otwarta / zamknięta” pochodzą z [mapawynajmu.pl](https://mapawynajmu.pl/gdansk-gdzie-szukac-mieszkania-na-wynajem)
(strona o najmie, bez daty). **Nie sprawdzono, czy grupy nadal działają, ilu mają członków i ile jest w nich sprzedaży.**

| Grupa | Dostęp wg źródła |
|---|---|
| [Mieszkania Kupie,Sprzedam,Wynajmę TRÓJMIASTO](https://www.facebook.com/groups/597797393650418/) | otwarta |
| [DOMY, MIESZKANIA, GDAŃSK, TRÓJMIASTO I OKOLICE, SPRZEDAŻ, KUPNO, WYNAJEM.](https://www.facebook.com/groups/679463765478698/) | otwarta |
| [Sprzedaż Wynajem Nieruchomości - Gdynia-Gdańsk-Sopot i okolice](https://www.facebook.com/groups/276462347482966/) | otwarta |
| [Mieszkania i Pokoje - Wynajem i Sprzedaż - Gdańsk - Sopot - Gdynia](https://www.facebook.com/groups/501707401497947/) | otwarta |
| [Mieszkania Gdańsk Przymorze / Sprzedaż i wynajem](https://www.facebook.com/groups/mieszkaniagdanskprzymorze/) | otwarta |
| [Gdańsk - mieszkania / pokoje / domy - Szukam, Sprzedam, Wynajmę](https://www.facebook.com/groups/gdanskmieszkaniaogloszenia/) | zamknięta |

Wynik wyszukiwarki pokazał też publiczną grupę „Gdańsk nieruchomości po znajomości pokój/mieszkanie/dom” (ok. 20 tys. członków,
liczba bez daty). Prawie wszystkie te grupy mieszają sprzedaż z najmem. Pozostałe znalezione dotyczą samego najmu.

## Ile ofert mogłoby dojść

**Nie wiadomo, nie znaleziono żadnych danych.** Punkt odniesienia z naszej bazy (28.12.2026, po naszych filtrach):

- 805 aktywnych ogłoszeń: 416 z trojmiasto.pl i 389 z Otodom;
- Otodom: 25 aktywnych od osób prywatnych, a w ostatnich 30 dniach doszły 22 nowe;
- trojmiasto.pl: 338 z 416 bez oznaczenia, kto sprzedaje. W 12 opisach jest wprost mowa o sprzedaży bez pośrednika, w 214 są
  słowa typowe dla biur, reszta jest niejasna.

Poradniki dla sprzedających radzą wystawiać mieszkanie w kilku miejscach naraz, więc część postów to pewnie powtórki z portali.
Jaka część, pokaże dopiero test. Recenzja z grudnia też odradza dokładanie źródeł, bo przynoszą głównie duplikaty.

## Porównanie dróg

| Droga | Zgodna z zasadami | Praca | Ocena |
|---|---|---|---|
| Automat lub agent czytający grupy | nie | duża | **odrzucone**: ryzyko konta |
| API | nie istnieje | – | **odrzucone** |
| Maile z Facebooka czytane przez program | raczej tak (czytamy własną pocztę), ale niepewne | średnia | **wybrane** (propozycja właściciela, 29.12). Nie wiadomo jeszcze, ile treści posta jest w mailu |
| **Maile z OLX i szersze szukanie na Otodom** | tak | średnia | **wybrane** |
| Powiadomienia „All Posts” w telefonie | tak | brak kodu | słabe: głównie najem, bez filtra |
| Zapisane wyszukiwania na Facebooku | tak | brak kodu | brak potwierdzonej funkcji z alertem |
| Ręczny przegląd i wklejanie treści posta | tak | brak kodu | **odrzucone przez właściciela** (29.12) |

## Test i próg

Przez 14 dni od włączenia liczyć oferty, które doszły tylko dzięki mailom z OLX albo ogłoszeniom bez roku i mieszczą się w limicie.
Mniej niż 3: wyłączyć maile z OLX i nie szukać kolejnych źródeł. Poprawka Otodom zostaje, bo nic nie kosztuje.
