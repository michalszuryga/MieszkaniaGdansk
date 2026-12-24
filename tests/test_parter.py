"""Parter na rynku wtórnym (2026-12-21): pobierany, zwykły parter z karą i poza limitem, wysoki parter bez kary.

    python3 -I -m unittest discover -s tests
"""
import json
import os
import sqlite3
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_ocena as T   # noqa: E402
from test_ocena import CFG, C, ocen, oferta   # noqa: E402

import rynek_wtorny   # noqa: E402
import sprawdz_oceny  # noqa: E402

KARA = C["parter"]["kara_pkt"]


class Sygnaly(unittest.TestCase):
    TAK = [
        "Mieszkanie usytuowane na wysokim parterze w kameralnym budynku.",
        "Parter wyniesiony jest o ok. 1m ponad poziom terenu, co chroni przed spojrzeniami obcych.",
        "Atutem jest prywatny ogródek usytuowany na podwyższeniu.",
        "Taras na podwyższeniu, od strony zieleni.",
        "Do wejścia prowadzi kilka stopni, okna nad poziomem chodnika.",
        "Ogródek z żywopłotem od strony osiedlowej ścieżki.",
        "Przy ogródku nie przebiegają żadne ciągi piesze.",
        "Lokal na podwyższonym parterze.",
        "Ogród osłonięty zielenią, niewidoczny z chodnika.",
    ]
    NIE = [
        "Parter – bez schodów i stopni na drodze do mieszkania, prywatny ogród 27 m².",
        "Niski parter z wejściem z poziomu gruntu – idealne dla rodzin z wózkiem. Kilka stopni do piwnicy.",
        "Do mieszkania przynależy prywatny ogródek o powierzchni około 25 m² z pergolą.",
        "Dla osób ceniących prywatność i spokój.",
        "Mieszkanie na parterze, lokale usługowe w budynku.",
        "",
    ]

    def test_sygnaly_prywatnosci(self):
        for t in self.TAK:
            self.assertTrue(rynek_wtorny.parter_sygnal(t.lower()), t)

    def test_bez_sygnalu(self):
        for t in self.NIE:
            self.assertIsNone(rynek_wtorny.parter_sygnal(t.lower()), t)

    def test_wysoki_parter_wygrywa_z_bez_schodow(self):
        self.assertTrue(rynek_wtorny.parter_sygnal("wysoki parter, bez barier w budynku – winda z garażu"))


class OcenaParteru(unittest.TestCase):
    setUp, tearDown = T.Ranking.setUp, T.Ranking.tearDown   # te same ustawienia oceny (bez dublowania testów rankingu)

    def test_zwykly_parter_kara_i_poza_limitem(self):
        p1, p0 = ocen(oferta(floor=1)), ocen(oferta(floor=0))
        self.assertEqual(p0["parter"], "parter")
        self.assertEqual(p0["parter_kara"], KARA)
        self.assertEqual(p1["score"] - p0["score"], KARA)
        self.assertTrue(any(n.startswith("parter – ") for n in p0["notes"]))
        r = dict(oferta(floor=0), **p0)
        self.assertFalse(rynek_wtorny.passes(r, C, hard=True))      # poza limitem → bez maila
        self.assertTrue(rynek_wtorny.passes(r, C, hard=False))      # ale w bazie i w raporcie
        self.assertTrue(rynek_wtorny.passes(dict(r, parter="wysoki parter"), C, hard=True))   # po „Parter OK”

    def test_wysoki_parter_bez_kary_w_limicie(self):
        p1 = ocen(oferta(floor=1))
        p0 = ocen(oferta(floor=0, descr="Lokal na wysokim parterze, ogródek 30 m²."))
        self.assertEqual(p0["parter"], "wysoki parter")
        self.assertEqual(p0["parter_kara"], 0)
        self.assertEqual(p0["score"], p1["score"])
        self.assertTrue(any(a["t"].startswith("⬆ wysoki parter") for a in p0["atuty"]))
        self.assertTrue(rynek_wtorny.passes(dict(oferta(floor=0), **p0), C, hard=True))

    def test_pietro_bez_zmian_suterena_odpada(self):
        p = ocen(oferta(floor=3))
        self.assertIsNone(p["parter"])
        self.assertFalse(rynek_wtorny.passes(oferta(floor=-1), C, hard=False))

    def test_claude_zmienia_ocene_parteru(self):
        r = dict(oferta(floor=0), **ocen(oferta(floor=0)))
        s0 = r["score"]
        rynek_wtorny.parter_wg_claude(r, "prywatny", KARA)
        self.assertEqual((r["parter"], r["parter_zrodlo"], r["parter_kara"], r["score"]), ("wysoki parter", "Claude", 0, s0 + KARA))
        self.assertFalse(any(n.startswith("parter – ") for n in r["notes"]))
        rynek_wtorny.parter_wg_claude(r, "widoczny", KARA)
        self.assertEqual((r["parter"], r["score"]), ("parter", s0))
        rynek_wtorny.parter_wg_claude(r, "nie wiadomo", KARA)
        self.assertEqual(r["parter"], "parter")


