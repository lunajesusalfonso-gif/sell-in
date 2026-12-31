"""Tablas HTML. Toda celda con `pares` es clicable y publica un filtro
global (ver `celda_filtro` + callback en filtros). Colores solo por tokens CSS (var(--...)): las tablas se ven bien
en modo dia y noche sin recalcularse. Las tablas largas son ordenables por valor crudo (asc -> desc -> original)."""
import json

import pandas as pd
from dash import html

from datos import metricas as m

from .tema import FUENTE
from .ui import encabezado_orden, estado_vacio


def celda_filtro(contenido, pares, clase="", titulo=None, tag=html.Td, **kw):
    """Celda clicable: al hacer click filtra el tablero por `pares` [[dim, valor], ...]."""
    if not pares:
        return tag(contenido, className=clase, title=titulo, **kw)
    serializado = json.dumps(pares, default=lambda o: o.item() if hasattr(o, "item") else str(o))  # numpy -> python
    return tag(contenido, id={"type": "celda-filtro", "pares": serializado}, n_clicks=0,
               className=f"{clase} clicable", title=titulo or "Clic para filtrar", **kw)


# ---------------------------------------------------------------------------
# Indicadores: cada fila tiene 4 celdas: actual, anterior, diferencia y % de diferencia
# ---------------------------------------------------------------------------
def _valores_kpi(r, metrica, actual, anterior):
    v = lambda p: r.get(f"venta_{p}") or 0.0
    c = lambda p: r.get(f"costo_{p}") or 0.0
    if metrica == "Venta":
        return v(actual), v(anterior)
    if metrica == "Costo":
        return c(actual), c(anterior)
    if metrica == "Utilidad":
        return v(actual) - c(actual), v(anterior) - c(anterior)
    return m.margen(v(actual) - c(actual), v(actual)), m.margen(v(anterior) - c(anterior), v(anterior))


def _delta(actual, anterior, metrica, porcentual, et):
    """Celda Dif / % Dif: color + flecha ▲▼ + signo (no depende solo del color)."""
    if actual is None or anterior is None or actual != actual or anterior != anterior:
        return html.Div("—", className="kpi-celda neutro", **{"data-et": et})
    dif = actual - anterior
    if metrica == "Margen":
        texto = m.puntos(dif) if not porcentual else m.porcentaje(m.variacion(actual, anterior), signo=True)
    else:
        texto = m.valor(dif, metrica, compacto=True, signo=True) if not porcentual else m.porcentaje(m.variacion(actual, anterior), signo=True)
    clase = "neutro" if not dif else ("positivo" if (dif > 0) != (metrica == "Costo") else "negativo")   # más costo no es mejor
    flecha = "" if not dif else ("▲ " if dif > 0 else "▼ ")
    return html.Div([html.Span(flecha, **{"aria-hidden": "true"}) if flecha else None, texto], className=f"kpi-celda delta {clase}",
                    **{"data-et": et})


def kpi_fila(r, metrica, actual, anterior, pares):
    """Una fila de indicador. Clic en el valor -> filtra Año (y Mes) del periodo actual."""
    a, b = _valores_kpi(r, metrica, actual, anterior)
    exacto = m.valor(a, metrica) if metrica == "Margen" else f"${a:,.2f}"
    return html.Div([
        celda_filtro(m.valor(a, metrica, compacto=True), pares, "kpi-celda kpi-valor", tag=html.Div,
                     titulo=f"{metrica} {actual.upper()}: {exacto}", **{"data-et": actual.upper()}),
        html.Div(m.valor(b, metrica, compacto=True), className="kpi-celda kpi-ref", title=f"{metrica} {anterior.upper()}: "
                 + (m.valor(b, metrica) if metrica == "Margen" else f"${b:,.2f}"), **{"data-et": anterior.upper()}),
        _delta(a, b, metrica, False, "Dif"),
        _delta(a, b, metrica, True, "% Dif"),
    ], className="kpi-fila")


# ---------------------------------------------------------------------------
# Indicadores por Año, Trimestre y Mes (jerarquia con expansores, ordenable por nivel)
# ---------------------------------------------------------------------------
_COLUMNAS_IND = [("Venta", "venta", "Venta"), ("Costo", "costo", "Costo"), ("Margen", "margen", "Margen"),
                 ("Utilidad", "utilidad", "Utilidad"), ("Cantidad", "cantidad", "Cantidad"), ("# SKUs", "skus", "Cantidad")]


