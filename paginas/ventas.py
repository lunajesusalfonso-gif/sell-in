"""Página principal: la onda del pulso, indicadores contra el periodo anterior, evolución, segmentos, extremos y detalle.

Filtros cruzados: cada visual ignora el filtro de su propia dimensión y resalta la selección.
"""
import logging

from dash import Input, Output, State, callback, clientside_callback, ctx, dcc, html, no_update

from componentes import filtros, graficas as g, tablas
from componentes.tema import es_noche
from componentes.ui import cargando, control, entrada_orden, estado_vacio, grafica, icono, protegido, seccion, selector, store_orden, tarjeta
from datos import consultas as q
from datos import metricas as m
from datos.conexion import paralelo

log = logging.getLogger(__name__)
ALTOS = {"mes": 320, "tendencia": 400, "agrupada": 440, "top": 380, "tabla": 520}   # alto (px) de cada visual
_GRAFICAS_POR = {"País": "pais", "Canal": "canal", "Región": "region", "Cliente": "cliente"}
_AGRUPACION_TB = {"Subfamilia": "subfamilia", "Categoría web": "categoria_web"}
_DIM_TABLA = {"Ninguno": None, "País": "pais", "Canal": "canal", "Región": "region", "Cliente": "cliente", "Familia": "familia",
              "Subfamilia": "subfamilia", "Categoría web": "categoria_web", "SKU": "sku", "Año": "anio", "Mes": "mes", "Día": "fecha"}
_FECHA = ("anio", "mes")
TOP_AGRUPADA = 15                                       # Top N + 'Otros'
KPIS = [(metrica, bloque) for metrica in ("Venta", "Costo", "Utilidad", "Margen") for bloque in "ATM"]   # año, trimestre, mes
AYUDAS = {
    "ytd": "A la fecha: compara ambos años hasta el mismo día. Periodo completo: años, trimestres y meses completos.",
    "ytd_trimestre": "Con A la fecha, el trimestre y el mes también se comparan hasta el mismo día del periodo.",
    "top": "Los N elementos con mayor y menor valor de la métrica principal. Clic en una barra para filtrar.",
    "tabla": "La métrica elegida por filas y columnas (40 filas y 12 columnas como máximo). Clic en una celda para filtrar.",
}


def _minus(nombre):
    """Nombre dentro de una frase: 'Canal' -> 'canal'; siglas intactas."""
    return nombre if nombre == "SKU" else nombre[0].lower() + nombre[1:]


def _id_kpi(metrica, bloque):
    return f"kpi-{metrica}-{bloque}".lower()


# ---------------------------------------------------------------------------
# Layout
# ---------------------------------------------------------------------------
def _periodos_por_defecto():
    """Año, trimestre y mes del ultimo dato cargado (la vista por defecto del bloque KPI)."""
    desde, hasta = q.rango_datos()
    desde, hasta = (v.date() if hasattr(v, "date") else v for v in (desde, hasta))
    return desde.year, hasta.year, (hasta.month - 1) // 3 + 1, hasta.month


_PERIODOS = [("A", "Año"), ("T", "Trimestre"), ("M", "Mes")]
SECCIONES = [("pulso", "Pulso", "pulso"), ("como-vamos", "Cómo vamos", "medidor"), ("evolucion", "Evolución", "tendencia"),
             ("donde", "Dónde se vende", "mapa"), ("top", "Top y bottom", "barras"), ("detalle", "Detalle", "tabla")]


def _tarjeta_kpi(metrica):
    encabezado = html.Div([html.Span("Periodo"), html.Span("Actual"), html.Span("Anterior"), html.Span("Diferencia"), html.Span("%")],
                          className="kpi-encabezado", **{"aria-hidden": "true"})
    filas = [html.Div([html.Span(nombre, className="kpi-periodo"),
                       html.Div(id=_id_kpi(metrica, b), className="kpi-contenedor", **{"aria-live": "polite"})],
                      className="kpi-renglon") for b, nombre in _PERIODOS]
    return html.Article([html.H3(metrica, className="kpi-nombre"), encabezado, *filas],
                        className=f"kpi-tarjeta luz inclina kpi-{metrica.lower()}", **{"aria-label": f"{metrica} contra el periodo anterior"})


