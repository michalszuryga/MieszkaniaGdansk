"""Rynek wtórny: ogłoszenia z Otodom i trojmiasto.pl – pobieranie, łączenie duplikatów, ocena punktowa.

Codziennie pobierane są najnowsze strony wyników; szczegóły (rok budowy, położenie, opis) tylko dla
ogłoszeń, których jeszcze nie znamy. Wszystko trafia do tabel wt_* w dane/mieszkania.db.
"""
import datetime as dt
import html
import json
import math
import os
import re
import time
import urllib.parse
import urllib.request
import urllib.error

import ocena

APP = os.path.dirname(os.path.abspath(__file__))
UA = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/130.0 Safari/537.36")
GEO_UA = "MieszkaniaGdansk-monitor/1.0 (uzytek prywatny)"
ERRORS = []

ROOMS = {"ONE": 1, "TWO": 2, "THREE": 3, "FOUR": 4, "FIVE": 5, "SIX": 6, "SEVEN": 7, "EIGHT": 8, "NINE": 9, "TEN": 10}
FLOORS = {"GROUND": 0, "FIRST": 1, "SECOND": 2, "THIRD": 3, "FOURTH": 4, "FIFTH": 5, "SIXTH": 6, "SEVENTH": 7,
          "EIGHTH": 8, "NINTH": 9, "TENTH": 10, "ABOVE_TENTH": 11, "CELLAR": -1, "GARRET": None}
# od 2026-12-21 także parter (GROUND) – w ocenie „podejrzany” (kara), nie wykluczony; suterena (CELLAR) nadal nie
OTO_FLOOR_PARAM = "%5BGROUND%2CFIRST%2CSECOND%2CTHIRD%2CFOURTH%2CFIFTH%2CSIXTH%2CSEVENTH%2CEIGHTH%2CNINTH%2CTENTH%2CABOVE_TENTH%5D"


# ----------------------------------------------------------------------------- narzędzia
def _get(url, ua=UA, tries=3):
    req = urllib.request.Request(url, headers={"User-Agent": ua, "Accept-Language": "pl-PL,pl;q=0.9"})
    for i in range(tries):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return r.read().decode("utf-8", "replace")
        except OSError:
            if i == tries - 1:
                raise
            time.sleep(8 * (i + 1))


def _text(s):
    s = re.sub(r"<script.*?</script>|<style.*?</style>", "", s, flags=re.S)
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " | ", s)))


def _num(s):
    if s is None:
        return None
    s = str(s).replace("\xa0", "").replace(" ", "").replace(",", ".")
    m = re.search(r"-?\d+(\.\d+)?", s)
    return float(m.group(0)) if m else None


def dist_m(a, b):
    la1, lo1 = map(math.radians, a)
    la2, lo2 = map(math.radians, b)
    return 6371000 * math.hypot((lo2 - lo1) * math.cos((la1 + la2) / 2), la2 - la1)


def norm_street(s):
    s = (s or "").lower()
    s = re.sub(r"^(ul\.|ulica|al\.|aleja)\s*", "", s)
    s = s.translate(str.maketrans("ąćęłńóśźż", "acelnoszz"))
    return re.sub(r"[^a-z0-9]", "", re.sub(r"\d+[a-z]?$", "", s.strip()))


def norm_district(s):
    s = (s or "").lower().translate(str.maketrans("ąćęłńóśźż", "acelnoszz"))
    return re.sub(r"[^a-z]", "", s)


# ----------------------------------------------------------------------------- baza
def init_db(con):
    con.executescript("""
    CREATE TABLE IF NOT EXISTS wt_listings(
        key TEXT PRIMARY KEY, source TEXT, ext_id TEXT, url TEXT, title TEXT,
        price INTEGER, area REAL, rooms INTEGER, floor INTEGER, floors INTEGER, year INTEGER,
        district TEXT, street TEXT, lat REAL, lon REAL, ownership TEXT, extras TEXT, rent INTEGER,
        seller TEXT, descr TEXT, details_ok INTEGER DEFAULT 0,
        first_seen TEXT, last_seen TEXT, gone_date TEXT, active INTEGER DEFAULT 1);
    CREATE TABLE IF NOT EXISTS wt_prices(key TEXT, date TEXT, price INTEGER, PRIMARY KEY(key, date));
    CREATE TABLE IF NOT EXISTS wt_geocode(q TEXT PRIMARY KEY, lat REAL, lon REAL);
    CREATE TABLE IF NOT EXISTS wt_reviews(key TEXT PRIMARY KEY, date TEXT, verdict TEXT, text TEXT);
    -- ocena prywatności parteru od Claude (prywatny / widoczny / nie wiadomo); osobna tabela, bo starszy kod czyta
    -- wt_reviews przez SELECT * i nowa kolumna by go wywróciła (2026-12-21)
    CREATE TABLE IF NOT EXISTS wt_reviews_parter(key TEXT PRIMARY KEY, parter TEXT);
    CREATE TABLE IF NOT EXISTS wt_stan(klucz TEXT PRIMARY KEY, wartosc TEXT);
    """)
    cols = [d[1] for d in con.execute("PRAGMA table_info(wt_listings)")]
    if "loc" not in cols:   # jakość położenia: dokladne / ulica / dzielnica / nieznane / brak
        con.execute("ALTER TABLE wt_listings ADD COLUMN loc TEXT")
    if "olat" not in cols:  # oryginalne współrzędne z portalu (do ponownej weryfikacji)
        con.execute("ALTER TABLE wt_listings ADD COLUMN olat REAL")
        con.execute("ALTER TABLE wt_listings ADD COLUMN olon REAL")
    if "listed" not in cols:  # data pierwszego wystawienia na portalu (Otodom: createdAtFirst)
        con.execute("ALTER TABLE wt_listings ADD COLUMN listed TEXT")
    if "photos" not in cols:  # adresy 3–4 pierwszych zdjęć z portalu (JSON), do miniatur w raporcie
        con.execute("ALTER TABLE wt_listings ADD COLUMN photos TEXT")
    if "pinned" not in cols:  # ogłoszenie dodane ręcznie (config: rynek_wtorny.obserwowane) – pokazywane mimo filtrów
        con.execute("ALTER TABLE wt_listings ADD COLUMN pinned INTEGER DEFAULT 0")


# ----------------------------------------------------------------------------- Otodom
def _otodom_lista(cfg, filtr, strony, rynek="wtorny"):
    """Ogłoszenia z wyników Otodom (najnowsze najpierw): wspólne kryteria ceny, metrażu i piętra + dodatkowy filtr."""
    c = cfg["rynek_wtorny"]
    out, page, total = [], 1, 1
    while page <= min(total, strony):
        url = (f"https://www.otodom.pl/pl/wyniki/sprzedaz/mieszkanie,rynek-{rynek}/pomorskie/gdansk/gdansk/gdansk"
               f"?priceMax={c['obserwuj_do_ceny']}&areaMin={c['metraz_min']}{filtr}"
               f"&floors={OTO_FLOOR_PARAM}&limit=72&by=LATEST&direction=DESC&page={page}")
        t = _get(url)
        m = re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', t, re.S)
        s = json.loads(m.group(1))["props"]["pageProps"]["data"]["searchAds"]
        total = s["pagination"]["totalPages"]
        for x in s["items"]:
            if x.get("estate") != "FLAT" or (x.get("totalPrice") or {}).get("value") is None:
                continue
            locs = ((x.get("location") or {}).get("reverseGeocoding") or {}).get("locations") or []
            district = next((l["name"] for l in locs if l.get("locationLevel") in ("district", "residential")), None)
            city = next((l["name"] for l in locs if l.get("locationLevel") == "city_or_village"), "")
            if city and city != "Gdańsk":
                continue
            street = (((x.get("location") or {}).get("address") or {}).get("street") or {}).get("name")
            ag = x.get("agency") or {}
            # jedno ogłoszenie na stronie wyników to wstawka z numerem tymczasowym (9000…, data „1999-02-29”);
            # ten sam numer dostają kolejno różne ogłoszenia, więc nie może być kluczem (2026-12-20)
            tymcz = int(x["id"]) >= OTO_ID_TYMCZASOWE or (x.get("createdAtFirst") or x.get("dateCreated") or "")[:4] == "1999"
            out.append(dict(source="otodom", ext_id=str(x["id"]), tymczasowe=tymcz, url=f"https://www.otodom.pl/pl/oferta/{x['slug']}",
                            title=x.get("title"), price=int(x["totalPrice"]["value"]), area=x.get("areaInSquareMeters"),
                            rooms=ROOMS.get(x.get("roomsNumber")), floor=FLOORS.get(x.get("floorNumber")),
                            district=district, street=street,
                            rent=int((x.get("rentPrice") or {}).get("value") or 0) or None,
                            listed=None if tymcz else (x.get("createdAtFirst") or x.get("dateCreated") or "")[:10] or None,
                            seller="prywatny" if x.get("isPrivateOwner") else (ag.get("name") or "biuro"),
                            photos=_photos([i.get("url") or i.get("medium") or i.get("large") for i in x.get("images") or []
                                            if isinstance(i, dict)])))
        page += 1
        time.sleep(1.5)
    return out


def otodom_search(cfg):
    c = cfg["rynek_wtorny"]
    return _otodom_lista(cfg, f"&buildYearMin={c['rok_min']}", c.get("otodom_strony_max", 6))


BEZ_ROKU_MAX = 150      # więcej naraz = Otodom zmienił filtry, a nie nagły wysyp ogłoszeń bez roku


