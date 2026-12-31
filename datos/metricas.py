"""Metricas derivadas y formato de numeros."""
import math

import numpy as np
import pandas as pd

METRICAS = ["Venta", "Costo", "Utilidad", "Margen", "Cantidad"]
COLUMNA = {"Venta": "venta", "Costo": "costo", "Utilidad": "utilidad", "Margen": "margen", "Cantidad": "cantidad"}
MESES = ["Ene", "Feb", "Mar", "Abr", "May", "Jun", "Jul", "Ago", "Sep", "Oct", "Nov", "Dic"]
MESES_LARGO = ["Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio", "Julio", "Agosto",
               "Septiembre", "Octubre", "Noviembre", "Diciembre"]


def margen(utilidad, venta):
    """Utilidad / venta cuando venta > 0.01, si no nulo."""
    if venta is None or utilidad is None or pd.isna(venta) or venta <= 0.01:
        return None
    return utilidad / venta


def completar(df: pd.DataFrame) -> pd.DataFrame:
    """Agrega utilidad y margen a un DataFrame con venta/costo."""
    df = df.copy()
    for c in ("venta", "costo", "cantidad"):
        if c in df:
            df[c] = pd.to_numeric(df[c], errors="coerce").fillna(0.0)
    df["utilidad"] = df["venta"] - df["costo"]
    df["margen"] = np.where(df["venta"] > 0.01, df["utilidad"] / df["venta"].where(df["venta"] > 0.01), np.nan)
    return df


def variacion(actual, anterior):
    """(actual - anterior) / |anterior|."""
    if actual is None or anterior is None or pd.isna(actual) or pd.isna(anterior) or anterior == 0:
        return None
    return (actual - anterior) / abs(anterior)


# ---------------------------------------------------------------------------
# Formato
# ---------------------------------------------------------------------------
def _nulo(v):
    return v is None or (isinstance(v, float) and math.isnan(v))


def moneda(v, compacto=False, signo=False):
    if _nulo(v):
        return "—"
    s = "+" if signo and v > 0 else ""
    if compacto:
        a = abs(v)
        for limite, sufijo in ((1e6, " M"), (1e3, " K")):   # miles de millones se muestran en M: $3,909.3 M
            if a >= limite:
                return f"{s}{'-' if v < 0 else ''}${a / limite:,.1f}{sufijo}"
    return f"{s}{'-' if v < 0 else ''}${abs(v):,.0f}"


def numero(v, compacto=False, signo=False):
    if _nulo(v):
        return "—"
    s = "+" if signo and v > 0 else ""
    if compacto and abs(v) >= 1e6:
        return f"{s}{v / 1e6:,.1f} M"
    if compacto and abs(v) >= 1e3:
        return f"{s}{v / 1e3:,.1f} K"
    return f"{s}{v:,.0f}"


def porcentaje(v, decimales=1, signo=False):
    if _nulo(v):
        return "—"
    return f"{'+' if signo and v > 0 else ''}{v * 100:,.{decimales}f}%"


def puntos(v, signo=True):
    """Diferencia de margen en puntos porcentuales."""
    if _nulo(v):
        return "—"
    return f"{'+' if signo and v > 0 else ''}{v * 100:,.1f} pp"


def valor(v, metrica, compacto=False, signo=False):
    """Formatea segun la metrica."""
    if metrica == "Margen":
        return porcentaje(v, signo=signo)
    if metrica == "Cantidad":
        return numero(v, compacto, signo)
    return moneda(v, compacto, signo)

