"""Wymiana plików z Supabase Storage (bucket „mieszkania”), sama biblioteka standardowa.

Zmienne środowiskowe: SUPABASE_URL, SUPABASE_SECRET_KEY (klucz sekretny / service role – tylko GitHub Actions
i lokalny plik .env, nigdy w przeglądarce).

  db/…   – stan skryptu (baza SQLite, punkty OSM, oceny Claude, dziennik zmian); czyta i zapisuje tylko skrypt
  web/…  – dane raportu dla strony; czytać mogą zalogowani członkowie (polityka w db/supabase.sql)

Ręcznie (np. zadanie ocen Claude na Macu):
  python3 -I app/chmura.py pobierz db/mieszkania.db dane/mieszkania.db
  python3 -I app/chmura.py wyslij dane/oceny_claude.json db/oceny_claude.json
"""
import json
import os
import sys
import urllib.error
import urllib.request

BUCKET = "mieszkania"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "dane")

# pliki stanu skryptu: (nazwa w Storage, plik lokalny w dane/)
STAN = [("db/mieszkania.db", "mieszkania.db"), ("db/poi_osm.json", "poi_osm.json"),
        ("db/oceny_claude.json", "oceny_claude.json"), ("db/zmiany.md", "zmiany.md"),
        ("db/wyslane_mailem.json", "wyslane_mailem.json")]


def zaladuj_env():
    """Dopisuje do otoczenia zmienne z pliku .env w katalogu projektu (laptop domowy / Mac); otoczenie ma pierwszeństwo."""
    p = os.path.join(ROOT, ".env")
    if os.path.exists(p):
        for line in open(p, encoding="utf-8"):
            if "=" in line and not line.lstrip().startswith("#"):
                k, v = line.strip().split("=", 1)
                os.environ.setdefault(k.strip(), v.strip().strip('"'))


def _env():
    zaladuj_env()
    url, key = os.environ.get("SUPABASE_URL", "").rstrip("/"), os.environ.get("SUPABASE_SECRET_KEY", "")
    if not url or not key:
        raise SystemExit("Brak SUPABASE_URL / SUPABASE_SECRET_KEY")
    return url, key


def wlaczona():
    return bool(os.environ.get("SUPABASE_URL") and os.environ.get("SUPABASE_SECRET_KEY"))


def _req(method, name, body=None, ctype=None):
    url, key = _env()
    r = urllib.request.Request(f"{url}/storage/v1/object/{BUCKET}/{name}", data=body, method=method,
                               headers={"apikey": key, "Authorization": f"Bearer {key}"})
    if body is not None:
        r.add_header("Content-Type", ctype or "application/octet-stream")
        r.add_header("x-upsert", "true")
        r.add_header("Cache-Control", "no-cache")
    return urllib.request.urlopen(r, timeout=120)


def pobierz(name, path):
    """Zwraca True, gdy plik był w Storage; brak pliku (pierwsze uruchomienie) to nie błąd."""
    try:
        with _req("GET", name) as r:
            data = r.read()
    except urllib.error.HTTPError as e:
        if e.code in (400, 404):
            return False
        raise
    os.makedirs(os.path.dirname(path), exist_ok=True)
    # zapis przez plik tymczasowy + os.replace: proces, który ma otwarty stary plik (np. bazę SQLite), nigdy nie
    # zobaczy pliku w połowie zapisu (2026-12-19: „database disk image is malformed” przy dwóch przebiegach naraz)
    tmp = f"{path}.pobieranie-{os.getpid()}"
    with open(tmp, "wb") as f:
        f.write(data)
    os.replace(tmp, path)
    return True


def wyslij(path, name, ctype=None):
    if not os.path.exists(path):
        return False
    if ctype is None:
        ctype = {".json": "application/json", ".md": "text/markdown; charset=utf-8"}.get(
            os.path.splitext(path)[1], "application/octet-stream")
    with open(path, "rb") as f:
        _req("POST", name, f.read(), ctype).close()
    return True


def pobierz_stan():
    for name, fn in STAN:
        print(("pobrano " if pobierz(name, os.path.join(DATA, fn)) else "brak w chmurze: ") + name)


KOPIE = "db/kopie/"
KOPIE_ZOSTAW = 14


def _json_req(method, path, payload):
    url, key = _env()
    r = urllib.request.Request(f"{url}/storage/v1/{path}", data=json.dumps(payload).encode(), method=method,
                               headers={"apikey": key, "Authorization": f"Bearer {key}", "Content-Type": "application/json"})
    with urllib.request.urlopen(r, timeout=60) as resp:
        return json.loads(resp.read() or b"null")


def kopia_bazy():
    """Kopia dzienna db/kopie/mieszkania-RRRR-MM-DD.db (raz dziennie) i usunięcie kopii starszych niż ostatnie 14."""
    import datetime as dt
    p = os.path.join(DATA, "mieszkania.db")
    if not os.path.exists(p):
        return
    nazwa = f"{KOPIE}mieszkania-{dt.date.today().isoformat()}.db"
    pliki = sorted(o["name"] for o in _json_req("POST", f"object/list/{BUCKET}", {"prefix": KOPIE, "limit": 1000})
                   if o.get("name", "").startswith("mieszkania-"))
    if nazwa[len(KOPIE):] not in pliki:          # pierwsza wersja dnia – późniejsze przebiegi jej nie nadpisują
        wyslij(p, nazwa)
        pliki.append(nazwa[len(KOPIE):])
        print("kopia bazy: " + nazwa)
    stare = sorted(pliki)[:-KOPIE_ZOSTAW]
    if stare:
        _json_req("DELETE", f"object/{BUCKET}", {"prefixes": [KOPIE + n for n in stare]})


def wyslij_stan():
    for name, fn in STAN:
        if wyslij(os.path.join(DATA, fn), name):
            print("wysłano " + name)
    try:
        kopia_bazy()
    except Exception as e:  # noqa: BLE001 – kopia nie może zepsuć przebiegu
        print("kopia bazy nie wyszła:", e)


def wyslij_dane_raportu(data):
    p = os.path.join(DATA, "raport.json")
    with open(p, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, separators=(",", ":"))
    wyslij(p, "web/raport.json")
    wyslij(os.path.join(DATA, "do_oceny.json"), "db/do_oceny.json")


if __name__ == "__main__":
    zaladuj_env()
    a = sys.argv[1:]
    if a[:1] == ["pobierz"] and len(a) == 3:
        print("ok" if pobierz(a[1], a[2]) else "brak pliku")
    elif a[:1] == ["wyslij"] and len(a) == 3:
        print("ok" if wyslij(a[1], a[2]) else "brak pliku lokalnie")
    elif a == ["pobierz-stan"]:
        pobierz_stan()
    elif a == ["wyslij-stan"]:
        wyslij_stan()
    else:
        print(__doc__)
