"""Comparativo de dos periodos libres (A y B): ranking, variaciones y detalle por la dimensión elegida."""
import datetime as dt

import numpy as np
import pandas as pd
from dash import Input, Output, State, callback, ctx, dash_table, dcc, html, no_update
from dash.dash_table.Format import Format, Group, Scheme, Sign, Symbol

from componentes import filtros, graficas as g
from componentes.tema import es_noche
from componentes.tablas import celda_filtro, estilo_datatable
from componentes.ui import (aplicar_orden, cargando, control, encabezado_orden, entrada_orden, estado_vacio, grafica, protegido, seccion,
                            selector, store_orden, tarjeta)
from datos import consultas as q
from datos import metricas as m

ALTO = {"ranking": 460, "variaciones": 480}          # alto (px) de cada visual
DIMENSIONES = {"Canal": "canal", "Región": "region", "Giro": "giro", "Cliente": "cliente", "Familia": "familia",
               "Subfamilia": "subfamilia", "SKU": "sku"}


def _minus(nombre):
    return nombre if nombre == "SKU" else nombre[0].lower() + nombre[1:]


def _fechas_por_defecto():
    """Periodo A = ultimo mes cerrado con datos; periodo B = el mes anterior."""
    fin_a = q.fecha_cierre()
    inicio_a = fin_a.replace(day=1)
    fin_b = inicio_a - dt.timedelta(days=1)
    return inicio_a, fin_a, fin_b.replace(day=1), fin_b


def _fecha(id, fecha, maximo):
    return dcc.DatePickerSingle(id=id, date=fecha, display_format="DD/MM/YYYY", first_day_of_week=1, max_date_allowed=maximo)


def _tabla_ranking(alto):
    """DataTable fija en el layout (el callback solo cambia datos/columnas): sus eventos de click siempre existen,
    aunque una consulta falle. Colores solo por tokens CSS."""
    var = ["Var. A − B", "% var."]
    return dash_table.DataTable(
        id="c-tabla-ranking", data=[], columns=[], tooltip_duration=None, page_action="none", sort_action="native",
        **{**estilo_datatable(), "style_table": {"maxHeight": f"{alto}px", "overflowY": "auto", "overflowX": "auto"},
             "style_cell": {**estilo_datatable()["style_cell"], "minWidth": "112px", "width": "112px",
                            "maxWidth": "112px", "whiteSpace": "nowrap", "overflow": "hidden", "textOverflow": "ellipsis"}},
        style_data_conditional=[
            {"if": {"filter_query": "{_signo} > 0", "column_id": var}, "color": "var(--delta-positivo-texto)"},
            {"if": {"filter_query": "{_signo} < 0", "column_id": var}, "color": "var(--delta-negativo-texto)"},
            {"if": {"filter_query": "{_mov} > 0", "column_id": "Posiciones"}, "color": "var(--delta-positivo-texto)"},
            {"if": {"filter_query": "{_mov} < 0", "column_id": "Posiciones"}, "color": "var(--delta-negativo-texto)"},
            {"if": {"filter_query": "{_sel} = 1"}, "backgroundColor": "var(--tabla-seleccionada)"},
            {"if": {"state": "active"}, "backgroundColor": "var(--tabla-hover)", "border": "none"},
        ],
    )


