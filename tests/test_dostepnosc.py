"""Odsiewanie lokali zajętych u dewelopera i obowiązkowe dopłaty (bez sieci)."""
import os
import sys
import unittest
import urllib.error
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app"))
import dostepnosc as d  # noqa: E402
import monitor as m  # noqa: E402
import ocena  # noqa: E402


def lokale(*nazwy):
    return [dict(source="deweloperuch", name=n, price=500000) for n in nazwy]


def nazwy(lista):
    return [f["name"] for f in lista]


class CzytnikiTest(unittest.TestCase):
    def test_numer(self):
        for nazwa, oczekiwany in (("B1 - B1.M38", "b1.m38"), ("A1/9M10", "a1.9m10"), ("C_2M20", "c.2m20"),
                                  ("F/104", "f.104"), ("WO/P3/15", "wo.p3.15")):
            self.assertEqual(d.numer(nazwa), oczekiwany)
        self.assertNotEqual(d.numer("B.1.02"), d.numer("B.10.2"))

    def test_statusy(self):
        self.assertEqual(d.domesta('{\\"localNumber\\":\\"B.6.5\\",\\"price\\":1,\\"status\\":\\"reserved\\"},'
                                   '{\\"localNumber\\":\\"B.6.6\\",\\"price\\":1,\\"status\\":\\"free\\"}'),
                         {"b.6.5": False, "b.6.6": True})
        self.assertEqual(d.spravia('{"id":"ZSPWSK_1_A1_4","status":"W","x":1},{"id":"ZSPWSK_2_A2_167","status":"Z"}'),
                         {"a1.4": True, "a2.167": False})
        self.assertEqual(d.unidevelopment("<b>Mieszkanie F/95</b> <i>Dostępne</i> <b>Mieszkanie F/92</b> <i>Zarezerwowane</i>"),
                         {"f.95": True, "f.92": False})
        self.assertEqual(d.robyg('<div class="item" data-url="x" data-status="3"><b>A1.9M11</b></div>'
                                 '<div class="item" data-url="y" data-status="6"><b>A1.9M10</b></div>'),
                         {"a1.9m11": True, "a1.9m10": False})

    def test_gorski_wolny_nie_ma_statusu(self):
        s = ('{"@type":"Apartment","name":"Mieszkanie B55","containedInPlace":{}},'
             '{"@type":"Apartment","name":"Mieszkanie B41","additionalProperty":{"@type":"PropertyValue","name":"Status",'
             '"value":"zarezerwowane"},"containedInPlace":{}}')
        self.assertEqual(d.gorski(s), {"b55": True, "b41": False})

    def test_lipy(self):
        self.assertTrue(d.lipy("<p>Dostępny A.03.11</p>"))
        self.assertTrue(d.lipy("<p>Rabat 45 700 zł</p><p>A.02.11</p>"))
        self.assertFalse(d.lipy("<p>Niedostępny A.03.12</p>"))
        self.assertFalse(d.lipy("<p>Niedostępny A.03.12 Rabat 10 zł</p>"))


class BezZajetychTest(unittest.TestCase):
    def czytnik(self, wynik):
        p = mock.patch.dict(d.STRONY, {"X": lambda _l: wynik})
        p.start()
        self.addCleanup(p.stop)

    def test_zostaja_tylko_wolne(self):
        self.czytnik({"a.1": True, "a.2": False})
        self.assertEqual(nazwy(d.bez_zajetych("X", lokale("A.1", "A.2", "A.3"))), ["A.1"])

    def test_zmiana_strony_nie_kasuje_oferty(self):
        self.czytnik({})
        with self.assertRaises(RuntimeError):
            d.bez_zajetych("X", lokale("A.1"))
        self.czytnik({"a.1": True, "z.9": True})
        with self.assertRaises(RuntimeError):
            d.bez_zajetych("X", lokale(*[f"A.{i}" for i in range(1, 11)]))

    def test_lista_reczna(self):
        zajete = {"Y": {"sprawdzone": "2026-12-27", "lokale": ["WO/P3/15"]}}
        self.assertEqual(nazwy(d.bez_zajetych("Y", lokale("WO/P3/15", "WO/P3/20"), zajete)), ["WO/P3/20"])
        self.assertEqual(nazwy(d.bez_zajetych("Z", lokale("WO/P3/15"), zajete)), ["WO/P3/15"])

    def test_bravo_brak_strony_to_sprzedane_a_inny_blad_przerywa(self):
        def strona(url):
            if "m38" in url:
                raise urllib.error.HTTPError(url, 404, "", {}, None)
            return "<b>Status</b> Rezerwacja" if "m23" in url else "<b>Status</b> Dostępne"
        with mock.patch.object(d, "pobierz", strona), mock.patch.object(d.time, "sleep"):
            self.assertEqual(nazwy(d.bez_zajetych("Javorova II", lokale("B1 - B1.M38", "B2 - B2.M23", "B1 - B1.M25"))),
                             ["B1 - B1.M25"])
        with mock.patch.object(d, "pobierz", side_effect=urllib.error.HTTPError("", 503, "", {}, None)):
            with self.assertRaises(urllib.error.HTTPError):
                d.bez_zajetych("Javorova II", lokale("B1 - B1.M25"))

    def test_niepelna_lista_kusocinskiego_to_blad(self):
        with mock.patch.object(d, "pobierz", lambda _u: "Znaleziono 3 oferty Mieszkanie F/95 Dostępne"), \
                mock.patch.object(d.time, "sleep"):
            with self.assertRaises(RuntimeError):
                d.bez_zajetych("Kusocińskiego bud. B", lokale("F/95"))


class CollectTest(unittest.TestCase):
    def test_blad_jednej_strony_nie_psuje_pozostalych(self):
        self.addCleanup(m.POTWIERDZONE.clear)

        def zla(_l):
            raise OSError("brak sieci")
        with mock.patch.dict(d.STRONY, {"Dobra": lambda _l: {"a.1": True, "a.2": False}, "Zla": zla}), \
                mock.patch.object(m.zrodlo_deweloperuch, "fetch", lambda inv, slug: lokale("A.1", "A.2")), \
                mock.patch.object(m.zrodla_inne, "fetch_all", lambda: []), mock.patch.object(m.zrodla_inne, "ERRORS", []), \
                mock.patch.object(m.time, "sleep"):
            flats, ok, errors = m.collect({"deweloperuch": {"Dobra": "x", "Zla": "y", "Bez strony": "z"}})
        self.assertEqual(nazwy(flats), ["A.1", "A.1", "A.2"])
        self.assertEqual(ok, {("deweloperuch", "Dobra"), ("deweloperuch", "Bez strony")})
        self.assertEqual(m.POTWIERDZONE, {("deweloperuch", "Dobra")})
        self.assertEqual(len(errors), 1)
        self.assertIn("Zla", errors[0])


class DoplatyTest(unittest.TestCase):
    def test_obowiazkowe_w_koszcie_calkowitym(self):
        kc = {"wklad_wlasny": 200000}
        bez = ocena.koszt(564440, 39.7, "pierwotny", kc, stan_deweloperski=True)
        z = ocena.koszt(564440, 39.7, "pierwotny", kc, stan_deweloperski=True, obowiazkowe=50000)
        self.assertEqual(z["total"] - bez["total"], 50000)
        self.assertEqual(z["kredyt"] - bez["kredyt"], 50000)
        self.assertEqual((bez["obowiazkowe"], z["obowiazkowe"]), (0, 50000))


if __name__ == "__main__":
    unittest.main()
