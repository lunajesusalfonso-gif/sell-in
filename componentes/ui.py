"""Componentes de interfaz: secciones, tarjetas,
controles compactos, ayudas, botones del shell (modo dia/noche y mostrar/ocultar filtros), tablas ordenables,
skeletons, estados vacios y errores.

Todos los valores visuales salen de tokens (assets/00_tokens.css y assets/10_base.css: --ui-*)."""
import functools
import logging
from urllib.parse import quote

import pandas as pd
from dash import ALL, MATCH, Input, Output, State, callback, ctx, dcc, html, no_update

from . import graficas as g
from . import tema as t

log = logging.getLogger(__name__)

# Iconos (trazos estilo Lucide) como mascara CSS: toman el color del texto (currentColor) y se
# ven igual en modo dia y noche. Siempre decorativos (aria-hidden): el texto o aria-label explica.
_ICONOS = {
    "info": '<circle cx="12" cy="12" r="10"/><path d="M12 16v-4"/><path d="M12 8h.01"/>',
    "vacio": '<circle cx="11" cy="11" r="8"/><path d="m21 21-4.3-4.3"/><path d="M8 11h6"/>',
    "alerta": '<path d="m21.73 18-8-14a2 2 0 0 0-3.48 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.73-3"/><path d="M12 9v4"/><path d="M12 17h.01"/>',
    "filtro": '<path d="M22 3H2l8 9.46V19l4 2v-8.54z"/>',
    "x": '<path d="M18 6 6 18M6 6l12 12"/>',
    "chispa": '<path d="m12 3-1.9 5.8L4 10.7l6.1 1.9L12 18.5l1.9-5.9 6.1-1.9-6.1-1.9z"/><path d="M5 3v4M3 5h4M19 17v4M17 19h4"/>',
    # versión "Señal": dock y paleta de comandos
    "pulso": '<path d="M22 12h-4l-3 9L9 3l-3 9H2"/>',
    "medidor": '<path d="m12 14 4-4"/><path d="M3.34 19a10 10 0 1 1 17.32 0"/>',
    "tendencia": '<path d="M22 7 13.5 15.5 8.5 10.5 2 17"/><path d="M16 7h6v6"/>',
    "mapa": '<path d="M20 10c0 5-5.5 10.2-7.4 11.8a1 1 0 0 1-1.2 0C9.5 20.2 4 15 4 10a8 8 0 0 1 16 0"/><circle cx="12" cy="10" r="3"/>',
    "barras": '<path d="M3 3v16a2 2 0 0 0 2 2h16"/><path d="M18 17V9"/><path d="M13 17V5"/><path d="M8 17v-3"/>',
    "tabla": '<rect width="18" height="18" x="3" y="3" rx="2"/><path d="M12 3v18M3 9h18M3 15h18"/>',
    "ajustes": '<path d="M21 4h-7M10 4H3M21 12h-9M8 12H3M21 20h-5M12 20H3M14 2v4M8 10v4M16 18v4"/>',
    "buscar": '<circle cx="11" cy="11" r="8"/><path d="m21 21-4.3-4.3"/>',
    "abajo": '<path d="M12 5v14"/><path d="m19 12-7 7-7-7"/>',
}


def icono(nombre, tam=16, clase="icono"):
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="black" '
           f'stroke-width="2" stroke-linecap="round" stroke-linejoin="round">{_ICONOS[nombre]}</svg>')
    url = f'url("data:image/svg+xml;utf8,{quote(svg)}")'
    return html.Span(className=clase, **{"aria-hidden": "true"},
                     style={"width": f"{tam}px", "height": f"{tam}px", "WebkitMaskImage": url, "maskImage": url})


def ayuda(texto, etiqueta="Más información"):
    """Popover ⓘ (details.ayuda-pop): cierra con click fuera y con Escape; uno abierto a la vez (cerrar_desplegables.js)."""
    return html.Details([html.Summary(icono("info", tam=16), title=etiqueta, **{"aria-label": etiqueta}),
                         html.Div(texto, className="ayuda-cuerpo", role="note")], className="ayuda-pop")


