#!/usr/bin/env python3
"""Monitor cen mieszkań deweloperskich w Gdańsku.

Uruchomienie:
    python3 app/monitor.py            # pobierz dane, zapisz historię, odśwież raport, powiadom o zmianach
    python3 app/monitor.py --otworz   # to samo + otwórz raport w przeglądarce
    python3 app/monitor.py --bez-powiadomien

Dane: dane/mieszkania.db (SQLite), raport: dane/raport.html, dziennik zmian: dane/zmiany.md
"""
import datetime as dt
import html as htmllib
import json
import os
import re
import sqlite3
import subprocess
import sys
import time

APP = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(APP)
DATA = os.path.join(ROOT, "dane")
DB = os.path.join(DATA, "mieszkania.db")
LOG = os.path.join(DATA, "zmiany.md")
sys.path.insert(0, APP)

import dashboard  # noqa: E402
import dostepnosc  # noqa: E402
import ocena  # noqa: E402
import rynek_wtorny  # noqa: E402
import zrodlo_deweloperuch  # noqa: E402

try:
    import zrodla_inne  # noqa: E402  (Quercus, Linea, Puenta Morena, K48, Madalińskiego – strony deweloperów / dane.gov.pl)
except Exception as e:  # noqa: BLE001
    zrodla_inne = None
    _IMPORT_ERR = str(e)


def load_config():
    with open(os.path.join(APP, "config.json"), encoding="utf-8") as f:
        return json.load(f)


def connect():
    os.makedirs(DATA, exist_ok=True)
    con = sqlite3.connect(DB)
    con.executescript("""
    CREATE TABLE IF NOT EXISTS flats(
        key TEXT PRIMARY KEY, source TEXT, investment TEXT, developer TEXT, name TEXT,
        size REAL, rooms INTEGER, floor INTEGER, url TEXT, status TEXT,
        first_seen TEXT, last_seen TEXT, gone_date TEXT, active INTEGER DEFAULT 1);
    CREATE TABLE IF NOT EXISTS prices(
        key TEXT, date TEXT, price INTEGER, PRIMARY KEY(key, date));
    CREATE TABLE IF NOT EXISTS runs(date TEXT, finished TEXT, flats INTEGER, errors TEXT);
    CREATE TABLE IF NOT EXISTS investments(name TEXT PRIMARY KEY, total INTEGER, updated TEXT);
    CREATE TABLE IF NOT EXISTS flats_min30(key TEXT PRIMARY KEY, price INTEGER, date TEXT);
    """)
    return con


# inwestycje sprawdzone na stronie dewelopera – duży spadek liczby lokali jest tu prawdziwy, bezpiecznik zniknięć nie działa
POTWIERDZONE = set()


def collect(cfg):
    """Zwraca (lista lokali, zbiór (source, investment) pobranych poprawnie, lista błędów)."""
    flats, ok, errors, oferta, ile = [], set(), [], {}, {}
    for inv, slug in cfg["deweloperuch"].items():
        try:
            got = zrodlo_deweloperuch.fetch(inv, slug)
            ile[inv] = len(got)
            oferta[inv] = zrodla_inne.potwierdz(inv, got) if zrodla_inne is not None else got
        except Exception as e:  # noqa: BLE001
            errors.append(f"deweloperuch / {inv}: {e}")
        time.sleep(1)
    for inv, got in dostepnosc.sprawdz(oferta, cfg.get("zajete")).items():
        if isinstance(got, Exception):
            errors.append(f"deweloperuch / {inv}: {got}")
            continue
        if len(got) < ile[inv]:
            POTWIERDZONE.add(("deweloperuch", inv))
        flats += got
        ok.add(("deweloperuch", inv))
    if zrodla_inne is None:
        errors.append(f"zrodla_inne: nie udało się zaimportować ({_IMPORT_ERR})")
    else:
        try:
            got = zrodla_inne.fetch_all()
        except Exception as e:  # noqa: BLE001
            got = []
            errors.append(f"zrodla_inne: {e}")
        errors += [f"strony deweloperów: {e}" for e in getattr(zrodla_inne, "ERRORS", [])]
        ok |= {("inne", inv) for inv in zrodla_inne.BEZ_OFERTY}     # wszystko sprzedane: znane lokale mają zniknąć
        for f in got:
            if f.get("status") == "sold":
                continue
            flats.append(f)
            if not f.get("zapas"):          # źródło zapasowe nie decyduje, co zniknęło z oferty
                ok.add((f["source"], f["investment"]))
    return flats, ok, errors


def key_of(f):
    return f"{f['source']}|{f['investment']}|{f['name']}"


def last_price(con, key, before=None):
    q = "SELECT price FROM prices WHERE key=?" + (" AND date<?" if before else "") + " ORDER BY date DESC LIMIT 1"
    row = con.execute(q, (key, before) if before else (key,)).fetchone()
    return row[0] if row else None


def room_hints():
    """deweloperuch.pl nie podaje liczby pokoi; pokoje.json zawiera wartości wyliczone z zakresów metrażu."""
    p = os.path.join(APP, "pokoje.json")
    if not os.path.exists(p):
        return {}
    with open(p, encoding="utf-8") as f:
        return json.load(f)


ZNIKNIECIA_MIN_UDZIAL = 0.6     # źródło zwróciło < 60% wczorajszych lokali -> raczej zepsuty parser, nie wyprzedaż


