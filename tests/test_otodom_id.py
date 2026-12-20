"""Wstawki Otodom z numerem tymczasowym (9000…) nie mogą być kluczem ogłoszenia."""
import os
import sqlite3
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app"))
import rynek_wtorny as w  # noqa: E402


class OtodomIdTest(unittest.TestCase):
    def setUp(self):
        self.con = sqlite3.connect(":memory:")
        w.init_db(self.con)
        self.con.execute("INSERT INTO wt_listings(key, source, ext_id, url, price, first_seen, last_seen, active) "
                         "VALUES('otodom|68608233','otodom','68608233','https://www.otodom.pl/pl/oferta/stary-tytul-ID4DS8p',"
                         "1,'2026-11-15','2026-12-20',1)")

    def test_kod(self):
        self.assertEqual(w._oto_kod("https://www.otodom.pl/pl/oferta/odbior-w-tym-roku-ID4DS8p?x=1"), "ID4DS8p")
        self.assertIsNone(w._oto_kod("https://www.otodom.pl/pl/oferta/bez-kodu"))

    def test_z_bazy_bez_pobierania(self):
        stare, w.otodom_full = w.otodom_full, lambda url: self.fail("nie powinno pobierać strony")
        try:
            cache = {}
            self.assertEqual(w.otodom_prawdziwe_id(self.con, "https://www.otodom.pl/pl/oferta/nowy-tytul-ID4DS8p", cache),
                             "68608233")
        finally:
            w.otodom_full = stare

    def test_ze_strony(self):
        stare, w.otodom_full = w.otodom_full, lambda url: dict(ext_id="68693113")
        try:
            self.assertEqual(w.otodom_prawdziwe_id(self.con, "https://www.otodom.pl/pl/oferta/wiszace-ogrody-ID4Eedr", {}),
                             "68693113")
        finally:
            w.otodom_full = stare


if __name__ == "__main__":
    unittest.main()
