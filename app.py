import streamlit as st
import streamlit.components.v1 as components
from pathlib import Path
from tempfile import TemporaryDirectory
from shapely.geometry import Point, shape, mapping, box

import motor as m
from motor import wgs
from salida import ubicacion, pdf, kmz

st.set_page_config(page_title="WellFinder · Honduras", layout="wide", page_icon="💧")
st.markdown(
    """<style>
.block-container{max-width:1480px;padding:2rem 4vw 4rem}
[data-testid=stToolbar]{display:none}header[data-testid=stHeader]{background:transparent;height:0}
[data-testid=stMainBlockContainer] [data-testid=stVerticalBlockBorderWrapper]{background:white;border-radius:16px}
[data-testid=stForm]{border:none;padding:0}
[data-testid=stMetricValue]{font-size:1.8rem;font-weight:650;color:#103d50}
div.stButton button,div.stDownloadButton button{border-radius:9px;font-weight:600}
.top{display:flex;align-items:center;justify-content:space-between;border-bottom:1px solid #ccdce0;padding:0 0 18px;margin-bottom:4px}
.brand{display:flex;align-items:center;gap:12px;font-size:23px;letter-spacing:-.9px;font-weight:700}
.mark{background:#006b68;width:42px;height:42px;border-radius:13px;display:grid;place-items:center}
.kick{font-size:10px;letter-spacing:2px;color:#047570;font-weight:750}.tag{background:#dcefeb;color:#006761;padding:7px 12px;font-size:12px;font-weight:650;border-radius:20px}
h1{font-size:1.85rem!important;letter-spacing:-1px;padding:8px 0!important}[data-testid=stVerticalBlock][style*="border"]{background:white}h3{letter-spacing:-.5px;font-size:1.18rem!important;padding:2px 0!important}
.note{background:#e2f2ef;border-left:4px solid #00847a;padding:14px 17px;border-radius:6px;font-size:15px;color:#16474b}
@media(max-width:620px){.block-container{padding:1rem}.tag{font-size:10px}.brand{font-size:19px}}
.res{background:#12394c;color:white;border-radius:18px;padding:24px 28px;margin:8px 0 5px}
.res .f{display:grid;grid-template-columns:1.1fr 1fr 1fr;gap:22px}
.res .s{color:#9ee2da;text-transform:uppercase;letter-spacing:1.4px;font-size:11px;font-weight:700}
.res .val{font-size:31px;font-weight:700;line-height:1.2;margin:10px 0;letter-spacing:-.7px}
.res .loc{font-size:21px;letter-spacing:0}.res .sub{font-size:14px;color:#d3e4ec}
.res .foot{margin-top:19px;border-top:1px solid #467080;padding-top:15px;font-size:15px}
.res .f>div{min-width:0}.res .desc{font-size:17px;font-weight:650;margin:9px 0}
@media(max-width:760px){.res .f{grid-template-columns:1fr}.res{padding:20px}}
</style><div class="top"><div class="brand"><div class="mark"><svg width="28" height="30" viewBox="0 0 28 30"><path d="M14 2Q5 12 5 17a9 9 0 0 0 18 0Q23 12 14 2Z" stroke="white" fill="none" stroke-width="2"/><path d="M5 17q5-4 9 0t9 0M7 21q4-3 7 0t7 0" stroke="#8ee6d7" stroke-width="2" fill="none"/></svg></div><div><div class="kick">HYDROSAFE</div>WellFinder</div></div><span class="tag">HONDURAS &nbsp; / &nbsp; NACIONAL 2.0</span></div>""",
    unsafe_allow_html=True,
)
visor = components.declare_component("nacional_hn", path=str(m.P / "cliente"))
ss = st.session_state


def select(geom, source, r=0):
    if (
        geom.is_empty
        or not geom.is_valid
        or not box(-89.7, 12.7, -82.8, 17.65).covers(wgs(geom))
    ):
        raise ValueError("Comprueba la geometría y las coordenadas de Honduras.")
    ss.pop("archivo", None)
    ss.geom = geom
    ss.source = source
    ss.r = r
    ss.rev = ss.get("rev", 0) + 1
    ss.pop("resultado", None)
    ss.pop("files", None)


if "geom" not in ss:
    select(Point(m.tf.transform(-87.62, 14.38)), "Ejemplo · Comayagua", 1000)