def zapisz_min30(con, k, f, today):
    """Najniższa cena z 30 dni przed obniżką, którą deweloper podaje przy promocji; po promocji znika."""
    if f.get("min30"):
        con.execute("INSERT OR REPLACE INTO flats_min30 VALUES(?,?,?)", (k, f["min30"], today))
    else:
        con.execute("DELETE FROM flats_min30 WHERE key=?", (k,))


def store(con, flats, ok, today, errors=None):
    # „Pierwszy dzień” = brak uruchomień z wcześniejszych dni; wtedy nic nie jest „nowe”.
    first_day = con.execute("SELECT MIN(date) FROM runs").fetchone()[0]
    first_run = first_day is None or first_day == today
    hints = room_hints()
    seen = set()
    # lokale aktywne przed dzisiejszym pobraniem (do bezpiecznika zniknięć niżej)
    active = con.execute("SELECT key, source, investment FROM flats WHERE active=1").fetchall()
    for f in flats:
        k = key_of(f)
        if k in seen:
            continue
        seen.add(k)
        if f.get("rooms") is None and k in hints:
            f["rooms"] = hints[k]
        row = con.execute("SELECT key, active FROM flats WHERE key=?", (k,)).fetchone()
        if f.get("zapas") and (row is None or not row[1]):
            continue                        # zapas (dane.gov.pl): nie dodajemy ani nie wskrzeszamy lokali (są tam też sprzedane)
        if row is None:
            con.execute("INSERT INTO flats VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,1)",
                        (k, f["source"], f["investment"], f.get("developer"), f["name"], f["size"], f.get("rooms"),
                         f.get("floor"), f.get("url"), f.get("status"), today, today, None))
            for d, p in f.get("history") or []:
                if d < today:
                    con.execute("INSERT OR REPLACE INTO prices VALUES(?,?,?)", (k, d[:10], p))
        else:
            con.execute("""UPDATE flats SET size=?, rooms=COALESCE(?, rooms), floor=COALESCE(?, floor), url=?,
                           status=?, last_seen=?, gone_date=NULL, active=1 WHERE key=?""",
                        (f["size"], f.get("rooms"), f.get("floor"), f.get("url"), f.get("status"), today, k))
        if f.get("price") and last_price(con, k) != f["price"]:
            con.execute("INSERT OR REPLACE INTO prices VALUES(?,?,?)", (k, today, f["price"]))
        zapisz_min30(con, k, f, today)
    # Lokale, których dziś nie było, a ich źródło zadziałało -> zniknęły z oferty.
    # Bezpiecznik: gdy źródło zwróciło dużo mniej lokali niż wczoraj (zmiana HTML strony dewelopera, połowa
    # tabeli), nie oznaczamy zniknięć – lepiej dzień zwłoki niż setki fałszywych „sprzedanych”.
    byl, jest = {}, {}
    for k, src, inv in active:
        byl[(src, inv)] = byl.get((src, inv), 0) + 1
        if k in seen:
            jest[(src, inv)] = jest.get((src, inv), 0) + 1
    podejrzane = {si for si, n in byl.items() if n >= 5 and jest.get(si, 0) < ZNIKNIECIA_MIN_UDZIAL * n
                  and si not in POTWIERDZONE}
    for si in sorted(podejrzane):
        if si in ok and errors is not None:
            errors.append(f"{si[0]} / {si[1]}: dziś {jest.get(si, 0)} z {byl[si]} znanych lokali – zniknięć nie oznaczam (sprawdź źródło)")
    for k, src, inv in active:
        if k not in seen and (src, inv) in ok and (src, inv) not in podejrzane:
            con.execute("UPDATE flats SET active=0, gone_date=? WHERE key=?", (today, k))
    con.commit()
    return first_run


def in_watch(r, crit, limit_key="obserwuj_do_zl_m2"):
    crit = r.get("crit") or crit          # kryteria zależne od typu (mieszkanie / apartament inwestycyjny)
    if not (crit["metraz_min"] <= (r["size"] or 0) <= crit["metraz_max"]):
        return False
    if r["floor"] is not None and r["floor"] < crit["pietro_min"]:
        return False
    if r.get("typ", "mieszkanie") == "mieszkanie" and r["rooms"] is not None and r["rooms"] < 2:
        return False
    if r["price"] is None:
        return True
    # limit łącznej ceny (budżet) – dla apartamentów inwestycyjnych liczony tak jak zł/m² (netto, jeśli limit_netto)
    cap_key = "cena_max" if limit_key == "limit_zl_m2" else "obserwuj_do_ceny"
    cap = crit.get(cap_key)
    if cap and r["price"] / (1 + r.get("vat_div", 0)) > cap:
        return False
    return eff_ppm(r) <= crit[limit_key]


def flats_view(con):
    rows = []
    min30 = dict(con.execute("SELECT key, price FROM flats_min30"))
    for (k, src, inv, dev, name, size, rooms, floor, url, status, first, last, gone, active) in con.execute(
            "SELECT * FROM flats"):
        hist = con.execute("SELECT date, price FROM prices WHERE key=? ORDER BY date", (k,)).fetchall()
        rows.append(dict(key=k, source=src, investment=inv, developer=dev, name=name, size=size, rooms=rooms,
                         floor=floor, url=url, status=status, first_seen=first, last_seen=last, gone_date=gone,
                         active=bool(active), price=hist[-1][1] if hist else None, history=hist, min30=min30.get(k)))
    return rows


