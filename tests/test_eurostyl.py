"""Przystań Brzeźno: cena promocyjna ze strony, zwykła z pliku XLSX (bez sieci)."""
import io
import os
import sys
import unittest
import zipfile

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app"))
import zrodla_inne as z  # noqa: E402


def lokal(nr, area, floor, price, mk):
    return dict(flat=nr, area=area + " m<sup>2</sup>", rooms="2 pokoje z aneksem", floor=floor, price=price,
                more=dict(href=f"/pl-pl/trojmiasto/mieszkanie?id=przystan brzezno_1_2_b_mk_{mk}"))


PROMO = dict(isPromo=True, old="17 850 zł/m<sup>2</sup>", new="16 780 zł/m<sup>2</sup>")
BEZ = dict(isPromo=False, old=None, new=None)
STRONA = dict(tabs=[
    dict(id="mk", investments=[dict(flats=[lokal("B 13", "40,85", "1 <span>piętro</span>", PROMO, 13),
                                           lokal("B 5", "41,42", "Parter", BEZ, 5)])]),
    dict(id="ga", investments=[dict(flats=[lokal("G 1", "12,5", "-1", BEZ, 99)])])])


def xlsx(wiersze):
    b = io.BytesIO()
    kom = "".join("<row>" + "".join(f'<c r="{chr(65 + i)}{n}" t="inlineStr"><is><t>{v}</t></is></c>' if isinstance(v, str)
                                    else f'<c r="{chr(65 + i)}{n}"><v>{v}</v></c>' for i, v in enumerate(w)) + "</row>"
                  for n, w in enumerate(wiersze, 1))
    with zipfile.ZipFile(b, "w") as f:
        f.writestr("xl/worksheets/sheet1.xml", f"<worksheet><sheetData>{kom}</sheetData></worksheet>")
    return b.getvalue()


class EurostylTest(unittest.TestCase):
    def setUp(self):
        t = z.xlsx_na_csv(xlsx([
            ["Identyfikator lokalu mieszkalnego albo domu", "Cena 1 m2 powierzchni", "Cena lokalu mieszkalnego", "Data i czas"],
            ["PRZYSTAŃ BRZEŹNO_1_2_B_MK_13", 16780, 685463, "2026-12-04 13:29:00"],
            ["PRZYSTAŃ BRZEŹNO_1_2_B_MK_5", 17700, 733134, "2026-04-22 10:00:00"]]))
        self.ceny = {z._bez_ogonkow(r["name"]): r for r in z.parse_dane_csv(t)}

    def test_promocja_i_cena_zwykla(self):
        a, b = z.eurostyl_lokale(STRONA, self.ceny, *z.BRZEZNO)
        self.assertEqual((a["name"], a["size"], a["rooms"], a["floor"], a["price"]), ("B 13", 40.85, 2, 1, 685463))
        self.assertEqual(a["history"], [("2026-12-03", 729172), ("2026-12-04", 685463)])
        self.assertTrue(a["url"].endswith("mieszkanie?id=przystan%20brzezno_1_2_b_mk_13"))
        self.assertEqual((b["floor"], b["price"], b["history"]), (0, 733134, [("2026-04-22", 733134)]))

    def test_bez_pliku_zostaje_cena_promocyjna(self):
        a, b = z.eurostyl_lokale(STRONA, {}, *z.BRZEZNO)
        self.assertEqual((a["price"], a["history"], b["price"]), (685463, [], None))


if __name__ == "__main__":
    unittest.main()
