"""Linea bez mieszkań w cenniku i certyfikat pośredni budlex.pl (bez sieci)."""
import os
import sqlite3
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app"))
import dostepnosc  # noqa: E402
import monitor  # noqa: E402
import zrodla_inne as z  # noqa: E402


def rec(name, typ="lokal mieszkalny", street="Wojciecha Kiedrowskiego"):
    return dict(name=name, type=typ, street=street, size=50.0, rooms=2, floor=None, price=600000)


class LineaTest(unittest.TestCase):
    def setUp(self):
        z.ERRORS.clear()
        z.BEZ_OFERTY.clear()
        self.addCleanup(z.ERRORS.clear)
        self.addCleanup(z.BEZ_OFERTY.clear)

    def pobierz(self, recs):
        res = dict(download_url="x", dataset_id="1", data_date="2026-12-25")
        with mock.patch.object(z, "dane_latest_resource", return_value=res), mock.patch.object(z, "_get", return_value=""), \
                mock.patch.object(z, "parse_dane_csv", return_value=recs):
            return z._safe("Linea bud. A", z.linea_dane)

    def test_same_domy_to_koniec_oferty_a_nie_blad(self):
        self.assertEqual(self.pobierz([rec("B2", "dom jednorodzinny")]), [])
        self.assertEqual((z.BEZ_OFERTY, z.ERRORS), ({"Linea bud. A"}, []))

    def test_pusty_plik_albo_inne_numery_to_blad(self):
        for recs in ([], [rec("L-12")], [rec("A.1.1", street="Inna")]):
            z.ERRORS.clear()
            self.pobierz(recs)
            self.assertEqual((len(z.ERRORS), z.BEZ_OFERTY), (1, set()))

    def test_mieszkania_w_ofercie_bez_zmian(self):
        self.assertEqual([r["name"] for r in self.pobierz([rec("A.0.9"), rec("B2", "dom jednorodzinny")])], ["A.0.9"])
        self.assertEqual((z.BEZ_OFERTY, z.ERRORS), (set(), []))

    def test_ostatni_lokal_znika_z_oferty(self):
        with mock.patch.object(monitor.sqlite3, "connect", return_value=sqlite3.connect(":memory:")):
            con = monitor.connect()
        lokal = dict(source="inne", investment="Linea bud. A", name="A.0.9", size=50.0, price=600000)
        monitor.store(con, [lokal], {("inne", "Linea bud. A")}, "2026-12-17")
        z.BEZ_OFERTY.add("Linea bud. A")
        with mock.patch.object(z, "fetch_all", return_value=[]), mock.patch.object(dostepnosc, "sprawdz", return_value={}):
            flats, ok, errors = monitor.collect({"deweloperuch": {}})
        monitor.store(con, flats, ok, "2026-12-28", errors)
        self.assertEqual(con.execute("SELECT active, gone_date FROM flats").fetchall(), [(0, "2026-12-28")])


class CertyfikatTest(unittest.TestCase):
    def test_posredni_dolozony_a_sprawdzanie_wlaczone(self):
        ctx = dostepnosc.tls()
        nazwy = [dict(x[0] for x in c["subject"]).get("commonName") for c in ctx.get_ca_certs()]
        self.assertIn("Certum DV TLS G2 R39 CA", nazwy)
        self.assertTrue(ctx.check_hostname)
        self.assertEqual(ctx.verify_mode, dostepnosc.ssl.CERT_REQUIRED)


if __name__ == "__main__":
    unittest.main()
