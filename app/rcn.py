"""Ceny transakcyjne z Rejestru Cen Nieruchomości (RCN, bezpłatny od 13.02.2026).

Usługa WFS geoportalu: warstwa ms:lokale (akty notarialne lokali). Dla każdej oferty pobieramy transakcje lokali
mieszkalnych z małego obszaru wokół jej położenia i wybieramy budynek oferty: po adresie (ulica + numer), a gdy
numeru nie znamy – najbliższy budynek przy tej ulicy (wtedy wynik jest oznaczony jako przybliżony).
Dla zniknętych ogłoszeń szukamy transakcji tego samego mieszkania (budynek, metraż ±1,5 m², piętro, akt po zniknięciu).

Zapytania są zapamiętywane w bazie (rcn_zapytania); limit zapytań na przebieg i odstęp między nimi. Raz w tygodniu
jedno tanie zapytanie sprawdza datę ostatniego wgrania danych dla Gdańska (TRAN_WERSJA_ID, TERYT 2261); obszary
pobieramy ponownie dopiero wtedy, gdy urząd coś dograł (zapas: co ODSWIEZ_DNI). Dane publiczne RCN dla Gdańska są
opóźnione (stan 2026-12: najnowszy akt 2026-02-05, ostatnie wgranie 2026-02-27).
"""
import datetime as dt
import math
import re
import time
import urllib.parse
import urllib.request

URL = "https://mapy.geoportal.gov.pl/wss/service/rcn"
UA = "MieszkaniaGdansk-monitor/1.0 (uzytek prywatny)"
ERRORS = []

ODSWIEZ_DNI = 180       # zapas: ponowne pytanie o obszar nawet bez nowych danych w rejestrze
SPRAWDZ_STAN_DNI = 7    # jak często sprawdzać, czy urząd dograł dane dla Gdańska
TERYT = "2261"          # Gdańsk (miasto na prawach powiatu)
BBOX_GDANSK = ((54.27, 18.42), (54.45, 18.95))   # (lat, lon) narożników – z zapasem, zawężone filtrem TERYT
LIMIT_ZAPYTAN = 60      # nowych zapytań na jeden przebieg
ODSTEP_S = 1.5          # przerwa między zapytaniami
LAT_WSTECZ = 10         # ile lat transakcji pobierać
MAX_WYNIKOW = 1000


# ----------------------------------------------------------------------------- współrzędne (PUWG 1992 = EPSG:2180)
def do_2180(lat, lon):
    """WGS84 -> EPSG:2180 (Gauss-Krüger, południk 19°, k=0,9993). Zwraca (x = północ, y = wschód) w metrach."""
    a, f = 6378137.0, 1 / 298.257222101
    e2 = f * (2 - f)
    ep2 = e2 / (1 - e2)
    k0, lon0 = 0.9993, math.radians(19.0)
    p, lam = math.radians(lat), math.radians(lon)
    n = a / math.sqrt(1 - e2 * math.sin(p) ** 2)
    t, c = math.tan(p) ** 2, ep2 * math.cos(p) ** 2
    A = (lam - lon0) * math.cos(p)
    e4, e6 = e2 * e2, e2 ** 3
    m = a * ((1 - e2 / 4 - 3 * e4 / 64 - 5 * e6 / 256) * p - (3 * e2 / 8 + 3 * e4 / 32 + 45 * e6 / 1024) * math.sin(2 * p)
             + (15 * e4 / 256 + 45 * e6 / 1024) * math.sin(4 * p) - (35 * e6 / 3072) * math.sin(6 * p))
    east = k0 * n * (A + (1 - t + c) * A ** 3 / 6 + (5 - 18 * t + t * t + 72 * c - 58 * ep2) * A ** 5 / 120)
    north = k0 * (m + n * math.tan(p) * (A * A / 2 + (5 - t + 9 * c + 4 * c * c) * A ** 4 / 24
                                         + (61 - 58 * t + t * t + 600 * c - 330 * ep2) * A ** 6 / 720))
    return north - 5300000.0, east + 500000.0


