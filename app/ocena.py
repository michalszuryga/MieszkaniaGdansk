"""Wspólna ocena 0–100, koszt całkowity i rata – dla mieszkań od deweloperów i z rynku wtórnego."""
import datetime as dt
import math
import re

# Stacje z rzadkimi pociągami regionalnymi (linia do Tczewa) – nie liczą się jako dobra komunikacja.
RZADKIE_STACJE = {"Gdańsk Lipce", "Gdańsk Orunia", "Leźno"}


def dist_m(a, b):
    la1, lo1 = map(math.radians, a)
    la2, lo2 = map(math.radians, b)
    return 6371000 * math.hypot((lo2 - lo1) * math.cos((la1 + la2) / 2), la2 - la1)


PIESZO_M_MIN = 80          # ok. 4,8 km/h
OBJAZD = 1.3               # szacunek drogi pieszej z linii prostej, gdy nie ma policzonej trasy


class Walker:
    """Prawdziwa droga piesza z OpenStreetMap (routing.openstreetmap.de, profil pieszy), z pamięcią w bazie.
    budget = ile nowych tras wolno policzyć w tym uruchomieniu (reszta: szacunek z linii prostej)."""
    URL = "https://routing.openstreetmap.de/routed-foot/route/v1/foot/{lo1},{la1};{lo2},{la2}?overview=false"

    def __init__(self, con, budget=0):
        self.con, self.budget, self.fails, self.new = con, budget, 0, 0
        con.execute("CREATE TABLE IF NOT EXISTS walk_cache(k TEXT PRIMARY KEY, m REAL, date TEXT)")

    def get(self, lat, lon, s):
        k = f"{lat:.4f},{lon:.4f}|{s['nazwa']}"
        row = self.con.execute("SELECT m FROM walk_cache WHERE k=?", (k,)).fetchone()
        if row:
            return row[0]
        if self.budget <= 0 or self.fails >= 3:
            return None
        self.budget -= 1
        import json, subprocess, time
        try:   # curl zamiast urllib: systemowy Python 3.9 nie dogaduje się z TLS tego serwera
            out = subprocess.run(["curl", "-s", "-m", "20", "-A", "MieszkaniaGdansk-monitor/1.0 (uzytek prywatny)",
                                  self.URL.format(lo1=lon, la1=lat, lo2=s["lon"], la2=s["lat"])],
                                 capture_output=True, text=True, timeout=30).stdout
            m = json.loads(out)["routes"][0]["distance"]
        except Exception:  # noqa: BLE001
            self.fails += 1
            return None
        finally:
            time.sleep(1.1)        # grzecznie wobec darmowego serwera
        self.fails = 0
        self.new += 1
        self.con.execute("INSERT OR REPLACE INTO walk_cache VALUES(?,?,date('now'))", (k, m))
        if self.new % 20 == 0:
            self.con.commit()
        return m


WALK = None                # ustawiane w monitor.py
BUDZET = 800000            # ustawiane w monitor.py (rynek_wtorny.cena_max) – Twój maksymalny koszt zakupu


def okolica(lat, lon, parts, notes):
    """Życie okolicy (zycie.py): -8 sypialnia … +6 tętniąco; dopisuje część oceny i uwagę."""
    import zycie
    z = zycie.ocena(lat, lon)
    if z:
        parts["okolica"] = z["pkt"]
        if z["kat"] == "sypialnia":
            notes.append("sypialnia – mało życia wokół")
    return z


def budzet_cap(total, k, notes):
    """Koszt całkowity (cena + PCC/prowizja/wykończenie) ponad budżet -> ocena najwyżej 50, a ponad budżet +5% -> najwyżej 35."""
    kt = k["total"]
    if kt > BUDZET * 1.05:
        notes.append(f"ponad budżet: koszt ok. {round(kt / 1000)} tys.")
        return min(total, 35)
    if kt > BUDZET:
        notes.append(f"na granicy budżetu: koszt ok. {round(kt / 1000)} tys.")
        return min(total, 50)
    return total


def nearest(stops, lat, lon, typ, n=3, zasieg=1600):
    """Najbliższy przystanek danego typu wg drogi pieszej: (pieszo_m, nazwa, prosto_m, czy_policzona_trasa).
    Trasy liczone dla do n najbliższych w linii prostej (w zasięgu); dalej – szacunek linia prosta × 1,3."""
    cand = sorted((dist_m((lat, lon), (s["lat"], s["lon"])), s) for s in stops
                  if s["typ"] == typ and not (typ == "kolej" and s["nazwa"] in RZADKIE_STACJE))
    if not cand:
        return None
    best = None
    for d, s in cand[:n]:
        w = WALK.get(lat, lon, s) if (WALK and d <= zasieg) else None
        x = (round(w), s["nazwa"], round(d), True) if w is not None else (round(d * OBJAZD), s["nazwa"], round(d), False)
        if best is None or x[0] < best[0]:
            best = x
    return best


