"""Filtros globales y filtros cruzados.

Cada filtro es un panel con búsqueda, "Seleccionar todo", "Limpiar" y opciones DEPENDIENTES (solo valores con datos
bajo los demás filtros). Los checklists {"type": "filtro", "dim": d} son la única fuente de verdad: los cambia el usuario
o un clic en una gráfica, tabla o indicador (`click-seleccion` -> `aplicar_seleccion`).
Todas las visualizaciones dependen del store `estado` (persistente en la sesion: sobrevive al cambiar de pagina y al recargar).
"""
import datetime as dt
import json
import time

from dash import ALL, MATCH, Input, Output, State, callback, ctx, dcc, html, no_update

from datos import consultas as q
from datos import metricas as m

from .ui import control, icono, pulsado, selector

TIPOS_DIVISA = [{"label": "Día vs. día", "value": q.TIPO_DIA}, {"label": "Último día del mes cerrado", "value": q.TIPO_CIERRE},
                {"label": "Fecha específica", "value": q.TIPO_FECHA}]

PRINCIPALES = ["pais", "canal", "region", "mayoreo", "giro", "cliente", "familia", "categoria_web", "novedad", "edicion_especial",
               "sku", "anio", "mes"]
ADICIONALES = ["subfamilia"]          # sin panel propio: se alcanza con un clic
DIMS = PRINCIPALES + ADICIONALES
DEFAULTS = {"pais": ["México"]}
CATALOGOS = [d for d in DIMS if d not in q.BUSQUEDA]   # opciones dependientes precargadas
_BOOLEANOS = {"mayoreo", "novedad", "edicion_especial"}
_MAX_VISIBLES = 300
AYUDA = {
    "pais": "País donde se vendió", "canal": "Canal de venta (franquicias, mayoristas, cadenas…)", "region": "Región dentro del país",
    "mayoreo": "Clientes que compran por volumen", "giro": "Giro del cliente", "cliente": "Escribe al menos 2 letras del código o nombre",
    "familia": "Familia de producto", "categoria_web": "Categoría en la tienda en línea", "novedad": "Productos de lanzamiento reciente",
    "edicion_especial": "Productos de edición especial", "sku": "Escribe al menos 2 letras del SKU",
    "anio": "Año (no cambia los periodos de Cómo vamos)", "mes": "Mes (no cambia los periodos de Cómo vamos)", "subfamilia": "Subfamilia de producto",
}


def etiqueta_dim(dim):
    return q.DIMENSIONES.get(dim, dim)


def fid(dim, tipo="filtro"):
    return {"type": tipo, "dim": dim}


def etiqueta_valor(dim, valor):
    if dim in _BOOLEANOS:
        return "Sí" if str(valor) == "true" else "No"
    if dim == "mes":
        return m.MESES_LARGO[int(valor) - 1]
    return str(valor)


def _opcion(dim, valor):
    texto = etiqueta_valor(dim, valor)
    return {"label": html.Span(texto, title=texto), "value": str(valor)}


def estado_inicial():
    """Estado por defecto: evita un viaje extra al servidor. El tipo de cambio de 'Fecha especifica' arranca en el
    ultimo dia del ultimo mes cerrado con datos."""
    try:
        cierre = str(q.fecha_cierre())
    except Exception:  # noqa: BLE001 - sin conexion el layout igual se arma
        cierre = str(dt.date.today().replace(day=1) - dt.timedelta(days=1))
    return {"filtros": {d: v for d, v in DEFAULTS.items()}, "divisa": "MXN", "tipo_divisa": q.TIPO_DIA,
            "fecha_tc": cierre, "fecha_desde": None, "fecha_hasta": None}


