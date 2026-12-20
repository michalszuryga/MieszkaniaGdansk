"""Wybór zdjęcia inwestycji ze strony dewelopera (bez sieci)."""
import os
import sqlite3
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app"))
import foto_inwestycji as fi  # noqa: E402


class WyborTest(unittest.TestCase):
    def test_og_image(self):
        h = '<meta property="og:image" content="/img/osiedle.jpg?a=1&amp;b=2">'
        self.assertEqual(fi.wybierz(h, "https://dev.pl/inw/"), "https://dev.pl/img/osiedle.jpg?a=1&b=2")

    def test_logo_pomijane_i_pierwsze_zdjecie(self):
        h = ('<meta property="og:image" content="https://dev.pl/es_logo_1200x630.jpg">'
             '<img src="/m/ikona-150x150.jpg"><img data-src="/m/wizualizacja.webp">')
        self.assertEqual(fi.wybierz(h, "https://dev.pl/"), "https://dev.pl/m/wizualizacja.webp")

    def test_brak(self):
        self.assertIsNone(fi.wybierz("<html><img src='/logo.png'></html>", "https://dev.pl/"))

    def test_nadpisanie_z_configu(self):
        con = sqlite3.connect(":memory:")
        fi.init_db(con)
        con.executemany("INSERT INTO inv_foto VALUES(?,?,?,?)",
                        [("A", "u", "https://a/1.jpg", "2026-12-20"), ("B", "u", "https://b/1.jpg", "2026-12-20")])
        cfg = {"inwestycje_info": {"A": {"foto": "https://a/reczne.jpg"}, "B": {"foto": ""}}}
        self.assertEqual(fi.mapa(con, cfg), {"A": "https://a/reczne.jpg"})


if __name__ == "__main__":
    unittest.main()
