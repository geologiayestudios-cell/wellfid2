import sys, unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import motor as m
import salida
from io import BytesIO
from zipfile import ZipFile

capitals = [
    (15.78, -86.78),
    (16.316, -86.537),
    (15.91, -85.96),
    (14.46, -87.64),
    (14.43, -89.18),
    (14.77, -88.78),
    (15.50, -88.03),
    (13.30, -87.19),
    (14.07, -86.42),
    (14.09, -87.21),
    (15.26, -83.78),
    (14.31, -88.18),
    (14.32, -87.68),
    (14.59, -88.58),
    (14.67, -86.22),
    (14.92, -88.23),
    (13.53, -87.49),
    (15.14, -87.13),
]


def punto(y, x):
    return m.Point(m.tf.transform(x, y))


class Test(unittest.TestCase):
    def test_capitales(self):
        for y, x in capitals:
            with self.subTest(y=y, x=x):
                p = punto(y, x)
                r = m.analizar(p)
                self.assertAlmostEqual(r["lat"], y)
                self.assertAlmostEqual(r["lon"], x)
                self.assertLess(r["desde"], r["objetivo"])
                self.assertLess(r["objetivo"], r["hasta"])
                t = m.analizar(p, 600)
                self.assertLessEqual(p.distance(punto(t["lat"], t["lon"])), 600.001)

    def test_agua_extranjero(self):
        for y, x in [(14.87, -87.99), (16.5, -87), (12, -88)]:
            with self.assertRaises(ValueError):
                m.analizar(punto(y, x))

    def test_poligonos(self):
        p = m.entrada(m.P / "ejemplos/Predio.kml")
        self.assertEqual(p, m.entrada(m.P / "ejemplos/Predio.kmz"))
        p = p.difference(p.centroid.buffer(220))
        t = m.analizar(p)
        self.assertTrue(p.contains(punto(t["lat"], t["lon"])))
        self.assertTrue(salida.pdf(p, t).startswith(b"%PDF"))
        k = ZipFile(BytesIO(salida.kmz(p, t))).read("doc.kml")
        self.assertIn(b"innerBoundaryIs", k)
        self.assertNotIn(b"HN-", k)

    def test_privado(self):
        for f in m.P.rglob("*"):
            self.assertNotIn(f.suffix, [".csv", ".gpkg", ".xlsx"])
            self.assertNotIn(f.name, ["datos.js", "Registros.csv"])
        html = (m.P / "cliente/index.html").read_text()
        self.assertNotIn("data.wells", html)

    def test_corto(self):
        p = punto(14.38, -87.64).buffer(3)
        r = m.analizar(p)
        self.assertEqual(r["estado"], "Punto de referencia")
        self.assertTrue(p.contains(punto(r["lat"], r["lon"])))

    def test_regional(self):
        t = punto(14.09, -87.21)
        self.assertAlmostEqual(t.x, m.entrada(m.P / "ejemplos/Tegucigalpa.kml").x)
        self.assertEqual(m.analizar(t)["alcance"], "Estimación regional")
        for parte in m.atlas()[0].geoms:
            try:
                z = m.analizar(parte.representative_point(), 500)
                self.assertGreater(z["objetivo"], 0)
            except ValueError as e:
                self.assertIn("agua superficial", str(e))