def otodom_dodatkowe(cfg, con, today, znane):
    """Ogłoszenia, które gubi filtr „rok od” (2026-12-29):
    - bez podanego roku budowy: są na liście bez filtra, a nie ma ich ani wśród „od rok_min”, ani „do rok_min - 1”;
    - prywatne wystawione jako rynek pierwotny.
    Na co dzień po 2 najnowsze strony, raz na 7 dni wszystkie (wtedy dochodzą też starsze ogłoszenia)."""
    c = cfg["rynek_wtorny"]
    ost = con.execute("SELECT wartosc FROM wt_stan WHERE klucz='bez_roku_pelne'").fetchone()
    pelne = not ost or (dt.date.fromisoformat(today) - dt.date.fromisoformat(ost[0])).days >= 7
    strony = c.get("bez_roku_strony_pelne", 20) if pelne else c.get("bez_roku_strony", 2)
    wszystkie = _otodom_lista(cfg, "", strony)
    stare = _otodom_lista(cfg, f"&buildYearMax={c['rok_min'] - 1}", strony)
    pomin = {_oto_kod(f["url"]) for f in znane} | {_oto_kod(f["url"]) for f in stare}
    bez_roku = [f for f in wszystkie if _oto_kod(f["url"]) not in pomin]
    if not stare or len(bez_roku) > BEZ_ROKU_MAX:
        raise RuntimeError(f"ogłoszenia bez roku: {len(bez_roku)} z {len(wszystkie)}, starych {len(stare)} – zmienił się filtr roku?")
    prywatne = [f for f in _otodom_lista(cfg, "&ownerTypeSingleSelect=PRIVATE", 1, "pierwotny") if f["seller"] == "prywatny"]
    if pelne:
        con.execute("INSERT OR REPLACE INTO wt_stan VALUES('bez_roku_pelne', ?)", (today,))
    return bez_roku + prywatne


FOTO_MAX = 4
OTO_ID_TYMCZASOWE = 9_000_000_000


def _oto_kod(url):
    """Stały kod ogłoszenia Otodom z adresu: …-ID4DS8p → ID4DS8p."""
    m = re.search(r"-(ID\w+)$", (url or "").split("?")[0])
    return m.group(1) if m else None


def otodom_prawdziwe_id(con, url, cache):
    """Prawdziwy numer ogłoszenia dla wstawki z numerem tymczasowym: z bazy (ten sam kod w adresie) albo ze strony."""
    kod = _oto_kod(url)
    if not kod:
        return None
    if kod not in cache:
        row = con.execute("SELECT ext_id FROM wt_listings WHERE source='otodom' AND url LIKE ? AND LENGTH(ext_id) < 10 "
                          "ORDER BY first_seen LIMIT 1", ("%-" + kod,)).fetchone()
        if row:
            cache[kod] = row[0]
        else:
            f = otodom_full(url)
            cache[kod] = f["ext_id"] if f else None
    return cache[kod]


def napraw_tymczasowe_otodom(con, today):
    """Jednorazowa naprawa wierszy z numerem tymczasowym: tytuł/adres/cena pochodziły z ostatniego ogłoszenia, które
    dostało ten numer, a opis/położenie/rok z pierwszego. Dane bierzemy od nowa ze strony ogłoszenia (klucz zostaje,
    żeby nie zgubić ulubionych i „przejrzanych”)."""
    rows = con.execute("SELECT key, url FROM wt_listings WHERE source='otodom' AND LENGTH(ext_id) >= 10 AND active=1").fetchall()
    cols = ["url", "title", "price", "area", "rooms", "floor", "floors", "year", "district", "street", "lat", "lon",
            "ownership", "extras", "rent", "seller", "descr", "loc", "olat", "olon", "photos"]
    n = 0
    for key, url in rows:
        try:
            f = otodom_full(url)
        except urllib.error.HTTPError as e:
            f = None if e.code in (404, 410) else False
        except Exception:  # noqa: BLE001
            f = False
        if f is False:
            continue
        if not f:
            con.execute("UPDATE wt_listings SET active=0, gone_date=? WHERE key=?", (today, key))
            continue
        fix_location(con, f, f)
        con.execute("UPDATE wt_listings SET " + ", ".join(f"{k}=?" for k in cols) + ", listed=NULL WHERE key=?",
                    [f.get(k) for k in cols] + [key])
        con.execute("DELETE FROM wt_prices WHERE key=?", (key,))      # historia cen mieszała różne ogłoszenia
        con.execute("INSERT INTO wt_prices VALUES(?,?,?)", (key, today, f["price"]))
        n += 1
        time.sleep(1.2)
    con.commit()
    return n


def _photos(urls):
    """JSON z maks. 4 adresami zdjęć (tylko https), None gdy brak."""
    out = []
    for u in urls:
        if isinstance(u, str) and u.startswith("https://") and u not in out:
            out.append(u)
    return json.dumps(out[:FOTO_MAX]) if out else None


def _otodom_ad_photos(ad):
    return _photos([i.get("url") or i.get("medium") or i.get("large") or i.get("small") for i in ad.get("images") or []
                    if isinstance(i, dict) and not i.get("isFloorPlan")])


# rok budowy z opisu – tylko gdy portal go nie podaje i zdanie mówi wprost o budynku
ROK_OPIS = re.compile(r"(?:rok\w* budowy|(?:wy|z)budowan\w+|oddan\w+ do użyt\w+"
                      r"|(?:budyn\w+|blok\w*|kamienic\w*) (?:pochodzi )?z)(?: w| z| na)?[^.|\d]{0,12}((?:19|20)\d\d)(?!\d)", re.I)
STARY_OPIS = re.compile(r"wielk\w+ płyt|falowiec|falowc|przedwojenn|poniemieck"
                        r"|(?:budyn\w+|blok\w*|kamienic\w*)[^.|\d]{0,20}\blat\w* (?:19)?[3-9]0", re.I)


def rok_z_opisu(opis):
    m = ROK_OPIS.search(opis or "")
    rok = int(m.group(1)) if m else None
    return rok if rok and rok <= dt.date.today().year + 5 else None


def stary_bez_roku(r):
    """Brak roku budowy, ale opis zdradza stary blok albo kamienicę."""
    return r["year"] is None and bool(STARY_OPIS.search(f"{r.get('title') or ''} | {r.get('descr') or ''}"))


def otodom_details(rec):
    t = _get(rec["url"])
    m = re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', t, re.S)
    ad = json.loads(m.group(1))["props"]["pageProps"].get("ad")
    if not ad:
        return dict(details_ok=1, gone=True)
    tg = ad.get("target") or {}
    co = (ad.get("location") or {}).get("coordinates") or {}
    desc = _text(ad.get("description") or "")[:3000]
    return dict(year=int(_num(tg.get("Build_year"))) if _num(tg.get("Build_year")) else rok_z_opisu(desc),
                floors=int(_num(tg.get("Building_floors_num"))) if _num(tg.get("Building_floors_num")) else None,
                lat=co.get("latitude"), lon=co.get("longitude"), olat=co.get("latitude"), olon=co.get("longitude"),
                ownership=",".join(tg.get("Building_ownership") or []) or None,
                extras=json.dumps(tg.get("Extras_types") or []), descr=desc,
                rent=int(_num(tg.get("Rent"))) if _num(tg.get("Rent")) else rec.get("rent"), details_ok=1,
                photos=_otodom_ad_photos(ad))


OTO_FLOOR_NO = {"ground_floor": 0, "floor_1": 1, "floor_2": 2, "floor_3": 3, "floor_4": 4, "floor_5": 5, "floor_6": 6,
                "floor_7": 7, "floor_8": 8, "floor_9": 9, "floor_10": 10, "floor_higher_10": 11}


def otodom_full(url):
    """Pełne dane jednego ogłoszenia Otodom (dla ogłoszeń dodanych ręcznie, spoza wyników wyszukiwania)."""
    t = _get(url)
    m = re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', t, re.S)
    ad = json.loads(m.group(1))["props"]["pageProps"].get("ad")
    if not ad:
        return None
    tg = ad.get("target") or {}
    loc = ad.get("location") or {}
    locs = (loc.get("reverseGeocoding") or {}).get("locations") or []
    num = lambda k: _num(tg.get(k)) if not isinstance(tg.get(k), list) else _num((tg.get(k) or [None])[0])  # noqa: E731
    rec = dict(source="otodom", ext_id=str(ad["id"]), url=url, title=ad.get("title"),
               price=int(num("Price") or 0), area=float(num("Area") or 0) or None,
               rooms=int(num("Rooms_num")) if num("Rooms_num") else None,
               floor=OTO_FLOOR_NO.get((tg.get("Floor_no") or [None])[0]),
               district=next((l.get("name") for l in locs if l.get("locationLevel") in ("district", "residential")), None),
               street=((loc.get("address") or {}).get("street") or {}).get("name"),
               seller="prywatny" if ad.get("advertiserType") == "private" else ((ad.get("agency") or {}).get("name") or "biuro"),
               listed=(ad.get("createdAt") or "")[:10] or None)
    co = loc.get("coordinates") or {}
    desc = _text(ad.get("description") or "")[:3000]
    rec.update(year=int(num("Build_year")) if num("Build_year") else None,
               floors=int(num("Building_floors_num")) if num("Building_floors_num") else None,
               lat=co.get("latitude"), lon=co.get("longitude"), olat=co.get("latitude"), olon=co.get("longitude"),
               ownership=",".join(tg.get("Building_ownership") or []) or None,
               extras=json.dumps(tg.get("Extras_types") or []), descr=desc,
               rent=int(num("Rent")) if num("Rent") else None, details_ok=1, photos=_otodom_ad_photos(ad))
    return rec


