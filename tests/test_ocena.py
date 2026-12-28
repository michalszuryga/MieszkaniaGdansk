"""Testy rankingu i bezpieczników (biblioteka standardowa). Uruchomienie z katalogu projektu:

    python3 -I -m unittest discover -s tests

Sprawdzamy głównie PORZĄDEK ofert zgodny z kryteriami właściciela (strefy, PKM, budżet, atuty), a nie dokładne
punkty – żeby zmiana wag nie wymagała przepisywania testów, ale rozjechanie rankingu było widać od razu.
"""
import json
import os
import sys
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "app"))

import ocena          # noqa: E402
import rynek_wtorny   # noqa: E402
import sprawdz_oceny  # noqa: E402

CFG = json.load(open(os.path.join(ROOT, "app", "config.json"), encoding="utf-8"))
KC = CFG["kredyt"]
C = CFG["rynek_wtorny"]

# Przystanki testowe: tramwaj we Wrzeszczu i w Łostowicach, planowana PKM przy Niepołomickiej (daleko od tramwaju).
STOPS = [
    dict(nazwa="Wrzeszcz tramwaj", typ="tramwaj", lat=54.3800, lon=18.6000),
    dict(nazwa="Łostowice tramwaj", typ="tramwaj", lat=54.3300, lon=18.5800),
    dict(nazwa="Gdańsk Wrzeszcz", typ="kolej", lat=54.3810, lon=18.6050),
    dict(nazwa="Maćkowy (planowana)", typ="pkm_planowana", lat=54.3100, lon=18.6300),
]
M = 1 / 111000                       # ok. 1 m w stopniach szerokości


def oferta(**kw):
    r = dict(key="t|" + kw.get("district", "x"), source="otodom", title="Mieszkanie", descr="", extras="[]",
             price=640000, area=50.0, rooms=2, floor=2, floors=5, year=2015, district="Wrzeszcz Górny",
             street=None, lat=54.3800 + 300 * M, lon=18.6000, loc="dokladne", seller="prywatny",
             ownership=None, rent=None)
    r.update(kw)
    return r


def ocen(r):
    return rynek_wtorny.score(r, C, {"_gdansk": 13500}, STOPS, KC)


