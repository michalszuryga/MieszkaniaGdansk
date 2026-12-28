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
BUDZET = 800000            # ustawiane w monitor.py (rynek_wtorny.cena_max) – maksymalny koszt zakupu (strefa A)
STREFY = {}                # ustawiane w monitor.py (config.json → strefy): A Dolny Taras, B blisko tramwaju/SKM, C reszta
PKM_PKT = (10, 8, 5)       # planowana PKM: punkty za dojazd do 500 / 850 / 1200 m (config.json → ocena.pkm_pkt)
PKM_LIMIT = 50             # najwyższa ocena, gdy blisko jest tylko planowana PKM (config.json → ocena.pkm_limit)
KWOTA_PELNE = 650000       # koszt całkowity, do którego kwota daje pełne punkty (config.json → ocena.kwota_pelne_pkt_do)


def norm_district(s):
    s = (s or "").lower().translate(str.maketrans("ąćęłńóśźż", "acelnoszz"))
    return re.sub(r"[^a-z]", "", s)


def strefa(district, t):
    """Strefa lokalizacji: (litera, ustawienia). A = dzielnica z listy (Dolny Taras), B = dzielnica z listy B
    (Letnica, Brzeźno) albo pieszo do tramwaju, SKM lub budowanego tramwaju w zasięgu strefy B (domyślnie
    850 m ≈ 11 min), C = reszta (w tym sama planowana PKM)."""
    if not STREFY:
        return None, {}
    nd = norm_district(district)
    a, b = STREFY.get("A", {}), STREFY.get("B", {})
    for litera, s in (("A", a), ("B", b)):
        if nd and any(nd.startswith(norm_district(x)) for x in s.get("dzielnice", [])):
            return litera, s
    if t and t.get("blisko") is not None and t["blisko"] <= b.get("pieszo_m", 850):
        return "B", b
    return "C", STREFY.get("C", {})


def okolica(lat, lon, parts, notes):
    """Życie okolicy (zycie.py): -8 sypialnia … +6 tętniąco; dopisuje część oceny i uwagę."""
    import zycie
    z = zycie.ocena(lat, lon)
    if z:
        parts["okolica"] = z["pkt"]
        if z["kat"] == "sypialnia":
            notes.append("sypialnia – mało życia wokół")
    return z


def budzet_cap(total, k, notes, cena_max=None, nazwa=None):
    """Koszt całkowity (cena + PCC/prowizja/wykończenie) ponad budżet strefy -> ocena najwyżej 50,
    a ponad budżet +5% -> najwyżej 35. Bez strefy: ogólny BUDZET."""
    kt, lim = k["total"], cena_max or BUDZET
    gdzie = f" strefy {nazwa} ({round(lim / 1000)} tys.)" if nazwa else ""
    if kt > lim * 1.05:
        notes.append(f"ponad budżet{gdzie}: koszt ok. {round(kt / 1000)} tys.")
        return min(total, 35)
    if kt > lim:
        notes.append(f"na granicy budżetu{gdzie}: koszt ok. {round(kt / 1000)} tys.")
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
    """Najbliższy tramwaj, kolej (SKM/PKM), budowany tramwaj i planowana PKM Południe + punkty za dojazd (0–30),
    wg drogi pieszej. Planowana PKM (zacznie jeździć za 3–4 lata) daje mniej punktów (PKM_PKT) i NIE spełnia
    warunku dojazdu – oferta, która ma tylko PKM, dostaje najwyżej PKM_LIMIT pkt. Budowany tramwaj liczy się jak tramwaj, trochę mniej."""
    if lat is None or lon is None:
        return dict(tram=None, kolej=None, pkm=None, budowa=None, pts=10, ok=None, cap=None, blisko=None)
    tr, ko, pk = nearest(stops, lat, lon, "tramwaj"), nearest(stops, lat, lon, "kolej"), nearest(stops, lat, lon, "pkm_planowana")
    bu = nearest(stops, lat, lon, "tramwaj_budowa")
    d = min([x[0] for x in (tr, ko) if x] or [1e9])
    db = bu[0] if bu else 1e9
    # droga piesza: 500 m ≈ 6 min, 850 m ≈ 11 min, 1200 m ≈ 15 min
    pts_t = 30 if d <= 500 else 24 if d <= 850 else 15 if d <= 1200 else 0
    pts_b = 26 if db <= 500 else 20 if db <= 850 else 12 if db <= 1200 else 0
    dp = pk[0] if pk else 1e9
    pts_p = PKM_PKT[0] if dp <= 500 else PKM_PKT[1] if dp <= 850 else PKM_PKT[2] if dp <= 1200 else 0
    pts = max(pts_t, pts_b, pts_p)
    near = min(d, db)
    ok = near <= 1200                                  # Twój warunek: do 15 minut pieszo do tramwaju/SKM
    # limit oceny, gdy warunek nie jest spełniony: sama planowana PKM -> najwyżej 50; dalej od wszystkiego niżej
    cap = None if ok else PKM_LIMIT if dp <= 1200 else 40 if near <= 1600 else 25
    return dict(tram=tr, kolej=ko, pkm=pk, budowa=bu, pts=pts, ok=ok, cap=cap, blisko=near if near < 1e9 else None)


