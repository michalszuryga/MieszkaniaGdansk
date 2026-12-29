"""Link oferty połączonej z kilku ogłoszeń ma prowadzić do aktywnego ogłoszenia, nawet gdy zdjęte było tańsze."""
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


class LinkOfertyTest(unittest.TestCase):
    def widok(self, *ogloszenia):
        con = sqlite3.connect(":memory:")
        w.init_db(con)
        for i, (src, cena, aktywne) in enumerate(ogloszenia):
            con.execute("""INSERT INTO wt_listings(key, source, ext_id, url, title, price, area, rooms, floor, year, district, street,
                           lat, lon, loc, details_ok, first_seen, last_seen, gone_date, active)
                           VALUES(?,?,?,?,'x',?,49.9,2,2,2015,'Łostowice','Jana Kielasa',54.32,18.58,'ulica',1,?,?,?,?)""",
                        (f"{src}|{i}", src, str(i), f"https://{src}/{i}", cena, f"2026-11-2{i}", "2026-12-29",
                         None if aktywne else "2026-11-24", int(aktywne)))
        v = w.build_view(con, CFG, "2026-12-29")
        self.assertEqual(len(v), 1)
        return v[0]

    def test_zdjete_tansze_nie_jest_pierwsze(self):
        v = self.widok(("trojmiasto", 547000, False), ("trojmiasto", 587000, True), ("otodom", 577000, True))
        self.assertEqual([s["url"] for s in v["sources"]], ["https://otodom/2", "https://trojmiasto/1", "https://trojmiasto/0"])
        self.assertEqual(v["key"], "trojmiasto|0")      # stały identyfikator: ulubione i notatki zostają
        self.assertEqual(v["price"], 577000)

    def test_wszystkie_zdjete(self):
        v = self.widok(("trojmiasto", 547000, False), ("otodom", 540000, False))
        self.assertFalse(v["active"])
        self.assertEqual(v["sources"][0]["url"], "https://otodom/1")


class ZdjeteTrojmiastoTest(unittest.TestCase):
    BAZA = "https://ogloszenia.trojmiasto.pl/"
    URL = BAZA + "nieruchomosci-sprzedam-rynek-wtorny/2-pokoje-ogl66587574.html"

    def test_przekierowania(self):
        for koniec, wynik in ((self.URL, True), (self.BAZA + "?1284441969", False), (self.BAZA, False),
                              (self.BAZA + "x/zablokowane-ogl66587574.html", False), (self.BAZA + "zgoda.html", None)):
            odp = mock.MagicMock()
            odp.__enter__.return_value = odp
            odp.geturl.return_value, odp.read.return_value = koniec, b""
            with mock.patch.object(w.urllib.request, "urlopen", return_value=odp):
                self.assertIs(w.still_live("trojmiasto", self.URL), wynik, koniec)


if __name__ == "__main__":
    unittest.main()