def filtro(dim, estado=None):
    """Boton con resumen de seleccion + panel (buscar, todo, limpiar, lista) de una dimension."""
    valores = [str(v) for v in ((estado or {}).get("filtros") or {}).get(dim, [])]
    busqueda = dim in q.BUSQUEDA
    resumen = "(Todos)" if not valores else (etiqueta_valor(dim, valores[0]) if len(valores) == 1 else f"{len(valores)} seleccionados")
    return html.Details(
        [
            html.Summary([html.Span(etiqueta_dim(dim), className="filtro-nombre"),
                          html.Span(resumen, id=fid(dim, "filtro-resumen"), className="filtro-valor")],
                         className="filtro-boton", title=AYUDA.get(dim)),
            html.Div(
                [
                    dcc.Input(id=fid(dim, "filtro-busca"), type="search", debounce=0.3, autoComplete="off",
                              placeholder="Escribe para buscar…" if busqueda else "Buscar…", className="filtro-busca"),
                    html.Div([html.Button("Seleccionar todo", id=fid(dim, "filtro-todo"), className="enlace"),
                              html.Button("Limpiar", id=fid(dim, "filtro-limpia"), className="enlace")],
                             className="filtro-acciones"),
                    dcc.Checklist(id=fid(dim), options=[_opcion(dim, v) for v in valores], value=valores,
                                  className="filtro-lista", labelClassName="filtro-opcion"),
                    html.Div(id=fid(dim, "filtro-nota"), className="filtro-nota"),
                ],
                className="filtro-panel",
            ),
        ],
        className="filtro",
    )


def filtro_fecha(estado=None):
    """Rango de fechas; el resumen lo escribe `resumen_fecha`."""
    estado = estado or {}
    return html.Details(
        [
            html.Summary([html.Span("Fecha", className="filtro-nombre"),
                          html.Span("(Todas)", id="filtro-fecha-resumen", className="filtro-valor")], className="filtro-boton",
                         title="Rango de fechas (solo gráficas)"),
            html.Div([dcc.DatePickerRange(id="filtro-fecha", start_date=estado.get("fecha_desde"), end_date=estado.get("fecha_hasta"),
                                          display_format="DD/MM/YYYY", first_day_of_week=1, clearable=True,
                                          start_date_placeholder_text="Desde", end_date_placeholder_text="Hasta", minimum_nights=0)],
                     className="filtro-panel filtro-fecha"),
        ],
        className="filtro",
    )


def cajon(estado, *ajustes, sin=()):
    """Cajón lateral con todos los filtros y los ajustes de la página. Nunca se desmonta: se abre y cierra con CSS."""
    visibles = [d for d in PRINCIPALES if d not in sin]
    tipo = estado.get("tipo_divisa", q.TIPO_DIA)
    moneda = html.Fieldset([
        html.Legend("Moneda"),
        control("Divisa", selector("divisa", ["MXN", "USD", "ML"], estado.get("divisa", "MXN")), ayuda="MXN: pesos. USD: dólares. ML: moneda local de cada país"),
        control("Tipo de cambio", selector("tipo-divisa", TIPOS_DIVISA, tipo),
                ayuda="Día vs. día usa el tipo de cambio de cada día. Las otras dos opciones usan el de una sola fecha"),
        control("Fecha del tipo de cambio", dcc.DatePickerSingle(id="fecha-tc", date=estado.get("fecha_tc"), display_format="DD/MM/YYYY",
                                                                 first_day_of_week=1, disabled=tipo != q.TIPO_FECHA)),
    ], className="grupo-ajustes")
    fecha = [] if "fecha" in sin else [filtro_fecha(estado)]
    panel = html.Aside([
        html.Div([html.H2("Filtros", className="cajon-titulo"),
                  html.Button("Listo", type="button", className="boton boton-primario", **{"data-accion": "filtros"})], className="cajon-encabezado"),
        html.Div([html.Div([filtro(d, estado) for d in visibles] + fecha, className="filtros-rejilla"), *ajustes, moneda], className="cajon-cuerpo"),
    ], className="panel-filtros cajon", id="panel-filtros", **{"aria-label": "Filtros y ajustes"})
    return [html.Div(className="velo", **{"data-accion": "filtros", "aria-hidden": "true"}), panel,
            ocultos({*visibles} | ({"fecha"} if fecha else set()), estado)]


def ocultos(presentes, estado=None):
    """Filtros que la pagina no dibuja : se montan ocultos para que el estado, los
    chips y el cross-filtering sean los mismos en todas las paginas."""
    sobrantes = [html.Div(filtro(d, estado)) for d in DIMS if d not in presentes]
    if "fecha" not in presentes:
        sobrantes.append(html.Div(filtro_fecha(estado)))
    return html.Div(sobrantes, hidden=True, className="filtros-ocultos-fijos")