def uwaga_dojazd(t):
    return ("tylko planowana PKM (tramwaj/SKM daleko)" if t["cap"] == PKM_LIMIT and t["pkm"] and t["pkm"][0] <= 1200 else
            "daleko od tramwaju/kolei" if t["cap"] > 25 else "bardzo daleko od tramwaju/kolei")


def rata(kwota, proc, lata):
    if kwota <= 0:
        return 0
    i = proc / 100 / 12
    n = lata * 12
    return kwota * i / (1 - (1 + i) ** -n)


def koszt(price, area, rynek, kc, seller=None, stan_deweloperski=False, bez_prowizji=False, vat_netto_div=0.0,
          obowiazkowe=0):
    """Koszt całkowity zakupu i rata kredytu.
    obowiazkowe = dopłaty, bez których deweloper nie sprzeda mieszkania (np. miejsce postojowe i komórka).
    rynek: 'pierwotny' | 'wtorny'. Dla apartamentu inwestycyjnego z odliczeniem VAT podaj vat_netto_div=0.23."""
    cena = price / (1 + vat_netto_div)
    pcc = cena * kc.get("pcc_wtorny_proc", 2) / 100 if rynek == "wtorny" else 0
    prow = 0
    if rynek == "wtorny" and seller and seller != "prywatny" and not bez_prowizji:
        prow = cena * kc.get("prowizja_biura_proc", 2) / 100
    wyk = (area or 0) * kc.get("wykonczenie_zl_m2", 1600) if stan_deweloperski else 0
    total = cena + pcc + prow + wyk + obowiazkowe
    kredyt = max(0, total - kc.get("wklad_wlasny", 200000))
    return dict(cena=round(cena), pcc=round(pcc), prowizja=round(prow), wykonczenie=round(wyk), obowiazkowe=round(obowiazkowe),
                total=round(total),
                kredyt=round(kredyt), rata=round(rata(kredyt, kc.get("oprocentowanie_proc", 5.35), kc.get("lata", 25))))


def cena_pts(koszt_total, cena_max, ppm, median):
    """0–35 = kwota (0–20) + zł/m² (0–15).
    Kwota: koszt całkowity do KWOTA_PELNE (650 tys.) = 20 pkt, liniowo do 0 przy limicie strefy (cena_max).
    zł/m²: cena za m² (z wykończeniem, bez parkingu) na tle mediany ofert z budynków od 2000 r. w dzielnicy:
    −20% = 15 pkt, mediana = 7,5, +20% = 0. Brak mediany: 7 pkt."""
    lim = cena_max or BUDZET
    if koszt_total <= KWOTA_PELNE:
        kw = 20
    else:
        kw = max(0, 20 * (lim - koszt_total) / (lim - KWOTA_PELNE)) if lim > KWOTA_PELNE else 0
    ratio = ppm / median if ppm and median else None
    m2 = max(0, min(15, (1.2 - ratio) / 0.4 * 15)) if ratio else 7
    return kw + m2, ratio


def wielkosc_pts(rooms, area):
    return 15 if (rooms or 0) >= 3 else 10 if (area or 0) >= 45 else 7


