"""Szczegóły ogłoszenia z trojmiasto.pl: zdjęcia, adres i położenie (bez sieci)."""
import json
import os
import sqlite3
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app"))

import rynek_wtorny as rw  # noqa: E402

F = "https://s-trojmiasto.pl/ogloszenia/foto/1/{}/{}_900x700.jpg"


def strona(ld=True, adres="ul. Hermesa&nbsp;<br>40"):
    dane = json.dumps({"@type": ["Product", "Apartment"], "image": [F.format(10, 1), F.format(10, 2)]})
    return (f'<script type="application/ld+json">{dane if ld else "{}"}</script>'
            f'<img data-src="{F.format(10, 1)}"><img data-src="{F.format(10, 2)}">'
            f'<span>Lokalizacja</span><span> Gdańsk&nbsp;<br>{adres}</span><span>Powierzchnia</span><span>59,8</span>'
            '<div class="ogl__description">Opis mieszkania</div>'
            f'<a href="x"><img data-src="{F.format(99, 1)}"></a>')


class Zdjecia(unittest.TestCase):
    def test_bez_podobnych_ofert(self):
        for ld in (True, False):
            self.assertEqual(json.loads(rw._trm_foto(strona(ld))), [F.format(10, 1), F.format(10, 2)])

    def test_ogloszenie_bez_zdjec(self):
        self.assertIsNone(rw._trm_foto(f'<div class="ogl__description">x</div><img data-src="{F.format(99, 1)}">'))
        self.assertIsNone(rw._trm_foto(f'<img data-src="{F.format(99, 1)}">'))


class Adres(unittest.TestCase):
    def test_pola(self):
        for a, b, tytul, wynik in (
                ("ul. Hermesa", "40", "Gdańsk Osowa | 59,8 m²", ("Osowa", "ul. Hermesa 40")),
                ("Obrońców Wybrzeża", "10C", "Mieszkanie po remoncie", (None, "Obrońców Wybrzeża 10C")),
                ("ul. Hermesa", "Powierzchnia", "", (None, "ul. Hermesa")),
                ("Duivendijk 2", "Dąbka", "", (None, "Dąbka")),
                ("Kokoszki", "1", "", ("Kokoszki", None)),
                ("Śródmieście", "3 Maja", "", ("Śródmieście", "3 Maja")),
                ("Oliwa", "Aleja Grunwaldzka", "", ("Oliwa", "Aleja Grunwaldzka")),
                ("Trawki", "Powierzchnia", "", ("Trawki", None))):
            self.assertEqual(rw._trm_adres(a, b, tytul), wynik, (a, b))

    def test_cala_strona(self):
        with mock.patch.object(rw, "_get", lambda *a, **k: strona()):
            d = rw.trojmiasto_details({"url": "https://x", "title": "Gdańsk Osowa"})
        self.assertEqual((d["district"], d["street"], len(json.loads(d["photos"]))), ("Osowa", "ul. Hermesa 40", 2))


class DlugaUlica(unittest.TestCase):
    def test_odcinek_przy_dzielnicy(self):
        con = sqlite3.connect(":memory:")
        rw.init_db(con)
        for i in range(3):
            con.execute("INSERT INTO wt_listings(key, district, lat, lon, loc) VALUES(?, 'Oliwa', 54.41, 18.56, 'ulica')", (i,))
        det = {"district": "Oliwa", "street": "Aleja Grunwaldzka"}
        pkt = [(54.3754, 18.6166), (54.4123, 18.5663), (54.4024, 18.5714)]
        with mock.patch.dict(rw._CENTROIDS, clear=True), mock.patch.object(rw, "geocode", lambda *a: pkt):
            rw.fix_location(con, det, {})
        self.assertEqual((det["lat"], det["lon"], det["loc"]), (54.4123, 18.5663, "ulica_dluga"))


if __name__ == "__main__":
    unittest.main()
