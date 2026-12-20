"""Łączenie ogłoszeń z lokalami deweloperów (monitor.pasuje_do_lokalu)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app"))
import monitor  # noqa: E402

LOKAL = dict(size=46.67, price=680449, floor=1)
OGL = dict(area=46.67, price=691890, floor=1, year=None, title="2 pokoje, balkon", descr="")


class LaczenieTest(unittest.TestCase):
    def test_pasuje(self):
        self.assertTrue(monitor.pasuje_do_lokalu(dict(OGL), LOKAL, "2027-12-31", "2026-12-20"))

    def test_inne_pietro(self):
        self.assertFalse(monitor.pasuje_do_lokalu(dict(OGL, floor=2), LOKAL, "2027-12-31", "2026-12-20"))

    def test_gotowe_a_inwestycja_w_budowie(self):
        x = dict(OGL, descr="Gotowe do odbioru, bez PCC")
        self.assertFalse(monitor.pasuje_do_lokalu(x, LOKAL, "2027-12-31", "2026-12-20"))
        self.assertTrue(monitor.pasuje_do_lokalu(x, LOKAL, "2026-06-30", "2026-12-20"))   # już oddana

    def test_stary_budynek(self):
        self.assertFalse(monitor.pasuje_do_lokalu(dict(OGL, year=2013), LOKAL, "2028-10-30", "2026-12-20"))
        self.assertTrue(monitor.pasuje_do_lokalu(dict(OGL, year=2027), LOKAL, "2028-10-30", "2026-12-20"))

    def test_cena_i_metraz(self):
        self.assertFalse(monitor.pasuje_do_lokalu(dict(OGL, price=720000), LOKAL))
        self.assertFalse(monitor.pasuje_do_lokalu(dict(OGL, area=46.8), LOKAL))


if __name__ == "__main__":
    unittest.main()
