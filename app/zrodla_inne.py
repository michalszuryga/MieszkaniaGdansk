#!/usr/bin/env python3
"""Per-flat offer data for 5 Gdańsk investments not covered by deweloperuch.pl.

Stdlib only. Usage:
    from sources_extra import fetch_all, ERRORS
    rows = fetch_all()

Each row: source, investment, developer, name, size (m²), rooms, floor (0 = parter),
price (zł), status ('available'|'reserved'|'sold'|None), url.

Primary source per investment = developer's own public website data (has rooms/floor/status).
Fallback = official dane.gov.pl price-transparency CSV (ustawa o jawności cen), used
automatically when the website source fails or returns nothing. `fetch_all_dane()` returns
the dane.gov.pl view on its own (handy for cross-checking).
"""
from __future__ import annotations

import csv
import html
import io
import json
import re
import sys
import time
import urllib.parse
import urllib.request

UA = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/130.0 Safari/537.36")
TIMEOUT = 60
DANE_API = "https://api.dane.gov.pl/1.4"
STALE_DAYS = 10  # warn when the newest dane.gov.pl resource is older than this

ERRORS: list[str] = []


# --------------------------------------------------------------------------- helpers
def _get(url, data=None, headers=None) -> str:
    h = {"User-Agent": UA, "Accept-Language": "pl,en;q=0.8"}
    if headers:
        h.update(headers)
    body = None
    if data is not None:
        body = urllib.parse.urlencode(data, doseq=True).encode()
        h.setdefault("Content-Type", "application/x-www-form-urlencoded; charset=UTF-8")
    req = urllib.request.Request(url, data=body, headers=h)
    with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
        return r.read().decode("utf-8-sig", "replace")


def _get_json(url, data=None, headers=None):
    hh = {"Accept": "application/json, text/javascript, */*; q=0.01"}
    if headers:
        hh.update(headers)
    return json.loads(_get(url, data, hh))


def _num(s):
    """'1 354 392 zł' / '680448,60' / '13871.90' / 46.67 -> float, or None."""
    if s is None:
        return None
    if isinstance(s, (int, float)):
        return float(s)
    s = html.unescape(str(s)).replace("\xa0", "").replace(" ", "")
    s = re.sub(r"(zł|PLN|m2|m²)", "", s, flags=re.I).replace(",", ".")
    m = re.search(r"-?\d+(?:\.\d+)?", s)
    return float(m.group(0)) if m else None


def _int(s):
    v = _num(s)
    return int(round(v)) if v is not None else None


def _text(fragment: str) -> str:
    fragment = re.sub(r"<br\s*/?>", " ", fragment or "")
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", fragment))).strip()


def _row(source, investment, developer, name, size, rooms, floor, price, status, url):
    return dict(source=source, investment=investment, developer=developer, name=str(name),
                size=round(float(size), 2) if size else None, rooms=rooms, floor=floor,
                price=price, status=status, url=url)


def _floor_from_name(name):
    """'C.1.1' / 'A.2.3' -> middle part is the floor (Allcon, Elfeko naming)."""
    m = re.fullmatch(r"[A-Za-z]+\.(\d+)\.\d+[A-Za-z]?", name.strip())
    return int(m.group(1)) if m else None


