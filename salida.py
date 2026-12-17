from motor import wgs, tf, Point, sh
from datetime import datetime
from zoneinfo import ZoneInfo
from io import BytesIO
from xml.etree.ElementTree import Element, SubElement, tostring
from zipfile import ZipFile, ZIP_DEFLATED
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.utils import simpleSplit


def ubicacion(geom):
    p = wgs(geom.representative_point())
    return f"{p.y:.6f}, {p.x:.6f}"


def kmz(area, r):
    root = Element("kml", xmlns="http://www.opengis.net/kml/2.2")
    doc = SubElement(root, "Document")

    def put(p, t, v):
        SubElement(p, t).text = str(v)

    put(doc, "name", "WellFinder | Exploración de agua")
    if area.area:
        q = SubElement(doc, "Placemark")
        put(q, "name", "Área de consulta")
        st = SubElement(q, "Style")
        ln = SubElement(st, "LineStyle")
        put(ln, "color", "ff705800")
        put(ln, "width", 3)
        put(SubElement(st, "PolyStyle"), "color", "33765f00")
        multi = SubElement(q, "MultiGeometry")
        for poly in sh.get_parts(wgs(area)):
            obj = SubElement(multi, "Polygon")
            for i, ring in enumerate([poly.exterior, *poly.interiors]):
                el = SubElement(
                    SubElement(obj, "innerBoundaryIs" if i else "outerBoundaryIs"),
                    "LinearRing",
                )
                put(
                    el,
                    "coordinates",
                    " ".join(f"{x:.9f},{y:.9f},0" for x, y in ring.coords),
                )
    p = SubElement(doc, "Placemark")
    put(p, "name", f"{r['estado']} · {r['objetivo']} m")
    put(
        p,
        "description",
        f"{r['alcance']}. Intervalo orientativo {r['desde']}–{r['hasta']} m. {r['nombre']}. {r['lit']}. Acuífero probable · {r['tipo']}. {r['indicacion']} Verificar antes de perforar. Sin garantía de rendimiento.",
    )
    put(SubElement(p, "Point"), "coordinates", f"{r['lon']:.10f},{r['lat']:.10f},0")
    b = BytesIO()
    with ZipFile(b, "w", ZIP_DEFLATED) as z:
        z.writestr("doc.kml", tostring(root, encoding="utf-8", xml_declaration=True))
    return b.getvalue()


def pdf(area, r):
    b = BytesIO()
    p = Canvas(b, pagesize=(595, 842))
    p.setTitle("WellFinder · Recomendación de exploración")
    navy = "#12394c"
    teal = "#006c68"
    grey = "#50697b"

    def txt(x, y, t, size=11, b=False, color=navy):
        p.setFont("Helvetica-Bold" if b else "Helvetica", size)
        p.setFillColor(color)
        p.drawString(x, y, t)

    def rect(x, y, w, h, c):
        p.setFillColor(c)
        p.rect(x, y, w, h, stroke=0, fill=1)

    rect(0, 737, 595, 105, navy)
    txt(
        35,
        805,
        "HYDROSAFE    /    WELLFINDER                                    HONDURAS     ·     "
        + datetime.now(ZoneInfo("America/Tegucigalpa")).strftime("%d/%m/%Y"),
        10,
        True,
        "#9de5d9",
    )
    txt(35, 764, "Recomendación de exploración", 24, True, "white")
    txt(35, 698, "PROFUNDIDAD RECOMENDADA", 10, True, teal)
    txt(35, 654, f"{r['objetivo']} m", 32, True)
    txt(156, 656, f"{round(r['objetivo']/.3048)} pies", 14, False, grey)
    txt(35, 629, f"Rango orientativo de {r['desde']} a {r['hasta']} m")
    txt(309, 698, r["estado"].upper(), 10, True, teal)
    txt(309, 662, f"{r['lat']:.6f}, {r['lon']:.6f}", 17, True)
    txt(309, 629, "Latitud y longitud en WGS84")
    rect(35, 364, 525, 238, "#e9f3f1")
    for i in range(1, 21):
        rect(35 + i * 25, 364, 0.5, 238, "#d4e5e1")
    for i in range(1, 10):
        rect(35, 364 + i * 24, 525, 0.5, "#d4e5e1")
    x, y, u, v = area.bounds
    scale = min(455 / max(u - x, 100), 170 / max(v - y, 100))

    def xy(a, b):
        return 297 + (a - (x + u) / 2) * scale, 487 + (b - (y + v) / 2) * scale

    if area.area:
        for t in sh.get_parts(area):
            path = p.beginPath()
            for ring in [t.exterior, *t.interiors]:
                path.moveTo(*xy(*ring.coords[0]))
                for q in ring.coords[1:]:
                    path.lineTo(*xy(*q))
                path.close()
            p.setStrokeColor(teal)
            p.setFillColor("#bce4d9")
            p.setLineWidth(1.5)
            p.drawPath(path, stroke=1, fill=1, fillMode=0)
    a0, b0 = xy(*tf.transform(r["lon"], r["lat"]))
    p.setStrokeColor(navy)
    p.setFillColor("white")
    p.circle(a0, b0, 9, stroke=1, fill=1)
    p.setFillColor("#dc512e")
    p.circle(a0, b0, 6, stroke=0, fill=1)
    txt(528, 578, "N", 10, True)
    p.line(532, 550, 532, 573)
    p.line(532, 573, 528, 564)
    p.line(532, 573, 536, 564)
    txt(47, 375, "Esquema de ubicación   /   UTM 16N", 9, False, grey)
    if area.area:
        n = max(
            n
            for n in [
                0.001,
                0.01,
                0.1,
                1,
                5,
                10,
                25,
                50,
                100,
                250,
                500,
                1000,
                2500,
                5000,
            ]
            if n * scale < 90
        )
        p.line(535 - n * scale, 377, 535, 377)
        txt(493, 384, f"{n:g} m", 8)
    txt(35, 335, "UNIDAD LITOLÓGICA", 10, True, teal)
    txt(35, 313, r["nombre"], 15, True)
    txt(35, 293, r["lit"], 11)
    txt(35, 258, "ACUÍFERO PROBABLE", 10, True, teal)
    txt(35, 236, r["tipo"], 15, True)
    rect(35, 121, 525, 84, "#f0f4f7")
    txt(49, 180, r["alcance"], 12, True)
    note = r["indicacion"] + (
        " No se distingue un sector preferente dentro del predio."
        if r["estado"] == "Punto de referencia"
        else ""
    )
    for i, line in enumerate(simpleSplit(note, "Helvetica", 11, 490)):
        txt(49, 158 - 15 * i, line)
    txt(
        35,
        84,
        "Objetivo preliminar sujeto a verificación en campo. No garantiza agua ni rendimiento.",
        10,
        False,
        grey,
    )
    txt(
        35,
        58,
        "HYDROSAFE     /     HONDURAS                                                                                      WELLFINDER 2.0",
        9,
        True,
        teal,
    )
    p.save()
    return b.getvalue()