# ----------------------------------------------------------------------------- adresy
def norm_ulica(s):
    s = (s or "").lower().strip()
    s = re.sub(r"^(ul\.|ulica|al\.|aleja|pl\.|plac|os\.|osiedle)\s*", "", s)
    s = re.sub(r"\s+\d+[a-z]?(\s*/\s*\d+)?$", "", s)          # numer domu na końcu
    s = s.translate(str.maketrans("ąćęłńóśźż", "acelnoszz"))
    return re.sub(r"[^a-z0-9]", "", s)


def ostatnie_slowo(s):
    """Ostatnie słowo nazwy ulicy (np. „Kołodzieja”) – porównanie odporne na skróty imion („F. Polonusa”)."""
    s = re.sub(r"\s+\d+[a-zA-Z]?(\s*/\s*\d+)?$", "", (s or "").strip())
    w = re.findall(r"[^\s.]+", s)
    return w[-1] if w else ""


def _slowo_norm(s):
    return norm_ulica(ostatnie_slowo(s))


def numer_domu(street, title=None):
    """Numer budynku z pola ulicy („Hokejowa 27”), ewentualnie z tytułu ogłoszenia („… Kołodzieja 49 …”)."""
    m = re.search(r"\s(\d+[a-zA-Z]?)\s*(?:/\s*\d+)?$", (street or "").strip())
    if m:
        return m.group(1).upper()
    w = ostatnie_slowo(street)
    if title and len(w) >= 4:
        m = re.search(re.escape(w) + r"\s+(\d{1,3}[a-zA-Z]?)\b(?!\s*(?:m|m2|m²|pok|pokoj|piętr|pietr|min|%|zł|tys))",
                      title, flags=re.I)
        if m:
            return m.group(1).upper()
    return None


def kond_na_pietro(k):
    """RCN/EGiB numeruje kondygnacje od 1 = parter (w próbie z Gdańska: ok. 1900 lokali na kondygnacji 1, kilkanaście
    na 0). Ogłoszenia liczą piętra od 0 = parter, więc piętro = kondygnacja − 1."""
    if k is None:
        return None
    k = int(k)
    return k - 1 if k >= 1 else k


# ----------------------------------------------------------------------------- baza
def init_db(con):
    con.executescript("""
    CREATE TABLE IF NOT EXISTS rcn_lokale(
        gid INTEGER PRIMARY KEY, tran TEXT, data TEXT, ulica TEXT, nr TEXT, bud TEXT, lokal TEXT,
        pow REAL, pietro INTEGER, izby INTEGER, cena INTEGER, cena_lok INTEGER, rynek TEXT,
        x REAL, y REAL, n_lok INTEGER, pobrano TEXT);
    CREATE INDEX IF NOT EXISTS rcn_lokale_xy ON rcn_lokale(x, y);
    CREATE TABLE IF NOT EXISTS rcn_zapytania(q TEXT PRIMARY KEY, data TEXT, n INTEGER, ok INTEGER);
    CREATE TABLE IF NOT EXISTS rcn_stan(klucz TEXT PRIMARY KEY, wartosc TEXT, sprawdzono TEXT);
    """)


