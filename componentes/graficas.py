"""Gráficas Plotly.

Convenciones comunes:
  - customdata[0] (o [0..1]) = valor crudo de la dimension -> el click se vuelve filtro global.
  - `seleccion`: valores filtrados de la dimension propia; se resaltan y el resto se atenua.
  - Etiquetas largas se recortan con "…" (nombre completo en el tooltip); el alto crece con
    el numero de barras.
  - Tooltips enriquecidos: valor, participacion, ranking, comparacion con el periodo anterior
    (variacion absoluta y %), y contexto.
"""
import datetime as dt

import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from datos import metricas as m

from . import tema as t

ALTO_BARRA = 26


def corto(texto, largo=30):
    texto = str(texto)
    return texto if len(texto) <= largo else texto[: largo - 1] + "…"


def _eje(metrica):
    if metrica == "Margen":
        return dict(tickformat=".0%")
    if metrica == "Cantidad":
        return dict(tickformat="~s")
    return dict(tickprefix="$", tickformat="~s")


def _seleccionado(valor, seleccion):
    return not seleccion or str(valor) in {str(s) for s in seleccion}


def _var(actual, anterior):
    """Texto 'variacion absoluta (porcentaje)' para tooltips."""
    if anterior is None or pd.isna(anterior) or actual is None or pd.isna(actual):
        return "sin dato del periodo anterior"
    return f"{m.moneda(actual - anterior, signo=True)} ({m.porcentaje(m.variacion(actual, anterior), signo=True)})"


def rango_con_etiquetas(valores, relleno=0.9):
    """Rango del eje de valores con holgura para las etiquetas de barras negativas (no se montan sobre las categorias)."""
    v = [x for x in valores if x is not None and x == x]
    if not v or min(v) >= 0:
        return None
    lo, hi = min(v), max(max(v), 0)
    return [lo - relleno * (hi - lo), hi]


def alto_para(n_barras, minimo=260):
    return max(minimo, n_barras * ALTO_BARRA + 60)


def vacia(mensaje="Sin datos para la selección actual", noche=False):
    k = t.tokens(noche)
    fig = go.Figure()
    fig.add_annotation(text=mensaje, showarrow=False, font=dict(color=k["texto_suave"], size=14),
                       xref="paper", yref="paper", x=0.5, y=0.5)
    fig.update_xaxes(visible=False)
    fig.update_yaxes(visible=False)
    fig.update_layout(template=t.plantilla(noche))
    return fig


def _parcial(anio, mes, corte):
    """¿El mes del último dato está incompleto?"""
    return (int(anio), int(mes)) == (corte.year, corte.month) and (corte + dt.timedelta(days=1)).month == corte.month


def _etiqueta(v, metrica):
    return "" if v is None or pd.isna(v) else m.valor(v, metrica, compacto=True)


def _grosor(n, alto):
    """Ancho de barra (en unidades de categoría) para que nunca pase de 24 px."""
    return min(0.7, 24 * max(n, 1) / max(alto - 40, 1))


