"""Wyjątek od limitu zł/m² na Dolnym Tarasie (2026-12-23).

    python3 -I -m unittest discover -s tests
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_ocena as T   # noqa: E402
from test_ocena import C   # noqa: E402

import rynek_wtorny   # noqa: E402


def lokal(**k):
    d = dict(price=760000, area=41.0, floor=2, year=2015, rooms=2, district="Wrzeszcz Górny", koszt=dict(total=790000))
    d.update(k)
    return d


class Wyjatek(unittest.TestCase):
    setUp, tearDown = T.Ranking.setUp, T.Ranking.tearDown

    def w_limicie(self, **k):
        return rynek_wtorny.passes(lokal(**k), C)

    def test_dolny_taras_w_limicie(self):
        self.assertTrue(self.w_limicie())

    def test_granice(self):
        self.assertTrue(self.w_limicie(price=760000, area=40.0))               # równo 19 000
        self.assertFalse(self.w_limicie(price=760100, area=40.0))
        self.assertTrue(self.w_limicie(koszt=dict(total=800000)))
        self.assertFalse(self.w_limicie(koszt=dict(total=800001)))

    def test_poza_strefa_a_bez_wyjatku(self):
        self.assertFalse(self.w_limicie(district="Piecki-Migowo"))
        self.assertFalse(self.w_limicie(district="Letnica"))

    def test_parter_i_nieznane_pietro_bez_wyjatku(self):
        self.assertFalse(self.w_limicie(floor=0, parter="wysoki parter"))
        self.assertFalse(self.w_limicie(floor=None))

    def test_zwykly_limit_bez_zmian(self):
        self.assertTrue(self.w_limicie(price=690000, district="Letnica", koszt=dict(total=900000)))   # 16 829 zł/m²

    def test_widoczne_w_raporcie_do_19_tys(self):
        r = lokal(price=755000, area=40.0)                                      # 18 875 zł/m², przed oceną (bez kosztu)
        del r["koszt"]
        self.assertTrue(rynek_wtorny.passes(r, C, hard=False))
        self.assertFalse(rynek_wtorny.passes(dict(r, district="Letnica"), C, hard=False))


if __name__ == "__main__":
    unittest.main()