def fetch_pinned(con, cfg, today, only_new=False):
    """Ogłoszenia dodane ręcznie (rynek_wtorny.obserwowane): pobierane codziennie i pokazywane mimo filtrów."""
    init_db(con)
    for url in cfg.get("rynek_wtorny", {}).get("obserwowane", []):
        url = url.split("?")[0].strip()
        if "otodom.pl" not in url:
            ERRORS.append(f"obserwowane: na razie tylko Otodom ({url})")
            continue
        if only_new and con.execute("SELECT 1 FROM wt_listings WHERE url=? AND pinned=1", (url,)).fetchone():
            continue
        try:
            f = otodom_full(url)
        except urllib.error.HTTPError as e:
            if e.code not in (404, 410):
                ERRORS.append(f"obserwowane {url}: HTTP {e.code}")
                continue
            f = None                    # ogłoszenie zdjęte – to nie błąd, tylko „zniknęło”
        except Exception as e:  # noqa: BLE001
            ERRORS.append(f"obserwowane {url}: {type(e).__name__}: {e}")
            continue
        if not f:
            con.execute("UPDATE wt_listings SET active=0, gone_date=COALESCE(gone_date, ?) WHERE url=?", (today, url))
            continue
        key = f"otodom|{f['ext_id']}"
        fix_location(con, f, f)
        cols = ["source", "ext_id", "url", "title", "price", "area", "rooms", "floor", "floors", "year", "district", "street",
                "lat", "lon", "ownership", "extras", "rent", "seller", "descr", "details_ok", "loc", "olat", "olon", "listed",
                "photos"]
        if con.execute("SELECT 1 FROM wt_listings WHERE key=?", (key,)).fetchone():
            con.execute("UPDATE wt_listings SET " + ", ".join(f"{k}=?" for k in cols) +
                        ", pinned=1, active=1, gone_date=NULL, last_seen=? WHERE key=?", [f.get(k) for k in cols] + [today, key])
        else:
            con.execute(f"INSERT INTO wt_listings(key, {', '.join(cols)}, pinned, first_seen, last_seen, active) "
                        f"VALUES(?, {', '.join('?' * len(cols))}, 1, ?, ?, 1)", [key] + [f.get(k) for k in cols] + [today, today])
        last = con.execute("SELECT price FROM wt_prices WHERE key=? ORDER BY date DESC LIMIT 1", (key,)).fetchone()
        if not last or last[0] != f["price"]:
            con.execute("INSERT OR REPLACE INTO wt_prices VALUES(?,?,?)", (key, today, f["price"]))
        con.commit()
        time.sleep(1.2)


# ----------------------------------------------------------------------------- trojmiasto.pl
TRM_LIST = "https://ogloszenia.trojmiasto.pl/nieruchomosci-sprzedam-rynek-wtorny/f1i,1,wi,100,o1,1.html?strona={page}"


def _trm_articles(t):
    """Lista ogłoszeń z HTML strony wyników (układ od XII 2026: <article id="ogl-…">, bez JSON-LD Product)."""
    out = []
    for a in re.split(r'<article id="ogl-', t)[1:]:
        a = a[:a.find("</article>")]
        m = re.search(r'class="list__item__content__title__name[^"]*"[^>]*href=\'([^\']+)\'[^>]*>(.*?)</a>', a, re.S)
        pr = re.search(r'list__item__price__value[^>]*>\s*<span>([^<]+)</span>', a)
        if not m or not pr:
            continue
        fot = re.findall(r'(?:data-src|src)="(https://s-trojmiasto\.pl/ogloszenia/foto/[^"]+?_900x700\.jpg)"', a)
        if not fot:
            fot = re.findall(r'src="(https://s-trojmiasto\.pl/ogloszenia/foto/[^"]+?\.jpg)"', a)
        out.append(dict(url=m.group(1), name=_text(m.group(2)), price=pr.group(1), photos=fot))
    return out


def trojmiasto_search(cfg):
    c = cfg["rynek_wtorny"]
    out, seen = [], set()
    for page in range(1, c.get("trojmiasto_strony_max", 8) + 1):
        t = _get(TRM_LIST.format(page=page))
        offers = _trm_articles(t)
        for m in re.finditer(r'<script type="application/ld\+json">(.*?)</script>', t, re.S):
            try:
                d = json.loads(m.group(1))
            except ValueError:
                continue
            if d.get("@type") == "Product":
                offers += (d.get("offers") or {}).get("offers") or []
        if not offers:
            if page == 1:   # pusta pierwsza strona = zmiana wyglądu portalu, nie brak ogłoszeń – trzeba to zobaczyć
                raise RuntimeError("brak ogłoszeń na 1. stronie wyników – zmienił się wygląd strony?")
            break
        for o in offers:
            mid = re.search(r"ogl(\d+)\.html", o.get("url", ""))
            price = _num(o.get("price"))
            if not mid or mid.group(1) in seen or not price:
                continue
            seen.add(mid.group(1))
            if price > c["obserwuj_do_ceny"]:
                continue
            out.append(dict(source="trojmiasto", ext_id=mid.group(1), url=o["url"], title=html.unescape(o.get("name") or ""),
                            price=int(price), photos=_photos(o.get("photos") or [])))
        time.sleep(1.5)
    return out


# gdy ogłoszenie podaje tylko „Gdańsk | dzielnica”, regex łapie etykietę następnego pola zamiast ulicy
_TRM_LABELS = {"powierzchnia", "liczba pokoi", "piętro", "cena", "rok budowy", "liczba pięter w budynku", "forma własności",
               "dodatkowe informacje", "stan", "rynek", "czynsz"}


def _street_or_none(x):
    x = (x or "").strip()
    return None if not x or x.lower() in _TRM_LABELS or x.lower().startswith(("cena ", "powierzchnia")) else x


# nazwy dzielnic używane przez portal – do odróżnienia dzielnicy od ulicy (dłuższe nazwy przed krótszymi)
_TRM_DZIELNICE = sorted((
    "Aniołki", "Brętowo", "Brzeźno", "Chełm", "Dolne Miasto", "Jasień", "Jelitkowo", "Karczemki", "Kiełpinek", "Kokoszki",
    "Kowale", "Krakowiec - Górki Zachodnie", "Letnica", "Łostowice", "Maćkowy", "Matarnia", "Matemblewo", "Młode Miasto",
    "Młyniska", "Morena", "Niedźwiednik", "Nowy Port", "Oliwa", "Olszynka", "Orunia", "Orunia Górna", "Osowa",
    "Piecki-Migowo", "Przeróbka", "Przymorze", "Przymorze Małe", "Przymorze Wielkie", "Rudniki", "Siedlce", "Sobieszewo",
    "Stare Miasto", "Stogi", "Strzyża", "Suchanino", "Śródmieście", "Św. Wojciech - Lipce", "Ujeścisko", "VII Dwór",
    "Wrzeszcz", "Wrzeszcz Dolny", "Wrzeszcz Górny", "Zakoniczyn", "Zaspa", "Żabianka"), key=len, reverse=True)
_TRM_DZIELNICE_N = {norm_district(d) for d in _TRM_DZIELNICE}
_NR_DOMU = r"\d+\s*[a-zA-Z]?(?:\s*/\s*\d+\s*[a-zA-Z]?)?"


def _trm_adres(a, b, tytul=""):
    """(dzielnica, ulica) z dwóch pól adresu po „Gdańsk”. Portal pomija puste pola, więc bez dzielnicy pierwsze jest
    ulica, a drugie numer domu („ul. Hermesa | 40”) – dzielnicę bierzemy wtedy z tytułu albo zostaje pusta."""
    a, b = (a or "").strip(), _street_or_none(b)
    nr = bool(b and re.fullmatch(_NR_DOMU, b))
    if norm_district(a) in _TRM_DZIELNICE_N:
        return a, None if nr else b
    if not (nr or re.match(r"(ul\.|ulica|al\.|aleja|aleje|pl\.|plac)\s", a, re.I) or re.search(r"\s" + _NR_DOMU + "$", a)):
        return a or None, b
    dz = next((d for d in _TRM_DZIELNICE if re.search(r"(?<!\w)" + re.escape(d) + r"(?!\w)", tytul or "", re.I)), None)
    return dz, f"{a} {b}" if nr else (b or a)


def _trm_foto(t):
    """Zdjęcia tylko z tego ogłoszenia: z danych strukturalnych, a bez nich z galerii nad opisem. Pod opisem są zdjęcia
    „podobnych ofert”. Numer w adresie zdjęcia bywa inny niż numer ogłoszenia (wystawione ponownie) – nie filtrować po nim."""
    for m in re.finditer(r'<script type="application/ld\+json">(.*?)</script>', t, re.S):
        try:
            d = json.loads(m.group(1))
        except ValueError:
            continue
        typ = d.get("@type") if isinstance(d, dict) else None
        if "Product" in (typ if isinstance(typ, list) else [typ]) and d.get("image"):
            return _photos(d["image"] if isinstance(d["image"], list) else [d["image"]])
    galeria = t[:max(t.find('class="ogl__description"'), 0)]
    return _photos(re.findall(r'https://s-trojmiasto\.pl/ogloszenia/foto/[^"\'\s]+?_900x700\.jpg', galeria))