class Pobieranie(unittest.TestCase):
    def test_otodom_pobiera_parter(self):
        self.assertIn("GROUND", rynek_wtorny.OTO_FLOOR_PARAM)
        self.assertNotIn("CELLAR", rynek_wtorny.OTO_FLOOR_PARAM)
        self.assertEqual(C["pietro_min"], 0)

    def test_do_oceny_claude_dostaje_partery(self):
        v = lambda k, s, **kw: dict(dict(key=k, active=True, in_limit=True, review=None, score=s, floor=2, parter=None,  # noqa: E731
                                         title="", strefa="A", atuty=[], price=1, area=50, rent=None, rooms=2, year=2015,
                                         district="", street="", tram=None, kolej=None, pkm=None, budowa=None, loc=None,
                                         sources=[], descr=""), **kw)
        view = [v(f"n{i}", 90 - i) for i in range(10)] + [
            v("p1", 40, floor=0, parter="parter", in_limit=False, in_limit_parter_ok=True, parter_kara=KARA, parter_sygnal=None),
            v("p2", 40, floor=0, parter="parter", in_limit=False, in_limit_parter_ok=False, parter_kara=KARA)]
        with tempfile.TemporaryDirectory() as tmp, mock.patch.dict(CFG["rynek_wtorny"], claude_top_n=5):
            path = os.path.join(tmp, "do_oceny.json")
            n = rynek_wtorny.to_review(view, CFG, "2026-12-21", path)
            with open(path, encoding="utf-8") as f:
                d = json.load(f)
        keys = [o["key"] for o in d["ogloszenia"]]
        self.assertEqual(n, 6)
        self.assertIn("p1", keys)            # parter, który po „OK” byłby w limicie
        self.assertNotIn("p2", keys)         # parter poza kryteriami z innych powodów
        self.assertEqual(d["ogloszenia"][-1]["parter"]["wg_opisu"], "parter")
        self.assertNotIn("parter", d["ogloszenia"][0])

    def test_baza_zgodna_ze_starszym_kodem(self):
        # starszy kod (np. GitHub przed pushem) czyta wt_reviews przez SELECT * do 4 zmiennych – bez nowych kolumn
        con = sqlite3.connect(":memory:")
        rynek_wtorny.init_db(con)
        self.assertEqual([r[1] for r in con.execute("PRAGMA table_info(wt_reviews)")], ["key", "date", "verdict", "text"])
        self.assertIn("parter", [r[1] for r in con.execute("PRAGMA table_info(wt_reviews_parter)")])


class WalidacjaOcen(unittest.TestCase):
    def test_pole_parter(self):
        do = {"ogloszenia": [{"key": "a"}, {"key": "b"}]}
        ok = {"oceny": [{"key": "a", "data": "2026-12-21", "werdykt": "do rozważenia", "tekst": "x", "parter": "prywatny"},
                        {"key": "b", "data": "2026-12-21", "werdykt": "odpuść", "tekst": "x"}]}
        self.assertEqual(sprawdz_oceny.sprawdz(do, None, ok), [])
        zle = {"oceny": [{"key": "a", "data": "2026-12-21", "werdykt": "odpuść", "tekst": "x", "parter": "tak"}]}
        self.assertEqual(len(sprawdz_oceny.sprawdz(do, None, zle)), 1)


if __name__ == "__main__":
    unittest.main()