def _alto_fijo(alto, *hijos):
    return html.Div(list(hijos), className="alto-fijo", style={"height": f"{alto}px"})


def _heroe():
    return html.Section([
        html.Canvas(id="pulso-onda", className="pulso-onda", **{"aria-hidden": "true"}),
        html.Div([
            html.Div(cargando(html.Div(id="heroe", className="heroe-contenido", **{"aria-live": "polite"}), "esqueleto-heroe"),
                     className="heroe-texto"),
            html.Button([html.Span("Ver el detalle"), icono("abajo", tam=16)], type="button", className="heroe-pista",
                        **{"data-destino": "como-vamos"}),
        ], className="heroe-capa"),
        dcc.Store(id="pulso-datos"), dcc.Store(id="pulso-dibujado"),
    ], id="pulso", className="heroe", **{"aria-label": "Pulso de la venta"})


def _dock():
    destinos = [html.Button([icono(ic, tam=20), html.Span(et, className="dock-etiqueta")], type="button", className="dock-item",
                            **{"data-destino": d, "aria-label": f"Ir a {et}"}) for d, et, ic in SECCIONES]
    acciones = [html.Span(className="dock-separador", **{"aria-hidden": "true"}),
                html.Button([icono("ajustes", tam=20), html.Span("Filtros", className="dock-etiqueta")], type="button",
                            className="dock-item", **{"data-accion": "filtros", "aria-label": "Abrir filtros"})]
    return html.Nav(destinos + acciones, className="dock", **{"aria-label": "Secciones del tablero"})


def layout(estado=None):
    estado = estado or filtros.estado_inicial()
    anio_min, anio_max, tri, mes = _periodos_por_defecto()
    anios = [{"label": str(a), "value": a} for a in range(anio_min, anio_max + 1)]
    trims = [{"label": f"T{t}", "value": t} for t in (1, 2, 3, 4)]
    meses = [{"label": n, "value": i + 1} for i, n in enumerate(m.MESES)]

    ajustes = html.Fieldset([
        html.Legend("Qué medir"),
        control("Métrica principal", selector("p-metrica-1", m.METRICAS, "Venta"),
                ayuda="Dibuja la onda del pulso y se usa en Evolución, Dónde se vende y Top y bottom"),
        control("Métrica secundaria", selector("p-metrica-2", m.METRICAS + ["Ninguno"], "Margen"),
                ayuda="Se dibuja en su propio panel dentro de Tendencia")], className="grupo-ajustes")

    comparar = html.Div([
        control("Año actual", selector("p-aa", anios, anio_max)), control("Año anterior", selector("p-ap", anios, anio_max - 1)),
        control("Trimestre actual", selector("p-ta", trims, tri)), control("Trimestre anterior", selector("p-tp", trims, tri)),
        control("Mes actual", selector("p-ma", meses, mes)), control("Mes anterior", selector("p-mp", meses, mes)),
        control("Cálculo", selector("p-ytd", [{"label": "A la fecha", "value": True}, {"label": "Periodo completo", "value": False}], True),
                ayuda=AYUDAS["ytd"] + " " + AYUDAS["ytd_trimestre"]),
    ], className="comparar-rejilla luz", role="group", **{"aria-label": "Periodos que se comparan"})
    kpis = seccion("como-vamos", "Cómo vamos",
                    "Cada periodo contra el mismo periodo anterior. Toca una cifra actual para filtrar por ese periodo.",
                    comparar, *[_tarjeta_kpi(mt) for mt in ("Venta", "Costo", "Utilidad", "Margen")], clase="rejilla-kpi")

    evolucion = seccion("evolucion", "Evolución", "Toca un mes para filtrar el resto del tablero.",
                         tarjeta(html.Span(id="titulo-mes-a-mes"), grafica("g-mes-a-mes", ALTOS["mes"]), hallazgo="h-mes"),
                         tarjeta(html.Span(id="titulo-tendencia"), grafica("g-tendencia", ALTOS["tendencia"]), hallazgo="h-tendencia"))

    segmentos = seccion("donde", "Dónde se vende", "Toca una barra o una fila para filtrar.",
                         tarjeta(html.Span(id="titulo-agrupada"), grafica("g-agrupada", ALTOS["agrupada"], scroll=True), hallazgo="h-agrupada"),
                         tarjeta("Indicadores por año, trimestre y mes",
                                  _alto_fijo(ALTOS["agrupada"], cargando(html.Div(id="indicadores", className="tabla-scroll"), "esqueleto-tabla")),
                                  store_orden("indicadores")),
                         controles=[control("Agrupar por", selector("p-graficas", list(_GRAFICAS_POR), "Canal"))],
                         clase="rejilla-5-7")

    top = seccion("top", html.Span(["Top y bottom de ", html.Span("Venta", id="txt-metrica-tb")]), AYUDAS["top"],
                   tarjeta("Familia", grafica("g-top-familia", ALTOS["top"], scroll=True)),
                   tarjeta(html.Span(id="titulo-top-agrupacion"), grafica("g-top-agrupacion", ALTOS["top"], scroll=True)),
                   tarjeta("SKU", grafica("g-top-sku", ALTOS["top"], scroll=True)),
                   controles=[control("Cuántos", dcc.Input(id="p-top-n", type="number", min=1, max=25, step=1, value=4, debounce=True,
                                                           inputMode="numeric", className="entrada-numero")),
                              control("Agrupación", selector("p-agrupacion-tb", list(_AGRUPACION_TB), "Categoría web"))],
                   clase="rejilla-3")

    detalle = seccion("detalle", "Detalle", AYUDAS["tabla"],
                       tarjeta(html.Span(id="titulo-tabla"),
                                _alto_fijo(ALTOS["tabla"], cargando(html.Div(id="tabla-dinamica", className="tabla-scroll"), "esqueleto-tabla")),
                                store_orden("pivot")),
                       controles=[control("Métrica", selector("p-td-metrica", m.METRICAS, "Venta")),
                                  control("Filas", selector("p-td-filas", list(_DIM_TABLA), "Cliente")),
                                  control("Columnas", selector("p-td-columnas", list(_DIM_TABLA), "Canal"))])

    return html.Div([
        _heroe(), kpis, evolucion, segmentos, top, detalle,
        _dock(), *filtros.cajon(estado, ajustes),
    ], className="pagina pagina-senal")