# ----------------------------------------------------------------------------- WFS
def _filtr(x, y, r, slowo, od):
    war = [f"""<fes:BBOX><fes:ValueReference>GEOMETRIA</fes:ValueReference><gml:Envelope srsName="urn:ogc:def:crs:EPSG::2180">
<gml:lowerCorner>{x - r:.0f} {y - r:.0f}</gml:lowerCorner><gml:upperCorner>{x + r:.0f} {y + r:.0f}</gml:upperCorner></gml:Envelope></fes:BBOX>""",
           "<fes:PropertyIsEqualTo><fes:ValueReference>LOK_FUNKCJA</fes:ValueReference><fes:Literal>mieszkalna</fes:Literal></fes:PropertyIsEqualTo>",
           f"<fes:PropertyIsGreaterThanOrEqualTo><fes:ValueReference>DOK_DATA</fes:ValueReference><fes:Literal>{od}</fes:Literal></fes:PropertyIsGreaterThanOrEqualTo>"]
    if slowo:
        lit = re.sub(r"[<>&*.!]", "", slowo)
        war.append(f'<fes:PropertyIsLike wildCard="*" singleChar="." escapeChar="!"><fes:ValueReference>LOK_ADRES</fes:ValueReference>'
                   f"<fes:Literal>*UL:*{lit};*</fes:Literal></fes:PropertyIsLike>")
    return ('<fes:Filter xmlns:fes="http://www.opengis.net/fes/2.0" xmlns:gml="http://www.opengis.net/gml/3.2"><fes:And>'
            + "".join(war) + "</fes:And></fes:Filter>")


def _pole(m, t):
    r = re.search(rf"<ms:{t}[^>]*>(?:<gml:timePosition>)?(.*?)(?:</gml:timePosition>)?</ms:{t}>", m, re.S)
    return r.group(1).strip() if r else ""


def _liczba(s):
    try:
        return float(s)
    except (TypeError, ValueError):
        return None


