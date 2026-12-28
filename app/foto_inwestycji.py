"""Zdjęcie inwestycji deweloperskiej do kart lokali (lokale od deweloperów nie mają własnych zdjęć).

Źródło: obrazek podglądu strony inwestycji (`og:image` / `twitter:image`), a gdy go nie ma albo to logo – pierwsze
duże zdjęcie JPG/WebP ze strony. Wynik w tabeli `inv_foto`, sprawdzany ponownie co 30 dni. Ręczne nadpisanie:
config.json → inwestycje_info → <nazwa> → "foto": "<adres zdjęcia>" albo "" (bez zdjęcia).
Obrazki ładuje przeglądarka wprost ze strony dewelopera (referrerpolicy=no-referrer), skrypt pobiera tylko HTML.
"""
import datetime as dt
import html as htmllib
import re
import urllib.parse
import urllib.request

from dostepnosc import tls

UA = "MieszkaniaGdansk-monitor/1.0 (uzytek prywatny)"
ODSWIEZ_DNI = 30
LIMIT = 40                      # najwyżej tyle stron na jeden przebieg
ERRORS = []

_META = [r'<meta[^>]+property=["\']og:image(?::secure_url)?["\'][^>]*content=["\']([^"\']+)',
         r'<meta[^>]+content=["\']([^"\']+)["\'][^>]*property=["\']og:image["\']',
         r'<meta[^>]+name=["\']twitter:image["\'][^>]*content=["\']([^"\']+)']
_IMG = r'<img[^>]+(?:data-src|src)=["\']([^"\']+\.(?:jpe?g|webp)(?:\?[^"\']*)?)["\']'
_ZLE = re.compile(r"logo|icon|favicon|sprite|placeholder|avatar|mapk|banner-cookie", re.I)


def init_db(con):
    con.execute("CREATE TABLE IF NOT EXISTS inv_foto(investment TEXT PRIMARY KEY, strona TEXT, foto TEXT, sprawdzono TEXT)")


def wybierz(page_html, base):
    """Adres zdjęcia ze strony: og:image/twitter:image (bez logotypów), inaczej pierwsze zdjęcie JPG/WebP."""
    for pat in _META:
        m = re.search(pat, page_html, re.I)
        if m:
            u = urllib.parse.urljoin(base, htmllib.unescape(m.group(1)).strip())
            if not _ZLE.search(u):
                return u
    for m in re.finditer(_IMG, page_html, re.I):
        u = urllib.parse.urljoin(base, htmllib.unescape(m.group(1)).strip())
        if not _ZLE.search(u) and not re.search(r"-(\d{2,3})x(\d{2,3})\.", u):   # bez miniaturek 150x150 itp.
            return u
    return None


def _pobierz(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=20, context=tls()) as r:
        return r.read(800_000).decode("utf-8", "replace")


def odswiez(con, strony, today=None, limit=LIMIT):
    """strony: {inwestycja: adres strony}. Sprawdza nowe i starsze niż ODSWIEZ_DNI; błąd jednej strony nie przerywa."""
    init_db(con)
    ERRORS.clear()
    today = today or dt.date.today().isoformat()
    granica = (dt.date.fromisoformat(today) - dt.timedelta(days=ODSWIEZ_DNI)).isoformat()
    znane = {r[0]: (r[1], r[3]) for r in con.execute("SELECT investment, strona, foto, sprawdzono FROM inv_foto")}
    n = 0
    for inv, url in sorted(strony.items()):
        if not url or not url.startswith("http"):
            continue
        st = znane.get(inv)
        if st and st[0] == url and st[1] and st[1] >= granica:
            continue
        if n >= limit:
            break
        n += 1
        try:
            foto = wybierz(_pobierz(url), url)
        except Exception as e:  # noqa: BLE001
            ERRORS.append(f"zdjęcie inwestycji {inv}: {e}")
            foto = None
        con.execute("INSERT OR REPLACE INTO inv_foto VALUES(?,?,?,?)", (inv, url, foto, today))
    con.commit()


def mapa(con, cfg):
    """{inwestycja: adres zdjęcia}; ręczne "foto" z config.json ma pierwszeństwo ("" = bez zdjęcia)."""
    init_db(con)
    out = {r[0]: r[1] for r in con.execute("SELECT investment, foto FROM inv_foto") if r[1]}
    for inv, info in (cfg.get("inwestycje_info") or {}).items():
        if isinstance(info, dict) and "foto" in info:
            if info["foto"]:
                out[inv] = info["foto"]
            else:
                out.pop(inv, None)
    return out