# ---------------------------------------------------------------------------
# Heroe: cifra principal + onda del pulso
# ---------------------------------------------------------------------------
def _chip_delta(a, b, metrica, contra, grande=False):
    """Variacion con flecha y signo (no solo color)."""
    if metrica == "Margen":
        d = None if any(x is None or x != x for x in (a, b)) else a - b
        texto = m.puntos(d)
    else:
        d = m.variacion(a, b)
        texto = m.porcentaje(d, signo=True)
    if d is None:
        return html.Span("Sin comparación", className="delta-chip neutro")
    clase = "neutro" if not d else "positivo" if (d > 0) != (metrica == "Costo") else "negativo"          # más costo no es mejor
    flecha = "▲" if d > 0 else "▼" if d < 0 else "●"
    return html.Span([html.Span(flecha, className="delta-flecha", **{"aria-hidden": "true"}), f"{texto} contra {contra}"],
                     className=f"delta-chip {clase}" + (" grande" if grande else ""))


@callback(
    Output("heroe", "children"),
    Input("estado", "data"), Input("p-aa", "value"), Input("p-ap", "value"), Input("p-ta", "value"),
    Input("p-tp", "value"), Input("p-ma", "value"), Input("p-mp", "value"), Input("p-ytd", "value"),
)
@protegido("html")
def actualizar_heroe(estado, aa, ap, ta, tp, ma, mp, ytd):
    r = q.kpis(estado, dict(aa=aa, ap=ap, ta=ta, tp=tp, ma=ma, mp=mp, a_la_fecha=ytd))
    venta, venta_ant = tablas._valores_kpi(r, "Venta", "aa", "ap")
    _, hasta = q.rango_datos()
    paises = (estado.get("filtros") or {}).get("pais") or []
    lugar = "todos los países" if not paises else ", ".join(paises) if len(paises) <= 3 else f"{len(paises)} países"
    divisa = estado.get("divisa", "MXN")
    stats = []
    for met in ("Costo", "Utilidad", "Margen"):
        a, b = tablas._valores_kpi(r, met, "aa", "ap")
        stats.append(html.Li([html.Span(met, className="stat-nombre"),
                              html.Span(m.valor(a, met, compacto=True), className="stat-valor cuenta", **{"data-clave": f"heroe-{met}"}),
                              _chip_delta(a, b, met, ap)], className="heroe-stat luz"))
    return [
        html.P(f"Venta de {aa} a la fecha" if ytd else f"Venta de todo {aa}", id="heroe-titulo", className="heroe-etiqueta"),
        html.Div(m.valor(venta, "Venta", compacto=True), className="heroe-cifra cuenta", title=f"${venta:,.2f} {divisa}",
                 **{"data-clave": "heroe-venta"}),
        html.Div([_chip_delta(venta, venta_ant, "Venta", ap, grande=True),
                  html.Span(f"{divisa} · {lugar} · datos al {hasta:%d/%m/%Y}", className="heroe-contexto")], className="heroe-fila"),
        html.Ul(stats, className="heroe-stats") if stats else None,
    ]