def stores():
    return [dcc.Store(id="click-seleccion"), dcc.Store(id="opciones-filtros"),
            dcc.Interval(id="carga-inicial", interval=50, max_intervals=1)]


def chips():
    return html.Div(id="chips", className="chips", **{"aria-live": "polite"})


# ---------------------------------------------------------------------------
# Opciones: dependientes (catalogos) y busqueda (cliente / SKU)
# ---------------------------------------------------------------------------
@callback(Output("opciones-filtros", "data"), Input("estado", "data"), Input("url", "pathname"))
def cargar_opciones(estado, _ruta=None):
    """Una consulta para todas las listas, recalculada cuando cambia cualquier filtro."""
    return q.opciones_dependientes(estado or estado_inicial(), CATALOGOS)


@callback(
    Output(fid(MATCH), "options"), Output(fid(MATCH, "filtro-nota"), "children"),
    Input(fid(MATCH, "filtro-busca"), "value"), Input("opciones-filtros", "data"), Input(fid(MATCH), "value"),
    State("estado", "data"),
)
def opciones_visibles(texto, disponibles, seleccion, estado):
    dim = ctx.outputs_list[0]["id"]["dim"]
    seleccion = [str(v) for v in (seleccion or [])]
    texto = (texto or "").strip().lower()
    if dim in q.BUSQUEDA:
        encontrados = [str(v) for v in q.buscar(dim, texto, estado)] if len(texto) >= 2 else []
        nota = "Escribe al menos 2 letras" if len(texto) < 2 else ("" if encontrados else "Sin coincidencias")
    else:
        valores = [str(v) for v in (disponibles or {}).get(dim, [])]
        encontrados = [v for v in valores if texto in etiqueta_valor(dim, v).lower()] if texto else valores
        nota = f"Mostrando {_MAX_VISIBLES} de {len(encontrados)}; refina la búsqueda" if len(encontrados) > _MAX_VISIBLES else \
            ("Sin coincidencias" if texto and not encontrados else "")
    visibles = seleccion + [v for v in encontrados if v not in seleccion][:_MAX_VISIBLES]
    return [_opcion(dim, v) for v in visibles], nota


@callback(
    Output(fid(MATCH), "value", allow_duplicate=True),
    Input(fid(MATCH, "filtro-todo"), "n_clicks"), Input(fid(MATCH, "filtro-limpia"), "n_clicks"),
    State(fid(MATCH), "options"), prevent_initial_call=True,
)
def todo_o_nada(_todo, _limpia, opciones):
    if not ctx.triggered or not ctx.triggered[0]["value"]:
        return no_update
    if ctx.triggered_id["type"] == "filtro-limpia":
        return []
    return [o["value"] for o in opciones or []]


@callback(Output(fid(MATCH, "filtro-resumen"), "children"), Input(fid(MATCH), "value"))
def resumen_filtro(valores):
    dim = ctx.outputs_list["id"]["dim"]
    if not valores:
        return "(Todos)"
    if len(valores) == 1:
        return etiqueta_valor(dim, valores[0])
    return f"{len(valores)} seleccionados"


@callback(Output("fecha-tc", "disabled"), Input("tipo-divisa", "value"))
def habilitar_fecha_tc(tipo):
    """La fecha solo aplica con 'Fecha especifica' (en ambas paginas)."""
    return tipo != q.TIPO_FECHA


@callback(Output("filtro-fecha-resumen", "children"), Input("filtro-fecha", "start_date"), Input("filtro-fecha", "end_date"))
def resumen_fecha(desde, hasta):
    corto = lambda f: dt.date.fromisoformat(f[:10]).strftime("%d/%m/%y")
    if not desde and not hasta:
        return "(Todas)"
    return f"{corto(desde) if desde else '…'} – {corto(hasta) if hasta else '…'}"


# ---------------------------------------------------------------------------
# Estado global y chips
# ---------------------------------------------------------------------------
@callback(
    Output("estado", "data"),
    [Input(fid(d), "value") for d in DIMS]
    + [Input("filtro-fecha", "start_date"), Input("filtro-fecha", "end_date"),
       Input("divisa", "value"), Input("tipo-divisa", "value"), Input("fecha-tc", "date")],
    State("estado", "data"),
)
def construir_estado(*valores):
    previo = valores[-1] or {}
    filtros = {d: v for d, v in zip(DIMS, valores[: len(DIMS)]) if v}
    desde, hasta, divisa, tipo, fecha_tc = valores[len(DIMS):-1]
    nuevo = {"filtros": filtros, "divisa": divisa, "tipo_divisa": tipo, "fecha_tc": fecha_tc,
             "fecha_desde": desde, "fecha_hasta": hasta}
    return no_update if nuevo == previo else nuevo