def investments_view(con, rows, crit, cfg):
    """Podsumowanie per inwestycja: dostępne / zarezerwowane / łącznie lokali, ile w kryteriach."""
    totals = dict(con.execute("SELECT name, total FROM investments").fetchall())
    pages = cfg.get("strony_deweloperow", {})
    names = list(cfg["deweloperuch"]) + sorted({r["investment"] for r in rows if r["source"] != "deweloperuch"})
    out = []
    for name in names:
        act = [r for r in rows if r["investment"] == name and r["active"]]
        if not act and name not in totals:
            continue
        reserved = sum(1 for r in act if r["status"] == "reserved")
        ok = [r for r in act if in_watch(r, crit, "limit_zl_m2") and r["price"]]
        typ = act[0]["typ"] if act else "mieszkanie"
        dev = pages.get(name) or next((r["dev_url"] for r in act if r.get("dev_url")), None)
        am = cfg.get("udogodnienia", {}).get(name, {})
        out.append(dict(name=name, available=len(act) - reserved, reserved=reserved, total=totals.get(name),
                        gym=bool(am.get("silownia")), amenities=am.get("opis", ""),
                        in_limit=len(ok), min_price=min((r["price"] for r in ok), default=None),
                        min_ppm=min((r["price"] / r["size"] for r in ok), default=None),
                        min_ppm_net=min((eff_ppm(r) for r in ok), default=None) if typ == "inwestycyjny" else None,
                        typ=typ, dev_url=dev))
    return out


VAT_INW = 0.23


def eff_ppm(r, price=None):
    """Cena za m² porównywana z limitem: dla apartamentów inwestycyjnych netto (bez 23% VAT), jeśli tak ustawiono."""
    p = r["price"] if price is None else price
    return p / r["size"] / (1 + r.get("vat_div", 0))


def annotate(rows, cfg):
    types = cfg.get("typy", {})
    for r in rows:
        r["typ"] = types.get(r["investment"], "mieszkanie")
        r["crit"] = cfg["kryteria_inwestycyjne"] if r["typ"] == "inwestycyjny" else cfg["kryteria"]
        r["vat_div"] = VAT_INW if r["typ"] == "inwestycyjny" and r["crit"].get("limit_netto") else 0
        r["watch"] = in_watch(r, None)
        r["in_limit"] = bool(r["price"]) and in_watch(r, None, "limit_zl_m2")
        r["lim"] = r["crit"]["limit_zl_m2"]
        r["ppm_eff"] = eff_ppm(r) if r["price"] else None


def score_primary(con, rows, cfg, today):
    """Wspólna ocena 0–100 (jak na rynku wtórnym) + koszt całkowity i rata dla mieszkań od deweloperów."""
    infos = cfg.get("inwestycje_info", {})
    med = rynek_wtorny.mediany_ofert(con)        # mediana ofert z budynków od 2000 r. (jak na rynku wtórnym)
    stops = rynek_wtorny.load_stops()
    kc = cfg.get("kredyt", {})
    for r in rows:
        if not (r["active"] and r.get("watch") and r["price"]):
            continue
        info = infos.get(r["investment"], {})
        m = med.get(rynek_wtorny.norm_district(info.get("dzielnica"))) or med["_gdansk"]
        sc = ocena.score_pierwotny(dict(r, size=r["size"]), info, m, stops, today, kc)
        r["score"], r["parts"], r["ratio"], r["koszt"] = sc["score"], sc["parts"], sc["ratio"], sc["koszt"]
        r["tram"], r["kolej"], r["pkm"], r["snotes"] = sc["tram"], sc["kolej"], sc["pkm"], sc["notes"]
        r["budowa"], r["strefa"], r["atuty"] = sc["budowa"], sc["strefa"], sc["atuty"]
        r["zycie"] = sc.get("zycie")
        r["lat"], r["lon"], r["district"] = info.get("lat"), info.get("lon"), info.get("dzielnica")


GOTOWE_RE = re.compile(r"gotow|do odbioru|do zamieszkania|do wprowadzenia|od zaraz|oddan[eya] do użytk", re.I)


def pasuje_do_lokalu(x, r, oddanie=None, today=None):
    """Czy ogłoszenie x może być lokalem r od dewelopera. Sam metraż i cena to za mało (2026-12-20: 6 z 8 połączeń
    było błędnych – inne piętro, a nawet budynek z 2013 r. „połączony” z inwestycją oddawaną w 2028)."""
    if abs(r["size"] - x["area"]) > 0.05 or abs(r["price"] - x["price"]) / r["price"] > 0.03:
        return False
    if x.get("lat") and r.get("lat") and ocena.dist_m((x["lat"], x["lon"]), (r["lat"], r["lon"])) > 1500:
        return False
    if x.get("floor") is not None and r.get("floor") is not None and x["floor"] != r["floor"]:
        return False
    if oddanie and today and oddanie > today:          # inwestycja jeszcze w budowie
        if str(x.get("year") or "")[:4].isdigit() and int(str(x["year"])[:4]) < int(today[:4]):
            return False                                # ogłoszenie: budynek już stoi od lat
        if GOTOWE_RE.search((x.get("title") or "") + " " + (x.get("descr") or "")):
            return False                                # ogłoszenie: gotowe do odbioru / do zamieszkania
    return True


