"""Źródło: deweloperuch.pl – pełna lista lokali inwestycji z historią cen ofertowych."""
import json
import re
import time
import urllib.request

BASE = "https://deweloperuch.pl/ceny-ofertowe/gdansk/deweloperzy/"
UA = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/130.0 Safari/537.36")


def _fetch(url, tries=3):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    for attempt in range(tries):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return r.read().decode("utf-8", "replace")
        except OSError:
            if attempt == tries - 1:
                raise
            time.sleep(10 * (attempt + 1))   # chwilowe zerwanie połączenia – spróbuj ponownie


def _sales(html):
    chunks = re.findall(r'self\.__next_f\.push\(\[1,"(.*?)"\]\)', html, flags=re.S)
    payload = "".join(json.loads('"' + c + '"') for c in chunks)
    dec = json.JSONDecoder()
    seen = {}
    for m in re.finditer(r'\{"sale_id":', payload):
        try:
            o, _ = dec.raw_decode(payload[m.start():])
        except ValueError:
            continue
        seen[str(o["sale_id"])] = o
    return list(seen.values())


# investment -> (dostępne, łącznie) z nagłówka strony „Dostępne X z Y”; Y = wszystkie lokale,
# które deweloper wystawił w tej inwestycji (także już sprzedane).
META = {}


def fetch(investment, slug):
    """Zwraca listę lokali (aktywnych) z historią cen: [{..., 'history': [(data, cena), ...]}]."""
    page = _fetch(BASE + slug)
    plain = re.sub(r"<[^>]+>", " ", re.sub(r"<script.*?</script>", "", page, flags=re.S))
    m = re.search(r"Dostępne\s+(\d+)\s+z\s+(\d+)", re.sub(r"\s+", " ", plain))
    if m:
        META[investment] = (int(m.group(1)), int(m.group(2)))
    sales = _sales(page)
    if not sales:
        raise RuntimeError("brak danych o lokalach na stronie (zmiana formatu?)")
    out = []
    for o in sales:
        if o.get("status") != "active":
            continue
        try:
            size = float(o.get("size") or 0)
            price = int(float(o.get("amount") or 0))
        except ValueError:
            continue
        floor = str(o.get("floor") or "").strip()
        hist = [(e[0], int(e[1])) for e in o.get("ev", []) if len(e) > 1 and e[1]]
        out.append(dict(
            source="deweloperuch", investment=investment, developer=slug.split("/")[0],
            name=o["name"], size=size, rooms=None,
            floor=int(floor) if floor.lstrip("-").isdigit() else None,
            price=price or None, status="available",
            url=f"{BASE}{slug}#lokal-{o['name']}", history=hist,
        ))
    return out
