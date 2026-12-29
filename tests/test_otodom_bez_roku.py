"""Ogłoszenia Otodom bez roku budowy i prywatne z rynku pierwotnego (filtr „rok od” po cichu je gubi)."""
import os
import sqlite3
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app"))
import rynek_wtorny as w  # noqa: E402

CFG = {"rynek_wtorny": {"rok_min": 2000, "obserwuj_do_ceny": 850000, "metraz_min": 38}}


def og(kod, seller="biuro"):
    return dict(source="otodom", url=f"https://www.otodom.pl/pl/oferta/x-ID{kod}", seller=seller)


class BezRokuTest(unittest.TestCase):
    def setUp(self):
        self.con = sqlite3.connect(":memory:")
        w.init_db(self.con)
        self.strony = []
        self.listy = {"": [og("nowy"), og("stary"), og("bez")], "&buildYearMax=1999": [og("stary")],
                      "&ownerTypeSingleSelect=PRIVATE": [og("cesja", "prywatny"), og("biuro")]}
        self.org = w._otodom_lista

        def lista(cfg, filtr, strony, rynek="wtorny"):
            self.strony.append(strony)
            return self.listy[filtr]
        w._otodom_lista = lista

    def tearDown(self):
        w._otodom_lista = self.org

    def kody(self, dzien="2026-12-29"):
        return [f["url"][-5:].strip("D") for f in w.otodom_dodatkowe(CFG, self.con, dzien, [og("nowy")])]

    def test_tylko_bez_roku_i_prywatne(self):
        wynik = [w._oto_kod(f["url"]) for f in w.otodom_dodatkowe(CFG, self.con, "2026-12-29", [og("nowy")])]
        self.assertEqual(wynik, ["IDbez", "IDcesja"])

    def test_pelne_raz_na_tydzien(self):
        for dzien, ile in (("2026-12-29", 20), ("2026-12-30", 2), ("2027-01-04", 2), ("2027-01-05", 20)):
            self.strony.clear()
            self.kody(dzien)
            self.assertEqual(self.strony[0], ile, dzien)

    def test_zepsuty_filtr_to_blad(self):
        self.listy["&buildYearMax=1999"] = []
        with self.assertRaises(RuntimeError):
            self.kody()
        self.assertIsNone(self.con.execute("SELECT 1 FROM wt_stan").fetchone())


class RokZOpisuTest(unittest.TestCase):
    def test_rok(self):
        for t, rok in (("Budynek z 2016 r. (ROBYG), winda", 2016), ("budynek został oddany do użytkowania w 2021 roku", 2021),
                       ("Rok budowy: 1974", 1974), ("blok wybudowany w 2008", 2008),
                       ("mieszkanie po remoncie w 2023 roku", None), ("wydanie w maju 2027", None), ("", None)):
            self.assertEqual(w.rok_z_opisu(t), rok, t)

    def test_stary(self):
        r = lambda t, y=None: dict(year=y, title="", descr=t)  # noqa: E731
        self.assertTrue(w.stary_bez_roku(r("Wielka płyta, klatka po remoncie")))
        self.assertTrue(w.stary_bez_roku(r("Budynek z lat 70., ocieplony")))
        self.assertFalse(w.stary_bez_roku(r("nowoczesny blok z windą")))
        self.assertFalse(w.stary_bez_roku(r("Wielka płyta", 2005)))


if __name__ == "__main__":
    unittest.main()