def layout(estado=None):
    estado = estado or filtros.estado_inicial()
    ini_a, fin_a, ini_b, fin_b = _fechas_por_defecto()
    _, hasta = q.rango_datos()
    maximo = pd.Timestamp(hasta).date()
    parametros = html.Div([
        control("Agrupar por", selector("c-dimension", list(DIMENSIONES), "Familia")),
        control("Medida", selector("c-medida", m.METRICAS, "Venta"), ayuda="En margen, la variación se muestra en puntos porcentuales (pp)"),
        control("Inicio A", _fecha("c-a-ini", str(ini_a), maximo)), control("Fin A", _fecha("c-a-fin", str(fin_a), maximo)),
        control("Inicio B", _fecha("c-b-ini", str(ini_b), maximo)), control("Fin B", _fecha("c-b-fin", str(fin_b), maximo)),
    ], className="comparar-rejilla luz", role="group", **{"aria-label": "Periodos y medida que se comparan"})
    comparar = seccion("comparar", "Periodo A contra periodo B", "Toca una fila o una barra para filtrar.",
                       parametros,
                       tarjeta(html.Span(id="c-titulo-ranking"), cargando(html.Div([html.Div(id="c-ranking-mensaje"), _tabla_ranking(ALTO["ranking"])]), "esqueleto-tabla")))
    detalle = seccion("c-seccion-detalle", "Qué cambió", "Variación de A contra B y detalle del periodo elegido.",
                      tarjeta("Resumen de variaciones", grafica("c-variaciones", ALTO["variaciones"], scroll=True)),
                      tarjeta(html.Span(id="c-titulo-detalle"),
                              html.Div(cargando(html.Div(id="c-detalle", className="tabla-scroll"), "esqueleto-tabla"), className="alto-fijo",
                                       style={"height": f"{ALTO['variaciones']}px"}), store_orden("detalle")),
                      controles=[control("Periodo", selector("c-detalle-periodo", ["A", "B"], "A")),
                                 control("Agrupar por", selector("c-detalle-dim", list(DIMENSIONES), "SKU"))], clase="rejilla-5-7")
    # Año, mes y rango de fechas no aplican: aquí mandan los periodos A y B
    return html.Div([comparar, detalle, *filtros.cajon(estado, sin=("anio", "mes", "fecha"))], className="pagina pagina-senal")


# ---------------------------------------------------------------------------
# Calculos
# ---------------------------------------------------------------------------
def _medida(df, medida, p):
    venta, costo, cantidad = df[f"venta_{p}"], df[f"costo_{p}"], df[f"cantidad_{p}"]
    return {"Venta": venta, "Costo": costo, "Cantidad": cantidad, "Utilidad": venta - costo,
            "Margen": ((venta - costo) / venta.where(venta > 0.01)).fillna(0.0)}[medida]


def calcular_ranking(df, medida):
    df = df.copy()
    for p in ("a", "b"):
        df[p] = _medida(df, medida, p).astype(float)
        df[f"rank_{p}"] = df[p].rank(ascending=False, method="first").astype(int)
        positivos = df[p].where(df[p] >= 0)
        total = positivos.sum()
        df[f"pct_{p}"] = positivos / total if total else np.nan
        if medida != "Margen" and total:
            orden = df.sort_values(f"rank_{p}")
            df[f"acum_{p}"] = (orden[p].where(orden[p] >= 0).cumsum() / total).reindex(df.index)
        else:
            df[f"acum_{p}"] = np.nan
    df["var"] = df["a"] - df["b"]
    df["var_pct"] = df["var"] / df["b"].abs().where(df["b"] != 0)
    df["var_rank"] = df["rank_b"] - df["rank_a"]                    # > 0: subio posiciones
    return df.sort_values("rank_a")


def _fmt(v, medida, signo=False):
    return m.puntos(v) if medida == "Margen" and signo else m.valor(v, medida, signo=signo)


def _formato(medida, signo=False):
    """Formato de DataTable equivalente a metricas.valor / puntos (el dato sigue siendo el numero crudo)."""
    if medida == "Margen":
        if signo:   # diferencia de margen en puntos porcentuales (el dato llega x100)
            return Format(precision=1, scheme=Scheme.fixed, sign=Sign.positive).symbol(Symbol.yes).symbol_suffix(" pp").nully("—")
        return Format(precision=1, scheme=Scheme.percentage).nully("—")
    f = Format(precision=0, scheme=Scheme.fixed, group=Group.yes, sign=Sign.positive if signo else Sign.default)
    return (f if medida == "Cantidad" else f.symbol(Symbol.yes).symbol_prefix("$")).nully("—")


def _datos(estado, dim, medida, a, b):
    columna = DIMENSIONES[dim]
    df = q.comparativo(estado, columna, a, b, excluir=(columna,))   # la dimension propia se resalta
    return (calcular_ranking(df, medida) if not df.empty else df), columna


