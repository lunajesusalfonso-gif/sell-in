"""Glosario de términos del tablero."""
from dash import html

from componentes import filtros

_TERMINOS = [
    ("Sell In", "Lo que la empresa vende a sus canales y clientes (franquicias, cadenas, mayoristas), antes de que ellos vendan al consumidor."),
    ("Datos", "Todo es ficticio: la empresa, los productos, los clientes, los importes y los tipos de cambio salen de datos/generar.py."),
    ("Venta", "Venta en la divisa elegida: MXN, USD o ML (moneda local de cada país)."),
    ("Costo", "Costo de lo vendido en la divisa elegida."),
    ("Utilidad", "Venta − Costo."),
    ("Margen", "Utilidad / Venta. Solo se calcula cuando la venta es mayor a 0.01."),
    ("Cantidad", "Suma de piezas vendidas menos devoluciones."),
    ("# SKUs", "Número de SKU distintos con venta en el periodo."),
    ("A la fecha", "Corta ambos años al mismo día del último dato: año y trimestre hasta el mismo día del año, mes hasta el mismo día del mes. "
                   "Periodo completo usa años, trimestres y meses enteros."),
    ("Diferencia", "Actual − Anterior, y su porcentaje sobre el valor absoluto del anterior. En margen, en puntos porcentuales (pp)."),
    ("Día vs. día", "Cada venta se convierte con el tipo de cambio de su propio día."),
    ("Fecha específica", "Toda la venta se convierte con el tipo de cambio de una sola fecha."),
    ("Último día del mes cerrado", "Como Fecha específica, con el último día del último mes completo."),
    ("Top y bottom", "Los N elementos con mayor y menor valor de la métrica principal."),
    ("Comparativo", "Compara dos periodos libres (A y B) por una dimensión: posición, participación, porcentaje acumulado y variación."),
    ("Posiciones", "Cuántos lugares subió (+) o bajó (−) un elemento del periodo B al A; = sin cambio."),
    ("Filtros cruzados", "Un clic en una barra, punto, fila o celda filtra todo el tablero; otro clic (o la ✕ del filtro) lo quita."),
]


def layout(estado=None):
    terminos = html.Dl([e for termino, definicion in _TERMINOS for e in (html.Dt(termino), html.Dd(definicion))], className="glosario")
    # los filtros siguen montados (ocultos) para que el estado se conserve al volver
    return html.Div([terminos, html.Div(filtros.cajon(estado or filtros.estado_inicial()), hidden=True)], className="pagina-simple")