# --------------------------------------------------------------------------- dane.gov.pl
def dane_latest_resource(institution_id, title_keywords, default_dataset):
    """Newest resource (one CSV is published per day) among the institution's datasets whose
    title contains all keywords. Datasets are often per-year ("... w 2026 r."), so we discover
    them via /institutions/{id}/datasets instead of trusting a hard-coded id.
    Returns dict(created, data_date, download_url, dataset_id, title)."""
    ds_ids = []
    try:
        j = _get_json(f"{DANE_API}/institutions/{institution_id}/datasets?sort=-created&per_page=50")
        for d in j.get("data", []):
            t = d["attributes"].get("title", "").lower()
            if all(k.lower() in t for k in title_keywords):
                ds_ids.append(str(d["id"]))
    except Exception as e:  # noqa: BLE001
        ERRORS.append(f"dane.gov.pl institution {institution_id} lookup failed: {e}")
    if str(default_dataset) not in ds_ids:
        ds_ids.append(str(default_dataset))
    best = None
    for ds in ds_ids:
        j = _get_json(f"{DANE_API}/datasets/{ds}/resources?sort=-created&per_page=1")
        if not j.get("data"):
            continue
        a = j["data"][0]["attributes"]
        cand = dict(created=a["created"], data_date=a.get("data_date"),
                    download_url=a["download_url"], dataset_id=ds, title=a.get("title"))
        if best is None or cand["created"] > best["created"]:
            best = cand
    if best is None:
        raise RuntimeError(f"no dane.gov.pl resources for institution {institution_id}")
    try:
        import datetime as dt
        age = (dt.date.today() - dt.date.fromisoformat(best["created"][:10])).days
        if age > STALE_DAYS:
            ERRORS.append(f"warning: newest dane.gov.pl resource for dataset {best['dataset_id']} "
                          f"is {age} days old ({best['title']})")
    except ValueError:
        pass
    return best


def _find_col(headers, pred):
    for i, h in enumerate(headers):
        if pred(h.strip()):
            return i
    return None


def parse_dane_csv(text):
    """Parse any of the developer CSV dialects (comma/semicolon, standard 57-col schema,
    Elfeko's simplified schema, Bravo's price-history file). Returns latest record per flat:
    dict(name, type, street, ppm, price, size, rooms, floor, date)."""
    first = text.split("\n", 1)[0]
    delim = ";" if first.count(";") > first.count(",") else ","
    rows = list(csv.reader(io.StringIO(text), delimiter=delim))
    if not rows:
        return []
    H = [h.strip() for h in rows[0]]
    low = [h.lower() for h in H]

    def col(pred):
        return _find_col(low, pred)

    c_name = col(lambda h: ("nadany przez" in h and "lokal" in h) or h == "numer" or h.startswith("identyfikator lokalu mieszkalnego"))
    c_type = col(lambda h: h.startswith("rodzaj nieruchomości") or h == "typ")
    c_street = col(lambda h: h.startswith("ulica lokalizacji przedsięwzięcia"))
    c_ppm = col(lambda h: re.match(r"cena (1 )?m ?2|cena/m2|cena za m2", h) and "obowiązuje" not in h)
    c_price = col(lambda h: ("iloczyn" in h and h.startswith("cena")) or h.startswith("cena od pow")
                  or h.startswith("cena lokalu mieszkalnego"))   # schema from 2026-11 (48 cols)
    c_area = col(lambda h: h.startswith("pow. użytkowa") or h.startswith("powierzchnia użytkowa"))
    c_rooms = col(lambda h: h == "liczba pokoi")
    c_floor = col(lambda h: h == "piętro")
    if c_name is None or c_price is None:
        raise ValueError(f"unrecognised dane.gov.pl CSV header: {H[:5]}...")
    c_date = c_price + 1 if c_price + 1 < len(H) and ("data" in low[c_price + 1] or "obowiązuje" in low[c_price + 1]) else None

    def g(r, c):
        return r[c].strip() if c is not None and c < len(r) else ""

    latest = {}
    for r in rows[1:]:
        name = re.sub(r"_[0-9a-fA-F]{8}-[0-9a-fA-F-]{27}$", "", g(r, c_name))   # Bravo appends a UUID since 2026-11
        if not name or name.upper() == "X":
            continue
        price = _num(g(r, c_price))
        ppm = _num(g(r, c_ppm))
        area = _num(g(r, c_area))
        if area is None and price and ppm:
            area = price / ppm
        rec = dict(name=name, type=g(r, c_type), street=g(r, c_street), ppm=ppm,
                   price=int(round(price)) if price else None, size=area,
                   rooms=_int(g(r, c_rooms)) if g(r, c_rooms).upper() != "X" else None,
                   floor=_int(g(r, c_floor)) if g(r, c_floor) not in ("", "X", "x") else None,
                   date=g(r, c_date))
        prev = latest.get(name)
        if prev is None or rec["date"] >= prev["date"]:   # history files: keep newest price
            latest[name] = rec
    return list(latest.values())


