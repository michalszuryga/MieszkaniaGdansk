"""Dostępność lokali na stronach deweloperów – korekta listy z deweloperuch.pl.

deweloperuch.pl trzyma na liście także lokale już zarezerwowane i sprzedane. Tu czytamy publiczne strony deweloperów
(zwykły HTML, zgodnie z robots.txt) i odsiewamy zajęte. Klucze, ceny i historia zostają z deweloperucha.

Czytnik inwestycji zwraca {numer: czy_wolny}. Lokal, którego strona w ogóle nie pokazuje, też uznajemy za zajęty.
Strony, których listy działają tylko w przeglądarce: `config.json` → `zajete` (sprawdzane ręcznie, z datą).
"""
import gzip
import html
import json
import os
import re
import ssl
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor

UA = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/130.0 Safari/537.36")
PRZERWA = 1.0            # s między stronami tego samego dewelopera
MIN_UDZIAL = 0.4         # strona zna mniejszą część lokali niż tyle -> raczej zmiana jej budowy niż wyprzedaż

_CERTY = os.path.join(os.path.dirname(os.path.abspath(__file__)), "certyfikaty_posrednie.pem")


def tls():
    """Zwykłe sprawdzanie certyfikatów plus pośrednie, których serwer dewelopera nie wysyła (budlex.pl)."""
    ctx = ssl.create_default_context()
    ctx.load_verify_locations(_CERTY)
    return ctx


def pobierz(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Encoding": "gzip"})
    for proba in range(2):
        try:
            with urllib.request.urlopen(req, timeout=40, context=tls()) as r:
                b = r.read()
                if r.headers.get("Content-Encoding") == "gzip":
                    b = gzip.decompress(b)
                return b.decode("utf-8", "replace")
        except urllib.error.HTTPError:
            raise
        except OSError:
            if proba:
                raise
            time.sleep(5)


def tekst(s):
    s = re.sub(r"(?s)<(script|style).*?</\1>", " ", s)
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s))).strip()


def numer(nazwa):
    """'B1 - B1.M38' -> 'b1.m38', 'A1/9M10' -> 'a1.9m10', 'F/104' -> 'f.104'."""
    return re.sub(r"[^a-z0-9]+", ".", nazwa.split(" - ")[-1].lower()).strip(".")


# ---- czytniki: treść strony -> {numer: czy_wolny}
def domesta(s):
    pary = re.findall(r'"localNumber":"([^"]+)".*?"status":"(\w+)"', s.replace("\\", ""))
    return {numer(n): st.lower() in ("free", "available", "wolne", "dostepne") for n, st in pary}


def spravia(s):
    return {numer(n): st == "W" for n, st in re.findall(r'"id":"ZSPWSK_\d_(A\d_\d+)".*?"status":"(\w+)"', s)}


def budlex(s):
    return {numer(n): st.lower() in ("free", "available", "wolne", "dostepne")
            for n, st in re.findall(r'"name":"([A-Z]\.\d+)".*?"status":"(\w+)"', s)}


def inpro(s):
    return {numer(n): True for n in re.findall(r'data-sort-symbol="([^"]+)"', s)}


def gorski(s):
    """Dane schema.org: zajęte lokale mają dopisany „Status”, wolne nie mają żadnego."""
    out = {}
    for blok in re.split(r'(?=\{"@type":"Apartment",)', s)[1:]:
        n = re.search(r'"name":"Mieszkanie (\w+)"', blok)
        if n:
            out[numer(n.group(1))] = '"name":"Status","value":' not in blok.split('"containedInPlace"')[0]
    return out


def lipy(s):
    """Strona lokalu; przy lokalu w promocji zamiast „Dostępny” jest tylko kwota rabatu."""
    t = tekst(s)
    return bool(re.search(r"\bDostępny\b|\bRabat\b", t)) and not re.search(r"Niedostępny|Zarezerwowany|Sprzedany", t)


def unidevelopment(s):
    return {numer(n): st == "Dostępne" for n, st in re.findall(r"Mieszkanie ([A-Z]/\d+) (\w+)", tekst(s))}


def robyg(s):
    out = {}
    for blok in re.split(r'(?=<div class="item" data-url=)', s)[1:]:
        t, st = tekst(blok), re.search(r'data-status="(\d)"', blok)
        n = re.search(r"\b([A-Z]\w*)[._ ](\d+M\d+)\b", t)
        if n and st:
            out[numer(f"{n.group(1)}.{n.group(2)}")] = st.group(1) == "3"
    return out


# ---- strony inwestycji
def _strona(url, czytnik):
    return lambda lokale: czytnik(pobierz(url))


def _robyg(slug):
    def f(lokale):
        out = {}
        for nr in range(1, 41):
            strona = robyg(pobierz(f"https://robyg.pl/gdansk/inwestycje/{slug}/page={nr}/sort=default/view=table"))
            if not strona:
                break
            out.update(strona)
            time.sleep(PRZERWA)
        return out
    return f


