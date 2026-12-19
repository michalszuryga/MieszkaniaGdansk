"""Dwa przebiegi naraz na jednym komputerze nie mogą sobie psuć bazy (błąd z 2026-12-19)."""
import os
import sqlite3
import subprocess
import sys
import tempfile
import unittest

APP = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app")
sys.path.insert(0, APP)

import chmura  # noqa: E402
import monitor  # noqa: E402


class _Odp:
    def __init__(self, data):
        self.data = data

    def read(self):
        return self.data

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


class PobieranieTest(unittest.TestCase):
    def test_otwarta_baza_nie_psuje_sie_przy_pobraniu(self):
        with tempfile.TemporaryDirectory() as d:
            stara, nowa = os.path.join(d, "a.db"), os.path.join(d, "b.db")
            for p, n in ((stara, 1), (nowa, 2)):
                c = sqlite3.connect(p)
                c.execute("CREATE TABLE t(x)")
                c.executemany("INSERT INTO t VALUES(?)", [(n,)] * 5000)
                c.commit()
                c.close()
            con = sqlite3.connect(stara)          # „pierwszy przebieg” ma bazę otwartą
            con.execute("SELECT COUNT(*) FROM t").fetchone()
            dane = open(nowa, "rb").read()
            orig = chmura._req
            chmura._req = lambda *a, **k: _Odp(dane)
            try:
                self.assertTrue(chmura.pobierz("db/mieszkania.db", stara))   # „drugi przebieg” pobiera bazę
            finally:
                chmura._req = orig
            # stary proces dalej czyta spójną (swoją) kopię; zapisu SQLite już mu nie da – przed tym chroni blokada
            self.assertEqual(con.execute("PRAGMA quick_check").fetchone()[0], "ok")
            self.assertEqual(con.execute("SELECT COUNT(*) FROM t").fetchone()[0], 5000)
            con.close()
            c = sqlite3.connect(stara)
            self.assertEqual(c.execute("SELECT MIN(x), MAX(x) FROM t").fetchone(), (2, 2))
            c.close()
            self.assertEqual([f for f in os.listdir(d) if "pobieranie" in f], [])


class BlokadaTest(unittest.TestCase):
    def test_drugi_przebieg_czeka(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, ".przebieg.lock")
            f = monitor.zablokuj(p)
            kod = ("import sys; sys.path.insert(0, %r); import monitor; monitor.zablokuj(%r, czekaj_s=0)" % (APP, p))
            r = subprocess.run([sys.executable, "-I", "-c", kod], capture_output=True, text=True)
            self.assertNotEqual(r.returncode, 0)
            self.assertIn("Inny przebieg", r.stderr)
            f.close()                                 # koniec pierwszego przebiegu zwalnia blokadę
            r = subprocess.run([sys.executable, "-I", "-c", kod], capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr)


if __name__ == "__main__":
    unittest.main()