def mes_a_mes(df, metrica, anio, corte, sel_meses=(), noche=False):
    """El año elegido (sólido) junto al anterior (gris), mes por mes. Devuelve (figura, mensaje)."""
    k = t.tokens(noche)
    serie = df.set_index(["anio", "mes"])[m.COLUMNA[metrica]]
    total = {a: serie.get(a, pd.Series(dtype=float)).sum() for a in (anio, anio - 1)}
    ejes = [f"{n}<br>al {corte.day}" if _parcial(anio, i, corte) else n for i, n in enumerate(m.MESES, 1)]
    con_dato = [i for i in range(1, 13) if serie.get((anio, i)) is not None]
    destacados = {con_dato[-1], max(con_dato, key=lambda i: serie[(anio, i)])} if con_dato else set()      # el último y el mejor
    fig = go.Figure()
    for a, color in ((anio - 1, k["previo"]), (anio, k["marca_1"])):
        valores = [serie.get((a, i)) for i in range(1, 13)]
        if all(v is None for v in valores):
            continue
        tooltip = []
        for i, v in enumerate(valores, 1):
            if v is None:
                tooltip.append("")
                continue
            ant = serie.get((a - 1, i))
            lineas = [f"<b>{m.MESES_LARGO[i - 1]} {a}</b>" + (f" (al día {corte.day})" if _parcial(a, i, corte) else ""), f"{metrica}: <b>{m.valor(v, metrica)}</b>"]
            if metrica != "Margen" and total[a]:
                lineas.append(f"Participación en {a}: {m.porcentaje(v / total[a])}")
            if ant is not None:
                lineas.append(f"Contra {m.MESES[i - 1]} {a - 1}: " + (m.puntos(v - ant) if metrica == "Margen" else m.porcentaje(m.variacion(v, ant), signo=True)))
            tooltip.append("<br>".join([*lineas, "<i>Clic para filtrar este mes</i>"]))
        fig.add_bar(x=ejes, y=valores, name=str(a), customdata=[[a, i] for i in range(1, 13)], hovertext=tooltip, hovertemplate="%{hovertext}<extra></extra>",
                    marker=dict(color=color, cornerradius=4, opacity=[1 if _seleccionado(i, sel_meses) else 0.25 for i in range(1, 13)]),
                    text=[_etiqueta(v, metrica) if i in destacados else "" for i, v in enumerate(valores, 1)] if a == anio else None, textposition="outside", textangle=0, cliponaxis=False,
                    textfont=dict(size=12, color=k["texto"]))
    fig.update_layout(template=t.plantilla(noche), yaxis=_eje(metrica), xaxis=dict(showgrid=False, tickangle=0), hovermode="closest", bargap=0.34, bargroupgap=0.06,
                      legend=dict(y=1.06, traceorder="reversed"), margin=dict(t=36, l=8, r=8, b=8))
    completos = [i for i in range(1, 13) if not _parcial(anio, i, corte) and serie.get((anio, i)) is not None and serie.get((anio - 1, i)) is not None]
    arriba = sum(serie[(anio, i)] > serie[(anio - 1, i)] for i in completos)
    mensaje = f"{anio} supera a {anio - 1} en {arriba} de {len(completos)} meses completos" if completos else f"Sin meses comparables con {anio - 1}"
    return fig, mensaje