def same_as_developer(view, rows, cfg=None, today=None):
    """Ogłoszenie z Otodom/trojmiasto, które jest lokalem ze śledzonej inwestycji (metraż i cena ±3%, to samo piętro,
    zgodny stan budowy): przejmuje ocenę, położenie i koszt z karty dewelopera – żeby to samo mieszkanie nie miało
    dwóch różnych ocen."""
    info = (cfg or {}).get("inwestycje_info") or {}
    dev = [r for r in rows if r["active"] and r.get("score") is not None and r.get("price")]
    for x in view:
        if not x.get("area") or not x.get("price"):
            continue
        m = [r for r in dev if pasuje_do_lokalu(x, r, (info.get(r["investment"]) or {}).get("oddanie"), today)]
        if len(m) != 1:
            continue
        r = m[0]
        x["same_as"] = dict(investment=r["investment"], name=r["name"], id="p:" + r["key"])
        for k in ("score", "parts", "ratio", "koszt", "tram", "kolej", "pkm", "lat", "lon", "zycie"):
            x[k] = r.get(k)
        x["in_limit"] = r.get("in_limit", x.get("in_limit"))
        x["notes"] = [f"to samo co {r['investment']} {r['name']} od dewelopera – ocena jak tam"] + list(r.get("snotes") or [])


def spadek(prev, now):
    """Obniżka warta pokazania: od PROG_OBNIZKI. Mniejsze to zwykle korekta metrażu o 0,01 m² (Sky Point, 2.01.2027)."""
    return now <= prev * (1 - dashboard.PROG_OBNIZKI)


def changes(rows, crit, today, first_run):
    out = dict(crossed=[], drops=[], rises=[], new=[], gone=[])
    for r in rows:
        if not in_watch(r, crit):
            continue
        if r["active"] and r["first_seen"] == today:
            if not first_run:
                out["new"].append(r)
            continue
        if not r["active"] and r["gone_date"] == today:
            out["gone"].append(r)
            continue
        h = r["history"]
        if r["active"] and len(h) >= 2 and h[-1][0] == today:
            prev, cur = h[-2][1], h[-1][1]
            if cur < prev:
                if spadek(prev, cur):
                    out["drops"].append((r, prev))
                if eff_ppm(r, prev) > r["crit"]["limit_zl_m2"] >= eff_ppm(r, cur):
                    out["crossed"].append(r)
            elif cur > prev:
                out["rises"].append((r, prev))
    return out


def zl(x):
    return f"{x:,.0f}".replace(",", " ")


def report_md(ch, today, first_run, n_watch, errors):
    def line(r):
        ppm = f" ({zl(r['price'] / r['size'])} zł/m²)" if r["price"] else ""
        fl = "?" if r["floor"] is None else r["floor"]
        return f"[{r['investment']} – {r['name']}]({r['url']}): {r['size']:.1f} m², p. {fl}, {zl(r['price'] or 0)} zł{ppm}"
    out = [f"## {today}", ""]
    if first_run:
        out.append(f"Pierwsze uruchomienie aplikacji: śledzę {n_watch} mieszkań spełniających kryteria.")
    elif not any(ch.values()):
        out.append("Brak zmian.")
    if ch["crossed"]:
        out.append("### Spadły poniżej limitu")
        out += [f"- {line(r)}" for r in ch["crossed"]]
    if ch["drops"]:
        out.append("### Obniżki")
        out += [f"- {line(r)}: było {zl(p)} zł, **{(r['price'] - p) / p * 100:+.1f}%**"
                for r, p in sorted(ch["drops"], key=lambda x: (x[0]['price'] - x[1]) / x[1])]
    if ch["rises"]:
        out.append("### Podwyżki")
        out += [f"- {line(r)}: było {zl(p)} zł, {(r['price'] - p) / p * 100:+.1f}%" for r, p in ch["rises"]]
    if ch["new"]:
        out.append("### Nowe w ofercie")
        out += [f"- {line(r)}" for r in ch["new"]]
    if ch["gone"]:
        out.append("### Zniknęły z oferty")
        out += [f"- {line(r)}" for r in ch["gone"]]
    if errors:
        out.append("### Problemy z pobraniem")
        out += [f"- {e}" for e in errors]
    return "\n".join(out) + "\n"


def sprawdz_zapowiedzi(con, cfg, today, errors, pobierz=None):
    """Inwestycje przed startem sprzedaży (config: czekamy_na_sprzedaz). Zwraca te, których strona właśnie się zmieniła."""
    import foto_inwestycji
    pobierz = pobierz or foto_inwestycji._pobierz
    con.execute("CREATE TABLE IF NOT EXISTS zapowiedzi(name TEXT PRIMARY KEY, status TEXT, od TEXT, sprawdzono TEXT)")
    nowe = []
    for name, z in cfg.get("czekamy_na_sprzedaz", {}).items():
        if name.startswith("_"):
            continue
        try:
            strona = pobierz(z["url"])
        except Exception as e:  # noqa: BLE001
            errors.append(f"czekamy na sprzedaż / {name}: {e}")
            continue
        tekst = re.sub(r"\s+", " ", htmllib.unescape(re.sub(r"<[^>]+>", " ", strona))).lower()
        status = "czekamy" if all(f.lower() in tekst for f in z["frazy"]) else "zmiana"
        stary = con.execute("SELECT status FROM zapowiedzi WHERE name=?", (name,)).fetchone()
        if stary and stary[0] == status:
            con.execute("UPDATE zapowiedzi SET sprawdzono=? WHERE name=?", (today, name))
            continue
        con.execute("INSERT OR REPLACE INTO zapowiedzi VALUES(?,?,?,?)", (name, status, today, today))
        if status == "zmiana":
            nowe.append(dict(name=name, **z))
    con.commit()
    return nowe


