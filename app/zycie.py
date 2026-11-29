"""„Życie okolicy” – czy wokół mieszkania coś się dzieje (lokale, sklepy, park, kino…), na podstawie OpenStreetMap.

Dane: dane/poi_osm.json (pobierane z Overpass API, odświeżane co ok. 30 dni – patrz odswiez()).
Indeks = suma wag punktów w promieniu 1000 m, z wagą malejącą liniowo z odległością.
Kategorie (progi skalibrowane na Twoich przykładach – patrz PROGI):
  sypialnia  – nic się nie dzieje (np. Wieżycka-Folwark)          -> -8 pkt
  spokojnie  – podstawowe sklepy, mało życia                      -> -3 pkt
  żywo       – sporo lokali i usług w zasięgu spaceru (Morena)    -> +3 pkt
  tętniąco   – miejskie centrum dzielnicy (Zaspa, Przymorze K48)  -> +6 pkt
"""
import json
import math
import os
import subprocess
import time

APP = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(os.path.dirname(APP), "dane")
PLIK = os.path.join(DATA, "poi_osm.json")
R = 1000  # m – ok. 12–13 min spaceru

BBOX = "54.27,18.45,54.45,18.75"
QUERY = ('[out:json][timeout:240];('
         'nwr["amenity"~"^(restaurant|cafe|bar|pub|fast_food|ice_cream|cinema|theatre|library|marketplace|arts_centre|'
         'community_centre|biergarten|food_court)$"](' + BBOX + ');'
         'nwr["shop"](' + BBOX + ');'
         'nwr["leisure"~"^(park|fitness_centre|sports_centre|playground)$"](' + BBOX + '););out center tags;')
SERWERY = ["https://overpass-api.de/api/interpreter", "https://overpass.kumi.systems/api/interpreter",
           "https://overpass.private.coffee/api/interpreter"]

KAT = [("sypialnia", -8), ("spokojnie", -3), ("żywo", 3), ("tętniąco", 6)]
# kalibracja na Twoich przykładach (indeks, R=1000 m): Wieżycka-Folwark 22 (sypialnia), Niepołomicka 34, Srebrniki 37,
# Kusocińskiego 67, Rakoczego 17 108, K48 117, Zaspa 234 (tętniąco); kontrolnie Wrzeszcz/Długi Targ ok. 300+
PROGI = [25, 35, 100]   # Dualis (26) i Niepołomicka (34) – ten sam rejon, oba „spokojnie”; Srebrniki (37) już „żywo”

AMENITY_W = {"restaurant": 1.0, "cafe": 1.2, "bar": 1.2, "pub": 1.2, "biergarten": 1.2, "ice_cream": 0.8,
             "food_court": 1.5, "fast_food": 0.5, "cinema": 4, "theatre": 4, "arts_centre": 3, "library": 1.5,
             "community_centre": 1.5, "marketplace": 2}
SHOP_W = {"mall": 6, "department_store": 3, "supermarket": 1.5, "bakery": 0.6, "convenience": 0.4}
LEISURE_W = {"park": 3, "fitness_centre": 1, "sports_centre": 1, "playground": 0.3}

_POI = None


def odswiez(max_dni=30):
    """Pobiera punkty z Overpass, jeśli plik jest starszy niż max_dni (albo go nie ma). Błąd -> zostają stare dane."""
    if os.path.exists(PLIK) and time.time() - os.path.getmtime(PLIK) < max_dni * 86400:
        return True
    for u in SERWERY:
        try:
            out = subprocess.run(["curl", "-s", "-m", "280", "-A", "MieszkaniaGdansk-monitor/1.0 (uzytek prywatny)",
                                  "--data-urlencode", "data=" + QUERY, u], capture_output=True, text=True, timeout=300).stdout
            d = json.loads(out)
            if len(d.get("elements", [])) > 500:
                with open(PLIK, "w", encoding="utf-8") as f:
                    json.dump(d, f)
                global _POI
                _POI = None
                return True
        except Exception:  # noqa: BLE001
            pass
        time.sleep(5)
    return os.path.exists(PLIK)


def _waga(t):
    if t.get("amenity") in AMENITY_W:
        return AMENITY_W[t["amenity"]]
    if t.get("leisure") in LEISURE_W:
        return LEISURE_W[t["leisure"]]
    if "shop" in t:
        return SHOP_W.get(t["shop"], 0.4)
    return 0


def _poi():
    global _POI
    if _POI is None:
        _POI = []
        if os.path.exists(PLIK):
            with open(PLIK, encoding="utf-8") as f:
                for e in json.load(f).get("elements", []):
                    la = e.get("lat") or (e.get("center") or {}).get("lat")
                    lo = e.get("lon") or (e.get("center") or {}).get("lon")
                    w = _waga(e.get("tags", {}))
                    if la and lo and w:
                        _POI.append((la, lo, w, e.get("tags", {})))
    return _POI


def indeks(lat, lon):
    """Indeks życia okolicy + liczniki (lokale, sklepy, park w zasięgu)."""
    if lat is None or lon is None or not _poi():
        return None
    k = math.cos(math.radians(lat))
    s, lok, skl, park = 0.0, 0, 0, False
    for la, lo, w, t in _POI:
        dy = (la - lat) * 111195
        if abs(dy) > R:
            continue
        dx = (lo - lon) * 111195 * k
        d = math.hypot(dx, dy)
        if d > R:
            continue
        s += w * (1 - d / R * 0.7)          # bliżej = więcej (na granicy 30% wagi)
        if t.get("amenity") in ("restaurant", "cafe", "bar", "pub", "biergarten", "food_court", "ice_cream"):
            lok += 1
        elif "shop" in t:
            skl += 1
        if t.get("leisure") == "park" and d <= 500:
            park = True
    return dict(ind=round(s, 1), lokale=lok, sklepy=skl, park=park)


def ocena(lat, lon):
    """{'kat', 'pkt', 'ind', 'lokale', 'sklepy', 'park'} albo None, gdy brak danych."""
    x = indeks(lat, lon)
    if x is None:
        return None
    i = sum(1 for p in PROGI if x["ind"] >= p)
    x["kat"], x["pkt"] = KAT[i]
    return x