def tendencia(df, m1, m2, corte, sel_anios=(), sel_meses=(), noche=False):
    """Serie mensual. Cada métrica tiene su propio panel y escala (nunca doble eje). Devuelve (figura, mensaje)."""
    k = t.tokens(noche)
    df = df.assign(periodo=pd.to_datetime(dict(year=df["anio"], month=df["mes"], day=1))).sort_values("periodo")
    metricas = [m1] + ([m2] if m2 and m2 not in ("Ninguno", m1) else [])
    custom = [[int(a), int(mm)] for a, mm in zip(df["anio"], df["mes"])]
    activos = [_seleccionado(a, sel_anios) and _seleccionado(mm, sel_meses) for a, mm in custom]
    hay_seleccion = bool(sel_anios or sel_meses)
    ultimo = df.iloc[-1]
    parcial = _parcial(ultimo["anio"], ultimo["mes"], corte)
    fig = make_subplots(rows=len(metricas), cols=1, shared_xaxes=True, vertical_spacing=0.14, row_heights=[0.64, 0.36][: len(metricas)] if len(metricas) > 1 else [1])
    for fila, metrica in enumerate(metricas, 1):
        col, color = m.COLUMNA[metrica], k["marca_1"] if fila == 1 else k["marca_2"]
        serie = df.set_index("periodo")[col]
        dif = (lambda v, a: "sin dato" if a is None or pd.isna(a) else m.puntos(v - a) if metrica == "Margen" else m.porcentaje(m.variacion(v, a), signo=True))
        tooltip = ["<br>".join([f"<b>{m.MESES_LARGO[p.month - 1]} {p.year}</b>" + (f" (al día {corte.day})" if _parcial(p.year, p.month, corte) else ""),
                                f"{metrica}: <b>{m.valor(v, metrica)}</b>", f"Contra el mes anterior: {dif(v, serie.get(p - pd.DateOffset(months=1)))}",
                                f"Contra {m.MESES[p.month - 1]} {p.year - 1}: {dif(v, serie.get(p - pd.DateOffset(years=1)))}"]) for p, v in serie.items()]
        corte_linea = len(df) - 1 if parcial and len(df) > 1 else len(df)
        fig.add_scatter(x=df["periodo"][:corte_linea], y=df[col][:corte_linea], mode="lines", hoverinfo="skip", showlegend=False, line=dict(color=color, width=2), row=fila, col=1)
        if corte_linea < len(df):          # el mes en curso, punteado: todavía no cierra
            fig.add_scatter(x=df["periodo"][-2:], y=df[col][-2:], mode="lines", hoverinfo="skip", showlegend=False, line=dict(color=color, width=2, dash="dot"), row=fila, col=1)
        grande = [hay_seleccion and a or i == len(df) - 1 for i, a in enumerate(activos)]
        fig.add_scatter(x=df["periodo"], y=df[col], name=metrica, mode="markers", showlegend=False, customdata=custom, hovertext=tooltip, hovertemplate="%{hovertext}<extra></extra>",
                        marker=dict(size=[10 if x else 8 for x in grande], color=color, opacity=[1 if x else 0 for x in grande], line=dict(width=2, color=k["superficie"])), row=fila, col=1)
        eje = "" if fila == 1 else str(fila)
        fig.add_annotation(text=f"<b>{metrica}</b>", x=0, xref="paper", y=1, yref=f"y{eje} domain", xanchor="left", yanchor="bottom", yshift=6, showarrow=False, font=dict(size=12, color=k["texto_suave"]))
        fig.add_annotation(text=f"<b>{_etiqueta(ultimo[col], metrica)}</b>", x=ultimo["periodo"], y=ultimo[col], xref=f"x{eje}", yref=f"y{eje}", xanchor="left", xshift=10, showarrow=False, font=dict(size=12, color=k["texto"]))
        fig.update_yaxes(**{**_eje(metrica), "nticks": 5 if fila == 1 else 3}, **(dict(rangemode="tozero") if metrica != "Margen" else {}), row=fila, col=1)
    fig.update_xaxes(showgrid=False, showspikes=True, spikemode="across", spikethickness=1, spikedash="solid", spikecolor=k["texto_suave"], tickvals=[p for p in df["periodo"] if p.month in (1, 7)],
                     ticktext=[f"{m.MESES[p.month - 1]} {p.year}" for p in df["periodo"] if p.month in (1, 7)])
    fig.update_layout(template=t.plantilla(noche), hovermode="closest", hoverdistance=60, margin=dict(t=26, l=8, r=64, b=8))
    mejor = df.loc[df[m.COLUMNA[m1]].idxmax()]
    return fig, f"Mejor mes: {m.MESES_LARGO[int(mejor['mes']) - 1].lower()} de {int(mejor['anio'])}, con {m.valor(mejor[m.COLUMNA[m1]], m1, compacto=True)}"


def _tooltip_categoria(nombre, valor, metrica, total, ranking, n, actual=None, anterior=None, extra=None):
    lineas = [f"<b>{nombre}</b>", f"{metrica}: <b>{m.valor(valor, metrica)}</b>"]
    if total and metrica != "Margen":
        lineas.append(f"Participación: {m.porcentaje(valor / total)}")
    lineas.append(f"Ranking: #{ranking} de {n}")
    if actual is not None:
        lineas.append(f"Año a la fecha contra el anterior (MXN): {_var(actual, anterior)}")
    if extra:
        lineas.append(extra)
    lineas.append("<i>Clic para filtrar</i>")
    return "<br>".join(lineas)


