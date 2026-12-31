"""Paleta para Plotly y componentes Dash; los mismos tokens están en assets/00_tokens.css.
  PALETA["dia" | "noche"][token] -> hex     tokens(noche) -> dict del modo     plantilla(noche) -> nombre de plantilla Plotly
  estado(nombre, texto=None) -> insignia de estado (exito, advertencia, riesgo, error, pendiente, info)
  variacion(valor) -> (símbolo, clase CSS) para ▲▼●
"""
import plotly.graph_objects as go
import plotly.io as pio

FUENTE = "Figtree, 'Segoe UI', system-ui, sans-serif"

PALETA = {
    "dia": {
        "base.fondo": "#F3F5F6",
        "base.superficie": "#FFFFFF",
        "base.superficie_2": "#F7F8F9",
        "base.borde": "#E1E4E5",
        "base.borde_control": "#8C9396",
        "base.texto": "#1C1C1E",
        "base.texto_suave": "#5A6064",
        "shell.fondo": "#3B3552",
        "shell.texto": "#FFFFFF",
        "marca.acento": "#7C5CF5",
        "marca.acento_texto": "#5A3CC9",
        "marca.sobre_acento": "#FFFFFF",
        "fijo.placa": "#FFFFFF",
        "fijo.placa_suave": "#F7F8F9",
        "delta.positivo": "#2E9E4F",
        "delta.positivo_texto": "#1E7B3C",
        "delta.negativo": "#D93A3F",
        "delta.negativo_texto": "#C2262E",
        "delta.neutro": "#E5A800",
        "delta.neutro_texto": "#8A6500",
        "estado.exito": "#2E9E4F",
        "estado.exito_texto": "#1E7B3C",
        "estado.exito_fondo": "#E7F5EC",
        "estado.advertencia": "#E5A800",
        "estado.advertencia_texto": "#7A5900",
        "estado.advertencia_fondo": "#FDF5DC",
        "estado.riesgo": "#E2711D",
        "estado.riesgo_texto": "#A04B0C",
        "estado.riesgo_fondo": "#FDEEE2",
        "estado.error": "#D93A3F",
        "estado.error_texto": "#B3212A",
        "estado.error_fondo": "#FCE8E8",
        "estado.pendiente": "#8C9396",
        "estado.pendiente_texto": "#4F5559",
        "estado.pendiente_fondo": "#EEF0F1",
        "estado.info": "#6B4BE0",
        "estado.info_texto": "#5536B8",
        "estado.info_fondo": "#EFEAFE",
        "serie.1": "#6B4BE0",
        "serie.2": "#B8660F",
        "serie.3": "#668E8C",
        "serie.4": "#73605B",
        "serie.5": "#828486",
        "serie.6": "#324851",
        "serie.7": "#34675C",
        "serie.8": "#6E8F2E",
        "serie.9": "#B06A52",
        "grafica.previo": "#A8A1BC",
        "grafica.atenuado": "#D9DCDD",
        "grafica.rejilla": "#ECEEEF"
    },
    "noche": {
        "base.fondo": "#0E141B",
        "base.superficie": "#16202B",
        "base.superficie_2": "#1D2936",
        "base.borde": "#2A3644",
        "base.borde_control": "#6B7885",
        "base.texto": "#ECEFF3",
        "base.texto_suave": "#A7B1BC",
        "shell.fondo": "#1D2936",
        "shell.texto": "#ECEFF3",
        "marca.acento": "#A992FF",
        "marca.acento_texto": "#A992FF",
        "marca.sobre_acento": "#0E141B",
        "fijo.placa": "#FFFFFF",
        "fijo.placa_suave": "#F7F8F9",
        "delta.positivo": "#4CC97A",
        "delta.positivo_texto": "#4CC97A",
        "delta.negativo": "#FF6B6B",
        "delta.negativo_texto": "#FF6B6B",
        "delta.neutro": "#F2C14E",
        "delta.neutro_texto": "#F2C14E",
        "estado.exito": "#4CC97A",
        "estado.exito_texto": "#6FD894",
        "estado.exito_fondo": "#173326",
        "estado.advertencia": "#F2C14E",
        "estado.advertencia_texto": "#F5CF73",
        "estado.advertencia_fondo": "#352D17",
        "estado.riesgo": "#FF9A4D",
        "estado.riesgo_texto": "#FFB27A",
        "estado.riesgo_fondo": "#3A2618",
        "estado.error": "#FF6B6B",
        "estado.error_texto": "#FF8C8C",
        "estado.error_fondo": "#3B1F25",
        "estado.pendiente": "#8B97A4",
        "estado.pendiente_texto": "#B5BEC8",
        "estado.pendiente_fondo": "#243140",
        "estado.info": "#A992FF",
        "estado.info_texto": "#C3B3FF",
        "estado.info_fondo": "#2A2250",
        "serie.1": "#A992FF",
        "serie.2": "#D98A35",
        "serie.3": "#9CC3C0",
        "serie.4": "#C2A9A1",
        "serie.5": "#9A9EA3",
        "serie.6": "#7FA3B3",
        "serie.7": "#6FB3A2",
        "serie.8": "#A8CC66",
        "serie.9": "#E5B1A0",
        "grafica.previo": "#6E6884",
        "grafica.atenuado": "#3A4656",
        "grafica.rejilla": "#223040"
    }
}