def score_pierwotny(r, info, median, stops, today, kc):
    """Ocena mieszkania od dewelopera (lub apartamentu inwestycyjnego). median = mediana zł/m² ofert z budynków
    od 2000 r. w dzielnicy."""
    inw = r.get("typ") == "inwestycyjny"
    k = koszt(r["price"], r["size"], "pierwotny", kc, stan_deweloperski=True, vat_netto_div=r.get("vat_div", 0),
              obowiazkowe=(info.get("obowiazkowe") or {}).get("kwota", 0))
    parts, notes = {}, []
    t = transport(stops, info.get("lat"), info.get("lon"))
    sl, sc = strefa(info.get("dzielnica"), t)
    parts["cena"], ratio = cena_pts(k["total"], sc.get("cena_max"), (k["cena"] + k["wykonczenie"]) / r["size"], median)
    if sl:
        parts["strefa"] = sc.get("pkt", 0)
    parts["dojazd"] = t["pts"]
    parts["wielkosc"] = wielkosc_pts(r.get("rooms"), r["size"])
    parts["wiek"] = 10
    parts["dodatki"] = 4                                        # nowy budynek: winda standard
    at = [dict(t="🏋 siłownia na osiedlu", p=4)] if r.get("gym") else []
    parts["atuty"] = sum(a["p"] for a in at)
    z = okolica(info.get("lat"), info.get("lon"), parts, notes)
    pen = 0
    odd = info.get("oddanie")
    if odd and odd > today:
        lat = (dt.date.fromisoformat(odd[:10]) - dt.date.fromisoformat(today)).days / 365
        if lat > 1:
            pen += round(2 * (lat - 1))
            notes.append(f"oddanie {odd[:7]}")
    if k["obowiazkowe"]:
        notes.append(f"do ceny doliczono ok. {k['obowiazkowe']} zł: {info['obowiazkowe']['opis']}")
    if inw:
        notes.append("apartament inwestycyjny (ceny netto)")
    total = round(max(0, min(100, sum(parts.values()) - pen)))
    if t["ok"] is False:
        total = min(total, t["cap"])
        notes.append(uwaga_dojazd(t))
    total = budzet_cap(total, k, notes, sc.get("cena_max"), sl)
    return dict(score=total, parts={a: round(b) for a, b in parts.items()}, ratio=ratio, median=median,
                tram=t["tram"], kolej=t["kolej"], pkm=t["pkm"], budowa=t["budowa"], strefa=sl, atuty=at, koszt=k, notes=notes, zycie=z)


def od_dewelopera(text, seller=None, year=None):
    """Sprzedaż od dewelopera (bez PCC). Samo „0% prowizji” nie wystarcza – tak reklamują się też agencje
    sprzedające mieszkania z drugiej ręki, a wtedy kupujący płaci PCC. Nazwa sprzedawcy („… Development”)
    liczy się tylko przy nowym budynku, bo noszą ją też agencje."""
    t = (text or "").lower()
    return bool(re.search(r"(bez|brak|0 ?%)( \d ?%)?( podatku)? pcc|bez prowizji i pcc|bezpośrednio od( \w+)? dewelopera", t)
                or ((year or 0) >= dt.date.today().year - 1 and re.search(r"develop|dewelop", (seller or "").lower())))


def bez_prowizji(text):
    return bool(re.search(r"bez prowizji|0 ?% prowizji|prowizj\w+[^.|]{0,20} 0 ?%", (text or "").lower()))


WYKONCZONE = (r"(?<!do )wykończon\w* (\w+ )?(pod klucz|w wysokim|w podwyższonym)|gotow\w+ do (zamieszkania|wprowadzenia)|"
              r"w pełni (wyposażon|wykończon|umeblowan)|umeblowan|meble w cenie|sprzęt\w* agd|po remoncie")


def stan_deweloperski(text, pierwotny=False):
    """Czy doliczyć wykończenie. pierwotny=True (sprzedaje deweloper): tak, chyba że opis mówi, że mieszkanie jest wykończone."""
    t = (text or "").lower()
    if re.search(r"wykończon\w* pod klucz|w pełni wykończon|gotowe do zamieszkania|umeblowan", t):
        return False
    if re.search(r"rozpoczęci\w+ prac wykończeniowych", t) or (pierwotny and not re.search(WYKONCZONE, t)):
        return True
    # „podwyższony standard wykończenia: tynk, szpachlowanie, malowanie raz na biało…” to też stan deweloperski
    return bool(re.search(r"stan(ie|u)? deweloperski|do wykończenia|surow|standard(zie)? wykończenia|"
                          r"szpachl|tynkiem gipsowym|jednokrotnie malujemy", t))