st.title("Planificación de un pozo de agua")
st.caption(
    "Indica un punto o delimita el predio para obtener una ubicación de estudio y una profundidad recomendada."
)
left, right = st.columns([1, 2.25], gap="medium")
dirty = False
if "proximo" in ss:
    ss.entrada_ui = ss.pop("proximo")
with left:
    with st.container(border=True):
        st.markdown("### 01  ·  Ubicación")
        modo = st.radio(
            "Entrada",
            ["Coordenadas", "KML / KMZ", "Mapa"],
            horizontal=True,
            key="entrada_ui",
            label_visibility="collapsed",
        )
        if modo == "Coordenadas":
            sistema = st.selectbox(
                "Sistema de coordenadas",
                ["WGS84 · grados decimales", "UTM 16N · WGS84", "UTM 17N · WGS84"],
                label_visibility="collapsed",
            )
            p = ss.geom.representative_point()
            ll = wgs(p)
            with st.container():
                if sistema.startswith("WGS"):
                    lat = st.number_input(
                        "Latitud",
                        key=f"lat{ss.rev}",
                        value=ll.y,
                        format="%.7f",
                        step=0.001,
                    )
                    lon = st.number_input(
                        "Longitud",
                        key=f"lon{ss.rev}",
                        value=ll.x,
                        format="%.7f",
                        step=0.001,
                    )
                else:
                    crs = 32616 if "16N" in sistema else 32617
                    proj = m.Transformer.from_crs(32616, crs, always_xy=True)
                    xx, yy = proj.transform(p.x, p.y)
                    east = st.number_input(
                        "Este (m)", key=f"este{ss.rev}{crs}", value=xx, format="%.2f"
                    )
                    north = st.number_input(
                        "Norte (m)", key=f"norte{ss.rev}{crs}", value=yy, format="%.2f"
                    )
                dirty = (
                    (abs(ll.y - lat) + abs(ll.x - lon) > 1e-8)
                    if sistema.startswith("WGS")
                    else (abs(east - xx) + abs(north - yy) > 0.005)
                )
                if st.button("Localizar punto", width="stretch"):
                    try:
                        point = (
                            Point(m.tf.transform(lon, lat))
                            if sistema.startswith("WGS")
                            else Point(proj.transform(east, north, direction="INVERSE"))
                        )
                        select(
                            point, "Coordenadas", ss.get("radius" + str(ss.rev), ss.r)
                        )
                        st.rerun()
                    except ValueError as ex:
                        st.error(str(ex))
        elif modo == "KML / KMZ":
            upload = st.file_uploader(
                "Un punto o polígonos · 10 MB", type=["kml", "kmz"]
            )
            dirty = upload is not None and ss.get("archivo") != upload.file_id
            if st.button("Localizar archivo", disabled=upload is None, width="stretch"):
                try:
                    with TemporaryDirectory() as tmp:
                        file = Path(tmp) / (
                            "consulta" + Path(upload.name).suffix.lower()
                        )
                        file.write_bytes(upload.getvalue())
                        gm = m.entrada(file)
                    select(
                        gm, "Archivo importado", ss.r if gm.geom_type == "Point" else 0
                    )
                    ss.archivo = upload.file_id
                    st.rerun()
                except Exception:
                    st.error(
                        "Revisa el archivo. Usa un punto o polígonos válidos en Honduras, en WGS84."
                    )
        else:
            st.write(
                "Selecciona **Punto** en el mapa o usa **Predio** para delimitar el terreno. Pulsa el primer vértice para cerrar el polígono."
            )
            st.caption("Cada selección reemplaza la anterior. Esc cancela el dibujo.")
        if ss.geom.geom_type == "Point":
            rr = st.number_input(
                "Radio de búsqueda (m)", 0, 5000, ss.r, 50, key="radius" + str(ss.rev)
            )
            if rr != ss.r and not dirty:
                ss.r = rr
                ss.rev += 1
                ss.pop("resultado", None)
                ss.pop("files", None)
                st.rerun()
        area = ss.geom.buffer(ss.r, quad_segs=64) if ss.r else ss.geom
        if ss.geom.geom_type == "Point" and ss.r == 0:
            st.caption("Radio 0 m · Se evalúa la coordenada exacta.")
        st.caption("SELECCIÓN ACTIVA  ·  " + ss.source)
        st.markdown(
            "**"
            + ubicacion(ss.geom)
            + "**  \n"
            + (
                f"{area.area/10000:.2f} ha · WGS84"
                if area.area
                else "Consulta puntual · WGS84"
            )
        )
        if dirty:
            st.warning("Localiza la nueva entrada para analizarla.")
        if st.button(
            "Analizar emplazamiento",
            disabled=dirty,
            icon=":material/query_stats:",
            type="primary",
            width="stretch",
        ):
            try:
                with st.spinner("Evaluando el terreno…"):
                    ss.resultado = m.analizar(ss.geom, ss.r)
                    ss.pop("files", None)
            except ValueError as e:
                ss.pop("resultado", None)
                ss.pop("files", None)
                st.warning(str(e))
        if st.button("Restablecer ejemplo", type="tertiary", width="stretch"):
            select(Point(m.tf.transform(-87.62, 14.38)), "Ejemplo · Comayagua", 1000)
            ss.proximo = "Coordenadas"
            st.rerun()
