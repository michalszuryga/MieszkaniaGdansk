"""Sprawdza wynik kroku z Claude w GitHub Actions, zanim cokolwiek trafi do chmury.

Claude czyta treść ogłoszeń z internetu, więc jego wynik traktujemy jak dane z zewnątrz:
- nowe/zmienione oceny tylko dla kluczy z dane/do_oceny.json,
- werdykt z trzech dozwolonych, opcjonalna ocena prywatności parteru („parter”) z trzech dozwolonych, tekst do 700 znaków, daty w formacie RRRR-MM-DD,
- wcześniejsze oceny bez zmian.

Użycie: python3 -I app/sprawdz_oceny.py dane/do_oceny.json <oceny_przed.json> dane/oceny_claude.json
Kod wyjścia 0 = w porządku, 1 = odrzucone (powód na stderr).
"""
import json
import re
import sys

WERDYKTY = {"warte obejrzenia", "do rozważenia", "odpuść"}
PARTER = {"prywatny", "widoczny", "nie wiadomo"}
MAX_TEKST = 700
DATA = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def sprawdz(do_oceny, przed, po):
    """Zwraca listę problemów (pusta = OK)."""
    bledy = []
    if not isinstance(po, dict) or not isinstance(po.get("oceny"), list):
        return ["brak listy „oceny”"]
    if set(po) - {"data", "oceny"}:
        bledy.append(f"nieznane pola: {sorted(set(po) - {'data', 'oceny'})}")
    dozwolone = {o.get("key") for o in (do_oceny or {}).get("ogloszenia", [])}
    stare = {o.get("key"): o for o in (przed or {}).get("oceny", []) if isinstance(o, dict)}
    for o in po["oceny"]:
        if not isinstance(o, dict) or set(o) - {"key", "data", "werdykt", "tekst", "parter"}:
            bledy.append(f"zły wpis: {str(o)[:80]}")
            continue
        k = o.get("key")
        if stare.get(k) == o:
            continue                                   # niezmieniona wcześniejsza ocena
        if k not in dozwolone:
            bledy.append(f"ocena spoza listy do oceny: {str(k)[:60]}")
        if o.get("werdykt") not in WERDYKTY:
            bledy.append(f"{k}: werdykt {str(o.get('werdykt'))[:30]!r}")
        if "parter" in o and o["parter"] not in PARTER:
            bledy.append(f"{k}: parter {str(o.get('parter'))[:30]!r}")
        if not isinstance(o.get("tekst"), str) or len(o["tekst"]) > MAX_TEKST:
            bledy.append(f"{k}: tekst pusty albo dłuższy niż {MAX_TEKST} znaków")
        if not DATA.match(str(o.get("data", ""))):
            bledy.append(f"{k}: zła data")
    znikniete = set(stare) - {o.get("key") for o in po["oceny"] if isinstance(o, dict)}
    if znikniete:
        bledy.append(f"usunięte wcześniejsze oceny: {len(znikniete)}")
    return bledy


def _wczytaj(p):
    try:
        with open(p, encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return None


if __name__ == "__main__":
    try:
        bl = sprawdz(_wczytaj(sys.argv[1]), _wczytaj(sys.argv[2]), _wczytaj(sys.argv[3]))
    except (ValueError, OSError) as e:
        bl = [f"nie da się wczytać: {e}"]
    for b in bl:
        print(b, file=sys.stderr)
    sys.exit(1 if bl else 0)