def zapowiedzi_view(con, cfg):
    con.execute("CREATE TABLE IF NOT EXISTS zapowiedzi(name TEXT PRIMARY KEY, status TEXT, od TEXT, sprawdzono TEXT)")
    st = {r[0]: r[1:] for r in con.execute("SELECT name, status, od, sprawdzono FROM zapowiedzi")}
    out = []
    for name, z in cfg.get("czekamy_na_sprzedaz", {}).items():
        if not name.startswith("_"):
            s = st.get(name, (None, None, None))
            out.append(dict(name=name, url=z["url"], opis=z.get("opis", ""), status=s[0], od=s[1], sprawdzono=s[2]))
    return out


def powiadom(title, msg):
    """Powiadomienie macOS (na serwerze w chmurze go nie ma – tam idzie mail z podsumowaniem)."""
    if sys.platform == "darwin":
        subprocess.run(["osascript", "-e", f'display notification "{msg}" with title "{title}" sound name "Glass"'], check=False)


def mail_podsumowanie(today, ch, view, wt_drops, app_url):
    """Krótki mail HTML: tylko oferty w limicie (nowe i obniżki), każda wysłana raz (plik stanu wyslane_mailem.json)."""
    import html as H
    p = os.path.join(DATA, "wyslane_mailem.json")
    try:
        sent = json.load(open(p, encoding="utf-8"))
    except (OSError, ValueError):
        sent = {}
    e = H.escape
    wiersze = []   # (sekcja, sortowanie, id, html)

    def dojazd(x):
        t = [f"{n} {max(1, round(x[k][0] / 80))} min" for k, n in (("tram", "tramwaj"), ("kolej", "SKM"))
             if x.get(k) and x[k][0] < 2000]
        return ", ".join(t) or "daleko"

    for v in view:
        if not (v["active"] and v["in_limit"]) or v["score"] <= 0:
            continue
        url = next((s["url"] for s in v["sources"] if s.get("active")), v["sources"][0]["url"])
        pi = (v.get("parter") or "parter") if v["floor"] == 0 else f"p. {v['floor']}"
        opis = (f"{e(v['district'] or '')} · {v['area']:.0f} m², {v['rooms']} pok., {pi}, "
                f"{v['year'] or '?'} r. · {dojazd(v)}{' · parking' if v.get('parking') else ''}")
        if v["first_seen"] == today:
            wid, kol = "w:" + v["key"], f"{zl(v['price'])} zł"
            wiersze.append(("Nowe – rynek wtórny", -v["score"], wid, v["score"], url, v["title"], opis, kol))
        elif v in wt_drops:
            d = v["drop"]
            wid = f"w:{v['key']}:{d['now']}"
            kol = f"{zl(d['prev'])} → <b>{zl(d['now'])}</b> zł ({(d['now'] - d['prev']) / d['prev'] * 100:+.1f}%)"
            wiersze.append(("Obniżki – rynek wtórny", -v["score"], wid, v["score"], url, v["title"], opis, kol))
    for r in ch["new"]:
        if r.get("in_limit"):
            wiersze.append(("Nowe u deweloperów", -(r.get("score") or 0), "p:" + r["key"], r.get("score", ""), r["url"],
                            f"{r['investment']} – {r['name']}", f"{r['size']:.0f} m², p. {r['floor']} · {dojazd(r)}",
                            f"{zl(r['price'])} zł"))
    for r, prev in ch["drops"]:
        if r.get("in_limit"):
            wiersze.append(("Obniżki u deweloperów", (r["price"] - prev) / prev, f"p:{r['key']}:{r['price']}", r.get("score", ""),
                            r["url"], f"{r['investment']} – {r['name']}", f"{r['size']:.0f} m², p. {r['floor']} · {dojazd(r)}",
                            f"{zl(prev)} → <b>{zl(r['price'])}</b> zł ({(r['price'] - prev) / prev * 100:+.1f}%)"
                            + (f"<br><span style='color:#666;font-size:12px'>najniższa z 30 dni: {zl(r['min30'])} zł</span>" if r.get("min30") else "")))
    wiersze = [w for w in wiersze if w[2] not in sent]
    if not wiersze:
        return False
    body, tekst = [], []
    for sek in ("Nowe – rynek wtórny", "Obniżki – rynek wtórny", "Nowe u deweloperów", "Obniżki u deweloperów"):
        ws = sorted([w for w in wiersze if w[0] == sek], key=lambda w: w[1])
        if not ws:
            continue
        body.append(f"<h3 style='margin:18px 0 6px'>{sek} ({len(ws)})</h3><table cellpadding=5 style='border-collapse:collapse'>")
        for _, _, _, sc, url, tyt, opis, kol in ws:
            body.append(f"<tr style='border-bottom:1px solid #e3e7ee'><td style='text-align:right;color:#666'>{sc}</td>"
                        f"<td><a href=\"{e(url)}\">{e(tyt[:90])}</a><br><span style='color:#666;font-size:12px'>{opis}</span></td>"
                        f"<td style='text-align:right;white-space:nowrap'>{kol}</td></tr>")
            tekst.append(f"{sc} | {tyt[:90]} | {url}")
        body.append("</table>")
    link = f"<p><a href=\"{e(app_url)}\">Otwórz pełny raport</a></p>" if app_url else ""
    tresc = (f"<div style='font:14px Arial,sans-serif;color:#1d2430'>{link}<p style='color:#666'>Tylko oferty w Twoim limicie; "
             f"liczba z lewej to ocena 0–100.</p>{''.join(body)}</div>")
    n_new = sum(1 for w in wiersze if w[0].startswith("Nowe"))
    tyt = f"Mieszkania Gdańsk: {n_new} nowych w limicie, {len(wiersze) - n_new} obniżek"
    if wyslij_mail(tyt, "\n".join(tekst), tresc):
        for w in wiersze:
            sent[w[2]] = today
        json.dump(sent, open(p, "w", encoding="utf-8"), ensure_ascii=False)
    return True