def _crudo(serie):
    return [None if v is None or pd.isna(v) else float(v) for v in serie]


# ---------------------------------------------------------------------------
# Callbacks
# ---------------------------------------------------------------------------
_ENTRADAS = [Input("estado", "data"), Input("c-dimension", "value"), Input("c-medida", "value"),
             Input("c-a-ini", "date"), Input("c-a-fin", "date"), Input("c-b-ini", "date"), Input("c-b-fin", "date")]


@callback(Output("c-ranking-mensaje", "children"), Output("c-tabla-ranking", "data"),
          Output("c-tabla-ranking", "columns"), Output("c-tabla-ranking", "style_cell_conditional"),
          Output("c-tabla-ranking", "tooltip_data"), *_ENTRADAS)
@protegido("html", "lista", "lista", "lista", "lista")
def actualizar_ranking(estado, dim, medida, a_ini, a_fin, b_ini, b_fin):
    if not all((a_ini, a_fin, b_ini, b_fin)):
        return estado_vacio("Selecciona ambos periodos"), [], [], [], []
    df, columna = _datos(estado, dim, medida, (a_ini, a_fin), (b_ini, b_fin))
    if df.empty:
        return estado_vacio(), [], [], [], []
    seleccion = {str(v) for v in (estado.get("filtros") or {}).get(columna, [])}
    margen = medida == "Margen"
    filas = pd.DataFrame({
        "Pos. A": df["rank_a"], dim: df["dimension"].astype(str),
        f"{medida} A": _crudo(df["a"]), "% total A": _crudo(df["pct_a"]), "% acum. A": _crudo(df["acum_a"]),
        "Pos. B": df["rank_b"], f"{medida} B": _crudo(df["b"]),
        "Var. A − B": _crudo(df["var"] * 100 if margen else df["var"]),
        "% var.": _crudo(df["var_pct"]),
        # 0 -> nulo para mostrar "=" (el formato pone signo: +3 subio, −2 bajo)
        "Posiciones": [None if v == 0 else int(v) for v in df["var_rank"]],
        "_signo": np.sign(df["var"]), "_mov": np.sign(df["var_rank"]),
        "_sel": [1 if str(v) in seleccion else 0 for v in df["dimension"]],
    })
    pct = Format(precision=1, scheme=Scheme.percentage).nully("—")
    formatos = {f"{medida} A": _formato(medida), f"{medida} B": _formato(medida), "Var. A − B": _formato(medida, True),
                "% total A": pct, "% acum. A": pct, "% var.": Format(precision=1, scheme=Scheme.percentage, sign=Sign.positive).nully("—"),
                "Posiciones": Format(precision=0, scheme=Scheme.fixed, sign=Sign.positive).nully("="),
                "Pos. A": Format(precision=0, scheme=Scheme.fixed), "Pos. B": Format(precision=0, scheme=Scheme.fixed)}
    columnas = [{"name": c, "id": c, "type": "numeric", "format": formatos[c]} if c in formatos else {"name": c, "id": c}
                for c in filas.columns if not c.startswith("_")]
    alineacion = [{"if": {"column_id": dim}, "textAlign": "left", "fontWeight": 600, "minWidth": "240px", "width": "240px", "maxWidth": "240px"}]
    datos = filas.replace({np.nan: None}).to_dict("records")
    tooltips = [{c["id"]: {"value": str(r[c["id"]]), "type": "text"} for c in columnas} for r in datos]
    return None, datos, columnas, alineacion, tooltips


@callback(Output("c-titulo-ranking", "children"), Output("c-titulo-detalle", "children"),
          Input("c-dimension", "value"), Input("c-medida", "value"), Input("c-detalle-dim", "value"),
          Input("c-detalle-periodo", "value"))
def titulos(dim, medida, dim_detalle, periodo):
    return f"Ranking de {_minus(medida)} por {_minus(dim)}", f"Detalle por {_minus(dim_detalle)} · periodo {periodo}"