def _dane_rows(investment, developer, inst, kws, ds, page_url, keep, floor_from_name=False):
    res = dane_latest_resource(inst, kws, ds)
    recs = parse_dane_csv(_get(res["download_url"]))
    out = []
    for r in recs:
        if "mieszk" not in r["type"].lower() or not keep(r):
            continue
        floor = r["floor"]
        if floor is None and floor_from_name:
            floor = _floor_from_name(r["name"])
        out.append(_row(f"dane.gov.pl:{res['dataset_id']}@{res['data_date']}", investment, developer,
                        r["name"], r["size"], r["rooms"], floor, r["price"], None, page_url))
    return out


# --------------------------------------------------------------------------- 1. Quercus C (Bravo)
QUERCUS = ("Quercus bud. C", "Bravo Developer")
QUERCUS_PAGE = "https://bravodeveloper.pl/inwestycja/quercus/"


def quercus_web():
    """Same XHR the Quercus page fires on load (WordPress admin-ajax, action=get_nieruchomosci).
    Lists only flats on offer: available + reserved."""
    j = _get_json("https://bravodeveloper.pl/wp-admin/admin-ajax.php",
                  data={"invest_flat[]": "Quercus", "action": "get_nieruchomosci"},
                  headers={"X-Requested-With": "XMLHttpRequest", "Referer": QUERCUS_PAGE,
                           "Origin": "https://bravodeveloper.pl"})

    def attr(h):
        m = re.search(r'name="([^"]*)"', h or "")
        return html.unescape(m.group(1)) if m else None

    st = {"dostepne": "available", "rezerwacja": "reserved", "zarezerwowane": "reserved",
          "sprzedane": "sold"}
    out = []
    for x in j.get("data", []):
        name = _text(x.get("numer"))
        if not name.startswith("C."):
            continue
        link = re.search(r'href="([^"]+)"', x.get("link") or "")
        out.append(_row("bravodeveloper.pl", *QUERCUS, name, _num(attr(x.get("metraz"))),
                        _int(attr(x.get("pokoje"))), _int(attr(x.get("pietro"))),
                        _int(attr(x.get("cena"))), st.get((attr(x.get("status")) or "").lower()),
                        link.group(1) if link else QUERCUS_PAGE))
    return out


def quercus_dane():
    return _dane_rows(*QUERCUS, 1619, ["Quercus"], 5598, QUERCUS_PAGE,
                      keep=lambda r: r["name"].startswith("C."))


# --------------------------------------------------------------------------- 2+3. Allcon
ALLCON_API = "https://panel.allcon.pl/api/v1/investment/{slug}/local"


def _allcon_pages(slug, extra=""):
    page = 1
    while True:
        j = _get_json(ALLCON_API.format(slug=slug) + f"?per_page=100&page={page}{extra}",
                      headers={"Referer": f"https://www.allcon.pl/{slug}/oferta",
                               "Origin": "https://www.allcon.pl"})
        yield from j.get("data", [])
        if page >= int((j.get("meta") or {}).get("last_page") or 1):
            return
        page += 1


def _allcon_web(slug, investment, building=None):
    """Public JSON behind allcon.pl/<slug>/oferta (panel.allcon.pl CMS backend, no auth, no
    robots.txt there). Lists flats on offer only (free + reserved; sold ones disappear)."""
    st = {"dostępny": "available", "wolny": "available", "rezerwacja": "reserved",
          "zarezerwowany": "reserved", "sprzedany": "sold"}
    # The per-record "status" label is unreliable (a reserved flat still says "Dostępny"),
    # but the server-side status filter is correct -> ask for the reserved set separately.
    try:
        reserved = {x["number"] for x in _allcon_pages(slug, "&filter%5Bstatus%5D=Rezerwacja")}
    except Exception as e:  # noqa: BLE001
        ERRORS.append(f"{investment}: allcon reserved-filter query failed: {e}")
        reserved = set()
    out = []
    seen = set()
    for x in _allcon_pages(slug):
        lt = x.get("local_type") or {}
        if lt.get("is_commercial") or lt.get("is_non_residential") or "mieszk" not in (lt.get("name") or "").lower():
            continue
        if building and x.get("building_name") != building:
            continue
        if x["number"] in seen:
            continue
        seen.add(x["number"])
        status = "reserved" if x["number"] in reserved else st.get((x.get("status") or "").lower())
        p = (x.get("prices") or {}).get("price")   # current (promo) gross price
        out.append(_row("allcon.pl", investment, "Allcon Osiedla", x["number"], x.get("area"),
                        x.get("rooms"), _int(x.get("floor")), _int(p), status,
                        f"https://www.allcon.pl/{slug}/oferta/{urllib.parse.quote(str(x.get('slug') or x['number']))}"))
    return out


