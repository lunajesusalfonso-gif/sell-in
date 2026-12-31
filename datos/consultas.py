"""Consultas de la App sobre la tabla ficticia `ventas`.

Los valores siempre viajan como parámetros ($nombre) y las columnas pasan por una lista blanca (DIMENSIONES).

`estado` es el diccionario global de la App:
    {"filtros": {"pais": ["México"], ...}, "divisa": "MXN" | "USD" | "ML", "tipo_divisa": TIPO_*, "fecha_tc": "2026-11-30",
     "fecha_desde" / "fecha_hasta": rango opcional (solo gráficas)}
"""
import datetime as dt

import pandas as pd

from .conexion import consultar

TIPO_DIA, TIPO_CIERRE, TIPO_FECHA = "dia", "cierre", "fecha"
DIMENSIONES = {
    "pais": "País", "canal": "Canal", "region": "Región", "mayoreo": "Mayoreo", "giro": "Giro", "cliente": "Cliente",
    "familia": "Familia", "subfamilia": "Subfamilia", "categoria_web": "Categoría web", "sku": "SKU", "novedad": "Novedad",
    "edicion_especial": "Edición especial", "anio": "Año", "trimestre": "Trimestre", "mes": "Mes", "fecha": "Día",
}
FILTROS_FECHA = ("anio", "mes")          # no aplican al bloque de indicadores, que tiene sus propios periodos
BUSQUEDA = {"cliente", "sku"}            # catálogos largos: opciones bajo demanda


def _validar(columna):
    if columna not in DIMENSIONES:
        raise ValueError(f"Dimensión no permitida: {columna}")
    return columna


def _filtros(estado, excluir=()):
    return {c: v for c, v in (estado.get("filtros") or {}).items() if v and c not in excluir}


def _where(filtros, rango=None, prefijo=""):
    condiciones, params = ["TRUE"], {}
    for columna, valores in sorted(filtros.items()):
        nombres = []
        for i, valor in enumerate(valores):
            nombre = f"{prefijo}f_{_validar(columna)}_{i}"
            params[nombre] = str(valor)
            nombres.append(f"${nombre}")
        condiciones.append(f"CAST({columna} AS VARCHAR) IN ({', '.join(nombres)})")
    for limite, signo in zip(rango or (), (">=", "<=")):
        if limite:
            nombre = f"{prefijo}r_{'desde' if signo == '>=' else 'hasta'}"
            condiciones.append(f"fecha {signo} CAST(${nombre} AS DATE)")
            params[nombre] = str(limite)[:10]
    return " AND ".join(condiciones), params


def _rango(estado):
    return estado.get("fecha_desde"), estado.get("fecha_hasta")


# ---------------------------------------------------------------------------
# Fechas y tipo de cambio
# ---------------------------------------------------------------------------
def rango_datos():
    fila = consultar("SELECT MIN(fecha) AS desde, MAX(fecha) AS hasta FROM ventas").iloc[0]
    return pd.Timestamp(fila["desde"]).date(), pd.Timestamp(fila["hasta"]).date()


def fecha_cierre():
    """Último día del último mes completo."""
    _, hasta = rango_datos()
    return hasta if (hasta + dt.timedelta(days=1)).day == 1 else hasta.replace(day=1) - dt.timedelta(days=1)


def _fuente(estado):
    """(FROM, factor de conversión, parámetros). La venta se guarda en moneda local."""
    divisa, tipo = estado.get("divisa", "MXN"), estado.get("tipo_divisa", TIPO_DIA)
    if divisa == "ML":
        return "ventas", "1", {}
    if tipo == TIPO_DIA:
        return "ventas", "tc_mxn" if divisa == "MXN" else "tc_usd", {}
    fecha = estado.get("fecha_tc") if tipo == TIPO_FECHA else None
    desde, hasta = rango_datos()
    fecha = min(max(str(fecha or fecha_cierre())[:10], str(desde)), str(hasta))
    fijo = ("(SELECT l.moneda, l.mxn AS fijo_mxn, l.mxn / u.mxn AS fijo_usd FROM tc l JOIN tc u ON u.fecha = l.fecha AND u.moneda = 'USD' "
            "WHERE l.fecha = CAST($fecha_tc AS DATE))")
    return f"ventas JOIN {fijo} USING (moneda)", f"fijo_{divisa.lower()}", {"fecha_tc": fecha}


# ---------------------------------------------------------------------------
# Opciones de los filtros
# ---------------------------------------------------------------------------
def _orden_natural(v):
    return (0, int(v), "") if str(v).isdigit() else (1, 0, str(v))


def opciones_dependientes(estado, columnas):
    """Valores de cada columna disponibles con los DEMÁS filtros activos."""
    partes, params = [], {}
    for i, c in enumerate(columnas):
        where, p = _where(_filtros(estado, excluir=(_validar(c),)), prefijo=f"o{i}_")
        params.update(p)
        partes.append(f"SELECT DISTINCT '{c}' AS dim, CAST({c} AS VARCHAR) AS valor FROM ventas WHERE {where}")
    df = consultar(" UNION ALL ".join(partes), params)
    return {c: sorted(df.loc[df["dim"] == c, "valor"], key=_orden_natural) for c in columnas}