ESTADOS = {
    "exito": {
        "etiqueta": "Éxito",
        "simbolo": "✓"
    },
    "advertencia": {
        "etiqueta": "Advertencia",
        "simbolo": "!"
    },
    "riesgo": {
        "etiqueta": "Riesgo",
        "simbolo": "◆"
    },
    "error": {
        "etiqueta": "Error",
        "simbolo": "✕"
    },
    "pendiente": {
        "etiqueta": "Pendiente",
        "simbolo": "◷"
    },
    "info": {
        "etiqueta": "Información",
        "simbolo": "i"
    }
}

VARIACIONES = {
    "positivo": {
        "simbolo": "▲",
        "signo": "+"
    },
    "negativo": {
        "simbolo": "▼",
        "signo": "−"
    },
    "neutro": {
        "simbolo": "●",
        "signo": ""
    }
}

SERIES = [f"serie.{i}" for i in range(1, 7)]   # 7-9 solo al final y nunca junto a variaciones


def tokens(noche=False):
    """Tokens del modo activo (mismos nombres en día y noche)."""
    return PALETA["noche" if noche else "dia"]


def color(token, noche=False):
    return tokens(noche)[token]


def estado(nombre, texto=None):
    """Insignia de estado condicional: símbolo + etiqueta + color de la paleta (clases de tokens.css)."""
    from dash import html
    e = ESTADOS[nombre]
    return html.Span([html.Span(e["simbolo"], className="estado-simbolo", **{"aria-hidden": "true"}),
                      texto or e["etiqueta"]], className=f"estado estado--{nombre}")


def variacion(valor):
    """(símbolo, clase CSS) de una variación: ▲ positivo, ▼ negativo, ● sin cambio."""
    if valor is None or valor != valor:
        return "", ""
    clave = "positivo" if valor > 0 else "negativo" if valor < 0 else "neutro"
    return VARIACIONES[clave]["simbolo"], f"delta--{clave}"


def _plantilla(t):
    return go.layout.Template(layout=go.Layout(
        font=dict(family=FUENTE, size=12, color=t["base.texto"]),
        colorway=[t[s] for s in SERIES],
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        margin=dict(l=8, r=8, t=8, b=8),
        hoverlabel=dict(bgcolor=t["base.superficie"], bordercolor=t["base.borde_control"],
                        font=dict(family=FUENTE, size=14, color=t["base.texto"]), align="left"),
        xaxis=dict(gridcolor=t["grafica.rejilla"], linecolor=t["grafica.rejilla"], zeroline=False, automargin=True,
                   tickfont=dict(color=t["base.texto_suave"]), title=dict(font=dict(color=t["base.texto_suave"]))),
        yaxis=dict(gridcolor=t["grafica.rejilla"], linecolor=t["grafica.rejilla"], zeroline=False, automargin=True,
                   tickfont=dict(color=t["base.texto_suave"]), title=dict(font=dict(color=t["base.texto_suave"]))),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0, font=dict(color=t["base.texto_suave"])),
        bargap=0.3,
        transition=dict(duration=200, easing="cubic-in-out"),
    ))


pio.templates["pulso_dia"] = _plantilla(PALETA["dia"])
pio.templates["pulso_noche"] = _plantilla(PALETA["noche"])
pio.templates.default = "pulso_dia"


def plantilla(noche=False):
    """Nombre de la plantilla de Plotly del modo activo."""
    return "pulso_noche" if noche else "pulso_dia"