def _fila_ind(etiqueta, r, nivel, pares, seleccionada, columnas):
    celdas = [html.Td(m.valor(r[col], tipo), title=f"{nombre}: {m.valor(r[col], tipo)}") for nombre, col, tipo in columnas]
    clase = f"nivel-{nivel}" + (" seleccionada" if seleccionada else "")
    return html.Tr([celda_filtro(etiqueta, pares, "celda-etiqueta")] + celdas, className=clase)


def _ordenar_nivel(d, clave, orden, defecto_desc=False):
    """Orden de los hermanos de un nivel: por la columna elegida (valor crudo) o por fecha (numero) por omision."""
    if orden and orden.get("col") in {c for _, c, _ in _COLUMNAS_IND}:
        return d.sort_values(orden["col"], ascending=orden["dir"] == "asc", na_position="last", kind="mergesort")
    asc = (orden["dir"] == "asc") if orden and orden.get("col") == "fecha" else not defecto_desc
    return d.sort_values(clave, ascending=asc, kind="mergesort")


def indicadores(df, sel_anios=(), sel_meses=(), orden=None, tabla="indicadores"):
    df = df[df["anio"].notna()]
    if df.empty or float(df["venta"].abs().sum()) == 0:
        return estado_vacio()
    df = m.completar(df)
    columnas = _COLUMNAS_IND
    fila = lambda *a: _fila_ind(*a, columnas)
    sel_anios, sel_meses = {str(a) for a in sel_anios}, {str(x) for x in sel_meses}
    encabezado = html.Table(html.Thead(html.Tr(
        [encabezado_orden(tabla, "fecha", "Fecha", orden)] + [encabezado_orden(tabla, col, n, orden) for n, col, _ in columnas])),
        className="tabla tabla-encabezado")
    anios = _ordenar_nivel(df[df["trimestre"].isna() & df["mes"].isna()], "anio", orden, defecto_desc=True)
    bloques = []
    for _, fa in anios.iterrows():
        a = int(fa["anio"])
        d = df[df["anio"] == fa["anio"]]
        tris = _ordenar_nivel(d[d["trimestre"].notna() & d["mes"].isna()], "trimestre", orden)
        trimestres = []
        for _, ft in tris.iterrows():
            tri = ft["trimestre"]
            dm = _ordenar_nivel(d[(d["trimestre"] == tri) & d["mes"].notna()], "mes", orden)
            meses = [fila(m.MESES_LARGO[int(r["mes"]) - 1], r, 3, [["anio", a], ["mes", int(r["mes"])]],
                          str(a) in sel_anios and str(int(r["mes"])) in sel_meses) for _, r in dm.iterrows()]
            trimestres.append(html.Details([html.Summary(html.Table(html.Tbody(fila(f"T{int(tri)}", ft, 2, [["anio", a]], False)))),
                                            html.Table(html.Tbody(meses))], className="expansor", open=bool(sel_meses)))
        bloques.append(html.Details([html.Summary(html.Table(html.Tbody(fila(str(a), fa, 1, [["anio", a]],
                                                                             str(a) in sel_anios and not sel_meses)))), *trimestres],
                                    className="expansor", open=bool(a == int(df["anio"].max()) or str(a) in sel_anios)))
    return html.Div([encabezado, *bloques], className="tabla-arbol")


# ---------------------------------------------------------------------------
# Tabla dinamica ([Metrica] por [Filas] x [Columnas]) ordenable
# ---------------------------------------------------------------------------
_ORDEN_TIEMPO = {"anio", "mes", "fecha"}


def _etiqueta(dim, v):
    if dim == "mes":
        return m.MESES_LARGO[int(v) - 1]
    if dim == "anio":
        return str(int(v))
    if dim == "fecha":
        return pd.Timestamp(v).strftime("%d/%m/%Y")
    return str(v)