def barras_horizontales(df, columna, metrica, seleccion=(), top_n=15, noche=False, minimo=260):
    """Barras ordenadas con Top N dinamico y barra 'Otros' (agrupacion)."""
    k = t.tokens(noche)
    if df.empty:
        return vacia(noche=noche), minimo
    col = m.COLUMNA[metrica]
    df = df.dropna(subset=[columna]).sort_values(col, ascending=False).reset_index(drop=True)
    n, total = len(df), (df[col].sum() if metrica != "Margen" else None)
    df["ranking"] = range(1, n + 1)
    resto = df.iloc[top_n:] if top_n and n > top_n and metrica != "Margen" else df.iloc[0:0]
    df = df.head(top_n) if top_n else df
    tooltips = [_tooltip_categoria(r[columna], r[col], metrica, total, r["ranking"], n,
                                   r.get("venta_act"), r.get("venta_ant")) for _, r in df.iterrows()]
    etiquetas, custom, valores = [corto(v) for v in df[columna]], list(df[columna]), list(df[col])
    colores = [k["marca_1"] if _seleccionado(v, seleccion) else k["no_seleccionado"] for v in df[columna]]
    if len(resto):
        etiquetas.append(f"Otros ({len(resto)})")
        custom.append(None)
        valores.append(resto[col].sum())
        colores.append(k["otros"])
        tooltips.append(f"<b>Otros {len(resto)} elementos</b><br>{metrica}: <b>{m.valor(resto[col].sum(), metrica)}</b>"
                        + (f"<br>Participación: {m.porcentaje(resto[col].sum() / total)}" if total else ""))
    textos = [_etiqueta(v, metrica) for v in valores]
    fig = go.Figure(go.Bar(x=valores[::-1], y=etiquetas[::-1], orientation="h", customdata=custom[::-1],
                           marker=dict(color=colores[::-1], cornerradius=4), width=_grosor(len(etiquetas), alto_para(len(etiquetas), minimo)), text=textos[::-1], textposition="outside", cliponaxis=False,
                           textfont=dict(size=12), hovertext=tooltips[::-1], hovertemplate="%{hovertext}<extra></extra>"))
    fig.update_layout(template=t.plantilla(noche), xaxis=dict(visible=False),
                      yaxis=dict(automargin=True, tickfont=dict(size=12), ticksuffix="  "), margin=dict(r=72))
    return fig, alto_para(len(etiquetas), minimo)


def concentracion(df, columna, metrica):
    """Frase con el hallazgo de una agrupación."""
    col = m.COLUMNA[metrica]
    d = df.dropna(subset=[columna, col]).sort_values(col, ascending=False)
    if d.empty:
        return ""
    if metrica == "Margen" or len(d) < 3 or d[col].sum() <= 0:
        return f"{d[columna].iloc[0]} va primero, con {m.valor(d[col].iloc[0], metrica, compacto=True)}"
    return f"{d[columna].iloc[0]} aporta {m.porcentaje(d[col].iloc[0] / d[col].sum(), 0)}; los dos primeros, {m.porcentaje(d[col].head(2).sum() / d[col].sum(), 0)}"


def top_bottom(df, columna, metrica, n, seleccion=(), etiqueta=None, noche=False, minimo=260):
    """Los N mayores y los N menores."""
    k = t.tokens(noche)
    col = m.COLUMNA[metrica]
    df = df.dropna(subset=[columna, col])
    if df.empty:
        return vacia(noche=noche), minimo
    df = df.sort_values(col, ascending=False).reset_index(drop=True)
    total, cuantos = (df[col].sum() if metrica != "Margen" else None), len(df)
    df["ranking"] = range(1, cuantos + 1)
    mayores = df.head(n).assign(grupo=f"Mayor {metrica.lower()}")
    menores = df.tail(n).assign(grupo=f"Menor {metrica.lower()}") if cuantos > n else df.iloc[0:0]
    menores = menores[~menores[columna].isin(mayores[columna])]
    d = pd.concat([mayores, menores]).iloc[::-1]
    colores = [(k["mayor"] if g.startswith("Mayor") else k["menor"]) if _seleccionado(v, seleccion) else k["no_seleccionado"]
               for g, v in zip(d["grupo"], d[columna])]
    nombres = d[etiqueta] if etiqueta else d[columna]
    tooltips = [_tooltip_categoria(r[columna], r[col], metrica, total, r["ranking"], cuantos, r.get("venta_act"),
                                   r.get("venta_ant"), extra=r["grupo"]) for _, r in d.iterrows()]
    fig = go.Figure(go.Bar(
        x=d[col], y=[corto(v, 26) for v in nombres], orientation="h", marker=dict(color=colores, cornerradius=4), width=_grosor(len(d), alto_para(len(d), minimo)), customdata=d[columna],
        text=[_etiqueta(v, metrica) for v in d[col]], textposition="outside", cliponaxis=False, textfont=dict(size=12),
        hovertext=tooltips, hovertemplate="%{hovertext}<extra></extra>",
    ))
    fig.update_layout(template=t.plantilla(noche), xaxis=dict(visible=False, range=rango_con_etiquetas(list(d[col]))),
                      yaxis=dict(automargin=True, tickfont=dict(size=12), ticksuffix="  "), margin=dict(r=72), bargap=0.3)
    return fig, alto_para(len(d), minimo)


