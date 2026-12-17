"""Motor nacional. No se requieren registros de perforaciones en producción."""

from pathlib import Path
from functools import lru_cache
from defusedxml import ElementTree as ET
from zipfile import ZipFile
from shapely.geometry import Point, Polygon, box, shape
import numpy as np, shapely as sh, rasterio as rio
from rasterio.windows import Window
from pyproj import Transformer
import gzip, json
from unidades import U

P = Path(__file__).resolve().parent
D = P / "datos"
tf = Transformer.from_crs(4326, 32616, always_xy=True)
rev = Transformer.from_crs(32616, 4326, always_xy=True)


def wgs(obj):
    return sh.transform(obj, rev.transform, interleaved=False)


def entrada(path):
    if str(path).lower().endswith(".kmz"):
        with ZipFile(path) as z:
            k = next(v for v in z.infolist() if v.filename.lower().endswith(".kml"))
            if k.file_size > 10000000:
                raise ValueError("KML excede 10 MB")
            data = z.read(k)
    else:
        data = Path(path).read_bytes()
    if len(data) > 10000000 or b"<!DOCTYPE" in data.upper():
        raise ValueError("KML no admitido")
    root = ET.fromstring(data)
    for node in root.iter():
        node.tag = node.tag.split("}")[-1]

    def ring(el):
        return [
            tf.transform(*map(float, t.split(",")[:2]))
            for t in el.find(".//coordinates").text.split()
        ]

    poly = [
        Polygon(
            ring(el.find("outerBoundaryIs")),
            [ring(i) for i in el.findall("innerBoundaryIs")],
        )
        for el in root.findall(".//Placemark//Polygon")
    ]
    if poly:
        if not all(i.is_valid and not i.is_empty for i in poly):
            raise ValueError("Polígono inválido")
        return sh.union_all(poly)
    points = root.findall(".//Placemark//Point")
    if len(points) != 1:
        raise ValueError("Se requiere un punto o polígonos")
    return Point(ring(points[0])[0])


@lru_cache(maxsize=1)
def atlas():
    tierra = sh.transform(
        shape(json.loads((D / "HND.geojson").read_text())["features"][0]["geometry"]),
        tf.transform,
        interleaved=False,
    )
    sh.prepare(tierra)
    capas = []
    for name in ["unidades", "geologia"]:
        with gzip.open(D / (name + ".json.gz"), "rt") as f:
            capa = [(k, sh.from_wkb(bytes.fromhex(w))) for k, w in json.load(f)]
        for _, g in capa:
            sh.prepare(g)
        capas.append(capa)
    return tierra, capas, json.loads((D / "criterios.json").read_text())