def trojmiasto_details(rec):
    t = _get(rec["url"])
    txt = _text(t)

    def field(label, pat=r"([^|]+)"):
        m = re.search(re.escape(label) + r":?\s*\|[\s|]*" + pat, txt)
        return m.group(1).strip() if m else None

    loc = re.search(r"Lokalizacja\s*\|[\s|]*([^|]+)\|[\s|]*([^|]+)\|[\s|]*([^|]+)\|", txt)
    city = loc.group(1).strip() if loc else ""
    # ogłoszenie bez dzielnicy/ulicy: regex łapie wtedy kolejny parametr („Powierzchnia | 47,5”) – odrzucamy
    if loc and (loc.group(2).strip().lower() in _TRM_LABELS or not re.search(r"[A-Za-zĄĆĘŁŃÓŚŹŻąćęłńóśźż]", loc.group(2))):
        loc = None
    dzielnica, ulica = _trm_adres(loc.group(2), loc.group(3), rec.get("title")) if loc else (None, None)
    desc = ""
    for m in re.finditer(r'<script type="application/ld\+json">(.*?)</script>', t, re.S):
        try:
            d = json.loads(m.group(1))
        except ValueError:
            continue
        if d.get("@type") in ("Product", "Offer") and d.get("description"):
            desc = html.unescape(d.get("description") or "")
    if not desc:          # układ od XII 2026: opis tylko w HTML
        m = re.search(r'<div class="ogl__description">(.*?)</div>', t, re.S)
        desc = html.unescape(re.sub(r"<br\s*/?>", ". ", re.sub(r"<(?!br)[^>]+>", "", m.group(1)))) if m else ""
        desc = re.sub(r"(\.\s*){2,}", ". ", desc)
    fl = field("Piętro")
    floor = 0 if fl and "parter" in fl.lower() else (int(_num(fl)) if _num(fl) is not None else None)
    rooms = _num(field("Liczba pokoi"))
    year = _num(field("Rok budowy"))
    floors = _num(field("Liczba pięter w budynku"))
    i = txt.find("Dodatkowe informacje")
    params = txt[i:i + 400] if i >= 0 else ""
    low = (desc + " " + params).lower()       # tylko opis i parametry ogłoszenia, bez menu portalu
    extras = []
    for k, words in {"lift": ["winda", "windą"], "balcony": ["balkon", "loggi"], "terrace": ["taras"],
                     "garage": ["hali garaż", "miejsce postojowe", "garaż", "miejsce parkingowe"],
                     "usable_room": ["komórk"]}.items():
        if any(w in low for w in words):
            extras.append(k)
    return dict(area=_num(field("Powierzchnia")), rooms=int(rooms) if rooms else None, floor=floor,
                floors=int(floors) if floors else None, year=int(year) if year else None,
                district=dzielnica, street=ulica,
                ownership="cooperative_ownership" if "spółdziel" in low else None, extras=json.dumps(extras),
                descr=re.sub(r"\s+", " ", desc)[:3000], details_ok=1, city=city,
                photos=_trm_foto(t),
                seller="biuro" if re.search(r"biuro nieruchomo|agencj|prowizj", low) else None)


GDANSK_BBOX = (54.27, 54.45, 18.43, 18.80)


def in_gdansk(lat, lon):
    return lat is not None and GDANSK_BBOX[0] <= lat <= GDANSK_BBOX[1] and GDANSK_BBOX[2] <= lon <= GDANSK_BBOX[3]


def geocode(con, street, district):
    """Odcinki ulicy z OpenStreetMap (Nominatim), z pamięcią podręczną: lista punktów w granicach Gdańska.
    Długie ulice (np. Myśliwska, ok. 2,3 km) mają wiele odcinków – sam punkt ulicy nie mówi wtedy, gdzie jest blok."""
    if not street:
        return []
    st = re.sub(r"^(ul\.|ulica|al\.)\s*", "", street.strip(), flags=re.I)
    q = f"v3|{st}|{district or ''}"
    con.execute("CREATE TABLE IF NOT EXISTS wt_geocode3(q TEXT PRIMARY KEY, pts TEXT)")
    row = con.execute("SELECT pts FROM wt_geocode3 WHERE q=?", (q,)).fetchone()
    if row:
        return [tuple(p) for p in json.loads(row[0])]
    pts = []
    for params in ({"street": st, "city": "Gdańsk"}, {"q": f"{st}, {district}, Gdańsk"} if district else None):
        if not params:
            continue
        params.update(format="json", limit=15, countrycodes="pl")
        try:
            d = json.loads(_get("https://nominatim.openstreetmap.org/search?" + urllib.parse.urlencode(params), ua=GEO_UA))
        except Exception:  # noqa: BLE001
            d = []
        time.sleep(1.1)   # zasady Nominatim: max 1 zapytanie na sekundę
        pts = [(float(x["lat"]), float(x["lon"])) for x in d if in_gdansk(float(x["lat"]), float(x["lon"]))]
        if pts:
            break
    con.execute("INSERT OR REPLACE INTO wt_geocode3 VALUES(?,?)", (q, json.dumps(pts)))
    return pts


def spread_m(pts):
    return max((dist_m(a, b) for a in pts for b in pts), default=0)


_CENTROIDS = {}