def tabla_dinamica(df, metrica, dim_f, dim_c, filtrables, seleccion, orden=None, max_filas=40, max_columnas=12, tabla="pivot"):
    """df agregado por dim_f / dim_c. Margen se recalcula por celda (no se suma)."""
    df = m.completar(df)
    col = m.COLUMNA[metrica]
    claves_f = df[dim_f] if dim_f else pd.Series("Total", index=df.index)
    claves_c = df[dim_c] if dim_c and dim_c != dim_f else pd.Series(metrica, index=df.index)
    base = df.assign(_f=claves_f, _c=claves_c)
    venta = base.pivot_table(index="_f", columns="_c", values="venta", aggfunc="sum")
    tab = (base.pivot_table(index="_f", columns="_c", values="utilidad", aggfunc="sum") / venta.where(venta > 0.01)
           if metrica == "Margen" else base.pivot_table(index="_f", columns="_c", values=col, aggfunc="sum"))
    peso = venta if metrica == "Margen" else tab
    orden_f = sorted(tab.index) if dim_f in _ORDEN_TIEMPO else list(peso.sum(axis=1).sort_values(ascending=False).index)
    orden_c = sorted(tab.columns) if dim_c in _ORDEN_TIEMPO else list(peso.sum(axis=0).sort_values(ascending=False).index)
    tab = tab.loc[orden_f[:max_filas], orden_c[:max_columnas]]
    # orden elegido por el usuario: por el valor crudo de una columna, o por la etiqueta de fila (numero para año / mes / fecha)
    if orden and orden.get("col") == "__fila":
        tab = tab.sort_index(ascending=orden["dir"] == "asc", kind="mergesort")
    elif orden:
        elegida = next((c for c in tab.columns if str(c) == orden["col"]), None)
        if elegida is not None:
            tab = tab.sort_values(elegida, ascending=orden["dir"] == "asc", na_position="last", kind="mergesort")

    maximo = float(tab.abs().max().max() or 1)
    sel_f, sel_c = {str(s) for s in seleccion.get(dim_f, [])}, {str(s) for s in seleccion.get(dim_c, [])}

    def pares(fila=None, columna=None):
        p = []
        if fila is not None and dim_f in filtrables:
            p.append([dim_f, fila])
        if columna is not None and dim_c in filtrables and dim_c != dim_f:
            p.append([dim_c, columna])
        return p

    encabezado = [encabezado_orden(tabla, "__fila", "Fila" if dim_f else "Total", orden)] + [
        encabezado_orden(tabla, str(c), _etiqueta(dim_c, c) if dim_c else str(c), orden,
                         className="seleccionada" if str(c) in sel_c else "")
        for c in tab.columns]
    cuerpo = []
    for fila, r in tab.iterrows():
        celdas = [celda_filtro(_etiqueta(dim_f, fila) if dim_f else fila, pares(fila=fila),
                               "celda-etiqueta" + (" seleccionada" if str(fila) in sel_f else ""))]
        for c in tab.columns:
            v = r[c]
            # mapa de calor: token --tabla-calor (dia / noche) mezclado segun el valor (5 % - 47 %)
            fondo = None if pd.isna(v) else {"--calor": f"{5 + 42 * min(abs(v) / maximo, 1):.0f}%"}
            celdas.append(celda_filtro(m.valor(v, metrica), pares(fila, c), "calor" if fondo else "",
                                       titulo=f"{_etiqueta(dim_f, fila) if dim_f else fila} · "
                                              f"{_etiqueta(dim_c, c) if dim_c else c}: {m.valor(v, metrica)}", style=fondo))
        cuerpo.append(html.Tr(celdas))
    return html.Table([html.Thead(html.Tr(encabezado)), html.Tbody(cuerpo)], className="tabla tabla-dinamica columna-fija")


# ---------------------------------------------------------------------------
# DataTable (ranking del comparativo): mismo estilo por tokens
# ---------------------------------------------------------------------------
def estilo_datatable():
    """Props de estilo comunes de dash_table.DataTable, solo con tokens CSS (cambian con el modo)."""
    return dict(
        style_as_list_view=True, style_table={"overflowX": "auto"},
        style_header={"fontWeight": 500, "backgroundColor": "var(--tabla-encabezado-fondo)",
                      "color": "var(--base-texto-suave)", "border": "none", "fontSize": "12px",
                      "letterSpacing": "0.02em", "fontFamily": FUENTE, "whiteSpace": "normal"},
        style_filter={"backgroundColor": "var(--base-superficie)", "color": "var(--base-texto)", "border": "none",
                      "borderBottom": "1px solid var(--base-borde)"},
        style_data={"backgroundColor": "var(--base-superficie)", "color": "var(--base-texto)"},
        style_cell={"fontFamily": FUENTE, "fontSize": "14px", "padding": "4px 8px", "border": "none",
                    "borderBottom": "1px solid var(--base-borde)", "textAlign": "right",
                    "maxWidth": "260px", "overflow": "hidden", "textOverflow": "ellipsis",
                    "fontVariantNumeric": "tabular-nums"},
    )