def linea_web():
    return _allcon_web("linea", "Linea bud. A", building="A")


def linea_dane():
    return _dane_rows("Linea bud. A", "Allcon Osiedla", 648, ["Allcon Osiedla 4"], 28171,
                      "https://www.allcon.pl/linea/oferta",
                      keep=lambda r: "kiedrowskiego" in r["street"].lower() and r["name"].startswith("A."),
                      floor_from_name=True)


def puenta_morena_web():
    return _allcon_web("puenta-morena", "Puenta Morena")


def puenta_morena_dane():
    return _dane_rows("Puenta Morena", "Allcon Osiedla", 574, ["Allcon Osiedla"], 27693,
                      "https://www.allcon.pl/puenta-morena/oferta",
                      keep=lambda r: "morenowe" in r["street"].lower(), floor_from_name=True)


# --------------------------------------------------------------------------- 4. K48 (Elfeko)
K48 = ("K48", "Elfeko Invest")
K48_PAGE = "https://elfekoinvest.pl/k48-ul-kolobrzeska/"


def k48_web():
    """Data behind the 'Znajdź mieszkanie' floor-plan widget (Point View WP plugin, project 3).
    Public WP REST route; includes sold flats too."""
    j = _get_json("https://elfekoinvest.pl/wp-json/pv/v1/shortcode/3", headers={"Referer": K48_PAGE})
    fn = {f["id"]: (f.get("config") or {}).get("name") for f in j.get("fields", [])}
    st = {"available": "available", "reserved": "reserved", "sold": "sold"}
    out = []
    for sec in j.get("sections", []):
        for d in sec.get("data", []):
            e = {fn.get(en["field_id"]): en.get("value") for en in d.get("entries", [])}
            name = str(e.get("Nr lokalu") or "").strip()
            if not name:
                continue
            fl = e.get("Piętro")
            out.append(_row("elfekoinvest.pl", *K48, name, _num(e.get("Powierzchnia")),
                            _int(e.get("Liczba pokoi")),
                            _int(fl) if fl not in (None, "") else _floor_from_name(name),
                            _int(e.get("Cena brutto")), st.get(d.get("status")),
                            K48_PAGE + "#mieszkanie"))
    return out


def k48_dane():
    return _dane_rows(*K48, 2220, ["KOŁOBRZESKA"], 22475, K48_PAGE + "#mieszkanie",
                      keep=lambda r: True, floor_from_name=True)


# --------------------------------------------------------------------------- 5. Madalińskiego (5W)
MAD = ("Madalińskiego", "5W Sp. z o.o.")
MAD_PAGE = "https://madalinskiego.pl/"


def madalinskiego_web():
    """Flat cards (JetEngine listing) rendered server-side on the home page. Includes sold
    flats (without price)."""
    s = _get(MAD_PAGE)
    st = {"dostępne": "available", "zarezerwowane": "reserved", "sprzedane": "sold"}
    seen = {}
    for chunk in s.split('class="jet-listing-grid__item')[1:]:
        heads = [_text(h) for h in re.findall(r"<h2[^>]*>(.*?)</h2>", chunk, flags=re.S)]
        if not any(h.lower().startswith("piętro") for h in heads):
            continue
        name = next((h for h in heads if re.fullmatch(r"M\d+[A-Za-z]?", h)), None)
        if not name or name in seen:
            continue
        floor = rooms = size = price = status = None
        for h in heads:
            hl = h.lower()
            if hl.startswith("piętro"):
                v = h.split(":", 1)[-1].strip()
                floor = 0 if "parter" in v.lower() else _int(v)
            elif hl.startswith("pokoje"):
                rooms = _int(h.split(":", 1)[-1])
            elif re.fullmatch(r"[\d\s,.]+ m ?2?", h):
                size = _num(h.replace("m2", "").replace("m", ""))
            elif "brutto" in hl:
                price = _int(h.split(":", 1)[-1])
            elif hl in st:
                status = st[hl]
        if size is None:
            continue
        # Deweloper nie ma podstron lokali (tylko karty PDF) – linkujemy do strony z listą mieszkań.
        seen[name] = _row("madalinskiego.pl", *MAD, name, size, rooms, floor, price, status, MAD_PAGE)
    return list(seen.values())


