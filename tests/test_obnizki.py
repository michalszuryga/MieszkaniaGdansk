"""Próg obniżki i najniższa cena z 30 dni (2.01.2027: „0 tys. taniej” w Sky Point, „150 tys. taniej” u Murapolu)."""
import os
import sys
import tempfile
import unittest
from unittest import mock

APP = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app")
sys.path.insert(0, APP)
import dashboard  # noqa: E402
import monitor  # noqa: E402
import zrodla_inne  # noqa: E402

DZIS, WCZORAJ = "2027-01-02", "2027-01-01"


def karta(name, size, ceny, niska=None):
    return (f'<div class="investments-apartments-card-premium col-12 Available" style="x"><b>{name}</b> Murapol Stoczniova '
            f'<i>1 room</i> Size {size} m<sup>2</sup> Floor 3 Status Available '
            + " ".join(f"<s>{c} PLN/m²</s>" for c in ceny)
            + (f" The lowest price from 30 days before the reduction: <b>{niska} PLN/m²</b>" if niska else "") + "</div>")


class MurapolTest(unittest.TestCase):
    def test_promocja_i_najnizsza_cena(self):
        strona = (karta("3.D.3.01", "38,76", ["19,725.00", "15,780.00"], "14,900.00")
                  + karta("2.B.1.01", "43,37", ["19,025.00"]))
        with mock.patch.object(zrodla_inne, "_get", side_effect=[strona, ""]), mock.patch.object(zrodla_inne.time, "sleep"):
            a, b = zrodla_inne.stoczniova_web()
        self.assertEqual((a["price"], a["min30"]), (611633, 577524))      # tyle samo podaje strona lokalu
        self.assertEqual(b["price"], 825114)
        self.assertNotIn("min30", b)


class BazaTest(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        with mock.patch.object(monitor, "DATA", d.name), mock.patch.object(monitor, "DB", os.path.join(d.name, "m.db")):
            self.con = monitor.connect()
        self.addCleanup(self.con.close)

    def zapisz(self, dzien, cena, min30=None):
        f = dict(source="s", investment="I", name="1", size=40.0, rooms=2, floor=3, price=cena, status="available", url="u")
        if min30:
            f["min30"] = min30
        monitor.store(self.con, [f], {("s", "I")}, dzien)
        self.con.execute("INSERT INTO runs VALUES(?,?,1,'[]')", (dzien, dzien))
        return monitor.flats_view(self.con)[0]

    def test_min30_znika_po_promocji(self):
        self.assertIsNone(self.zapisz("2026-12-31", 700000)["min30"])
        self.assertEqual(self.zapisz(WCZORAJ, 560000, 530000)["min30"], 530000)
        self.assertIsNone(self.zapisz(DZIS, 700000)["min30"])

    def obnizki(self, przed, po):
        r = dict(active=True, first_seen="2026-11-15", gone_date=None, history=[("2026-08-01", przed), (DZIS, po)], price=po,
                 size=41.19, vat_div=0, crit=dict(limit_zl_m2=17000))
        with mock.patch.object(monitor, "in_watch", return_value=True):
            return len(monitor.changes([r], {}, DZIS, False)["drops"])

    def test_prog(self):
        self.assertEqual(self.obnizki(663856, 663694), 0)      # Sky Point A2/3M03
        self.assertEqual(self.obnizki(600000, 597001), 0)
        self.assertEqual(self.obnizki(600000, 597000), 1)      # dokładnie 0,5%
        self.assertEqual(self.obnizki(764541, 611633), 1)

    def test_prog_rynek_wtorny(self):
        def v(przed, po):
            return dict(active=True, first_seen=WCZORAJ, in_limit=True, score=70, drop=dict(date=DZIS, prev=przed, now=po))
        self.assertEqual(len(monitor.wt_changes([v(600000, 599999), v(600000, 590000)], DZIS, {})[1]), 1)

    def test_mail_podaje_najnizsza_cene(self):
        r = dict(key="k", in_limit=True, price=611633, min30=577524, score=78, url="https://x", investment="I", name="1", size=38.8, floor=3)
        ch = dict(new=[], drops=[(r, 764541), (dict(r, key="b", min30=None), 764541)])
        with tempfile.TemporaryDirectory() as d, mock.patch.object(monitor, "DATA", d), \
                mock.patch.object(monitor, "wyslij_mail", return_value=True) as mail:
            monitor.mail_podsumowanie(DZIS, ch, [], [], "")
        self.assertEqual(mail.call_args[0][2].count("najniższa z 30 dni: 577 524 zł"), 1)

    def test_strona_ma_ten_sam_prog(self):
        with tempfile.TemporaryDirectory() as d:
            dashboard.write([], {}, DZIS, [], os.path.join(d, "r.html"))
        self.assertEqual(dashboard.LAST_DATA["progObn"], dashboard.PROG_OBNIZKI)


if __name__ == "__main__":
    unittest.main()