def wyslij_mail(subject, body, html_body=None):
    """Mail z podsumowaniem (GitHub Actions): SMTP_USER / SMTP_PASSWORD (Gmail, hasło aplikacji), SUMMARY_TO."""
    import smtplib
    from email.message import EmailMessage
    user, pwd = os.environ.get("SMTP_USER"), os.environ.get("SMTP_PASSWORD")
    to = os.environ.get("SUMMARY_TO") or user
    if not (user and pwd and to):
        return False
    m = EmailMessage()
    m["Subject"], m["From"], m["To"] = subject, user, to
    m.set_content(body)
    if html_body:
        m.add_alternative(html_body, subtype="html")
    with smtplib.SMTP_SSL(os.environ.get("SMTP_HOST", "smtp.gmail.com"), 465, timeout=60) as s:
        s.login(user, pwd)
        s.send_message(m)
    return True


def notify(ch, crit):
    new_ok = [r for r in ch["new"] if r["price"] and eff_ppm(r) <= r["crit"]["limit_zl_m2"]]
    parts = []
    if ch["crossed"]:
        parts.append(f"{len(ch['crossed'])} poniżej limitu")
    if ch["drops"]:
        best = min(ch["drops"], key=lambda x: (x[0]["price"] - x[1]) / x[1])
        parts.append(f"{len(ch['drops'])} obniżek (np. {best[0]['investment']} {best[0]['name']} "
                     f"{(best[0]['price'] - best[1]) / best[1] * 100:+.1f}%)")
    if new_ok:
        parts.append(f"{len(new_ok)} nowych w limicie")
    if not parts:
        return
    msg = "; ".join(parts).replace('"', "'")
    powiadom("Mieszkania Gdańsk", msg)


def merge_reviews(con):
    """Oceny opisów od Claude (dane/oceny_claude.json) -> tabela wt_reviews."""
    p = os.path.join(DATA, "oceny_claude.json")
    if not os.path.exists(p):
        return
    try:
        with open(p, encoding="utf-8") as f:
            d = json.load(f)
    except ValueError:
        return
    for o in d.get("oceny", []):
        if o.get("key") and o.get("tekst"):
            con.execute("INSERT OR REPLACE INTO wt_reviews VALUES(?,?,?,?)",
                        (o["key"], o.get("data") or d.get("data"), o.get("werdykt"), o["tekst"]))
            if o.get("parter"):
                con.execute("INSERT OR REPLACE INTO wt_reviews_parter VALUES(?,?)", (o["key"], o["parter"]))
            else:
                con.execute("DELETE FROM wt_reviews_parter WHERE key=?", (o["key"],))
    con.commit()


def wt_changes(view, today, c):
    new = [v for v in view if v["active"] and v["first_seen"] == today and v["in_limit"]]
    drops = [v for v in view if v["active"] and v["drop"] and v["drop"]["date"] == today and spadek(v["drop"]["prev"], v["drop"]["now"])]
    good_new = [v for v in new if v["score"] >= c.get("powiadom_od_oceny", 65)]
    return new, drops, good_new


def wt_report_md(view, new, drops, today):
    out = ["### Rynek wtórny"]
    if not new and not drops:
        out.append("Brak nowych ogłoszeń w limicie ani obniżek.")
    for v in sorted(new, key=lambda v: -v["score"])[:15]:
        out.append(f"- nowe, ocena {v['score']}: [{v['title']}]({v['sources'][0]['url']}) – {v['area']:.1f} m², "
                   f"{v['rooms']} pok., p. {v['floor']}, {v['year'] or '?'} r., {zl(v['price'])} zł, {v['district'] or ''}")
    for v in drops[:15]:
        d = v["drop"]
        out.append(f"- obniżka {(d['now'] - d['prev']) / d['prev'] * 100:+.1f}%: [{v['title']}]({v['sources'][0]['url']}) "
                   f"{zl(d['prev'])} → {zl(d['now'])} zł")
    return "\n".join(out) + "\n"