@callback(Output("pulso-datos", "data"), Input("estado", "data"), Input("p-metrica-1", "value"))
def actualizar_pulso(estado, m1):
    """Ultimos 24 meses de la metrica principal para la onda del heroe (la dibuja assets/senal.js)."""
    try:
        df = q.agregado(estado, ["anio", "mes"], excluir=_FECHA)
        if q.vacio(df):
            return {"valores": []}
        df = m.completar(df).dropna(subset=["anio", "mes"])
        df = df.assign(anio=df["anio"].astype(int), mes=df["mes"].astype(int)).sort_values(["anio", "mes"]).tail(24)
        col, hasta = m.COLUMNA[m1], q.rango_datos()[1]
        valores = [float(v) if v == v else 0.0 for v in df[col]]
        return {"metrica": m1, "valores": valores, "textos": [m.valor(v, m1, compacto=True) for v in valores],
                "parcial": f" (al {hasta.day})" if g._parcial(df["anio"].iloc[-1], df["mes"].iloc[-1], hasta) else "",
                "meses": [m.MESES[x - 1] for x in df["mes"]], "anios": [int(a) for a in df["anio"]]}
    except Exception:  # noqa: BLE001 - la onda es decorativa: si falla, el heroe queda sin ella
        log.exception("Pulso")
        return {"valores": []}


clientside_callback("function (d) { if (window.senal) { window.senal.pulso(d); } return Date.now(); }",
                    Output("pulso-dibujado", "data"), Input("pulso-datos", "data"))


# ---------------------------------------------------------------------------
# Titulos dinamicos (sin consultas)
# ---------------------------------------------------------------------------
@callback(
    Output("titulo-mes-a-mes", "children"), Output("titulo-tendencia", "children"), Output("titulo-agrupada", "children"),
    Output("txt-metrica-tb", "children"), Output("titulo-top-agrupacion", "children"), Output("titulo-tabla", "children"),
    Input("p-metrica-1", "value"), Input("p-metrica-2", "value"), Input("p-graficas", "value"),
    Input("p-agrupacion-tb", "value"), Input("p-td-metrica", "value"), Input("p-td-filas", "value"),
    Input("p-td-columnas", "value"),
)
def titulos(m1, m2, por, agrupacion, td_m, td_f, td_c):
    pares = _minus(m1) + (f" y {_minus(m2)}" if m2 != "Ninguno" else "")
    filas = "" if td_f == "Ninguno" else f" por {_minus(td_f)}"
    columnas = "" if td_c == "Ninguno" or td_c == td_f else (" y " if filas else " por ") + _minus(td_c)
    return (f"{m1} mes a mes contra el año anterior", f"Tendencia de {pares}", f"{m1} por {_minus(por)}", m1,
            agrupacion, f"{td_m}{filas}{columnas}")