def district_centroid(con, district):
    """Środek dzielnicy: mediana współrzędnych ogłoszeń o pewnym położeniu, a gdy jest ich za mało (np. Oliwa) – także
    ustalonych po krótkiej ulicy."""
    if not district:
        return None
    if district not in _CENTROIDS:
        for loc in ("('dokladne')", "('dokladne', 'ulica')"):
            pts = con.execute(f"SELECT lat, lon FROM wt_listings WHERE district=? AND loc IN {loc} AND lat IS NOT NULL",
                              (district,)).fetchall()
            if len(pts) >= 3:
                break
        if len(pts) >= 3:
            la = sorted(p[0] for p in pts)[len(pts) // 2]
            lo = sorted(p[1] for p in pts)[len(pts) // 2]
            _CENTROIDS[district] = (la, lo)
        else:
            _CENTROIDS[district] = None
    return _CENTROIDS[district]


def fix_location(con, det, f):
    """Otodom bywa nieprecyzyjny (np. współrzędne środka dzielnicy), trojmiasto.pl podaje tylko ulicę.
    Sprawdzamy położenie z odcinkami ulicy w OpenStreetMap:
    - punkt z portalu ≤ 500 m od którejś części ulicy -> zgodny, zostaje ('dokladne');
    - ulica krótka (wszystkie odcinki w promieniu 800 m) -> bierzemy ulicę ('ulica');
    - ulica długa i nie wiadomo, który odcinek -> 'ulica_dluga' (ocena najwyżej 60, jak przy samej dzielnicy)."""
    street = det.get("street") or f.get("street")
    district = det.get("district") or f.get("district")
    cen = district_centroid(con, district)
    pts = geocode(con, street, district) if street else []
    if cen:   # odcinki ulicy o tej nazwie w zupełnie innej części miasta odrzucamy
        pts = [p for p in pts if dist_m(p, cen) <= 3000] or []
    short = bool(pts) and spread_m(pts) <= 800
    o = (det.get("olat"), det.get("olon"))
    o_ok = o[0] is not None and in_gdansk(*o)
    if o_ok and pts and min(dist_m(o, p) for p in pts) <= 500:
        det["lat"], det["lon"], det["loc"] = o[0], o[1], "dokladne"
    elif short:
        det["lat"], det["lon"], det["loc"] = pts[0][0], pts[0][1], "ulica"
    elif pts:
        ref = o if o_ok else cen         # bez punktu z portalu: odcinek najbliżej środka dzielnicy, nie pierwszy z brzegu
        p = min(pts, key=lambda p: dist_m(ref, p)) if ref else pts[0]
        det["lat"], det["lon"], det["loc"] = p[0], p[1], "ulica_dluga"
    elif o_ok:
        det["lat"], det["lon"], det["loc"] = o[0], o[1], "nieznane"       # nie ma czym sprawdzić
    elif cen:
        det["lat"], det["lon"], det["loc"] = cen[0], cen[1], "dzielnica"
    else:
        det["lat"] = det["lon"] = None
        det["loc"] = "brak"


# ----------------------------------------------------------------------------- zapis
def collect_and_store(con, cfg, today):
    init_db(con)
    c = cfg["rynek_wtorny"]
    found, ok_sources = [], set()
    for name, fn in (("otodom", otodom_search), ("trojmiasto", trojmiasto_search)):
        try:
            got = fn(cfg)
            found += got
            ok_sources.add(name)
        except Exception as e:  # noqa: BLE001
            ERRORS.append(f"rynek wtórny / {name}: {type(e).__name__}: {e}")
    if "otodom" in ok_sources:
        try:
            found += otodom_dodatkowe(cfg, con, today, [f for f in found if f["source"] == "otodom"])
        except Exception as e:  # noqa: BLE001 – główna lista już jest, brakuje tylko dodatku
            ERRORS.append(f"rynek wtórny / otodom bez roku: {type(e).__name__}: {e}")
    seen, kody = set(), {}
    details_budget = c.get("szczegoly_max_dziennie", 400)
    for f in found:
        if f.get("tymczasowe"):
            try:
                f["ext_id"] = otodom_prawdziwe_id(con, f["url"], kody)
            except Exception as e:  # noqa: BLE001
                ERRORS.append(f"rynek wtórny / numer ogłoszenia {f['url']}: {type(e).__name__}: {e}")
                continue
            if not f["ext_id"]:
                continue
        key = f"{f['source']}|{f['ext_id']}"
        if key in seen:
            continue
        seen.add(key)
        row = con.execute("SELECT details_ok FROM wt_listings WHERE key=?", (key,)).fetchone()
        if row is None:
            con.execute("""INSERT INTO wt_listings(key, source, ext_id, url, title, price, area, rooms, floor, district,
                           street, rent, seller, photos, first_seen, last_seen, active) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,1)""",
                        (key, f["source"], f["ext_id"], f["url"], f.get("title"), f["price"], f.get("area"), f.get("rooms"),
                         f.get("floor"), f.get("district"), f.get("street"), f.get("rent"), f.get("seller"), f.get("photos"),
                         today, today))
            details_ok = 0
        else:
            details_ok = row[0]
            # tytuł i adres (slug) biura często zmieniają – odświeżamy, żeby raport i wyszukiwarka pokazywały aktualne
            con.execute("""UPDATE wt_listings SET price=?, area=COALESCE(?, area), rooms=COALESCE(?, rooms),
                           floor=COALESCE(?, floor), title=COALESCE(NULLIF(?, ''), title), url=COALESCE(NULLIF(?, ''), url),
                           photos=COALESCE(?, photos), last_seen=?, gone_date=NULL, active=1 WHERE key=?""",
                        (f["price"], f.get("area"), f.get("rooms"), f.get("floor"), f.get("title"), f.get("url"),
                         f.get("photos"), today, key))
        if f.get("listed"):
            con.execute("UPDATE wt_listings SET listed=? WHERE key=? AND (listed IS NULL OR listed>?)",
                        (f["listed"], key, f["listed"]))
        last = con.execute("SELECT price FROM wt_prices WHERE key=? ORDER BY date DESC LIMIT 1", (key,)).fetchone()
        if not last or last[0] != f["price"]:
            con.execute("INSERT OR REPLACE INTO wt_prices VALUES(?,?,?)", (key, today, f["price"]))
        if not details_ok and details_budget > 0:
            details_budget -= 1
            try:
                det = (otodom_details if f["source"] == "otodom" else trojmiasto_details)(f)
                if det.get("gone"):
                    continue
                if f["source"] == "trojmiasto" and det.get("city") and "gdańsk" not in det["city"].lower():
                    con.execute("UPDATE wt_listings SET active=0, gone_date=?, details_ok=1 WHERE key=?", (today, key))
                    continue
                fix_location(con, det, f)
                cols = ["area", "rooms", "floor", "floors", "year", "district", "street", "lat", "lon", "ownership",
                        "extras", "rent", "seller", "descr", "details_ok", "loc", "olat", "olon", "photos"]
                vals = [det.get(k) for k in cols]
                con.execute("UPDATE wt_listings SET " + ", ".join(f"{k}=COALESCE(?, {k})" for k in cols) + " WHERE key=?",
                            vals + [key])
            except Exception as e:  # noqa: BLE001
                ERRORS.append(f"rynek wtórny / szczegóły {f['url']}: {type(e).__name__}: {e}")
            time.sleep(1.2)
        con.commit()
    uzupelnij_zdjecia(con, c.get("zdjecia_uzupelnij_max", 40), c["obserwuj_do_ceny"])
    # Ogłoszenie, którego nie ma w przejrzanych stronach wyników, NIE musi być zdjęte – starsze ogłoszenia
    # spadają poza limit stron. Zanim oznaczymy je jako zniknięte, otwieramy je i sprawdzamy (z limitem na przebieg).
    # Przy okazji odświeżamy cenę: na liście wyników jej nie zobaczymy (2026-12-29: 749 tys. zamiast 949 tys.).
    # Reszta zostaje aktywna i będzie sprawdzona przy kolejnym przebiegu.
    for k, src, url in kolejka_sprawdzenia(con, c, seen, ok_sources, c.get("sprawdz_znikniete_max", 250)):
        live, cena = stan_ogloszenia(src, url)
        if live is False:
            con.execute("UPDATE wt_listings SET active=0, gone_date=? WHERE key=?", (today, k))
        elif live:
            con.execute("UPDATE wt_listings SET last_seen=? WHERE key=?", (today, k))
            zapisz_cene(con, k, cena, today)
        time.sleep(1.0)
    con.commit()


def kolejka_sprawdzenia(con, c, seen, ok_sources, limit):
    """Ogłoszenia spoza dzisiejszej listy wyników, najdawniej widziane najpierw. 4/5 limitu dla tych, które widać
    w raporcie; reszta (np. stare budynki) nie może ich opóźniać, ale też musi się kiedyś doczekać."""
    cols = [d[1] for d in con.execute("PRAGMA table_info(wt_listings)")]
    rows = [dict(zip(cols, x)) for x in con.execute("SELECT * FROM wt_listings WHERE active=1 AND COALESCE(pinned, 0)=0 "
                                                    "ORDER BY last_seen, key")]
    rows = [r for r in rows if r["key"] not in seen and r["source"] in ok_sources]
    najn = dict(con.execute("SELECT key, MIN(price) FROM wt_prices GROUP BY key"))
    wazne = [r for r in rows if r["details_ok"] and w_raporcie(r, c, najn.get(r["key"]))]
    klucze = {r["key"] for r in wazne}
    inne = [r for r in rows if r["key"] not in klucze]
    n_inne = min(len(inne), max(limit - len(wazne), limit // 5))
    return [(r["key"], r["source"], r["url"]) for r in wazne[:limit - n_inne] + inne[:n_inne]]


def zapisz_cene(con, key, cena, today):
    """Nowa cena ogłoszenia + wpis w historii. Zmiana ponad dwukrotna to raczej błąd odczytu – pomijamy. True = zmieniona."""
    stara = con.execute("SELECT price FROM wt_listings WHERE key=?", (key,)).fetchone()[0]
    if not cena or cena == stara or (stara and not 0.5 <= cena / stara <= 2):
        return False
    con.execute("UPDATE wt_listings SET price=? WHERE key=?", (cena, key))
    con.execute("INSERT OR REPLACE INTO wt_prices VALUES(?,?,?)", (key, today, cena))
    return True


def uzupelnij_zdjecia(con, limit, cena_max=850000):
    """Zdjęcia dla aktywnych ogłoszeń sprzed F1 (spoza dzisiejszych stron wyników): najlepsze ceny najpierw, limit na przebieg."""
    rows = con.execute("""SELECT key, source, url FROM wt_listings WHERE active=1 AND details_ok=1 AND photos IS NULL
                          AND price<=? ORDER BY first_seen DESC LIMIT ?""", (cena_max, limit)).fetchall()
    for k, src, url in rows:
        try:
            t = _get(url, tries=1)
            if src == "otodom":
                m = re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', t, re.S)
                ad = json.loads(m.group(1))["props"]["pageProps"].get("ad") if m else None
                ph = _otodom_ad_photos(ad) if ad else None
            else:
                ph = _trm_foto(t)
            con.execute("UPDATE wt_listings SET photos=? WHERE key=?", (ph or "[]", k))   # „[]” = sprawdzone, brak zdjęć
        except urllib.error.HTTPError as e:
            if e.code in (404, 410):     # zdjęte – zniknięcie oznaczy still_live; tu tylko nie próbujemy w kółko
                con.execute("UPDATE wt_listings SET photos='[]' WHERE key=?", (k,))
        except Exception:  # noqa: BLE001 – zdjęcia to dodatek; błąd sieci = spróbujemy przy kolejnym przebiegu
            pass
        time.sleep(1.2)
    con.commit()


def _cena_ze_strony(source, body):
    """Cena w zł ze strony ogłoszenia (dane strukturalne); None, gdy jej nie ma albo jest w innej walucie."""
    try:
        if source == "otodom":
            m = re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', body, re.S)
            ad = json.loads(m.group(1))["props"]["pageProps"].get("ad") or {} if m else {}
            tg = ad.get("target") or {}
            ch = next((x for x in ad.get("characteristics") or [] if x.get("key") == "price"), {})
            if (ch.get("currency") or "PLN") != "PLN":
                return None
            return int(_num(tg.get("Price")) or _num(ch.get("value")) or 0) or None      # target bywa bez ceny
        for m in re.finditer(r'<script type="application/ld\+json">(.*?)</script>', body, re.S):
            try:
                d = json.loads(m.group(1))
            except ValueError:
                continue
            typ = d.get("@type") if isinstance(d, dict) else None
            o = d.get("offers") if "Product" in (typ if isinstance(typ, list) else [typ]) else None
            if isinstance(o, dict) and o.get("price") and o.get("priceCurrency", "PLN") == "PLN":
                return int(float(o["price"])) or None
    except (ValueError, KeyError, TypeError, AttributeError):
        pass
    return None


def still_live(source, url):
    return stan_ogloszenia(source, url)[0]


def stan_ogloszenia(source, url):
    """(stan, cena): True = ogłoszenie nadal wystawione, False = zdjęte / sprzedane, None = nie wiadomo (błąd sieci,
    blokada). Cena tylko przy wystawionym i tylko, gdy da się ją pewnie odczytać."""
    final, body = _otworz_ogloszenie(url)
    live = body if final is None else _czy_wystawione(source, url, final, body)
    return live, _cena_ze_strony(source, body) if live else None


def _otworz_ogloszenie(url):
    """(adres po przekierowaniach, treść) albo (None, False/None), gdy strony nie ma / nie da się pobrać."""
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "pl-PL,pl;q=0.9"})
    try:
        with urllib.request.urlopen(req, timeout=40) as r:
            return r.geturl(), r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return None, False if e.code in (404, 410) else None
    except OSError:
        return None, None


def _czy_wystawione(source, url, final, body):
    if source == "otodom":
        # „zdjęte” tylko przy jawnym sygnale; strona zgody na cookies, antybot albo zmiana wyglądu = „nie wiadomo”
        if '"status":"active"' in body:
            return True
        if "/oferta/" not in final or re.search(r'"status":"(inactive|removed\w*|archived|expired|deleted|closed|moderated)"', body):
            return False
        return None
    if source == "trojmiasto":
        # zdjęte ogłoszenie: 404, przekierowanie na …/zablokowane-ogl….html albo na stronę główną portalu (od 2026-12-29 wiemy)
        if "zablokowane" in final or urllib.parse.urlsplit(final).path in ("", "/"):
            return False
        nr = re.search(r"ogl\d+", url)
        return True if nr and nr.group(0) in final else None
    return None


def napraw_znikniete(con, od, limit=600):
    """Jednorazowa naprawa: ogłoszenia błędnie oznaczone jako zniknięte (spadły poza przeglądane strony wyników)."""
    rows = con.execute("""SELECT key, source, url FROM wt_listings WHERE active=0 AND gone_date>=? AND COALESCE(pinned,0)=0
                          ORDER BY gone_date DESC LIMIT ?""", (od, limit)).fetchall()
    wrocilo = []
    for k, src, url in rows:
        live, cena = stan_ogloszenia(src, url)
        if live:
            con.execute("UPDATE wt_listings SET active=1, gone_date=NULL WHERE key=?", (k,))
            zapisz_cene(con, k, cena, dt.date.today().isoformat())
            wrocilo.append(k)
        time.sleep(1.0)
    con.commit()
    return wrocilo


# ----------------------------------------------------------------------------- ocena
def load_stops():
    with open(os.path.join(APP, "przystanki.json"), encoding="utf-8") as f:
        return json.load(f)


# Stacje z rzadkimi pociągami regionalnymi (linia do Tczewa) – nie liczą się jako dobra komunikacja.
RZADKIE_STACJE = {"Gdańsk Lipce", "Gdańsk Orunia", "Leźno"}


def nearest(stops, lat, lon, types):
    best = None
    for s in stops:
        if s["typ"] == "kolej" and s["nazwa"] in RZADKIE_STACJE:
            continue
        if s["typ"] in types:
            d = dist_m((lat, lon), (s["lat"], s["lon"]))
            if best is None or d < best[0]:
                best = (d, s["nazwa"])
    return best


def podejrzana_cena(r):
    """Cena nierealna dla Gdańska: poniżej 7 000 zł/m² albo poniżej 250 tys. zł."""
    return bool(r["price"] and r["area"] and (r["price"] / r["area"] < 7000 or r["price"] < 250000))


SILOWNIA = re.compile(r"siłowni\w*|sal\w* fitness|strefa? fitness|klub fitness|\bgym\b")
SILOWNIA_GDZIE = re.compile(r"na osiedlu|w budynku|dla mieszkańców|na terenie|osiedlow|częś\w* wspóln|dla lokatorów|w hali|w garażu|na parterze")
SILOWNIA_PLENER = re.compile(r"siłowni\w* (plenerow|zewnętrzn|na świeżym)|street ?workout")
TARAS_M2 = re.compile(r"(taras\w*|balkon\w*|loggi\w*|ogród\w*|ogródek\w*)[^.|\d]{0,30}?(\d{1,3}(?:[,.]\d{1,2})?)\s*(?:m2|m²|m\.?\s?kw|metr)")


# Parter (2026-12-21): zwykły parter = kara i poza limitem; parter z sygnałem prywatności w opisie = „wysoki parter”.
# Wysokość: lokal/ogródek/taras nad poziomem chodnika. Osłona: żywopłot, ogród niewidoczny z ciągów pieszych.
PARTER_WYSOKI = re.compile(r"wysok\w* parter|parter\w* wysok")
PARTER_WYSOKOSC = re.compile(
    r"(parter|lokal|mieszkani|ogród|ogródek|ogródk|taras)\w*[^.|;]{0,40}?(podwyższ|podnies|wynies)\w*"
    r"|(podwyższ|podnies|wynies)\w*[^.|;]{0,25}?(parter|poziom)"
    r"|(nad|ponad|powyżej) poziom\w* (terenu|gruntu|chodnika|ulicy|ziemi)"
    r"|(?<!bez )(kilka|kilku|parę|paru|kilkanaście|[2-9]) (stopni|schodów|schodków)\b")
PARTER_OSLONA = re.compile(
    r"żywopło\w*"
    r"|(chroni|osłania|zasłania)\w*[^.|;]{0,30}(spojrze|wzrok)"
    r"|nie przebiega\w*[^.|;]{0,30}ciąg\w* piesz"
    r"|(ogród|ogródek|ogródk|taras)\w*[^.|;]{0,50}(osłonięt|niewidoczn|nie (jest )?widoczn)")
# ten sam poziom co chodnik – znosi sygnały „wysokości” (ale nie jawny „wysoki parter” ani żywopłot)
PARTER_NISKI = re.compile(r"nisk\w* parter|wejści\w* (bezpośrednio )?z poziomu (gruntu|terenu|chodnika|ulicy)"
                          r"|bez (schodów|stopni|progów)|bez barier|na poziomie (chodnika|ulicy|terenu|gruntu)")


def parter_sygnal(low):
    """Fragment opisu świadczący o prywatności parteru („wysoki parter”, „kilka stopni”, żywopłot…) albo None."""
    m = PARTER_WYSOKI.search(low) or PARTER_OSLONA.search(low)
    if not m and not PARTER_NISKI.search(low):
        m = PARTER_WYSOKOSC.search(low)
    return m.group(0).strip() if m else None


def atuty(r, low, extras):
    """Atuty premiowane przez właściciela (opis + pola portalu): siłownia, duży taras/balkon/loggia, niski czynsz.
    Zwraca (punkty -3…10, lista {t: tekst, p: punkty}, uwagi ostrzegawcze)."""
    out, warn = [], []
    m = None
    for x in SILOWNIA.finditer(low):
        okno = low[max(0, x.start() - 80):x.end() + 80]
        if SILOWNIA_PLENER.search(okno):
            m = m or "plener"
        elif SILOWNIA_GDZIE.search(okno):
            m = "osiedle"
            break
    if m == "osiedle":
        out.append(dict(t="🏋 siłownia na osiedlu", p=4))
    elif m == "plener":
        out.append(dict(t="🏋 siłownia plenerowa", p=1))
    sizes, area = [], r.get("area")
    for x in TARAS_M2.finditer(low):
        v = float(x.group(2).replace(",", "."))
        if re.search(r"mieszk|lokal|powierzchn|pokój|pokoj|salon|kuchni|użytkow|sypialn", x.group(0)):
            continue                    # „z balkonem, mieszkanie 47,5 m²” – to metraż mieszkania, nie balkonu
        if area and v >= area:
            continue
        if 2 <= v <= 200 and not (x.group(1).startswith("ogr") and (r.get("floor") or 0) < 1):   # ogródek na parterze – nie
            sizes.append((v, "taras" if x.group(1).startswith(("taras", "ogr")) else "loggia" if x.group(1).startswith("loggi") else "balkon"))
    if sizes:
        v, co = max(sizes)
        if v >= 15:
            out.append(dict(t=f"☀ {co} {v:g} m²".replace(".", ","), p=5))
        elif v >= 8:
            out.append(dict(t=f"☀ {co} {v:g} m²".replace(".", ","), p=3))
    rent = r.get("rent")
    bez = bool(re.search(r"bezczynszow|brak czynszu|bez czynszu", low))
    rpm = rent / area if rent and area and 100 <= rent <= 3000 and rent / area >= 3 else None   # 1 zł/m² = błąd w ogłoszeniu
    if bez or (rpm is not None and rpm <= 8):
        out.append(dict(t="💰 bez czynszu" if bez and rpm is None else f"💰 czynsz {rpm:.1f} zł/m²".replace(".", ","), p=4))
    elif rpm is not None and rpm <= 10:
        out.append(dict(t=f"💰 czynsz {rpm:.1f} zł/m²".replace(".", ","), p=2))
    elif rpm is None and re.search(r"nis\w* czynsz|czynsz\w* (jest )?(bardzo )?nis", low):
        out.append(dict(t="💰 niski czynsz (wg opisu)", p=1))
    pts = sum(a["p"] for a in out)
    if rpm is not None and rpm >= 17:
        pts -= 3
        warn.append(f"wysoki czynsz {rpm:.0f} zł/m²")
    return max(-3, min(10, pts)), out, warn


def score(r, c, medians, stops, kc):
    """0–100: koszt za m² na tle mediany dzielnicy (35), dojazd (30), wielkość (15), wiek (10), dodatki (10), minus ryzyka."""
    extras = set(json.loads(r["extras"] or "[]"))
    low = ((r["descr"] or "") + " " + (r["title"] or "")).lower()
    has_parking = "garage" in extras or "miejsce postojowe" in low or "hali garaż" in low
    # „możliwość zakupu miejsca postojowego za 34 590 zł” – parking NIE jest w cenie
    if re.search(r"możliwoś\w+ (zakupu|dokupienia)[^.|]{0,40}(miejsc|garaż|postoj)|"
                 r"(miejsc\w* postojow\w*|garaż\w*)[^.|]{0,60}(dodatkowo|za dopłatą|dodatkowo płatn|dostępne za|w cenie \d)", low):
        has_parking = False
    extras_val = (40000 if has_parking and ("w cenie" in low or "cena obejmuje" in low or r["source"] == "otodom") else 0)
    od_dewelopera = ocena.od_dewelopera(low, r["seller"], r["year"])
    # cena netto, do której trzeba doliczyć 23% VAT (apartamenty inwestycyjne / lokale usługowe)
    plus_vat = bool(re.search(r"doliczy\w*\s+(\w+\s+){0,2}23\s?%\s?vat|\+\s?23\s?%\s?vat|\+\s?vat\b|cen\w* netto", low))
    price = round(r["price"] * 1.23) if plus_vat else r["price"]
    k = ocena.koszt(price, r["area"], "pierwotny" if (od_dewelopera or plus_vat) else "wtorny", kc, seller=r["seller"],
                    stan_deweloperski=ocena.stan_deweloperski(low, od_dewelopera), bez_prowizji=ocena.bez_prowizji(low))
    med = medians.get(norm_district(r["district"])) or medians.get("_gdansk")
    parts, notes = {}, []
    if plus_vat:
        notes.append(f"cena netto – z 23% VAT ok. {round(price / 1000)} tys. (lokal inwestycyjny)")
    cost_ppm = (k["total"] - extras_val) / r["area"] if r["area"] else None
    t = ocena.transport(stops, r["lat"], r["lon"]) if r["lat"] and r["lon"] else ocena.transport(stops, None, None)
    sl, sc = ocena.strefa(r["district"], t)
    ppm = (k["cena"] + k["wykonczenie"] - extras_val) / r["area"] if r["area"] else None
    parts["cena"], ratio = ocena.cena_pts(k["total"], sc.get("cena_max"), ppm, med)
    if sl:
        parts["strefa"] = sc.get("pkt", 0)
    parts["dojazd"] = t["pts"]
    if not (r["lat"] and r["lon"]):
        notes.append("brak położenia")
    if r.get("loc") in ("ulica", "nieznane", "dzielnica", "ulica_dluga"):
        notes.append({"ulica": "położenie wg ulicy", "nieznane": "położenie niesprawdzone",
                      "dzielnica": "położenie tylko wg dzielnicy",
                      "ulica_dluga": "długa ulica – położenie niepewne"}[r["loc"]])
    parts["wielkosc"] = ocena.wielkosc_pts(r["rooms"], r["area"])
    y = r["year"]
    if not y:
        kam = re.search(r"kamienic", f"{r.get('title') or ''} {r.get('descr') or ''}", re.I)
        notes.append("rok budowy nieznany, kamienica – pewnie stary budynek" if kam else "rok budowy nieznany – sprawdź")
    parts["wiek"] = 10 if y and y >= 2015 else 7 if y and y >= 2008 else 4 if y and y >= 2000 else 2
    # szukamy tylko względnie nowych budynków – winda jest standardem (portale często jej nie zaznaczają)
    dod = (2 if extras & {"balcony", "terrace"} else 0) + (3 if has_parking else 0) + 3 + \
          (2 if "usable_room" in extras else 0)
    parts["dodatki"] = max(-5, min(10, dod))
    parts["atuty"], at, warn = atuty(r, low, extras)
    notes += warn
    # do wyświetlenia: atuty premiowane osobno + zwykłe dodatki (punkty są w części „dodatki”)
    if has_parking:
        at.append(dict(t="🅿 parking" + (" w cenie" if extras_val else ""), p=0))
    if "usable_room" in extras:
        at.append(dict(t="📦 komórka", p=0))
    if extras & {"balcony", "terrace"} and not any(a["t"].startswith("☀") for a in at):
        at.append(dict(t="☀ " + ("taras" if "terrace" in extras else "balkon"), p=0))
    z = ocena.okolica(r["lat"], r["lon"], parts, notes) if r["lat"] and r["lon"] else None
    pen = 0
    if r["ownership"] and "cooperative" in r["ownership"]:
        pen += 5
        notes.append("spółdzielcze")
    if re.search(r"do remontu|do odświeżenia|wymaga remontu", low):
        pen += 5
        notes.append("do remontu")
    if od_dewelopera:
        notes.append("oferta dewelopera / cesja")
        if k["wykonczenie"] and not ocena.stan_deweloperski(low):
            notes.append("wykończenie doliczone szacunkowo – sprawdź stan w ogłoszeniu")
    elif k["prowizja"]:
        notes.append("możliwa prowizja")
    total = round(max(0, min(100, sum(parts.values()) - pen)))
    if not (r["lat"] and r["lon"]) or r.get("loc") == "dzielnica":
        total = min(total, 45)          # nie da się sprawdzić dojazdu – Twojego kluczowego warunku
    elif r.get("loc") == "ulica_dluga":
        total = min(total, 60)          # wiadomo, która ulica, ale nie który jej koniec
    elif r.get("loc") == "nieznane":
        total = min(total, 80)
    if t["ok"] is False:
        total = min(total, t["cap"])    # Twój warunek: tramwaj/SKM w zasięgu spaceru (sama PKM -> max 50, do 1,6 km -> 40, dalej 25)
        notes.append(ocena.uwaga_dojazd(t))
    total = ocena.budzet_cap(total, k, notes, sc.get("cena_max"), sl)
    parter, parter_syg, parter_kara = None, None, 0
    if r.get("floor") == 0:
        parter_syg = parter_sygnal(low)
        if parter_syg:
            parter = "wysoki parter"
            at.append(dict(t="⬆ wysoki parter (wg opisu)", p=0))
        else:
            parter = "parter"
            parter_kara = min(total, (c.get("parter") or {}).get("kara_pkt", 15))
            total -= parter_kara        # zwykły parter: „podejrzany” – kara i poza limitem, dopóki ktoś nie potwierdzi prywatności
            notes.insert(0, f"parter – sprawdź prywatność (−{parter_kara} pkt)" if parter_kara else "parter – sprawdź prywatność")
    if podejrzana_cena(r):
        parter_kara = 0
        total = 0                       # „300 m² za 300 tys.”, „59 m² za 119 900 zł” – błąd w ogłoszeniu, licytacja albo oszustwo
        notes.insert(0, "podejrzana cena – sprawdź ogłoszenie")
    return dict(score=total, parts={a: round(b) for a, b in parts.items()}, adj_ppm=cost_ppm, median=med,
                ratio=ratio, tram=t["tram"], kolej=t["kolej"], pkm=t["pkm"], budowa=t["budowa"], strefa=sl, cena_max=sc.get("cena_max") or ocena.BUDZET, atuty=at,
                parter=parter, parter_sygnal=parter_syg, parter_kara=parter_kara, parter_zrodlo="opis" if parter else None, parking=has_parking, notes=notes, koszt=k, zycie=z)


def wyjatek_zl_m2(r, c, hard=True):
    """Wyższy limit zł/m² w wybranej strefie (config.json → rynek_wtorny.wyjatek_zl_m2; od 2026-12-23: Dolny Taras,
    od 1. piętra, koszt całkowity w budżecie). hard=False – przed oceną: koszt nie jest jeszcze znany."""
    w = c.get("wyjatek_zl_m2")
    if not w or r["floor"] is None or r["floor"] < w.get("pietro_min", 1):
        return False
    if r["price"] / r["area"] > w["limit_zl_m2"] or ocena.strefa(r["district"], None)[0] != w["strefa"]:
        return False
    return not hard or bool(r.get("koszt")) and r["koszt"]["total"] <= w["koszt_max"]


def passes(r, c, hard=True):
    lim_price = c["cena_max"] if hard else c["obserwuj_do_ceny"]
    if not r["price"] or r["price"] > lim_price:
        return False
    if not r["area"] or r["area"] < c["metraz_min"]:
        return False
    if r["floor"] is not None and r["floor"] < c["pietro_min"]:
        return False
    if hard and r["floor"] == 0 and r.get("parter") != "wysoki parter":
        return False                    # zwykły parter – poza limitem (i mailem), dopóki nie ma sygnału prywatności
    if r["year"] is not None and r["year"] < c["rok_min"] or stary_bez_roku(r):
        return False
    if r["rooms"] is not None and r["rooms"] < 2:
        return False
    return r["price"] / r["area"] <= (c["limit_zl_m2"] if hard else c["obserwuj_do_zl_m2"]) or wyjatek_zl_m2(r, c, hard)


def w_raporcie(r, c, najnizsza=None):
    """Czy ogłoszenie pokazujemy (w limicie albo wyszarzone). Ręcznie dodane zawsze; oferta, która już była w raporcie,
    zostaje w nim po podwyżce (poza limitem), żeby nie znikała z Mojej listy bez słowa – stąd najniższa cena z historii."""
    return bool(r.get("pinned") or passes(r, c, hard=False)
                or najnizsza and r["price"] and passes(dict(r, price=min(najnizsza, r["price"])), c, hard=False))


def mediany_ofert(con, min_n=8):
    """Mediana zł/m² ogłoszeń z budynków od 2000 r. (aktywnych i zniknętych) wg dzielnicy; „_gdansk” = całe miasto.
    Porównanie z ofertami w nowszych budynkach, a nie z medianą transakcji całej dzielnicy (głównie stare bloki)."""
    init_db(con)
    by = {}
    for d, p, a in con.execute("SELECT district, price, area FROM wt_listings WHERE details_ok=1 AND year>=2000 "
                               "AND price>0 AND area>0"):
        ppm = p / a
        if 7000 <= ppm <= 30000:
            by.setdefault(norm_district(d), []).append(ppm)
            by.setdefault("_gdansk", []).append(ppm)
    med = lambda v: sorted(v)[len(v) // 2]  # noqa: E731
    out = {k: round(med(v)) for k, v in by.items() if k and len(v) >= min_n}
    out.setdefault("_gdansk", 13453)
    return out


def build_view(con, cfg, today):
    """Grupy ogłoszeń (duplikaty z różnych portali razem) z oceną; do raportu i powiadomień."""
    init_db(con)
    c = cfg["rynek_wtorny"]
    medians = mediany_ofert(con)
    stops = load_stops()
    cols = [d[1] for d in con.execute("PRAGMA table_info(wt_listings)")]
    rows = [dict(zip(cols, x)) for x in con.execute("SELECT * FROM wt_listings WHERE details_ok=1")]
    reviews = {k: dict(date=d, verdict=v, text=t, parter=pa) for k, d, v, t, pa in
               con.execute("SELECT r.key, r.date, r.verdict, r.text, p.parter FROM wt_reviews r "
                           "LEFT JOIN wt_reviews_parter p ON p.key = r.key")}
    for r in rows:
        r["history"] = con.execute("SELECT date, price FROM wt_prices WHERE key=? ORDER BY date", (r["key"],)).fetchall()
    rows = [r for r in rows if w_raporcie(r, c, min((h[1] for h in r["history"]), default=None))]
    for r in rows:
        r.update(score(r, c, medians, stops, cfg.get("kredyt", {})))
    # łączenie duplikatów: ten sam metraż (±0,6 m²), piętro i ulica lub odległość < 250 m
    groups = []
    for r in sorted(rows, key=lambda r: r["price"]):
        for g in groups:
            h = g[0]
            if abs((h["area"] or 0) - (r["area"] or 0)) <= 0.6 and h["floor"] == r["floor"] and (
                    (norm_street(h["street"]) and norm_street(h["street"]) == norm_street(r["street"])) or
                    (h["lat"] and r["lat"] and dist_m((h["lat"], h["lon"]), (r["lat"], r["lon"])) < 250)):
                g.append(r)
                break
        else:
            groups.append([r])
    out = []
    for g in groups:
        act = [r for r in g if r["active"]]
        best = min(act or g, key=lambda r: r["price"])
        first = min(r["first_seen"] for r in g)
        listed = min([r["listed"] for r in g if r.get("listed")], default=None)
        hist = best["history"]
        drop = None
        for i in range(len(hist) - 1, 0, -1):
            if hist[i][1] != hist[i - 1][1]:
                drop = dict(date=hist[i][0], prev=hist[i - 1][1], now=hist[i][1])
                break
        rv = next((reviews[r["key"]] for r in g if r["key"] in reviews), None)
        if rv and rv.get("verdict"):
            vv = rv["verdict"].lower()
            if vv.startswith("odpu"):
                best["score"] = min(best["score"], 40)        # Twoja/Claude ocena: odpuść
            elif vv.startswith("warte"):
                best["score"] = min(100, best["score"] + 5)
        if rv and best["floor"] == 0:
            parter_wg_claude(best, rv.get("parter"), (c.get("parter") or {}).get("kara_pkt", 15))
        out.append(dict(
            # stały identyfikator grupy: najstarsze ogłoszenie (nie najtańsze aktywne) – dzięki temu ponowne
            # wystawienie / kopia na innym portalu nie zmienia id, a „przejrzane”, ulubione i 👎 zostają
            key=min(g, key=lambda r: (r["first_seen"] or "", r["key"]))["key"], keys=sorted({r["key"] for r in g}),
            active=bool(act), gone_date=None if act else max(r["gone_date"] or "" for r in g),
            title=best["title"], price=best["price"], area=best["area"], rooms=best["rooms"], floor=best["floor"],
            floors=best["floors"], year=best["year"], district=best["district"], street=best["street"],
            rent=best["rent"], seller=best["seller"], score=best["score"], parts=best["parts"],
            ppm=best["price"] / best["area"], adj_ppm=best["adj_ppm"], median=best["median"], ratio=best["ratio"],
            tram=best["tram"], kolej=best["kolej"], pkm=best["pkm"], budowa=best["budowa"], strefa=best["strefa"], atuty=best["atuty"], loc=best.get("loc"), koszt=best["koszt"], zycie=best.get("zycie"),
            lat=best["lat"], lon=best["lon"], parking=best["parking"], notes=best["notes"],
            in_limit=passes(best, c, hard=True), first_seen=first,
            parter=best.get("parter"), parter_zrodlo=best.get("parter_zrodlo"), parter_sygnal=best.get("parter_sygnal"),
            parter_kara=best.get("parter_kara") or 0,
            # w limicie po ręcznym „parter OK” w raporcie (dla zwykłego parteru; reszta = in_limit)
            in_limit_parter_ok=passes(dict(best, parter="wysoki parter"), c, hard=True), listed=listed, drop=drop, history=hist,
            # najpierw aktywne: raport, mail i dziennik linkują do sources[0], a adres zdjętego ogłoszenia
            # trojmiasto.pl przekierowuje na stronę główną portalu (zgłoszenie 2026-12-29)
            sources=[dict(source=r["source"], url=r["url"], price=r["price"], seller=r["seller"], active=bool(r["active"]))
                     for r in sorted(g, key=lambda r: (not r["active"], r["price"]))],
            review=rv, descr=(best["descr"] or "")[:1200], pinned=any(r.get("pinned") for r in g),
            photos=next((json.loads(r["photos"]) for r in sorted(g, key=lambda r: (not r["active"], r["price"]))
                         if r.get("photos") and r["photos"] != "[]"), []),
            cena_max=best.get("cena_max")))
    out.sort(key=lambda x: -x["score"])
    return out


def parter_wg_claude(r, ocena_claude, kara):
    """Ocena prywatności parteru od Claude jest ważniejsza niż słowa z opisu (Claude czyta całość i ogłoszenie)."""
    if ocena_claude == "prywatny" and r.get("parter") == "parter":
        r["score"] = min(100, r["score"] + (r.get("parter_kara") or 0))
        r["notes"] = [x for x in r["notes"] if not x.startswith("parter – ")]
        r["atuty"] = r["atuty"] + [dict(t="⬆ wysoki parter (wg Claude)", p=0)]
        r.update(parter="wysoki parter", parter_kara=0, parter_zrodlo="Claude")
    elif ocena_claude == "widoczny" and r.get("parter") == "wysoki parter":
        k = min(r["score"], kara)
        r["score"] -= k
        r["atuty"] = [a for a in r["atuty"] if not a["t"].startswith("⬆ wysoki parter")]
        r["notes"] = [f"parter widoczny z zewnątrz (wg Claude, −{k} pkt)"] + r["notes"]
        r.update(parter="parter", parter_kara=k, parter_zrodlo="Claude")


def to_review(view, cfg, today, path):
    """Plik dla codziennej oceny Claude: najlepsze nowe/nieocenione ogłoszenia w limicie; osobno kilka parterów
    (bez sygnału prywatności są poza limitem, a Claude ma ocenić, czy to wysoki parter / osłonięty ogród)."""
    n = cfg["rynek_wtorny"].get("claude_top_n", 5)
    n_par = (cfg["rynek_wtorny"].get("parter") or {}).get("claude_max", 3)
    cand = [v for v in view if v["active"] and v["in_limit"] and not v["review"]]
    cand = sorted(cand, key=lambda v: -v["score"])[:n]
    par = [v for v in view if v["active"] and v.get("parter") == "parter" and v.get("in_limit_parter_ok")
           and not v["review"] and v not in cand]
    cand += sorted(par, key=lambda v: -(v["score"] + (v.get("parter_kara") or 0)))[:n_par]
    with open(path, "w", encoding="utf-8") as f:
        json.dump(dict(data=today, ogloszenia=[dict(key=v["key"], ocena_punktowa=v["score"], tytul=v["title"],
                                                     strefa=v.get("strefa"), atuty=[a["t"] for a in v.get("atuty") or []], cena=v["price"], metraz=v["area"], czynsz=v.get("rent"), pokoje=v["rooms"], pietro=v["floor"],
                                                     rok=v["year"], dzielnica=v["district"], ulica=v["street"],
                                                     dojazd=dict(tramwaj=v["tram"] and [v["tram"][1], round(v["tram"][0])],
                                                                 kolej=v["kolej"] and [v["kolej"][1], round(v["kolej"][0])],
                                                                 pkm_planowana=v["pkm"] and [v["pkm"][1], round(v["pkm"][0])],
                                                                 tramwaj_w_budowie=v.get("budowa") and [v["budowa"][1], round(v["budowa"][0])],
                                                                 dokladnosc_polozenia=v.get("loc")),
                                                     zrodla=[s["url"] for s in v["sources"]], opis=v["descr"],
                                                     **({"parter": dict(wg_opisu=v.get("parter"), sygnal=v.get("parter_sygnal"))}
                                                        if v["floor"] == 0 else {}))
                                                for v in cand]), f, ensure_ascii=False, indent=1)
    return len(cand)


def run_stats(con, cfg, view):
    """Co się stało z ogłoszeniami pobranymi w ostatnim dniu: nowe w raporcie / już znane / odrzucone (z powodem)."""
    day = con.execute("SELECT MAX(first_seen) FROM wt_listings").fetchone()[0]
    if not day:
        return None
    c = cfg["rynek_wtorny"]
    by_url = {}
    for v in view:
        for s in v.get("sources") or []:
            by_url[s.get("url")] = v
    cols = [d[1] for d in con.execute("PRAGMA table_info(wt_listings)")]
    rows = [dict(zip(cols, x)) for x in con.execute("SELECT * FROM wt_listings WHERE first_seen=?", (day,))]
    nowe, znane, odrz = 0, [], {}
    for r in rows:
        v = by_url.get(r["url"])
        if v is not None:
            if v["first_seen"] >= day:
                nowe += 1
            else:
                if any(z["gid"] == v["key"] for z in znane):
                    continue                                   # ta sama oferta z kilku portali – raz
                znane.append(dict(gid=v["key"], adr=", ".join(x for x in (v.get("street"), v.get("district")) if x) or (v.get("title") or "")[:60],
                                  url=r["url"], od=v["first_seen"], area=v.get("area"), price=v.get("price")))
            continue
        if not r["details_ok"]:
            why = "brak szczegółów ogłoszenia"
        elif r["floor"] is not None and r["floor"] < c["pietro_min"]:
            why = "parter" if r["floor"] == 0 else "suterena"
        elif r["year"] is not None and r["year"] < c["rok_min"] or stary_bez_roku(r):
            why = f"budynek sprzed {c['rok_min']}"
        elif not r["area"] or r["area"] < c["metraz_min"]:
            why = f"poniżej {c['metraz_min']} m²"
        elif r["rooms"] is not None and r["rooms"] < 2:
            why = "kawalerka"
        elif not r["price"] or r["price"] > c["obserwuj_do_ceny"]:
            why = f"cena ponad {c['obserwuj_do_ceny'] // 1000}k"
        elif r["price"] / r["area"] > c["obserwuj_do_zl_m2"]:
            why = f"ponad {c['obserwuj_do_zl_m2']:,} zł/m²".replace(",", " ")
        elif not r["active"]:
            why = "ogłoszenie już zdjęte"
        else:
            why = "inne"
        odrz[why] = odrz.get(why, 0) + 1
    return dict(day=day, total=len(rows), nowe=nowe, znane=sorted(znane, key=lambda z: z["od"]),
                odrz=sorted(odrz.items(), key=lambda kv: -kv[1]))