def madalinskiego_dane():
    return _dane_rows(*MAD, 6476, ["5W"], 28882, MAD_PAGE, keep=lambda r: True)


# --------------------------------------------------------------------------- 6. Murapol Stoczniova (apartamenty inwestycyjne)
MUR_LIST = "https://murapol.pl/en/offer/gdansk/investment-apartments?listType=apartments&toInvestment=off&page={page}"


def stoczniova_web():
    """Publiczna lista apartamentów inwestycyjnych Murapolu w Gdańsku (strony z kartami lokali).
    Ceny na liście: zł/m² brutto (z 23% VAT); przy promocji ostatnia wartość to cena promocyjna."""
    st = {"available": "available", "dostępny": "available", "reserved": "reserved",
          "zarezerwowany": "reserved", "sold": "sold", "sprzedany": "sold"}
    out, seen = [], set()
    for page in range(1, 80):
        s = _get(MUR_LIST.format(page=page))
        cards = re.split(r'class="investments-apartments-card-premium ', s)[1:]
        if not cards:
            break
        new = 0
        for c in cards:
            status = st.get(c.split('"')[0].split()[-1].lower())
            body = c[:9000]
            txt = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", re.sub(r"<script.*?</script>", "", body, flags=re.S))))
            m = re.search(r"\b([23])\.([A-Z])\.(\d+)\.(\d+)\b", txt)
            if not m or "Stoczniova" not in txt:
                continue
            name = m.group(0)
            if name in seen:
                continue
            seen.add(name)
            new += 1
            size = _num((re.search(r"Size ([\d,\.]+) m", txt) or [None, None])[1])
            fl = re.search(r"Floor (\d+)", txt)
            rooms = re.search(r"(\d+) room", txt)
            before_low = txt.split("The lowest price")[0]
            ppm = [float(x.replace(",", "")) for x in re.findall(r"([\d,]+\.\d\d) PLN/m", before_low)]  # format 15,460.00
            price = int(round(ppm[-1] * size)) if ppm and size else None
            slug = name.lower().replace(".", "-")
            out.append(_row("murapol.pl", f"Murapol Stoczniova bud. {m.group(1)}", "Murapol", name, size,
                            _int(rooms.group(1)) if rooms else None,
                            int(fl.group(1)) if fl else (0 if "Ground" in txt else None), price, status,
                            f"https://murapol.pl/oferta/gdansk/murapol-stoczniova/{slug}"))
        if new == 0:
            break
        time.sleep(1)
    return out


# --------------------------------------------------------------------------- 7. CG01 (Invest Komfort, Cygańska Góra, Suchanino)
CG01 = ("CG01", "Invest Komfort")
CG01_PAGE = "https://investkomfort.pl/pl"


def cg01_dane():
    """Oficjalny cennik dewelopera w dane.gov.pl (CSV bez kolumny metrażu: metraż = cena / cena za m²).
    Identyfikatory 'CYGA_ADE_E.4.7': budynek E, poziom 4 (1 = parter, więc piętro 3), lokal 7.
    Liczba pokoi nie jest publikowana – szacunek z metrażu."""
    res = dane_latest_resource(571, ["Invest Komfort"], 14039)
    out = []
    for r in parse_dane_csv(_get(res["download_url"])):
        if not r["name"].startswith("CYGA_") or "mieszk" not in r["type"].lower():
            continue
        name = r["name"].split("_")[-1]
        m = re.fullmatch(r"[A-Z]\d?\.(\d+)\.\d+", name)
        floor = int(m.group(1)) - 1 if m else None
        a = r["size"] or 0
        rooms = 1 if a < 35 else 2 if a < 52 else 3 if a < 70 else 4
        out.append(_row(f"dane.gov.pl:{res['dataset_id']}@{res['data_date']}", *CG01, name, r["size"], rooms,
                        floor, r["price"], None, CG01_PAGE))
    return out