class Ranking(unittest.TestCase):
    def setUp(self):
        ocena.WALK = None
        ocena.BUDZET = C["cena_max"]
        ocena.STREFY = CFG["strefy"]
        ocena.KWOTA_PELNE = CFG.get("ocena", {}).get("kwota_pelne_pkt_do", 650000)
        ocena.PKM_PKT = tuple(CFG.get("ocena", {}).get("pkm_pkt", ocena.PKM_PKT))
        ocena.PKM_LIMIT = CFG.get("ocena", {}).get("pkm_limit", ocena.PKM_LIMIT)
        self.p = mock.patch.object(ocena, "okolica", lambda *a, **k: None)   # bez danych OSM
        self.p.start()

    def tearDown(self):
        self.p.stop()

    def test_kolejnosc_wg_kryteriow_wlasciciela(self):
        wrzeszcz = ocen(oferta(price=640000, year=2015))
        niepolomicka = ocen(oferta(district="Ujeścisko-Łostowice", price=669000, area=57.6, year=2020,
                                   lat=54.3100 + 300 * M, lon=18.6300))
        lostowice = ocen(oferta(district="Ujeścisko-Łostowice", price=790000, area=60, year=2018,
                                lat=54.3300 + 300 * M, lon=18.5800))
        self.assertEqual(wrzeszcz["strefa"], "A")
        self.assertEqual(lostowice["strefa"], "B")
        self.assertEqual(niepolomicka["strefa"], "C")
        self.assertGreater(wrzeszcz["score"], niepolomicka["score"])
        self.assertGreater(wrzeszcz["score"], lostowice["score"])

    def test_letnica_zawsze_w_strefie_b_brzezno_w_a(self):
        daleko, blisko = dict(blisko=1250), dict(blisko=300)
        for t in (daleko, blisko, None):
            self.assertEqual(ocena.strefa("Letnica", t)[0], "B", t)
            self.assertEqual(ocena.strefa("Brzeźno", t)[0], "A", t)
        self.assertEqual(ocena.strefa("Letnica", daleko)[1]["cena_max"], 720000)
        self.assertEqual(ocena.strefa("Jasień", daleko)[0], "C")
        self.assertEqual(ocena.strefa("Oliwa", daleko)[0], "A")
        self.assertEqual(ocena.strefa(None, daleko)[0], "C")

    def test_wykonczenie_przy_ofercie_dewelopera(self):
        opis = "Gotowe do odbioru. Kupujesz bezpośrednio od dewelopera – 0% prowizji i brak podatku PCC."
        r = ocen(oferta(year=2026, descr=opis))
        self.assertEqual(r["koszt"]["wykonczenie"], 50 * KC.get("wykonczenie_zl_m2", 1600))
        self.assertEqual(r["koszt"]["pcc"], 0)
        self.assertTrue(any("szacunkowo" in n for n in r["notes"]))
        for stan in ("Mieszkanie wykończone pod klucz.", "W pełni umeblowane.", "Gotowe do zamieszkania."):
            self.assertEqual(ocen(oferta(year=2026, descr=opis + " " + stan))["koszt"]["wykonczenie"], 0, stan)
        self.assertGreater(ocen(oferta(year=2026, descr=opis + " Możliwość wykończenia pod klucz."))["koszt"]["wykonczenie"], 0)

    def test_zero_prowizji_z_drugiej_reki_to_nie_deweloper(self):
        r = ocen(oferta(year=2006, seller="Agencja X", descr="0% prowizji. Osiedle znanego dewelopera, zadbane."))
        self.assertGreater(r["koszt"]["pcc"], 0)
        self.assertEqual(r["koszt"]["prowizja"], 0)
        self.assertEqual(r["koszt"]["wykonczenie"], 0)
        self.assertFalse(any("oferta dewelopera" in n for n in r["notes"]))

    def test_development_w_nazwie_sprzedawcy_tylko_przy_nowym_budynku(self):
        self.assertFalse(ocena.od_dewelopera("", "Harmony Development sp. z o.o.", 2005))
        self.assertTrue(ocena.od_dewelopera("", "Tree Development sp. z o.o.", ocena.dt.date.today().year))

    def test_sama_pkm_nie_spelnia_warunku_dojazdu(self):
        r = ocen(oferta(district="Ujeścisko-Łostowice", price=600000, lat=54.3100 + 200 * M, lon=18.6300))
        self.assertLessEqual(r["parts"]["dojazd"], ocena.PKM_PKT[0])
        self.assertLess(ocena.PKM_PKT[0], 24)              # mniej niż tramwaj/SKM do 11 min
        self.assertLessEqual(r["score"], ocena.PKM_LIMIT)
        self.assertTrue(any("planowana PKM" in n for n in r["notes"]))

    def test_budzet_zalezy_od_strefy(self):
        a = ocen(oferta(price=760000))                                                  # Wrzeszcz: OK
        b = ocen(oferta(district="Ujeścisko-Łostowice", price=760000, lat=54.3300 + 300 * M, lon=18.5800))
        self.assertFalse(any("budżet" in n for n in a["notes"]))
        self.assertTrue(any("budżet" in n for n in b["notes"]))
        self.assertLessEqual(b["score"], 50)

    def test_kwota_wplywa_na_punkty_za_cene(self):
        tanio = ocen(oferta(price=600000))
        drogo = ocen(oferta(price=750000, area=50 * 750 / 600))                       # to samo zł/m²
        self.assertGreater(tanio["parts"]["cena"], drogo["parts"]["cena"])

    def test_atuty(self):
        r = ocen(oferta(descr="Na osiedlu siłownia dla mieszkańców. Duży taras 18 m2 od południa.", rent=350))
        t = " ".join(a["t"] for a in r["atuty"])
        self.assertIn("siłownia na osiedlu", t)
        self.assertIn("taras 18", t)
        self.assertIn("czynsz 7", t)
        self.assertGreaterEqual(r["parts"]["atuty"], 10)
        bez = ocen(oferta(descr="Siłownia 5 min pieszo, balkon. Mieszkanie 47,5 m2.", rent=900))
        self.assertFalse(any(a["p"] > 0 for a in bez["atuty"]))
        self.assertTrue(any("wysoki czynsz" in n for n in bez["notes"]))


