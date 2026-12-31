"""Codzienne sprawdzanie ogłoszeń spoza listy wyników odświeża też cenę (2026-12-29: 749 tys. w raporcie, 949 tys. na stronie)."""
import json
import os
import sqlite3
import sys
import unittest
from unittest import mock

APP = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app")
sys.path.insert(0, APP)
import rynek_wtorny as w  # noqa: E402

with open(os.path.join(APP, "config.json"), encoding="utf-8") as _f:
    CFG = json.load(_f)
C = CFG["rynek_wtorny"]


def otodom(cena, waluta="PLN"):
    ad = dict(status="active", target=dict(Price=cena), characteristics=[dict(key="price", value=str(cena), currency=waluta)])
    dane = json.dumps(dict(props=dict(pageProps=dict(ad=ad))), separators=(",", ":"))
    return f'<script id="__NEXT_DATA__" type="application/json">{dane}</script>'


def trojmiasto(cena):
    inne = '<script type="application/ld+json">{"@type":"BreadcrumbList"}</script>'
    return inne + ('<script type="application/ld+json">{"@type":["Product","Apartment"],"offers":{"@type":"Offer",'
                   f'"price":{cena},"priceCurrency":"PLN"}}}}</script>')


class CenaTest(unittest.TestCase):
    def test_odczyt(self):
        self.assertEqual(w._cena_ze_strony("otodom", otodom(949000)), 949000)
        self.assertEqual(w._cena_ze_strony("otodom", otodom(829000).replace('"Price":829000', '"Area":"50"')), 829000)
        self.assertIsNone(w._cena_ze_strony("otodom", otodom(180000, "EUR")))
        self.assertEqual(w._cena_ze_strony("trojmiasto", trojmiasto(619000)), 619000)
        for src in ("otodom", "trojmiasto"):
            self.assertIsNone(w._cena_ze_strony(src, "<html>nic</html>"))


class PrzebiegTest(unittest.TestCase):
    def setUp(self):
        self.con = sqlite3.connect(":memory:")
        w.init_db(self.con)

    def dodaj(self, nr, src="otodom", cena=749000, rok=2015, widziane="2026-12-20", area=50.0):
        key, url = f"{src}|{nr}", f"https://{src}/oferta/ogl{nr}.html"
        self.con.execute("""INSERT INTO wt_listings(key, source, ext_id, url, title, price, area, rooms, floor, year, district,
                            street, lat, lon, loc, details_ok, first_seen, last_seen, active, photos)
                            VALUES(?,?,?,?,'x',?,?,2,2,?,'Łostowice','Jana Kielasa',54.32,18.58,'ulica',1,'2026-11-20',?,1,'[]')""",
                         (key, src, str(nr), url, cena, area, rok, widziane))
        self.con.execute("INSERT INTO wt_prices VALUES(?,'2026-11-20',?)", (key, cena))
        return key, url

    def przebieg(self, strony):
        def odp(req, timeout=0):
            r = mock.MagicMock()
            r.__enter__.return_value = r
            r.geturl.return_value, r.read.return_value = req.full_url, strony[req.full_url].encode()
            return r
        with mock.patch.object(w, "otodom_search", return_value=[]), mock.patch.object(w, "trojmiasto_search", return_value=[]), \
                mock.patch.object(w, "otodom_dodatkowe", return_value=[]), mock.patch.object(w.time, "sleep"), \
                mock.patch.object(w.urllib.request, "urlopen", side_effect=odp):
            w.collect_and_store(self.con, CFG, "2026-12-31")

    def ceny(self, key):
        return self.con.execute("SELECT date, price FROM wt_prices WHERE key=? ORDER BY date", (key,)).fetchall()

    def test_nowa_cena_i_historia(self):
        a, ua = self.dodaj(1)
        b, ub = self.dodaj(2, "trojmiasto", 629000, area=60.0)
        c_, uc = self.dodaj(3, cena=500000, area=70.0)
        d, ud = self.dodaj(4, cena=600000, area=80.0)
        self.przebieg({ua: otodom(949000), ub: trojmiasto(619000), uc: otodom(500000), ud: otodom(60000)})
        self.assertEqual(self.ceny(a), [("2026-11-20", 749000), ("2026-12-31", 949000)])
        self.assertEqual(self.ceny(b)[-1], ("2026-12-31", 619000))
        self.assertEqual(len(self.ceny(c_)), 1)
        self.assertEqual(len(self.ceny(d)), 1)            # dziesięć razy taniej = błąd odczytu
        v = {x["key"]: x for x in w.build_view(self.con, CFG, "2026-12-31")}
        self.assertEqual(v[a]["price"], 949000)           # po podwyżce zostaje w raporcie, ale poza limitem
        self.assertTrue(v[a]["active"])
        self.assertFalse(v[a]["in_limit"])
        self.assertEqual(v[b]["drop"], dict(date="2026-12-31", prev=629000, now=619000))

    def test_kolejka(self):
        for i in range(20):
            self.dodaj(i, rok=1975, widziane="2026-12-01")        # stary blok: nie ma go w raporcie
        for i in range(20, 40):
            self.dodaj(i, widziane=f"2026-12-{i - 10}")
        q = [k for k, _, _ in w.kolejka_sprawdzenia(self.con, C, {"otodom|20"}, {"otodom"}, 10)]
        self.assertEqual(q[:8], [f"otodom|{i}" for i in range(21, 29)])
        self.assertEqual(len(q), 10)
        self.assertEqual(len(w.kolejka_sprawdzenia(self.con, C, set(), {"otodom"}, 100)), 40)
        self.con.execute("UPDATE wt_listings SET price=990000 WHERE key='otodom|21'")       # podrożała ponad próg: dalej w raporcie
        self.assertEqual(w.kolejka_sprawdzenia(self.con, C, {"otodom|20"}, {"otodom"}, 10)[0][0], "otodom|21")
        self.assertEqual(w.kolejka_sprawdzenia(self.con, C, set(), {"trojmiasto"}, 100), [])


if __name__ == "__main__":
    unittest.main()