# ---------------------------------------------------------------------------
# Indicadores
# ---------------------------------------------------------------------------
@callback(
    [Output(_id_kpi(*k), "children") for k in KPIS],
    Input("estado", "data"), Input("p-aa", "value"), Input("p-ap", "value"), Input("p-ta", "value"),
    Input("p-tp", "value"), Input("p-ma", "value"), Input("p-mp", "value"), Input("p-ytd", "value"),
)
@protegido(*["html"] * len(KPIS))
def actualizar_kpis(estado, aa, ap, ta, tp, ma, mp, ytd):
    periodos = dict(aa=aa, ap=ap, ta=ta, tp=tp, ma=ma, mp=mp, a_la_fecha=ytd)
    r = q.kpis(estado, periodos)
    pares = {"A": [["anio", aa]], "T": [["anio", aa]], "M": [["anio", aa], ["mes", ma]]}
    pares_periodo = {"A": ("aa", "ap"), "T": ("ta", "tp"), "M": ("ma", "mp")}
    return [tablas.kpi_fila(r, metrica, *pares_periodo[bloque], pares[bloque]) for metrica, bloque in KPIS]


@callback(
    Output("p-aa", "value"), Output("p-ap", "value"), Output("p-ta", "value"), Output("p-tp", "value"),
    Output("p-ma", "value"), Output("p-mp", "value"),
    Input("estado", "data"), prevent_initial_call=True,
)
def sincronizar_periodos(estado):
    """Si se elige un solo Año (y Mes) en filtros o con un click, el bloque KPI pasa a ese periodo."""
    f = estado.get("filtros") or {}
    anios, meses = f.get("anio") or [], f.get("mes") or []
    if len(anios) != 1:
        return (no_update,) * 6
    aa = int(anios[0])
    if len(meses) == 1:
        mes = int(meses[0])
        tri = (mes - 1) // 3 + 1
        return aa, aa - 1, tri, tri, mes, mes
    return aa, aa - 1, no_update, no_update, no_update, no_update


# ---------------------------------------------------------------------------
# Mes a mes + Tendencia (una consulta; ignoran Año/Mes y resaltan la seleccion)
# ---------------------------------------------------------------------------
@callback(
    Output("g-mes-a-mes", "figure"), Output("h-mes", "children"), Output("g-tendencia", "figure"), Output("h-tendencia", "children"),
    Input("estado", "data"), Input("p-metrica-1", "value"), Input("p-metrica-2", "value"), Input("modo", "data"),
)
@protegido("figura", "texto", "figura", "texto")
def actualizar_series(estado, m1, m2, modo="dia"):
    noche = es_noche(modo)
    df = q.agregado(estado, ["anio", "mes"], excluir=_FECHA)
    if q.vacio(df):
        return g.vacia(noche=noche), "", g.vacia(noche=noche), ""
    df = m.completar(df)
    f, corte = estado.get("filtros") or {}, q.rango_datos()[1]
    anios, meses = f.get("anio", []), f.get("mes", [])
    anio = max(int(a) for a in (anios or df["anio"]))
    return (*g.mes_a_mes(df, m1, anio, corte, meses, noche), *g.tendencia(df, m1, m2, corte, anios, meses, noche))


# ---------------------------------------------------------------------------
# Categorías
# ---------------------------------------------------------------------------
def _con_comparacion(estado, dim):
    """Agregado por `dim` (sin filtrar su propia dimension) con la venta del año en curso y la del anterior a la misma fecha (tooltip)."""
    df = q.agregado(estado, [dim], (dim,), con_ytd=True)
    if q.vacio(df):
        return df
    df = m.completar(df.assign(venta_act=df.get("venta_act"), venta_ant=df.get("venta_ant")))
    df[dim] = df[dim].astype(str)
    return df


def _estilo(alto):
    return {"height": f"{alto}px"}


@callback(Output("g-agrupada", "figure"), Output("g-agrupada", "style"), Output("h-agrupada", "children"),
          Input("estado", "data"), Input("p-metrica-1", "value"), Input("p-graficas", "value"), Input("modo", "data"))
@protegido("figura", "estilo", "texto")
def actualizar_agrupada(estado, m1, por, modo="dia"):
    noche = es_noche(modo)
    dim = _GRAFICAS_POR[por]
    area = ALTOS["agrupada"]
    df = _con_comparacion(estado, dim)
    if q.vacio(df):
        return g.vacia(noche=noche), _estilo(area), ""
    fig, alto = g.barras_horizontales(df, dim, m1, (estado.get("filtros") or {}).get(dim, []), top_n=TOP_AGRUPADA, noche=noche, minimo=area)
    return fig, _estilo(alto), g.concentracion(df, dim, m1)