def zablokuj(sciezka, czekaj_s=45 * 60):
    """Jeden przebieg naraz na tym komputerze (launchd, zadanie ocen Claude, ręczne uruchomienie).

    Drugi przebieg czeka na koniec pierwszego (zamiast nadpisać mu bazę w trakcie), a potem pobiera świeży stan
    z chmury. Blokada znika sama, gdy proces się kończy (także po błędzie)."""
    import fcntl
    os.makedirs(os.path.dirname(sciezka), exist_ok=True)
    f = open(sciezka, "w")
    koniec = time.time() + czekaj_s
    while True:
        try:
            fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
            return f
        except BlockingIOError:
            if time.time() > koniec:
                raise SystemExit("Inny przebieg trwa ponad %d min – przerywam." % (czekaj_s // 60))
            print("Trwa inny przebieg – czekam…", flush=True)
            time.sleep(15)


def main(argv):
    blokada = zablokuj(os.path.join(DATA, ".przebieg.lock"))  # noqa: F841 – trzymana do końca procesu
    cfg = load_config()
    crit = cfg["kryteria"]
    today = dt.date.today().isoformat()
    import chmura
    if "--chmura" in argv:             # laptop domowy / Mac: klucze z pliku .env (GitHub Actions ma je w otoczeniu)
        chmura.zaladuj_env()
    w_chmurze = chmura.wlaczona()
    if w_chmurze:
        chmura.pobierz_stan()          # baza i pliki z poprzedniego uruchomienia (Supabase Storage)
    con = connect()
    if w_chmurze and "--pomin-jesli-zrobione" in argv:
        # zapasowy przebieg w GitHub Actions: jeśli dziś już było pobranie (laptop domowy, Mac albo wcześniejszy
        # przebieg GitHuba – crony GitHuba potrafią się spóźnić i odpalić dwa razy) – nic nie rób
        if con.execute("SELECT 1 FROM runs WHERE date=?", (today,)).fetchone():
            print("Dzisiejsze pobranie już było – pomijam.")
            return 0
    only_report = "--tylko-raport" in argv
    errors = []
    # prawdziwe dojścia piesze (OpenStreetMap) – zapamiętywane; limit nowych tras na jedno uruchomienie
    budget = cfg.get("pieszo_nowych_tras_max", 400)
    for a in argv:
        if a.startswith("--pieszo="):
            budget = int(a.split("=", 1)[1])
    ocena.WALK = ocena.Walker(con, budget)
    ocena.BUDZET = cfg.get("rynek_wtorny", {}).get("cena_max", 800000)
    ocena.STREFY = cfg.get("strefy", {})
    ocena.KWOTA_PELNE = cfg.get("ocena", {}).get("kwota_pelne_pkt_do", 650000)
    ocena.PKM_PKT = tuple(cfg.get("ocena", {}).get("pkm_pkt", ocena.PKM_PKT))
    ocena.PKM_LIMIT = cfg.get("ocena", {}).get("pkm_limit", ocena.PKM_LIMIT)
    if not only_report:
        import zycie
        if not zycie.odswiez(30):          # punkty z OpenStreetMap do oceny „życia okolicy” (co ok. 30 dni)
            errors.append("życie okolicy: nie udało się pobrać danych z OpenStreetMap")
    if only_report:
        first_run, flats = False, []
    else:
        flats, ok, errs = collect(cfg)
        errors += errs                     # nie nadpisywać wcześniejszych błędów (np. życie okolicy)
        first_run = store(con, flats, ok, today, errors)
        totals = dict(zrodlo_deweloperuch.META and {k: v[1] for k, v in zrodlo_deweloperuch.META.items()})
        if zrodla_inne is not None:
            totals.update(getattr(zrodla_inne, "TOTALS", {}))
        totals.update(cfg.get("lokali_lacznie", {}))          # ręczne wartości mają pierwszeństwo
        for name, total in totals.items():
            con.execute("INSERT OR REPLACE INTO investments VALUES(?,?,?)", (name, int(total), today))
        con.commit()
    start = [] if only_report else sprawdz_zapowiedzi(con, cfg, today, errors)
    rows = flats_view(con)
    pages = cfg.get("strony_deweloperow", {})
    for r in rows:
        # deweloperuch.pl nie ma linków do lokali u dewelopera -> strona inwestycji u dewelopera;
        # pozostałe źródła już linkują do strony dewelopera (lokal, karta PDF albo inwestycja).
        r["dev_url"] = pages.get(r["investment"]) if r["source"] == "deweloperuch" else r["url"]
        r["history_url"] = r["url"] if r["source"] == "deweloperuch" else None
        r["gym"] = bool(cfg.get("udogodnienia", {}).get(r["investment"], {}).get("silownia"))
    # zdjęcie inwestycji do kart lokali (strona inwestycji, cache 30 dni); błąd nie przerywa przebiegu
    try:
        import foto_inwestycji
        strony = {}
        for r in rows:
            if r["active"] and r["investment"] not in strony and r.get("dev_url"):
                strony[r["investment"]] = r["dev_url"].split("#")[0]
        foto_inwestycji.odswiez(con, strony, today)
        if not only_report:
            errors += foto_inwestycji.ERRORS
        fot = foto_inwestycji.mapa(con, cfg)
        for r in rows:
            if fot.get(r["investment"]):
                r["photos"] = [fot[r["investment"]]]
    except Exception as ex:  # noqa: BLE001
        errors.append(f"zdjęcia inwestycji: {ex}")
    annotate(rows, cfg)
    score_primary(con, rows, cfg, today)
    ch = changes(rows, crit, today, first_run) if not only_report else dict(crossed=[], drops=[], rises=[], new=[], gone=[])
    n_watch = sum(1 for r in rows if r["active"] and r["watch"])

    # --- rynek wtórny
    wt_cfg = cfg.get("rynek_wtorny", {})
    view, wt_new, wt_drops, wt_good = [], [], [], []
    if wt_cfg.get("wlaczony"):
        rynek_wtorny.ERRORS.clear()
        rynek_wtorny.init_db(con)
        wt_first = con.execute("SELECT COUNT(*) FROM wt_listings").fetchone()[0] == 0
        if not only_report:
            rynek_wtorny.collect_and_store(con, cfg, today)
        # ręcznie dodane ogłoszenia (przy --tylko-raport tylko nowe na liście)
        rynek_wtorny.fetch_pinned(con, cfg, today, only_new=only_report)
        if not only_report:
            errors += rynek_wtorny.ERRORS
        merge_reviews(con)
        view = rynek_wtorny.build_view(con, cfg, today)
        con.commit()                                   # zapamiętane trasy piesze
        same_as_developer(view, rows, cfg, today)
        rynek_wtorny.to_review(view, cfg, today, os.path.join(DATA, "do_oceny.json"))
        if not wt_first and not only_report:
            wt_new, wt_drops, wt_good = wt_changes(view, today, wt_cfg)

    # --- ceny transakcyjne z RCN (budynek oferty; sprzedaż zniknętych ogłoszeń); błąd RCN nie psuje przebiegu
    rcn_inw, rcn_do = {}, None
    try:
        import rcn
        if not only_report or "--rcn" in argv:
            rcn.odswiez(con, rcn.kolejka(view, rows, cfg), today, limit=wt_cfg.get("rcn_zapytan_max", rcn.LIMIT_ZAPYTAN))
            errors += rcn.ERRORS
        rcn_inw = rcn.dopisz(con, view, rows, today)
        rcn_do = rcn.najnowszy_akt(con)
        con.commit()
    except Exception as ex:  # noqa: BLE001
        errors.append(f"RCN (ceny transakcyjne): {ex}")

    if not only_report:
        md = report_md(ch, today, first_run, n_watch, errors)
        if wt_cfg.get("wlaczony"):
            md += "\n" + wt_report_md(view, wt_new, wt_drops, today)
        with open(LOG, "a", encoding="utf-8") as f:
            f.write(md + "\n")
        con.execute("INSERT INTO runs VALUES(?,?,?,?)", (today, dt.datetime.now().isoformat(timespec="seconds"),
                                                         len(flats), json.dumps(errors, ensure_ascii=False)))
        con.commit()
        print(md)
    invs = investments_view(con, rows, crit, cfg)
    last = con.execute("SELECT finished, errors FROM runs ORDER BY finished DESC LIMIT 1").fetchone()
    if only_report and last:
        errors = json.loads(last[1] or "[]")
    extra = dict(wnetrze=dict(cfg.get("wnetrze", {}), kwota_pelne=ocena.KWOTA_PELNE), kredyt=cfg.get("kredyt", {}), mediany=cfg.get("mediany_dzielnic", {}),
                 stops=rynek_wtorny.load_stops(), info=cfg.get("inwestycje_info", {}),
                 zapowiedzi=zapowiedzi_view(con, cfg), promocje=cfg.get("promocje", {}),
                 lastRun=last[0] if last else None, rcnInw=rcn_inw, rcnDo=rcn_do,
                 runStats=rynek_wtorny.run_stats(con, cfg, view) if wt_cfg.get("wlaczony") else None)
    html_path = dashboard.write(rows, crit, today, errors, os.path.join(DATA, "raport.html"), invs,
                                cfg.get("kryteria_inwestycyjne"), view, wt_cfg, extra)
    print(f"Raport: {html_path}")
    if cfg.get("powiadomienia", True) and "--bez-powiadomien" not in argv and not only_report:
        if not first_run:
            notify(ch, crit)
        if wt_good or wt_drops:
            parts = []
            if wt_good:
                b = max(wt_good, key=lambda v: v["score"])
                parts.append(f"{len(wt_good)} nowych z wysoką oceną, np. {b['score']} pkt: {b['district'] or ''} "
                             f"{b['area']:.0f} m², {zl(b['price'])} zł – raport: panel „Od wczoraj” (odśwież stronę)")
            if wt_drops:
                parts.append(f"{len(wt_drops)} obniżek")
            msg = "; ".join(parts).replace('"', "'")
            powiadom("Rynek wtórny – Gdańsk", msg)
    for z in start:
        tresc = f"{z['name']}: strona się zmieniła, sprzedaż mogła ruszyć"
        print(tresc)
        if cfg.get("powiadomienia", True) and "--bez-powiadomien" not in argv:
            powiadom("Mieszkania Gdańsk", tresc)
        if w_chmurze:
            try:
                wyslij_mail(tresc, f"Sprawdź: {z['url']}\n{z.get('opis', '')}")
            except Exception as ex:  # noqa: BLE001
                print("mail nie wyszedł:", ex)
    if w_chmurze:
        con.commit()
        con.close()
        chmura.wyslij_dane_raportu(dashboard.LAST_DATA)
        chmura.wyslij_stan()
        dashboard.write_web(os.path.join(ROOT, "web", "index.html"), os.environ["SUPABASE_URL"],
                            os.environ.get("SUPABASE_PUBLISHABLE_KEY", ""))
        if not only_report:
            try:
                mail_podsumowanie(today, ch, view, wt_drops, os.environ.get("APP_URL", ""))
                # stan „wysłane mailem” powstaje po wysłaniu stanu do chmury – bez tego kolejny przebieg
                # nie wiedział, co już poszło (2026-12-20)
                chmura.wyslij(os.path.join(DATA, "wyslane_mailem.json"), "db/wyslane_mailem.json")
            except Exception as ex:  # noqa: BLE001
                print("mail nie wyszedł:", ex)
    if "--otworz" in argv:
        subprocess.run(["open", html_path], check=False)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