with right:
    with st.container(border=True):
        st.markdown("### 02  ·  Mapa de estudio")
        feature = {
            "type": "FeatureCollection",
            "features": [
                {"type": "Feature", "properties": {}, "geometry": mapping(wgs(g))}
                for g in ([area, ss.geom] if ss.r else [area])
            ],
        }
        event = visor(
            feature=feature,
            stamp=str(ss.rev) + str("resultado" in ss and not dirty),
            result=ss.get("resultado") if not dirty else None,
            key="visor",
            zoom=13 if ss.source.startswith("Ejemplo") else 17,
            default=None,
        )
        if event and event["id"] != ss.get("event"):
            ss.event = event["id"]
            try:
                gm = m.sh.transform(
                    shape(event["g"]), m.tf.transform, interleaved=False
                )
                select(gm, "Selección en mapa", ss.r if gm.geom_type == "Point" else 0)
                ss.proximo = "Mapa"
                st.rerun()
            except ValueError as ex:
                st.error(str(ex))
        st.caption(
            "Satélite opcional en el selector de capas. Al activarlo, Esri recibe el área visible."
        )
if "resultado" in ss and not dirty:
    r = ss.resultado
    matiz = (
        "La coordenada corresponde al punto ingresado."
        if r["estado"] == "Punto solicitado"
        else (
            "La cartografía no distingue un sector preferente en esta selección."
            if r["estado"] == "Punto de referencia"
            else "Verifica el acceso y la viabilidad del punto en campo."
        )
    )
    st.markdown(
        f"""<div class="res"><div class="f">
 <div><div class="s">Profundidad recomendada</div><div class="val">{r['objetivo']} m <span style="font-size:18px;color:#a9dcd5">/ {round(r['objetivo']/.3048)} pies</span></div><div class="sub">Rango orientativo de {r['desde']} a {r['hasta']} m</div></div>
 <div><div class="s">{r['estado']}</div><div class="val loc">{r['lat']:.6f}, {r['lon']:.6f}</div><div class="sub">Latitud y longitud · WGS84</div></div>
 <div><div class="s">Unidad litológica</div><div class="desc">{r['nombre']}</div><div class="sub">{r['lit']}</div></div>
 </div><div class="foot"><b>Acuífero probable</b> &nbsp; · &nbsp; {r['tipo']}</div></div>""",
        unsafe_allow_html=True,
    )
    st.markdown(f"**{r['alcance']}.** {r['indicacion']} {matiz}")
    st.caption(
        "Objetivo de exploración sujeto a verificación. No garantiza agua ni rendimiento."
    )
    if "files" not in ss:
        ss.files = [pdf(area, r), kmz(area, r)]
    for col, label, fmt, blob, mime in zip(
        st.columns(2),
        ["Descargar recomendación PDF", "Abrir en Google Earth · KMZ"],
        ["pdf", "kmz"],
        ss.files,
        ["application/pdf", "application/vnd.google-earth.kmz"],
    ):
        col.download_button(
            label,
            blob,
            "WellFinder_Honduras." + fmt,
            mime=mime,
            width="stretch",
            on_click="ignore",
            icon=":material/download:",
        )