def leer(x, y):
    ix = np.floor((x - 240000) / 30).astype(int)
    iy = np.floor((1932000 - y) / 30).astype(int)
    z = np.full(len(x), 254, np.uint8)
    for j in set(ix // 3800):
        mask = (ix // 3800 == j) & (iy >= 0) & (iy < 16800)
        if not 0 <= j <= 5 or not mask.any():
            continue
        a = ix[mask] % 3800
        b = iy[mask]
        with rio.open(D / f"hn{j}.tif") as r:
            v = r.read(1, window=Window(a.min(), b.min(), np.ptp(a) + 1, np.ptp(b) + 1))
        z[mask] = v[b - b.min(), a - a.min()]
    return z


def malla(area):
    if area.geom_type == "Point":
        return np.array([area.x]), np.array([area.y])
    a, b, c, d = area.bounds
    if (c - a) * (d - b) > 400e6 or max(c - a, d - b) > 40000:
        raise ValueError(
            "Divide el área en predios más pequeños de hasta 400 km² y 40 km de extensión."
        )
    x, y = np.meshgrid(
        np.arange(np.floor(a / 30) * 30 + 15, c, 30),
        np.arange(np.floor(b / 30) * 30 + 15, d, 30),
    )
    sh.prepare(area)
    sel = sh.contains_xy(area, x, y)
    px, py = x[sel], y[sel]
    extras = [p.representative_point() for p in sh.get_parts(area) if p.area > 0]
    if area.contains(area.centroid):
        extras.append(area.centroid)
    return np.r_[px, [p.x for p in extras]], np.r_[py, [p.y for p in extras]]


def analizar(geom, radio=0):
    if not 0 <= radio <= 5000 or (radio and geom.geom_type != "Point"):
        raise ValueError("Usa un radio entre 0 y 5,000 m para puntos.")
    if (
        not geom.is_valid
        or geom.is_empty
        or geom.geom_type not in ("Point", "Polygon", "MultiPolygon")
    ):
        raise ValueError("Revisa la geometría de entrada.")
    area = geom.buffer(radio, quad_segs=64) if radio else geom
    tierra, capas, criterios = atlas()
    if geom.geom_type == "Point" and not tierra.covers(geom):
        raise ValueError(
            "La coordenada queda fuera de la tierra cartografiada de Honduras. Revisa el punto o la línea de costa."
        )
    if not tierra.intersects(area):
        raise ValueError("El área no intersecta territorio hondureño cartografiado.")
    x, y = malla(area)
    keep = sh.intersects_xy(tierra, x, y)
    x, y = x[keep], y[keep]
    if not len(x):
        raise ValueError(
            "No se identificó terreno dentro de Honduras en esta selección."
        )
    v = leer(x, y)
    unidades = np.full(len(x), "ND", dtype="<U12")
    water = v == 255
    for capa in capas:
        for key, g in capa:
            if not g.intersects(area):
                continue
            mask = sh.intersects_xy(g, x, y)
            if key == "water":
                water |= mask
            else:
                unidades[mask & (unidades == "ND")] = key
    if water.all():
        raise ValueError(
            "El emplazamiento coincide con agua superficial cartografiada. Selecciona terreno firme."
        )
    # La recomendación es un candidato para inspección. Preferir superficies accesibles y sin agua estacional.
    fiable = v < 128
    seasonal = fiable & ((v & 64) > 0)
    slope = np.where(fiable, v & 7, 2)
    alto = (v & 8) > 0
    peso = {
        "Qal": 1.0,
        "Ky": 0.68,
        "Tpm": 0.5,
        "Kva": 0.45,
        "JKhg": 0.42,
        "KTi": 0.3,
        "ND": 0.15,
    }
    prioridad = np.zeros(len(x))
    for cod in np.unique(unidades):
        prioridad[unidades == cod] = peso[U[cod][3]]
    if geom.geom_type == "Point":
        border = np.maximum(0, radio - np.hypot(x - geom.x, y - geom.y))
    else:
        border = sh.distance(area.boundary, sh.points(x, y))
    margen = np.minimum(1, border / 90)
    score = (
        prioridad * 0.32
        + (4 - slope) * 0.11
        + 0.12 * (~alto)
        + 0.10 * margen
        - 0.07 * ((v & 16) > 0)
        - 0.05 * ((v & 32) > 0)
        - 0.35 * (~fiable)
        - 1.3 * seasonal
    )
    score[water] = -np.inf
    # Desempate por proximidad a la referencia, manteniendo candidatos interiores.
    pt = geom if geom.geom_type == "Point" else geom.centroid
    dst = np.hypot(x - pt.x, y - pt.y)
    i = int(np.lexsort((dst, -np.round(score, 5)))[0])
    p = Point(x[i], y[i])
    if not area.covers(p) or not tierra.covers(p):
        raise ValueError("Revisa los límites del área de estudio.")
    cod = unidades[i]
    nombre, lit, tipo, ref = U[cod]
    low, med, high = criterios[ref + str(int(alto[i]))]
    lon, lat = rev.transform(p.x, p.y)
    # Contraste histórico del entorno urbano de Tegucigalpa (JICA, 7-7).
    if (
        ref in ("Kva", "Tpm")
        and abs(lat - 14.09) < 0.12
        and abs(lon + 87.21) < 0.12
        and np.hypot(
            p.x - tf.transform(-87.21, 14.09)[0], p.y - tf.transform(-87.21, 14.09)[1]
        )
        <= 8000
    ):
        med = 5 * round((med + 90) / 10)
        high = max(high, med + 20)
    local = (int(p.x // 10000), int(p.y // 10000), cod) in {
        (42, 158, "Qal"),
        (42, 159, "Qal"),
        (43, 157, "Qal"),
        (43, 158, "Qal"),
        (43, 159, "Qal"),
        (43, 159, "Tpm"),
    } and fiable[i]
    contexto = "Estimación con referencia local" if local else "Estimación regional"
    recomendacion = {
        "Qal": "Confirma el espesor de gravas y arenas saturadas antes de definir los filtros.",
        "Ky": "Verifica fracturas y cavidades con prospección geofísica antes de perforar.",
        "Kva": "Verifica la continuidad de los estratos permeables y la fracturación local.",
        "JKhg": "Confirma el espesor de los niveles permeables antes de definir la captación.",
        "Tpm": "Comprueba la fracturación y los contactos entre unidades volcánicas.",
        "KTi": "Localiza zonas de alteración y fracturas conectadas antes de perforar.",
        "ND": "Confirma la litología mediante reconocimiento local y geofísica.",
    }[ref]
    if seasonal[i]:
        recomendacion = "Posible inundación estacional. Verifica el terreno antes de considerar este punto."
    elif slope[i] >= 3:
        recomendacion = "Pendiente pronunciada. Verifica la estabilidad y el acceso de la perforadora."
    elif (
        lat > 16.03
        or (lat < 13.46 and lon < -87.38)
        or tierra.boundary.distance(p) < 1800
        and (lat > 15.5 or lon > -84.2 or lat < 13.55)
    ):
        recomendacion = "Verifica la salinidad y la presencia de agua dulce antes de aumentar la profundidad."
    if not fiable[i] or cod == "ND":
        contexto = "Estimación general · muy baja certeza"
    if geom.geom_type == "Point" and not radio:
        estado = "Punto solicitado"
    elif (
        not fiable[i]
        or np.ptp(score[~water]) < 0.105
        or (geom.geom_type != "Point" and geom.area < 1800)
    ):
        estado = "Punto de referencia"
    else:
        estado = "Ubicación sugerida"
    return dict(
        lat=float(lat),
        lon=float(lon),
        nombre=nombre,
        lit=lit,
        tipo=tipo,
        objetivo=med,
        desde=low,
        hasta=high,
        alcance=contexto,
        indicacion=recomendacion,
        estado=estado,
    )