def transport(stops, lat, lon):
    """Najbliższy tramwaj, kolej (SKM/PKM) i planowana PKM Południe + punkty za dojazd (0–30), wg drogi pieszej."""
    if lat is None or lon is None:
        return dict(tram=None, kolej=None, pkm=None, pts=10, ok=None, cap=None)
    tr, ko, pk = nearest(stops, lat, lon, "tramwaj"), nearest(stops, lat, lon, "kolej"), nearest(stops, lat, lon, "pkm_planowana")
    d = min(x[0] for x in (tr, ko) if x)
    # droga piesza: 500 m ≈ 6 min, 850 m ≈ 11 min, 1200 m ≈ 15 min
    pts_t = 30 if d <= 500 else 24 if d <= 850 else 15 if d <= 1200 else 0
    # planowana PKM Południe liczy się prawie jak tramwaj (trochę mniej – jeszcze nie jeździ)
    dp = pk[0] if pk else 1e9
    pts_p = 27 if dp <= 500 else 22 if dp <= 850 else 13 if dp <= 1200 else 0
    pts = max(pts_t, pts_p)
    if pts_t and pts_p:
        pts = min(30, pts + 4)                          # blisko i tramwaj, i PKM
    ok = d <= 1200 or dp <= 1200                       # Twój warunek: do 15 minut pieszo
    # limit oceny, gdy warunek nie jest spełniony: im dalej od tramwaju/kolei/przyszłej PKM, tym niżej
    near = min(d, dp)
    cap = None if ok else 40 if near <= 1600 else 25   # do ok. 20 min – najwyżej 40, dalej najwyżej 25
    return dict(tram=tr, kolej=ko, pkm=pk, pts=pts, ok=ok, cap=cap)


def rata(kwota, proc, lata):
    if kwota <= 0:
        return 0
    i = proc / 100 / 12
    n = lata * 12
    return kwota * i / (1 - (1 + i) ** -n)


def koszt(price, area, rynek, kc, seller=None, stan_deweloperski=False, bez_prowizji=False, vat_netto_div=0.0):
    """Koszt całkowity zakupu i rata kredytu.
    rynek: 'pierwotny' | 'wtorny'. Dla apartamentu inwestycyjnego z odliczeniem VAT podaj vat_netto_div=0.23."""
    cena = price / (1 + vat_netto_div)
    pcc = cena * kc.get("pcc_wtorny_proc", 2) / 100 if rynek == "wtorny" else 0
    prow = 0
    if rynek == "wtorny" and seller and seller != "prywatny" and not bez_prowizji:
        prow = cena * kc.get("prowizja_biura_proc", 2) / 100
    wyk = (area or 0) * kc.get("wykonczenie_zl_m2", 1600) if stan_deweloperski else 0
    total = cena + pcc + prow + wyk
    kredyt = max(0, total - kc.get("wklad_wlasny", 200000))
    return dict(cena=round(cena), pcc=round(pcc), prowizja=round(prow), wykonczenie=round(wyk), total=round(total),
                kredyt=round(kredyt), rata=round(rata(kredyt, kc.get("oprocentowanie_proc", 5.35), kc.get("lata", 25))))


def cena_pts(cost_ppm, median):
    """0–35: koszt za m² (z PCC/prowizją/wykończeniem) na tle mediany transakcji w dzielnicy."""
    if not cost_ppm or not median:
        return 0, None
    ratio = cost_ppm / median
    return max(0, min(35, (1.3 - ratio) / 0.5 * 35)), ratio


def wielkosc_pts(rooms, area):
    return 15 if (rooms or 0) >= 3 else 10 if (area or 0) >= 45 else 7


def score_pierwotny(r, info, median, stops, today, kc):
    """Ocena mieszkania od dewelopera (lub apartamentu inwestycyjnego)."""
    inw = r.get("typ") == "inwestycyjny"
    k = koszt(r["price"], r["size"], "pierwotny", kc, stan_deweloperski=True, vat_netto_div=r.get("vat_div", 0))
    parts, notes = {}, []
    parts["cena"], ratio = cena_pts(k["total"] / r["size"], median)
    t = transport(stops, info.get("lat"), info.get("lon"))
    parts["dojazd"] = t["pts"]
    parts["wielkosc"] = wielkosc_pts(r.get("rooms"), r["size"])
    parts["wiek"] = 10
    parts["dodatki"] = 4 + (3 if r.get("gym") else 0)          # nowy budynek: winda standard
    z = okolica(info.get("lat"), info.get("lon"), parts, notes)
    pen = 0
    odd = info.get("oddanie")
    if odd and odd > today:
        lat = (dt.date.fromisoformat(odd[:10]) - dt.date.fromisoformat(today)).days / 365
        if lat > 1:
            pen += round(2 * (lat - 1))
            notes.append(f"oddanie {odd[:7]}")
    if inw:
        notes.append("apartament inwestycyjny (ceny netto)")
    total = round(max(0, min(100, sum(parts.values()) - pen)))
    if t["ok"] is False:
        total = min(total, t["cap"])
        notes.append("daleko od tramwaju/kolei" if t["cap"] > 25 else "bardzo daleko od tramwaju/kolei/PKM")
    total = budzet_cap(total, k, notes)
    return dict(score=total, parts={a: round(b) for a, b in parts.items()}, ratio=ratio, median=median,
                tram=t["tram"], kolej=t["kolej"], pkm=t["pkm"], koszt=k, notes=notes, zycie=z)


def stan_deweloperski(text):
    t = (text or "").lower()
    if re.search(r"wykończon\w* pod klucz|w pełni wykończon|gotowe do zamieszkania|umeblowan", t):
        return False
    # „podwyższony standard wykończenia: tynk, szpachlowanie, malowanie raz na biało…” to też stan deweloperski
    return bool(re.search(r"stan(ie|u)? deweloperski|do wykończenia|surow|standard(zie)? wykończenia|"
                          r"szpachl|tynkiem gipsowym|jednokrotnie malujemy", t))