# ---------------------------------------------------------------------------
# Indicadores por año, trimestre y mes
# ---------------------------------------------------------------------------
@callback(Output("indicadores", "children"), Input("estado", "data"), entrada_orden("indicadores"))
@protegido("html")
def actualizar_indicadores(estado, orden=None):
    f = estado.get("filtros") or {}
    return tablas.indicadores(q.indicadores(estado), f.get("anio", []), f.get("mes", []), orden)


# ---------------------------------------------------------------------------
# Top y bottom (3 graficas en paralelo)
# ---------------------------------------------------------------------------
@callback(
    Output("g-top-familia", "figure"), Output("g-top-agrupacion", "figure"), Output("g-top-sku", "figure"),
    Output("g-top-familia", "style"), Output("g-top-agrupacion", "style"), Output("g-top-sku", "style"),
    Input("estado", "data"), Input("p-metrica-1", "value"), Input("p-top-n", "value"), Input("p-agrupacion-tb", "value"),
    Input("modo", "data"),
)
@protegido("figura", "figura", "figura", "estilo", "estilo", "estilo")
def actualizar_top_bottom(estado, m1, n, agrupacion, modo="dia"):
    noche = es_noche(modo)
    n = max(1, min(int(n or 4), 25))
    f = estado.get("filtros") or {}
    area = ALTOS["top"]

    def figura(dim):
        df = _con_comparacion(estado, dim)
        return (g.vacia(noche=noche), area) if q.vacio(df) else g.top_bottom(df, dim, m1, n, f.get(dim, []), noche=noche, minimo=area)

    resultados = paralelo(*[lambda d=d: figura(d) for d in ("familia", _AGRUPACION_TB[agrupacion], "sku")])
    return (*[r[0] for r in resultados], *[_estilo(r[1]) for r in resultados])


# ---------------------------------------------------------------------------
# Tabla dinamica
# ---------------------------------------------------------------------------
@callback(Output("tabla-dinamica", "children"),
          Input("estado", "data"), Input("p-td-metrica", "value"), Input("p-td-filas", "value"),
          Input("p-td-columnas", "value"), entrada_orden("pivot"))
@protegido("html")
def actualizar_tabla_dinamica(estado, metrica, filas, columnas, orden=None):
    dim_f, dim_c = _DIM_TABLA[filas], _DIM_TABLA[columnas]
    por = list(dict.fromkeys(d for d in (dim_f, dim_c) if d))
    df = q.agregado(estado, por, excluir=tuple(por))
    if q.vacio(df):
        return estado_vacio()
    return tablas.tabla_dinamica(df, metrica, dim_f, dim_c, set(filtros.DIMS), estado.get("filtros") or {}, orden)


# ---------------------------------------------------------------------------
# Cross-filtering desde graficas
# ---------------------------------------------------------------------------
@callback(
    Output("click-seleccion", "data", allow_duplicate=True),
    Input("g-mes-a-mes", "clickData"), Input("g-tendencia", "clickData"), Input("g-agrupada", "clickData"),
    Input("g-top-familia", "clickData"), Input("g-top-agrupacion", "clickData"), Input("g-top-sku", "clickData"),
    State("p-graficas", "value"), State("p-agrupacion-tb", "value"),
    prevent_initial_call=True,
)
def click_en_grafica(*_args):
    *_, por, agrupacion = _args
    datos = ctx.triggered[0]["value"] if ctx.triggered else None
    if not datos or not datos.get("points"):
        return no_update
    custom = datos["points"][0].get("customdata")
    if custom is None:                       # barra 'Otros'
        return no_update
    origen = ctx.triggered_id
    if origen in ("g-mes-a-mes", "g-tendencia"):
        return filtros.publicar([["anio", custom[0]], ["mes", custom[1]]])
    dim = {"g-agrupada": _GRAFICAS_POR[por], "g-top-familia": "familia",
           "g-top-agrupacion": _AGRUPACION_TB[agrupacion], "g-top-sku": "sku"}[origen]
    return filtros.publicar([[dim, custom]])