# --------------------------------------------------------------------------- orchestration
# Allcon: www.allcon.pl blokuje /api/ w robots.txt, więc nie korzystamy z ich API (panel.allcon.pl),
# tylko z oficjalnych plików dane.gov.pl (cena + metraż; piętro z numeru lokalu, bez statusu).
SOURCES = [
    ("Quercus bud. C", quercus_web, quercus_dane),
    ("Linea bud. A", None, linea_dane),
    ("Puenta Morena", None, puenta_morena_dane),
    ("K48", k48_web, k48_dane),
    ("Madalińskiego", madalinskiego_web, madalinskiego_dane),
    ("Murapol Stoczniova", stoczniova_web, None),   # apartamenty inwestycyjne – nie ma ich w dane.gov.pl
    ("CG01", None, cg01_dane),
]


def _safe(label, fn):
    try:
        rows = fn()
        if not rows:
            ERRORS.append(f"{label}: {fn.__name__} returned no flats (format change?)")
        return rows
    except Exception as e:  # noqa: BLE001
        ERRORS.append(f"{label}: {fn.__name__} failed: {type(e).__name__}: {e}")
        return []


def fetch_all(use_dane_fallback: bool = True) -> list[dict]:
    """Website source per investment; dane.gov.pl CSV if the website gives nothing."""
    out = []
    for label, web, dane in SOURCES:
        rows = _safe(label, web) if web else []
        zapas = False
        if not rows and dane and (use_dane_fallback or not web):
            rows = _safe(label, dane)
            # dane.gov.pl jako ZAPAS za stronę dewelopera: zawiera też sprzedane lokale (bez statusu) i inaczej
            # zapisane numery – wolno nim tylko zaktualizować ceny znanych lokali (patrz monitor.store/collect)
            zapas = web is not None
        for r in rows:
            r["zapas"] = zapas
            # Stały klucz źródła dla bazy aplikacji (adres pliku dane.gov.pl zmienia się codziennie).
            r["origin"] = r["source"]
            r["source"] = "inne"
        out.extend(rows)
        # Łączna liczba lokali: K48 i Madalińskiego podają też sprzedane; Quercus – historia cen
        # w dane.gov.pl obejmuje wszystkie lokale budynku C. Allcon (dane.gov.pl) – tylko oferta.
        if label in ("K48", "Madalińskiego") and rows and any(r["status"] == "sold" for r in rows):
            TOTALS[label] = len(rows)
        elif label == "Quercus bud. C":
            try:
                TOTALS[label] = len({r["name"] for r in quercus_dane()})
            except Exception as e:  # noqa: BLE001
                ERRORS.append(f"{label}: liczba lokali z dane.gov.pl: {e}")
    return out


TOTALS = {}


def fetch_all_dane() -> list[dict]:
    """Only the official dane.gov.pl data (price + area; no status, rooms/floor where missing)."""
    out = []
    for label, _web, dane in SOURCES:
        out.extend(_safe(label, dane))
    return out


def _report(rows, title):
    print(f"=== {title}: {len(rows)} flats")
    for label, *_ in SOURCES:
        sub = [r for r in rows if r["investment"] == label]
        srcs = sorted({r["source"] for r in sub})
        stat = {}
        for r in sub:
            stat[r["status"]] = stat.get(r["status"], 0) + 1
        print(f"\n{label}: {len(sub)} flats, source={srcs}, status={stat}")
        for r in sub[:3]:
            print("   ", json.dumps(r, ensure_ascii=False))


if __name__ == "__main__":
    rows = fetch_all()
    _report(rows, "fetch_all() [website, dane.gov.pl fallback]")
    if "--dane" in sys.argv:
        print()
        _report(fetch_all_dane(), "fetch_all_dane()")
    if ERRORS:
        print("\nERRORS:")
        for e in ERRORS:
            print(" -", e)