@callback(Output("chips", "children"), Input("estado", "data"), Input("url", "pathname"))
def mostrar_chips(estado, _ruta=None):
    estado = estado or {}
    activos = [(d, v) for d, valores in (estado.get("filtros") or {}).items() for v in valores]
    chips_ = [
        html.Button([html.Span(f"{etiqueta_dim(d)}: ", className="chip-dim"), html.Span(etiqueta_valor(d, v), className="chip-valor"),
                     icono("x", tam=12)],
                    id={"type": "chip", "dim": d, "valor": str(v)}, className="chip", title=f"Quitar {etiqueta_valor(d, v)}",
                    **{"aria-label": f"Quitar filtro {etiqueta_dim(d)}: {etiqueta_valor(d, v)}"})
        for d, v in activos
    ]
    if estado.get("fecha_desde") or estado.get("fecha_hasta"):
        chips_.append(html.Span(f"Fecha: {estado.get('fecha_desde') or '…'} – {estado.get('fecha_hasta') or '…'}",
                                className="chip chip-fijo"))
    if not chips_:
        return html.Span("Sin filtros: todos los países, canales y fechas", className="chips-vacio")
    return [html.Span([icono("filtro", tam=14), f"{len(chips_)} filtro{'s' if len(chips_) > 1 else ''} activo{'s' if len(chips_) > 1 else ''}"],
                      className="chips-total"), *chips_,
            html.Button("Limpiar filtros", id={"type": "limpiar", "id": 0}, className="chip-limpiar")]


# ---------------------------------------------------------------------------
# Cross-filtering: clicks -> valores de filtro
# ---------------------------------------------------------------------------
@callback(
    [Output(fid(d), "value", allow_duplicate=True) for d in DIMS],
    Input("click-seleccion", "data"),
    Input({"type": "chip", "dim": ALL, "valor": ALL}, "n_clicks"),
    Input({"type": "limpiar", "id": ALL}, "n_clicks"),
    [State(fid(d), "value") for d in DIMS],
    prevent_initial_call=True,
)
def aplicar_seleccion(seleccion, _chips, limpiar, *actuales):
    """Traduce clicks (graficas, tablas, KPI) y chips en valores de filtro."""
    valores = {d: [str(x) for x in (v or [])] for d, v in zip(DIMS, actuales)}
    origen = ctx.triggered_id
    sin_cambio = [no_update] * len(DIMS)

    if isinstance(origen, dict) and origen.get("type") == "limpiar":
        return [[] for _ in DIMS] if any(limpiar or []) else sin_cambio

    if isinstance(origen, dict) and origen.get("type") == "chip":
        if not pulsado():
            return sin_cambio
        dim = origen["dim"]
        valores[dim] = [v for v in valores[dim] if v != origen["valor"]]
        return [valores[d] if d == dim else no_update for d in DIMS]

    pares = [(d, str(v)) for d, v in (seleccion or {}).get("pares", []) if d in valores]
    if not pares:
        return sin_cambio
    ya_estaba = all(v in valores[d] for d, v in pares)       # click repetido = quitar (toggle)
    for d, v in pares:
        valores[d] = [x for x in valores[d] if x != v] if ya_estaba else [v]
    tocadas = {d for d, _ in pares}
    return [valores[d] if d in tocadas else no_update for d in DIMS]


@callback(Output("click-seleccion", "data", allow_duplicate=True),
          Input({"type": "celda-filtro", "pares": ALL}, "n_clicks"), prevent_initial_call=True)
def click_en_celda(_clicks):
    """Celdas de tablas y KPI (componentes.tablas.celda_filtro) -> filtro global."""
    if not pulsado():
        return no_update
    return publicar(json.loads(ctx.triggered_id["pares"]))


def publicar(pares):
    """Payload para `click-seleccion` (el timestamp fuerza el disparo aunque se repita el click)."""
    return {"pares": pares, "ts": time.time()}
