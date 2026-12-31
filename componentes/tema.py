"""Tokens de las gráficas según el tema (claro u oscuro)."""
from .paleta import FUENTE, PALETA, plantilla  # noqa: F401  (plantilla y FUENTE se reexportan)

# Alto de las graficas por defecto (px).
ALTO_GRAFICA = {"chica": 288, "mediana": 336, "grande": 368, "extra": 456}


def _k(modo):
    t = PALETA[modo]
    return {
        "marca_1": t["serie.1"], "marca_2": t["serie.2"],
        "positivo": t["delta.positivo"], "negativo": t["delta.negativo"],
        "mayor": t["serie.1"], "menor": t["serie.5"], "previo": t["grafica.previo"], "superficie": t["base.superficie"], "otros": t["serie.3"], "linea_cero": t["base.borde_control"],
        "no_seleccionado": t["grafica.atenuado"], "rejilla": t["grafica.rejilla"],
        "texto": t["base.texto"], "texto_suave": t["base.texto_suave"],
        "tooltip_fondo": t["base.superficie"], "tooltip_borde": t["base.borde_control"],
        "serie": [t[f"serie.{i}"] for i in range(1, 7)],
    }


_DIA, _NOCHE = _k("dia"), _k("noche")


def tokens(noche=False):
    """Tokens de grafica del modo activo (mismos nombres en dia y noche)."""
    return _NOCHE if noche else _DIA


def es_noche(modo):
    return modo == "noche"