def pobierz(x, y, r, slowo, od):
    """Transakcje lokali mieszkalnych w kwadracie ±r m wokół (x, y) w EPSG:2180, najnowsze pierwsze."""
    params = dict(SERVICE="WFS", VERSION="2.0.0", REQUEST="GetFeature", TYPENAMES="ms:lokale",
                  COUNT=str(MAX_WYNIKOW), SORTBY="DOK_DATA DESC", FILTER=_filtr(x, y, r, slowo, od))
    req = urllib.request.Request(URL + "?" + urllib.parse.urlencode(params), headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=90) as resp:
        body = resp.read().decode("utf-8", "replace")
    if "ExceptionReport" in body[:2000]:
        raise RuntimeError(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", body))[:200])
    out = []
    for m in re.findall(r"<ms:lokale .*?</ms:lokale>", body, re.S):
        adr = dict(re.findall(r"(\w+):([^;]*)", _pole(m, "LOK_ADRES")))
        pos = re.search(r"<gml:pos>([\d.]+) ([\d.]+)</gml:pos>", m)
        udz = _pole(m, "NIER_UDZIAL")
        if udz and "/" in udz:
            a, b = udz.split("/", 1)
            if a.strip() != b.strip():
                continue                                    # sprzedaż udziału, nie całego lokalu
        if _pole(m, "TRAN_RODZAJ_TRANS") not in ("", "wolnyRynek"):
            continue                                        # np. bezprzetargowa sprzedaż lokalu gminnego (bonifikaty)
        idl = _pole(m, "LOK_ID_LOKALU")
        bm = re.match(r"(.*_BUD)\.(\w+)_LOK$", idl)
        cena, cena_lok = _liczba(_pole(m, "TRAN_CENA_BRUTTO")), _liczba(_pole(m, "LOK_CENA_BRUTTO"))
        pw, pt = _liczba(_pole(m, "LOK_POW_UZYT")), _liczba(_pole(m, "LOK_NR_KOND"))
        if not (pos and pw and (cena or cena_lok)):
            continue
        if (cena_lok or cena) / pw < 3000:
            continue                                        # nierynkowa cena (np. w rodzinie, udział, błąd w rejestrze)
        out.append(dict(gid=int(_pole(m, "gid") or 0), tran=_pole(m, "TRAN_OZNACZENIE_TRANS") + "|" + _pole(m, "DOK_OZNACZENIE"),
                        data=_pole(m, "DOK_DATA")[:10], ulica=adr.get("UL", ""), nr=adr.get("NR_PORZ", "").upper(),
                        bud=bm.group(1) if bm else "", lokal=bm.group(2) if bm else "", pow=pw,
                        pietro=kond_na_pietro(pt), izby=int(_liczba(_pole(m, "LOK_LICZBA_IZB")) or 0) or None,
                        cena=int(cena) if cena else None, cena_lok=int(cena_lok) if cena_lok else None,
                        rynek={"rynekWtorny": "wtorny", "rynekPierwotny": "pierwotny"}.get(_pole(m, "TRAN_RODZAJ_RYNKU"), ""),
                        x=float(pos.group(1)), y=float(pos.group(2))))
    ile = {}
    for t in out:
        ile[t["tran"]] = ile.get(t["tran"], 0) + 1
    for t in out:
        t["n_lok"] = ile[t["tran"]]                        # kilka mieszkań w jednym akcie – cena łączna
    return out


def stan_gdanska():
    """Jedno tanie zapytanie: (ostatnie wgranie = TRAN_WERSJA_ID, data aktu) najnowszego rekordu lokalu mieszkalnego
    z Gdańska. Sortujemy po wersji, nie po DOK_DATA – urząd dogrywa też starsze akty."""
    (la1, lo1), (la2, lo2) = BBOX_GDANSK
    x1, y1 = do_2180(la1, lo1)
    x2, y2 = do_2180(la2, lo2)
    f = _filtr((x1 + x2) / 2, (y1 + y2) / 2, max(abs(x2 - x1), abs(y2 - y1)) / 2, "", "2000-01-01").replace(
        "</fes:And>", "<fes:PropertyIsEqualTo><fes:ValueReference>TERYT</fes:ValueReference>"
                      f"<fes:Literal>{TERYT}</fes:Literal></fes:PropertyIsEqualTo></fes:And>")
    params = dict(SERVICE="WFS", VERSION="2.0.0", REQUEST="GetFeature", TYPENAMES="ms:lokale", COUNT="1",
                  SORTBY="TRAN_WERSJA_ID DESC", FILTER=f)
    req = urllib.request.Request(URL + "?" + urllib.parse.urlencode(params), headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=60) as resp:
        body = resp.read().decode("utf-8", "replace")
    if "ExceptionReport" in body[:2000]:
        raise RuntimeError(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", body))[:200])
    wersja = _pole(body, "TRAN_WERSJA_ID")
    if not wersja:
        raise RuntimeError("brak TRAN_WERSJA_ID w odpowiedzi")
    return wersja, _pole(body, "DOK_DATA")[:10]


def sprawdz_stan(con, today, dni=SPRAWDZ_STAN_DNI):
    """Co `dni` dni pyta RCN o ostatnie wgranie danych dla Gdańska. Gdy urząd coś dograł – oznacza wszystkie obszary
    do ponownego pobrania. Zwraca True, jeśli wykonano zapytanie (liczy się do limitu przebiegu)."""
    row = con.execute("SELECT wartosc, sprawdzono FROM rcn_stan WHERE klucz='wersja'").fetchone()
    if row and row[1] and row[1] > (dt.date.fromisoformat(today) - dt.timedelta(days=dni)).isoformat():
        return False
    wersja, akt = stan_gdanska()
    if row and row[0] and wersja != row[0]:
        con.execute("UPDATE rcn_zapytania SET data=''")             # nowe dane w rejestrze – odśwież wszystko
    con.execute("INSERT OR REPLACE INTO rcn_stan VALUES('wersja',?,?)", (wersja, today))
    con.execute("INSERT OR REPLACE INTO rcn_stan VALUES('akt',?,?)", (akt, today))
    con.commit()
    return True


def stan(con):
    """{'wersja': ostatnie wgranie, 'akt': data aktu z ostatnio wgranego rekordu, 'sprawdzono': data sprawdzenia}."""
    init_db(con)
    out = {}
    for k, w, s in con.execute("SELECT klucz, wartosc, sprawdzono FROM rcn_stan"):
        out[k], out["sprawdzono"] = w, s
    return out


# ----------------------------------------------------------------------------- co pytać
DOKLADNE = ("dokladne", "nieznane")
PRZYBLIZONE = ("ulica", "ulica_dluga")


def zapytanie(o):
    """Dla oferty (dict z lat, lon, loc, street, title) -> parametry zapytania albo None (brak położenia)."""
    if not (o.get("lat") and o.get("lon")):
        return None
    loc = o.get("loc") or "dokladne"
    ul = o.get("street")
    slowo = _slowo_norm(ul) if ul else ""
    if loc in DOKLADNE:
        r = 120
    elif loc in PRZYBLIZONE and slowo:
        r = 300 if loc == "ulica" else 500
    else:
        return None                                         # tylko środek dzielnicy – nie zgadujemy budynku
    x, y = do_2180(o["lat"], o["lon"])
    # siatka 50 m – sąsiednie ogłoszenia z tego samego budynku dzielą jedno zapytanie
    gx, gy = round(x / 50) * 50, round(y / 50) * 50
    sl = ostatnie_slowo(ul) if (ul and loc not in DOKLADNE) else ""
    return dict(q=f"{gx:.0f}:{gy:.0f}:{r}:{norm_ulica(sl)}", x=x, y=y, gx=gx, gy=gy, r=r, slowo=sl,
                ulica=slowo, nr=numer_domu(ul, o.get("title")), przybl=loc not in DOKLADNE)


def odswiez(con, oferty, today, limit=LIMIT_ZAPYTAN, dni=ODSWIEZ_DNI, odstep=ODSTEP_S):
    """Pobiera brakujące/stare obszary dla ofert (w kolejności priorytetu). Zwraca liczbę wykonanych zapytań."""
    init_db(con)
    ERRORS.clear()
    granica = (dt.date.fromisoformat(today) - dt.timedelta(days=dni)).isoformat()
    od = f"{int(today[:4]) - LAT_WSTECZ}-01-01"
    zrobione, bledy = 0, 0
    try:
        if sprawdz_stan(con, today):
            zrobione = 1
    except Exception as e:  # noqa: BLE001
        bledy += 1
        ERRORS.append(f"RCN (sprawdzenie nowych danych): {e}")
    for o in oferty:
        if zrobione >= limit or bledy >= 3:
            break
        z = zapytanie(o)
        if not z:
            continue
        row = con.execute("SELECT data FROM rcn_zapytania WHERE q=?", (z["q"],)).fetchone()
        if row and row[0] >= granica:
            continue
        if zrobione:
            time.sleep(odstep)
        zrobione += 1
        try:
            tr = pobierz(z["gx"], z["gy"], z["r"] + 25, z["slowo"], od)
        except Exception as e:  # noqa: BLE001
            bledy += 1
            ERRORS.append(f"RCN (ceny transakcyjne): {e}")
            continue
        for t in tr:
            con.execute("INSERT OR REPLACE INTO rcn_lokale VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                        (t["gid"], t["tran"], t["data"], t["ulica"], t["nr"], t["bud"], t["lokal"], t["pow"], t["pietro"],
                         t["izby"], t["cena"], t["cena_lok"], t["rynek"], t["x"], t["y"], t["n_lok"], today))
        con.execute("INSERT OR REPLACE INTO rcn_zapytania VALUES(?,?,?,1)", (z["q"], today, len(tr)))
        con.commit()
    if bledy >= 3:
        ERRORS[:] = ERRORS[:1] + ["RCN: przerwano po 3 błędach"]
    return zrobione


# ----------------------------------------------------------------------------- dopasowanie
def _tr_dict(r):
    keys = ("gid", "tran", "data", "ulica", "nr", "bud", "lokal", "pow", "pietro", "izby", "cena", "cena_lok", "rynek",
            "x", "y", "n_lok", "pobrano")
    return dict(zip(keys, r))


def budynek(con, o, z=None):
    """Transakcje w budynku oferty: (lista transakcji, opis dopasowania) albo (None, powód)."""
    z = z or zapytanie(o)
    if not z:
        return None, "brak położenia"
    q = con.execute("SELECT data FROM rcn_zapytania WHERE q=?", (z["q"],)).fetchone()
    if not q:
        return None, "jeszcze nie sprawdzone"
    r = z["r"] + 25
    rows = [_tr_dict(x) for x in con.execute(
        "SELECT * FROM rcn_lokale WHERE x BETWEEN ? AND ? AND y BETWEEN ? AND ?",
        (z["gx"] - r, z["gx"] + r, z["gy"] - r, z["gy"] + r))]
    if z["ulica"]:
        na_ulicy = [t for t in rows if _slowo_norm(t["ulica"]) == z["ulica"]]
        if na_ulicy or z["przybl"]:
            rows = na_ulicy
        else:
            z = dict(z, ulica="")          # inna pisownia ulicy w ogłoszeniu – zostaje najbliższy budynek do 60 m
    if not rows:
        return [], dict(pobrano=q[0], sposob="brak")
    # budynki: ulica + numer (punkt w RCN jest wspólny dla budynku)
    bud = {}
    for t in rows:
        bud.setdefault((t["ulica"], t["nr"]), []).append(t)
    if z["nr"]:
        trafione = [k for k in bud if k[1] == z["nr"]]
        if len(trafione) == 1:
            k = trafione[0]
            return bud[k], dict(pobrano=q[0], sposob="adres", adres=f"{k[0]} {k[1]}", przybl=False)
    # najbliższy budynek (przy ulicy oferty, jeśli ją znamy)
    def odl(k):
        t = bud[k][0]
        return math.hypot(t["x"] - z["x"], t["y"] - z["y"])
    k = min(bud, key=odl)
    d = odl(k)
    if not z["przybl"] and not z["ulica"] and d > 60:
        return [], dict(pobrano=q[0], sposob="brak")
    return bud[k], dict(pobrano=q[0], sposob="najblizszy", adres=f"{k[0]} {k[1]}", odl=round(d), przybl=True)


def _cena(t):
    """(cena pokazywana, kwota za dodatki: garaż/miejsce/komórka w tym samym akcie, cena za m² samego lokalu)."""
    if t["n_lok"] and t["n_lok"] > 1 and t["cena_lok"]:
        cena, dod = t["cena_lok"], 0                     # kilka mieszkań w jednym akcie – tylko ten lokal
    else:
        cena = t["cena"] or t["cena_lok"]
        dod = cena - t["cena_lok"] if t["cena_lok"] and t["cena_lok"] < cena else 0
    return cena, dod, round((cena - dod) / t["pow"]) if t["pow"] else None


def _skrot(t):
    cena, dod, ppm = _cena(t)
    return dict(d=t["data"], pow=t["pow"], p=t["pietro"], izb=t["izby"], cena=cena, dod=dod, ppm=ppm,
                ryn=t["rynek"], lok=t["lokal"], n=t["n_lok"])


def sprzedane(trs, o, po_dacie):
    """Transakcja tego mieszkania po zniknięciu ogłoszenia: metraż ±1,5 m², to samo piętro, akt nie wcześniej niż
    14 dni przed zniknięciem (ogłoszenie bywa zdejmowane chwilę po akcie)."""
    if not (trs and o.get("area") and po_dacie):
        return None
    od = (dt.date.fromisoformat(po_dacie[:10]) - dt.timedelta(days=14)).isoformat()
    tol = 1.5 if o.get("floor") is not None else 0.5
    c = [t for t in trs if t["data"] >= od and abs(t["pow"] - o["area"]) <= tol
         and (o.get("floor") is None or t["pietro"] is None or t["pietro"] == o["floor"])]
    if not c:
        return None
    t = min(c, key=lambda t: (abs(t["pow"] - o["area"]), t["data"]))
    s = _skrot(t)
    s["pewne"] = len({(x["bud"], x["lokal"]) for x in c}) == 1
    return s


def opis(con, o, today, gone_date=None):
    """Dane do raportu dla jednej oferty (dict z lat, lon, loc, street, title, area, floor)."""
    trs, info = budynek(con, o)
    if trs is None:
        return None
    if not trs:
        return dict(n=0, pobrano=info["pobrano"])
    trs = sorted(trs, key=lambda t: t["data"], reverse=True)
    pi5 = f"{int(today[:4]) - 5}{today[4:]}"
    ost5 = [t for t in trs if t["data"] >= pi5]
    lista = []
    for t in trs[:15]:
        s = _skrot(t)
        if o.get("area") and abs(t["pow"] - o["area"]) <= 1.5 and (o.get("floor") is None or t["pietro"] == o.get("floor")):
            s["to"] = 1                                    # ten sam metraż i piętro – możliwe, że to samo mieszkanie
        lista.append(s)
    out = dict(n=len(ost5), n_all=len(trs), adres=info.get("adres"), przybl=info.get("przybl", False),
               odl=info.get("odl"), pobrano=info["pobrano"], last=_skrot(trs[0]), lista=lista)
    if gone_date:
        out["sprzedane"] = sprzedane(trs, o, gone_date)
    return out


def najnowszy_akt(con):
    init_db(con)
    return con.execute("SELECT MAX(data) FROM rcn_lokale").fetchone()[0]


# ----------------------------------------------------------------------------- spięcie z monitor.py
def kolejka(view, rows, cfg):
    """Oferty do sprawdzenia w kolejności: aktywne w limicie (wg oceny), zniknięte z oceną 50+ / dodane ręcznie,
    pozostałe aktywne, inwestycje deweloperów (po jednym punkcie na inwestycję)."""
    akt = [v for v in view if v["active"]]
    a = sorted([v for v in akt if v.get("in_limit")], key=lambda v: -(v.get("score") or 0))
    b = sorted([v for v in view if not v["active"] and ((v.get("score") or 0) >= 50 or v.get("pinned"))],
               key=lambda v: v.get("gone_date") or "", reverse=True)
    c = sorted([v for v in akt if not v.get("in_limit")], key=lambda v: -(v.get("score") or 0))
    inw, seen = [], set()
    for r in sorted(rows, key=lambda r: -(r.get("score") or 0)):
        if r.get("active") and r.get("lat") and r["investment"] not in seen:
            seen.add(r["investment"])
            inw.append(oferta_dewelopera(r))
    return a + b + inw + c


def oferta_dewelopera(r):
    return dict(lat=r["lat"], lon=r["lon"], loc="dokladne", street=None, title=r["investment"])


def dopisz(con, view, rows, today):
    """Dodaje pole „rcn” do ofert z rynku wtórnego; zwraca {inwestycja: opis} dla lokali deweloperów."""
    init_db(con)
    for v in view:
        o = dict(v)
        if not numer_domu(o.get("street"), o.get("title")):
            # duplikaty z innych portali mogą mieć ulicę z numerem budynku
            for (st,) in con.execute(f"SELECT street FROM wt_listings WHERE key IN ({','.join('?' * len(v['keys']))})",
                                     v["keys"]):
                if numer_domu(st) and norm_ulica(st) == norm_ulica(o.get("street")):
                    o["street"] = st
                    break
        v["rcn"] = opis(con, o, today, gone_date=None if v["active"] else v.get("gone_date"))
    inw = {}
    for r in rows:
        if r.get("lat") and r.get("lon") and r["investment"] not in inw:
            inw[r["investment"]] = opis(con, oferta_dewelopera(r), today)
    return {k: v for k, v in inw.items() if v}