def _kusocinskiego(lokale):
    """Kolejność listy nie jest stała i część pozycji się powtarza, dlatego łączymy listę pełną i samych dostępnych."""
    out, ile = {}, None
    for filtr in ("", "&available=1"):
        nr = stron = 1
        while nr <= stron:
            s = pobierz(f"https://kusocinskiego.pl/mieszkania?page={nr}{filtr}")
            out.update(unidevelopment(s))
            m = re.search(r"Znaleziono (\d+)", tekst(s))
            if nr == 1:
                n = int(m.group(1)) if m else 0
                ile = ile or n
                stron = min(20, -(-n // max(1, len(re.findall(r"Mieszkanie [A-Z]/\d+ \w+", tekst(s))))))
            nr += 1
            time.sleep(PRZERWA)
    if len(out) < ile:
        raise RuntimeError(f"lista ma {ile} lokali, odczytano {len(out)}")
    return out


def _bravo(lokale):
    """Każdy lokal ma własną stronę; po sprzedaży strona znika (404)."""
    def wolny(n):
        try:
            m = re.search(r"Status (\w+)", tekst(pobierz(f"https://bravodeveloper.pl/inwestycja/{n.replace('.', '-')}/")))
        except urllib.error.HTTPError as e:
            if e.code != 404:
                raise
            return None
        time.sleep(PRZERWA / 2)
        return m and m.group(1) == "Dostępne"

    numery = [numer(f["name"]) for f in lokale]
    with ThreadPoolExecutor(3) as ex:
        return {n: w for n, w in zip(numery, ex.map(wolny, numery)) if w is not None}


def _lipy(lokale):
    out = {}
    for f in lokale:
        n = numer(f["name"])
        try:
            out[n] = lipy(pobierz(f"https://3lipy.pl/wyszukiwarka/{n.replace('.', '-')}/"))
        except urllib.error.HTTPError as e:
            if e.code != 404:
                raise
        time.sleep(PRZERWA)
    return out


def _atal(lokale):
    out, nr, stron = {}, 1, 1
    while nr <= min(stron, 20):
        j = json.loads(pobierz(f"https://wzgorzeoruni.pl/wp-json/p42/v1/atal-nox-apartments?lang=pl&page={nr}"))
        stron = j["pagination"]["totalPages"]
        out.update({numer(x["productName"]): x["status"] == "free" for x in j["items"]})
        nr += 1
        time.sleep(PRZERWA)
    return out


STRONY = {
    "GreenLine": _strona("https://domesta.com.pl/gdansk/greenline", domesta),
    "Zaspa Wysoko": _strona("https://zaspawysoko.pl/", spravia),
    "Osiedle Platynowe": _strona("https://budlex.pl/gdansk/platynowe", budlex),
    "Park Migowo": _strona("https://www.parkmigowo.pl/cennik-apartamenty-na-sprzedaz", inpro),
    "Srebrniki VII": _strona("https://pbgorski.pl/gdansk/osiedle-srebrniki/", gorski),
    "Kusocińskiego bud. B": _kusocinskiego,
    "3 lipy": _lipy,
    "Wzgórze Oruni": _atal,
    "Javorova II": _bravo,
    "Sky Point": _robyg("sky-point"),
    "Pas Startowy bud. C": _robyg("pas-startowy"),
    "Lawendowe Wzgórza C12": _robyg("lawendowe-wzgorza"),
}


DEWELOPER = {"Sky Point": "robyg", "Pas Startowy bud. C": "robyg", "Lawendowe Wzgórza C12": "robyg"}


def sprawdz(oferta, zajete=None):
    """oferta = {inwestycja: lokale} -> {inwestycja: lokale bez zajętych albo wyjątek}. Różni deweloperzy równolegle,
    ten sam deweloper – po kolei."""
    grupy = {}
    for inv in oferta:
        grupy.setdefault(DEWELOPER.get(inv, inv), []).append(inv)

    def grupa(inwestycje):
        out = {}
        for inv in inwestycje:
            try:
                out[inv] = bez_zajetych(inv, oferta[inv], zajete)
            except Exception as e:  # noqa: BLE001
                out[inv] = e
        return out

    wynik = {}
    with ThreadPoolExecutor(6) as ex:
        for czesc in ex.map(grupa, grupy.values()):
            wynik.update(czesc)
    return wynik


def bez_zajetych(investment, lokale, zajete=None):
    """Lista z deweloperucha bez lokali zajętych u dewelopera. Gdy strony nie da się odczytać – wyjątek (inwestycja
    zostaje wtedy bez zmian z poprzedniego dnia, a błąd widać w raporcie)."""
    recznie = {numer(n) for n in ((zajete or {}).get(investment) or {}).get("lokale", [])}
    lokale = [f for f in lokale if numer(f["name"]) not in recznie]
    czytaj = STRONY.get(investment)
    if not czytaj or not lokale:
        return lokale
    wolne = czytaj(lokale)
    znane = sum(numer(f["name"]) in wolne for f in lokale)
    if not wolne or (len(lokale) >= 5 and znane < MIN_UDZIAL * len(lokale)):
        raise RuntimeError(f"dostępność u dewelopera: strona pokazuje {znane} z {len(lokale)} lokali (zmiana strony?)")
    return [f for f in lokale if wolne.get(numer(f["name"]))]