def divergente(df, columna, valor, etiqueta_valor, seleccion=(), max_barras=20, noche=False, minimo=260):
    """Variación A - B por dimension, color por signo.
    Tooltip: A, B, variacion absoluta y %, movimiento en el ranking."""
    k = t.tokens(noche)
    df = df.dropna(subset=[valor])
    df = df[df[valor] != 0]
    if df.empty:
        return vacia("Sin variaciones entre periodos", noche), minimo
    df = df.reindex(df[valor].abs().sort_values(ascending=False).index).head(max_barras).iloc[::-1]
    colores = [(k["positivo"] if v > 0 else k["negativo"]) if _seleccionado(d, seleccion) else k["no_seleccionado"]
               for v, d in zip(df[valor], df[columna])]
    tooltips = []
    for _, r in df.iterrows():
        mov = int(r.get("var_rank", 0) or 0)
        tooltips.append("<br>".join([
            f"<b>{r[columna]}</b>", f"Periodo A: {r.get('a_txt', '')}", f"Periodo B: {r.get('b_txt', '')}",
            f"Variación: <b>{r[etiqueta_valor]}</b> ({m.porcentaje(r.get('var_pct'), signo=True)})",
            f"Ranking: #{int(r['rank_b'])} → #{int(r['rank_a'])} ({'subió ' + str(mov) if mov > 0 else 'bajó ' + str(-mov) if mov < 0 else 'sin cambio'})",
            "<i>Clic para filtrar</i>"]))
    # Tres espacios independientes dentro de la misma gráfica: nombre, barra y cifra.
    # Las cifras negativas no se dibujan a la izquierda de la barra, junto al nombre.
    posiciones = list(range(len(df)))
    fig = go.Figure(go.Bar(
        x=df[valor], y=posiciones, orientation="h", marker=dict(color=colores, cornerradius=4), width=_grosor(len(df), alto_para(len(df), minimo)),
        customdata=df[columna], hovertext=tooltips, hovertemplate="%{hovertext}<extra></extra>",
    ))
    limite = max(float(df[valor].abs().max()), 1e-9) * 1.08
    for y, texto in zip(posiciones, df[etiqueta_valor]):
        fig.add_annotation(x=1.04, xref="paper", y=y, yref="y", text=str(texto),
                           showarrow=False, xanchor="left", align="left", font=dict(size=12, color=k["texto"]))
    fig.update_layout(template=t.plantilla(noche),
                      xaxis=dict(zeroline=True, zerolinecolor=k["linea_cero"], showticklabels=False, showgrid=False,
                                 range=[-limite, limite], fixedrange=True),
                      yaxis=dict(automargin=False, tickmode="array", tickvals=posiciones,
                                 ticktext=[corto(v, 13) for v in df[columna]], tickfont=dict(size=12),
                                 range=[-0.6, len(df) - 0.4], fixedrange=True),
                      margin=dict(l=104, r=104, t=8, b=16))
    return fig, alto_para(len(df), minimo)
