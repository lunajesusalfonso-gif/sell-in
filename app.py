"""Sell In: tablero interactivo con datos ficticios (Dash + Plotly + DuckDB).

  datos/        generador de la base ficticia, consultas y métricas
  componentes/  tema, piezas de interfaz, gráficas, tablas y filtros cruzados
  paginas/      ventas, comparativo y glosario
  assets/       estilos e interacción (la onda del pulso está en senal.js)
"""
import logging
import os

import dash
from dash import ClientsideFunction, Input, Output, State, callback, clientside_callback, dcc, html

from componentes import filtros
from componentes.ui import boton_filtros, boton_modo, icono, protegido
from datos import consultas as q
from paginas import comparativo, glosario, ventas

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")

EMPRESA = "Empresa ABC"        # nombre que se muestra en la barra
NOMBRE = f"Sell In · {EMPRESA}"
BASE = os.getenv("RUTA_BASE", "/")   # "/sell-in/" en GitHub Pages
MODO_DEFAULT = "noche"
app = dash.Dash(__name__, title=NOMBRE, url_base_pathname=BASE, suppress_callback_exceptions=True, update_title=None)
server = app.server

# El modo guardado se aplica antes de pintar (sin destello de modo dia al recargar en modo noche)
app.index_string = """<!DOCTYPE html>
<html lang="es">
  <head>
    {%metas%}<title>{%title%}</title><link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Crect width='32' height='32' rx='8' fill='%23171326'/%3E%3Cpath d='M4 18h5l3-9 6 15 4-10 2 4h4' fill='none' stroke='%23A78BFA' stroke-width='2.6' stroke-linecap='round' stroke-linejoin='round'/%3E%3C/svg%3E">{%css%}
    <meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
    <script>try{var g=localStorage.getItem("modo");if(g===null){g='"noche"';localStorage.setItem("modo",g);}if(JSON.parse(g)==="noche"){document.documentElement.classList.add("noche");}}catch(e){document.documentElement.classList.add("noche");}document.documentElement.classList.add("js");</script>
  </head>
  <body>{%app_entry%}<footer>{%config%}{%scripts%}{%renderer%}</footer></body>
</html>"""

# ruta: (pestaña, titulo, layout)
PAGINAS = {
    "/": ("Sell In", "Sell In", ventas.layout),
    "/comparativo": ("Comparativo", "Comparativo", comparativo.layout),
    "/glosario": ("Glosario", "Glosario", glosario.layout),
}


def _id_tab(ruta):
    return f"tab-{ruta.strip('/') or 'inicio'}"


def _ruta(ruta):
    ruta = f"/{app.strip_relative_path(ruta or BASE) or ''}".rstrip("/") or "/"
    return ruta if ruta in PAGINAS else "/"