def control(etiqueta, componente, ayuda=None):
    """Etiqueta + control. `ayuda` explica el parametro (tooltip nativo)."""
    titulo = [etiqueta, html.Span(" ⓘ", className="control-ayuda", **{"aria-hidden": "true"}) if ayuda else None]
    return html.Label([html.Span(titulo, className="control-etiqueta"), componente], className="control", title=ayuda)


def selector(id, opciones, valor, clearable=False, **kw):
    """Dropdown de una opcion con estilo compacto. Opciones: valores o {"label", "value"}."""
    ops = [o if isinstance(o, dict) else {"label": str(o), "value": o} for o in opciones]
    return dcc.Dropdown(id=id, options=ops, value=valor, clearable=clearable, searchable=False, className="selector", **kw)


# ---------------------------------------------------------------------------
# Botones del shell
# ---------------------------------------------------------------------------
def boton_modo(modo="dia"):
    """☾ Noche en modo dia / ☀ Dia en modo noche. El texto y los ARIA los actualiza el callback del shell."""
    noche = modo == "noche"
    destino = "Cambiar a modo día" if noche else "Cambiar a modo noche"
    return html.Button("Tema claro" if noche else "Tema oscuro", id="btn-modo", className="boton boton-modo", n_clicks=0,
                       title=destino, **{"aria-label": destino, "aria-pressed": "true" if noche else "false"})


def boton_filtros(visibles=True):
    """Boton unico Mostrar / Ocultar filtros (el icono ▾/▸ lo pone el CSS segun aria-expanded)."""
    return html.Button("Ocultar filtros" if visibles else "Mostrar filtros", id="btn-filtros",
                       className="boton boton-filtros", n_clicks=0,
                       **{"aria-expanded": "true" if visibles else "false", "aria-controls": "panel-filtros"})


# ---------------------------------------------------------------------------
# Carga, vacios y errores
# ---------------------------------------------------------------------------
def _esqueleto(clase):
    return html.Div([html.Div(className="esqueleto-linea") for _ in range(4)], className=f"esqueleto {clase}", **{"aria-hidden": "true"})


def cargando(hijo, clase="esqueleto-grafica"):
    """Carga progresiva: skeleton la primera vez; despues el contenido previo atenuado (sin parpadeo)."""
    return dcc.Loading(hijo, custom_spinner=_esqueleto(clase), delay_show=180,
                       overlay_style={"visibility": "visible", "opacity": 0.45}, parent_className="cargando")


def grafica(id, alto, scroll=False):
    """Grafica de `alto` px. scroll=True: el alto de la figura lo fija el callback (segun # de barras) dentro de un
    contenedor de `alto` px con scroll vertical propio."""
    figura = dcc.Graph(id=id, config={"displayModeBar": False, "responsive": True}, style={"height": f"{alto}px"}, className="grafica")
    if scroll:
        return html.Div(cargando(figura), className="grafica-scroll", style={"height": f"{alto}px"})
    return html.Div(cargando(figura), style={"height": f"{alto}px"})


def estado_vacio(mensaje="Sin datos para la selección actual", detalle="Ajusta o limpia los filtros."):
    return html.Div([icono("vacio", tam=24), html.Strong(mensaje), html.Span(detalle)], className="estado-vacio")


def estado_error(detalle):
    return html.Div([icono("alerta", tam=24), html.Strong("No se pudo cargar esta sección"), html.Span(detalle)],
                    className="estado-vacio error", role="alert")


def protegido(*tipos):
    """Decorador de callbacks: si falla la consulta, cada salida muestra un error claro en vez de
    romper la pagina. tipos: 'figura' | 'html' | 'texto' | 'lista' | 'estilo' | 'nada' por cada Output.
    La figura de error toma el modo del argumento "noche" (valor del store `modo`) si viene."""
    def decorador(funcion):
        @functools.wraps(funcion)
        def envoltura(*args, **kwargs):
            try:
                return funcion(*args, **kwargs)
            except Exception:  # noqa: BLE001 - se registra y se muestra al usuario
                log.exception("Error en %s", funcion.__name__)
                mensaje = "Intenta de nuevo; el detalle quedó en el registro."
                noche = any(isinstance(a, str) and a == "noche" for a in (*args, *kwargs.values()))
                vacios = {"figura": lambda: g.vacia("No se pudo cargar esta gráfica", noche),   # el detalle va al log
                          "html": lambda: estado_error(mensaje), "lista": list, "texto": str, "nada": lambda: no_update,
                          "estilo": lambda: {"height": f"{t.ALTO_GRAFICA['chica']}px"}}
                salida = [vacios[tp]() for tp in tipos]
                return salida[0] if len(salida) == 1 else tuple(salida)
        return envoltura
    return decorador