class Odpowiedz:
    def __init__(self, url, body):
        self.url, self.body = url, body.encode()

    def geturl(self):
        return self.url

    def read(self):
        return self.body

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


class Znikniecia(unittest.TestCase):
    URL = "https://www.otodom.pl/pl/oferta/test-ID1"

    def sprawdz(self, url, body):
        with mock.patch("urllib.request.urlopen", lambda *a, **k: Odpowiedz(url, body)):
            return rynek_wtorny.still_live("otodom", self.URL)

    def test_otodom(self):
        self.assertTrue(self.sprawdz(self.URL, '{"status":"active"}'))
        self.assertFalse(self.sprawdz(self.URL, '{"status":"inactive"}'))
        self.assertFalse(self.sprawdz("https://www.otodom.pl/pl/wyniki/sprzedaz", "<html>"))
        self.assertIsNone(self.sprawdz(self.URL, "<html>zgoda na cookies</html>"))   # nie wiadomo ≠ zdjęte


class Trojmiasto(unittest.TestCase):
    """Układ listy wyników od XII 2026 (bez JSON-LD Product) – zmiana wcześniej po cichu zatrzymała pobieranie."""
    HTML = """<article id="ogl-66608251" data-id="66608251" class="list__item">
      <img class="lazy" data-src="https://s-trojmiasto.pl/ogloszenia/foto/1/2/100_0_x_900x700.jpg">
      <div class="list__item__price"><p class="list__item__price__value "><span> 649 000 zł </span></p></div>
      <h2><a title="2 pokoje" class="list__item__content__title__name link" href='https://ogloszenia.trojmiasto.pl/x-ogl66608251.html'>2 pokoje z balkonem</a></h2>
      </article>"""

    def test_lista(self):
        a = rynek_wtorny._trm_articles(self.HTML)
        self.assertEqual(len(a), 1)
        self.assertTrue(a[0]["url"].endswith("ogl66608251.html"))
        self.assertEqual(rynek_wtorny._num(a[0]["price"]), 649000)
        self.assertEqual(len(a[0]["photos"]), 1)

    def test_pusta_strona_to_blad(self):
        with mock.patch.object(rynek_wtorny, "_get", lambda *a, **k: "<html>inny wygląd</html>"):
            with self.assertRaises(RuntimeError):
                rynek_wtorny.trojmiasto_search({"rynek_wtorny": {"obserwuj_do_ceny": 850000}})

    def test_zdjecia(self):
        self.assertIsNone(rynek_wtorny._photos(["http://x", None]))
        self.assertEqual(len(json.loads(rynek_wtorny._photos([f"https://x/{i}" for i in range(9)]))), 4)


class OcenyClaude(unittest.TestCase):
    def test_walidacja(self):
        do = {"ogloszenia": [{"key": "a"}]}
        przed = {"oceny": [{"key": "z", "data": "2026-12-01", "werdykt": "odpuść", "tekst": "x"}]}
        ok = {"data": "2026-12-17", "oceny": przed["oceny"] + [
            {"key": "a", "data": "2026-12-17", "werdykt": "do rozważenia", "tekst": "t"}]}
        self.assertEqual(sprawdz_oceny.sprawdz(do, przed, ok), [])
        zle = {"oceny": [{"key": "b", "data": "x", "werdykt": "super", "tekst": "t" * 900}]}
        self.assertGreaterEqual(len(sprawdz_oceny.sprawdz(do, przed, zle)), 4)


if __name__ == "__main__":
    unittest.main()