def layout():
    """Función: el estado inicial se arma en cada carga."""
    paleta = html.Button([icono("buscar", tam=16), html.Span("Buscar o ir a…", className="paleta-texto"), html.Kbd("Ctrl K", className="paleta-tecla")],
                         type="button", className="boton boton-paleta", title="Buscar una sección o una acción (Ctrl K)",
                         **{"data-accion": "paleta", "aria-haspopup": "dialog"})
    barra = html.Header(
        [
            html.Div([html.Span(className="marca-punto", **{"aria-hidden": "true"}), html.Span(EMPRESA, className="marca-nombre"),
                      html.Span(id="titulo-compacto", className="titulo-compacto")], className="marca"),
            html.Nav([dcc.Link(p[0], href=app.get_relative_path(ruta), id=_id_tab(ruta), className="pestana") for ruta, p in PAGINAS.items()],
                     className="pestanas", **{"aria-label": "Páginas"}),
            html.Div([html.Span("Datos ficticios", className="insignia-demo", title="Empresa, productos, clientes e importes inventados"), paleta, boton_filtros(), boton_modo(MODO_DEFAULT)], className="barra-acciones"),
        ],
        className="barra-app",
    )
    # Fondo vivo: aurora en el color de la señal + rejilla de puntos de circuito (decorativo)
    aurora = html.Div([html.Span(className="aurora-mancha m1"), html.Span(className="aurora-mancha m2"),
                       html.Span(className="aurora-mancha m3"), html.Span(className="aurora-rejilla")],
                      className="aurora", **{"aria-hidden": "true"})
    encabezado = html.Div([html.H1(id="titulo", className="titulo-grande"), html.P(id="frescura", className="frescura")],
                          className="encabezado-pagina")
    return html.Div(
        [
            dcc.Location(id="url"),
            dcc.Store(id="pestana-actual"),
            dcc.Store(id="estado", storage_type="session", data=filtros.estado_inicial()),
            dcc.Store(id="modo", storage_type="local", data=MODO_DEFAULT),
            # Filtros en un cajón lateral, cerrado al entrar
            dcc.Store(id="filtros-visibles", storage_type="local", data=None),
            aurora,
            barra,
            encabezado,
            html.Div(filtros.chips(), className="barra-chips", id="barra-chips"),
            *filtros.stores(),
            html.Main(id="contenido"),
        ],
        id="app-raiz", className="app",
    )


app.layout = layout


@callback(
    Output("contenido", "children"), Output("titulo", "children"), Output("titulo-compacto", "children"), Output("btn-filtros", "style"), Output("barra-chips", "style"),
    *[Output(_id_tab(r), "className") for r in PAGINAS],
    Input("url", "pathname"), State("estado", "data"),
)
def navegar(ruta, estado):
    ruta = _ruta(ruta)
    _, titulo, construir = PAGINAS[ruta]
    sin_filtros = ruta == "/glosario"
    pestanas = ["pestana activa" if r == ruta else "pestana" for r in PAGINAS]
    return (construir(estado), titulo, titulo, {"display": "none"} if sin_filtros else {}, {"display": "none"} if sin_filtros else {},
            *pestanas)


# aria-current de la pestaña activa: dcc.Link no acepta esa propiedad, se pone en el DOM desde el cliente
clientside_callback(ClientsideFunction(namespace="pulso", function_name="marcarPestana"),
                    Output("pestana-actual", "data"), Input("url", "pathname"))


# Modo dia / noche y filtros visibles: en el cliente (sin viaje al servidor, sin recargar la pagina)
clientside_callback(ClientsideFunction(namespace="pulso", function_name="alternarModo"),
                    Output("modo", "data"), Input("btn-modo", "n_clicks"), State("modo", "data"), prevent_initial_call=True)
clientside_callback(ClientsideFunction(namespace="pulso", function_name="alternarFiltros"),
                    Output("filtros-visibles", "data"), Input("btn-filtros", "n_clicks"), State("filtros-visibles", "data"),
                    prevent_initial_call=True)
clientside_callback(ClientsideFunction(namespace="pulso", function_name="aplicarShell"),
                    Output("app-raiz", "className"),
                    Output("btn-modo", "children"), Output("btn-modo", "aria-pressed"), Output("btn-modo", "title"),
                    Output("btn-modo", "aria-label"),
                    Output("btn-filtros", "children"), Output("btn-filtros", "aria-expanded"),
                    Input("modo", "data"), Input("filtros-visibles", "data"))


@callback(Output("frescura", "children"), Output("frescura", "title"), Input("carga-inicial", "n_intervals"))
@protegido("texto", "texto")
def mostrar_frescura(_):
    desde, hasta = q.rango_datos()
    return f"Datos al {hasta:%d/%m/%Y}", f"Datos ficticios · {desde:%d/%m/%Y} – {hasta:%d/%m/%Y}"


if __name__ == "__main__":
    app.run(debug=False, host=os.getenv("HOST", "127.0.0.1"), port=int(os.getenv("PORT", "8050")))