@callback(Output("c-variaciones", "figure"), Output("c-variaciones", "style"), *_ENTRADAS, Input("modo", "data"))
@protegido("figura", "estilo")
def actualizar_variaciones(estado, dim, medida, a_ini, a_fin, b_ini, b_fin, modo="dia"):
    noche = es_noche(modo)
    area = ALTO["variaciones"]
    if not all((a_ini, a_fin, b_ini, b_fin)):
        return g.vacia("Selecciona ambos periodos", noche), {"height": f"{area}px"}
    df, columna = _datos(estado, dim, medida, (a_ini, a_fin), (b_ini, b_fin))
    if df.empty:
        return g.vacia(noche=noche), {"height": f"{area}px"}
    df = df.assign(etiqueta=[_fmt(v, medida, signo=True) for v in df["var"]],
                   a_txt=[_fmt(v, medida) for v in df["a"]], b_txt=[_fmt(v, medida) for v in df["b"]])
    fig, alto = g.divergente(df, "dimension", "var", "etiqueta",
        (estado.get("filtros") or {}).get(columna, []), noche=noche, minimo=area)
    return fig, {"height": f"{alto}px"}


@callback(
    Output("click-seleccion", "data", allow_duplicate=True),
    Input("c-tabla-ranking", "active_cell"), Input("c-variaciones", "clickData"),
    State("c-tabla-ranking", "derived_viewport_data"), State("c-dimension", "value"),
    prevent_initial_call=True,
)
def seleccionar(celda, click, filas, dim):
    """Fila del ranking o barra de variaciones -> filtro global por la dimension del comparativo."""
    columna = DIMENSIONES[dim]
    if ctx.triggered_id == "c-variaciones":
        if not click or not click.get("points"):
            return no_update
        return filtros.publicar([[columna, click["points"][0]["customdata"]]])
    if not celda or not filas:
        return no_update
    return filtros.publicar([[columna, filas[celda["row"]][dim]]])


@callback(
    Output("c-detalle", "children"),
    Input("estado", "data"), Input("c-medida", "value"), Input("c-detalle-dim", "value"), Input("c-detalle-periodo", "value"),
    Input("c-a-ini", "date"), Input("c-a-fin", "date"), Input("c-b-ini", "date"), Input("c-b-fin", "date"), entrada_orden("detalle"),
)
@protegido("html")
def actualizar_detalle(estado, medida, dim_detalle, periodo, a_ini, a_fin, b_ini, b_fin, orden=None):
    ini, fin = (a_ini, a_fin) if periodo == "A" else (b_ini, b_fin)
    if not (ini and fin):
        return estado_vacio("Selecciona el periodo")
    columna = DIMENSIONES[dim_detalle]
    df = q.agregado(estado, [columna], excluir=(columna,), rango=(ini, fin))
    if q.vacio(df):
        return estado_vacio()
    df = m.completar(df).dropna(subset=[columna])
    df = df.assign(_orden=df[m.COLUMNA[medida]]).sort_values("_orden", ascending=False).head(300)
    df[columna] = df[columna].astype(str)
    df = aplicar_orden(df, orden)
    seleccion = {str(v) for v in (estado.get("filtros") or {}).get(columna, [])}
    formatos = {"Venta": ("venta", m.moneda), "Costo": ("costo", m.moneda), "Utilidad": ("utilidad", m.moneda),
                "Margen": ("margen", m.porcentaje), "Cantidad": ("cantidad", m.numero)}
    filas = [
        html.Tr([html.Td(i, className="celda-rank"), celda_filtro(str(r[columna]), [[columna, r[columna]]], "celda-etiqueta", titulo=str(r[columna]))]
                + [html.Td(formatos[c][1](r[formatos[c][0]])) for c in formatos],
                className="seleccionada" if str(r[columna]) in seleccion else None)
        for i, (_, r) in enumerate(df.iterrows(), 1)
    ]
    encabezado = html.Thead(html.Tr([html.Th("#", scope="col"), encabezado_orden("detalle", columna, dim_detalle, orden)]
                                    + [encabezado_orden("detalle", formatos[c][0], c, orden) for c in formatos]))
    return html.Table([encabezado, html.Tbody(filas)], className="tabla")
