"""Czekanie na start sprzedaży i korekta listy lokali Osiedla Warszawska (bez sieci)."""
import os
import sqlite3
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app"))
import monitor as m  # noqa: E402
import zrodla_inne as z  # noqa: E402

CFG = dict(czekamy_na_sprzedaz={"_uwaga": "x", "Park": dict(url="https://x.pl/", opis="30 mieszkań",
                                                            frazy=["Sprzedaż już wkrótce", "ceny nie zostały ustalone"])})
PRZED = "<p>Sprzedaż&nbsp;już\n<b>wkrótce</b></p><p>Ceny nie zostały ustalone.</p>"


class ZapowiedziTest(unittest.TestCase):
    def setUp(self):
        self.con = sqlite3.connect(":memory:")

    def dzien(self, data, strona):
        self.bledy = []
        return [x["name"] for x in m.sprawdz_zapowiedzi(self.con, CFG, data, self.bledy, strona)]

    def test_powiadomienie_raz_gdy_strona_sie_zmieni(self):
        self.assertEqual(self.dzien("2026-12-26", lambda u: PRZED), [])
        self.assertEqual(m.zapowiedzi_view(self.con, CFG)[0]["status"], "czekamy")
        self.assertEqual(self.dzien("2026-12-27", lambda u: "<p>Mieszkania od 500 000 zł</p>"), ["Park"])
        self.assertEqual(self.dzien("2026-12-28", lambda u: "<p>Mieszkania od 500 000 zł</p>"), [])
        w = m.zapowiedzi_view(self.con, CFG)[0]
        self.assertEqual((w["status"], w["od"], w["sprawdzono"]), ("zmiana", "2026-12-27", "2026-12-28"))

    def test_blad_strony_to_nie_start_sprzedazy(self):
        self.dzien("2026-12-26", lambda u: PRZED)

        def awaria(u):
            raise OSError("timeout")
        self.assertEqual(self.dzien("2026-12-27", awaria), [])
        self.assertEqual(len(self.bledy), 1)
        self.assertEqual(m.zapowiedzi_view(self.con, CFG)[0]["sprawdzono"], "2026-12-26")


class PotwierdzTest(unittest.TestCase):
    def setUp(self):
        web = [dict(name="A 4", url="https://x/mieszkanie?id=warszawska_1_4_a_mk_4", price=700, rooms=3),
               dict(name="C 15", url="https://x/mieszkanie?id=warszawska_1_2_c_mk_15", price=None, rooms=3)]
        z._WARSZAWSKA.clear()
        z._WARSZAWSKA.update(z.warszawska_etapy(web))
        self.addCleanup(z._WARSZAWSKA.clear)

    def test_zostaja_tylko_lokale_ze_strony(self):
        lista = [dict(name="A4", price=750, rooms=None), dict(name="A39", price=571, rooms=None)]
        self.assertEqual(z.potwierdz("Osiedle Warszawska IV", lista), [dict(name="A4", price=700, rooms=3)])
        self.assertEqual(z.potwierdz("Osiedle Warszawska II", [dict(name="C.15", price=837, rooms=None)]),
                         [dict(name="C.15", price=837, rooms=3)])
        self.assertIs(z.potwierdz("GreenLine", lista), lista)

    def test_potwierdzony_spadek_oznacza_znikniecia(self):
        con = sqlite3.connect(":memory:")
        con.executescript("""CREATE TABLE flats(key TEXT PRIMARY KEY, source TEXT, investment TEXT, developer TEXT, name TEXT,
            size REAL, rooms INTEGER, floor INTEGER, url TEXT, status TEXT, first_seen TEXT, last_seen TEXT, gone_date TEXT,
            active INTEGER DEFAULT 1); CREATE TABLE prices(key TEXT, date TEXT, price INTEGER, PRIMARY KEY(key, date));
            CREATE TABLE runs(date TEXT, finished TEXT, flats INTEGER, errors TEXT);
            CREATE TABLE flats_min30(key TEXT PRIMARY KEY, price INTEGER, date TEXT);""")
        lokal = [dict(source="deweloperuch", investment="W", name=f"A{i}", size=40.0, price=500) for i in range(10)]
        si = ("deweloperuch", "W")
        m.store(con, lokal, {si}, "2026-12-26", [])
        self.addCleanup(m.POTWIERDZONE.discard, si)
        for potwierdzone, zostaje in ((False, 10), (True, 3)):
            if potwierdzone:
                m.POTWIERDZONE.add(si)
            m.store(con, lokal[:3], {si}, "2026-12-27", [])
            self.assertEqual(con.execute("SELECT SUM(active) FROM flats").fetchone()[0], zostaje)


if __name__ == "__main__":
    unittest.main()