def buscar(columna, texto, estado=None, limite=60):
    if columna not in BUSQUEDA or not texto or len(texto) < 2:
        return []
    where, params = _where(_filtros(estado or {}, excluir=(columna,)))
    params["patron"] = f"%{texto}%"
    return consultar(f"SELECT DISTINCT {columna} AS valor FROM ventas WHERE {where} AND strip_accents({columna}) ILIKE strip_accents($patron) "
                     f"ORDER BY 1 LIMIT {int(limite)}", params)["valor"].tolist()


# ---------------------------------------------------------------------------
# Cifras
# ---------------------------------------------------------------------------
def _a_la_fecha(corte):
    return f"month(fecha) * 100 + day(fecha) <= {corte.month * 100 + corte.day}"


def kpis(estado, periodos):
    """Venta y costo de año, trimestre y mes, actual y anterior ({venta|costo}_{aa|ap|ta|tp|ma|mp})."""
    fuente, factor, params = _fuente(estado)
    where, p = _where(_filtros(estado, excluir=FILTROS_FECHA))
    params.update(p)
    corte, columnas = rango_datos()[1], []
    for s in ("a", "p"):
        anio, tri, mes = (int(periodos[f"{x}{s}"]) for x in ("a", "t", "m"))
        ytd, mtd = (_a_la_fecha(corte), f"day(fecha) <= {corte.day}") if periodos.get("a_la_fecha", True) else ("TRUE", "TRUE")
        condiciones = {f"a{s}": f"anio = {anio} AND {ytd}", f"t{s}": f"anio = {anio} AND trimestre = {tri} AND {ytd}",
                       f"m{s}": f"anio = {anio} AND mes = {mes} AND {mtd}"}
        columnas += [f"SUM({medida} * {factor}) FILTER (WHERE {c}) AS {medida}_{k}" for k, c in condiciones.items() for medida in ("venta", "costo")]
    return consultar(f"SELECT {', '.join(columnas)} FROM {fuente} WHERE {where}", params).iloc[0].to_dict()


def agregado(estado, por, excluir=(), rango=None, con_ytd=False):
    """Venta, costo y cantidad por las dimensiones `por`; con_ytd agrega el año en curso y el anterior a la misma fecha."""
    por = [_validar(c) for c in por]
    fuente, factor, params = _fuente(estado)
    where, p = _where(_filtros(estado, excluir), rango or _rango(estado))
    params.update(p)
    medidas = [f"SUM(venta * {factor}) AS venta", f"SUM(costo * {factor}) AS costo", "SUM(cantidad) AS cantidad"]
    if con_ytd and estado.get("divisa", "MXN") == "MXN":
        corte = rango_datos()[1]
        medidas += [f"SUM(venta * {factor}) FILTER (WHERE anio = {a} AND {_a_la_fecha(corte)}) AS venta_{n}"
                    for a, n in ((corte.year, "act"), (corte.year - 1, "ant"))]
    return consultar(f"SELECT {', '.join([*por, *medidas])} FROM {fuente} WHERE {where} {'GROUP BY ALL' if por else ''}", params)


def indicadores(estado, excluir=FILTROS_FECHA):
    """Mes, trimestre y año en una sola consulta; los SKU distintos se cuentan en cada nivel."""
    fuente, factor, params = _fuente(estado)
    where, p = _where(_filtros(estado, excluir), _rango(estado))
    params.update(p)
    return consultar(f"""SELECT anio, trimestre, mes, SUM(venta * {factor}) AS venta, SUM(costo * {factor}) AS costo, SUM(cantidad) AS cantidad,
                                COUNT(DISTINCT sku) AS skus
                         FROM {fuente} WHERE {where} GROUP BY GROUPING SETS ((anio, trimestre, mes), (anio, trimestre), (anio))""", params)


def comparativo(estado, dimension, a, b, excluir=()):
    """Venta, costo y cantidad de los periodos A y B (desde, hasta) por dimensión."""
    fuente, factor, params = _fuente(estado)
    where, p = _where(_filtros(estado, set(excluir) | set(FILTROS_FECHA)))
    params.update(p, a_ini=str(a[0])[:10], a_fin=str(a[1])[:10], b_ini=str(b[0])[:10], b_fin=str(b[1])[:10])
    en = {x: f"fecha BETWEEN CAST(${x}_ini AS DATE) AND CAST(${x}_fin AS DATE)" for x in ("a", "b")}
    medidas = [f"COALESCE(SUM({expr}) FILTER (WHERE {en[x]}), 0) AS {n}_{x}" for x in ("a", "b")
               for n, expr in (("venta", f"venta * {factor}"), ("costo", f"costo * {factor}"), ("cantidad", "cantidad"))]
    return consultar(f"SELECT {_validar(dimension)} AS dimension, {', '.join(medidas)} FROM {fuente} "
                     f"WHERE {where} AND ({en['a']} OR {en['b']}) GROUP BY 1", params)


def vacio(df):
    return df is None or df.empty or float(df["venta"].abs().sum() + df["cantidad"].abs().sum()) == 0