def pulsado():
    """¿El callback viene de un clic real? (ctx.triggered pierde el valor cuando el id lleva acentos)"""
    origen = ctx.triggered_id
    return isinstance(origen, dict) and any(
        i.get("value") and i["id"] == origen for grupo in ctx.inputs_list if isinstance(grupo, list) for i in grupo)


# ---------------------------------------------------------------------------
# Tablas ordenables: asc -> desc -> original, por valor crudo (nunca por el texto formateado)
# ---------------------------------------------------------------------------
def store_orden(tabla):
    """Un store por tabla ordenable: el callback MATCH solo recarga la tabla que cambio."""
    return dcc.Store(id={"type": "orden-estado", "tabla": tabla}, data=None)


def entrada_orden(tabla):
    return Input({"type": "orden-estado", "tabla": tabla}, "data")


def encabezado_orden(tabla, col, etiqueta, orden, tag=html.Th, **kw):
    """Celda de encabezado con boton de orden y aria-sort."""
    sentido = {"asc": "ascending", "desc": "descending"}.get(orden["dir"]) if orden and orden.get("col") == col else "none"
    boton = html.Button(etiqueta, id={"type": "orden", "tabla": tabla, "col": col}, className="orden-boton", n_clicks=0,
                        title=f"Ordenar por {etiqueta}")
    return tag(boton, scope="col", **{"aria-sort": sentido}, **kw)


def aplicar_orden(df, orden, columnas=None):
    """Ordena `df` por el valor crudo de la columna elegida (vacios al final). Sin orden: el del origen."""
    if not orden or orden.get("col") not in df.columns:
        return df
    col = orden["col"] if columnas is None else columnas.get(orden["col"], orden["col"])
    return df.sort_values(col, ascending=orden["dir"] == "asc", na_position="last", kind="mergesort")


@callback(Output({"type": "orden-estado", "tabla": MATCH}, "data"),
          Input({"type": "orden", "tabla": MATCH, "col": ALL}, "n_clicks"),
          State({"type": "orden-estado", "tabla": MATCH}, "data"), prevent_initial_call=True)
def ciclo_orden(_clicks, actual):
    """Click en un encabezado: ascendente -> descendente -> orden original."""
    if not pulsado():
        return no_update
    col = ctx.triggered_id["col"]
    if actual and actual.get("col") == col:
        return {"col": col, "dir": "desc"} if actual["dir"] == "asc" else None
    return {"col": col, "dir": "asc"}


def es_nulo(v):
    return v is None or (isinstance(v, float) and v != v) or (v is pd.NaT)


# ---------------------------------------------------------------------------
# Secciones y tarjetas
# ---------------------------------------------------------------------------
def tarjeta(titulo, *hijos, hallazgo=None, clase=""):
    """Tarjeta de cristal: titulo (h3) + cuerpo. La luz que sigue al cursor la pone assets/senal.js."""
    return html.Article([html.Header([html.H3(titulo, className="tarjeta-titulo"), html.P(id=hallazgo, className="tarjeta-hallazgo") if hallazgo else None], className="tarjeta-encabezado"),
                         html.Div(list(hijos), className="tarjeta-cuerpo")], className=f"tarjeta luz {clase}".strip())


def seccion(id_, titulo, texto, *cuerpo, controles=None, clase=""):
    encabezado = html.Header([
        html.Div([html.H2(titulo, id=f"{id_}-titulo", className="seccion-titulo"),
                  html.P(texto, className="seccion-texto") if texto else None], className="seccion-textos"),
        html.Div(controles, className="seccion-controles") if controles else None,
    ], className="seccion-encabezado")
    return html.Section([encabezado, html.Div(list(cuerpo), className=f"seccion-rejilla {clase}".strip())],
                        id=id_, className="seccion revelar", **{"aria-labelledby": f"{id_}-titulo"})
