"""Genera la base de ventas ficticia (datos/demo.duckdb). Todo es inventado: productos, clientes, precios y tipos de cambio.

Uso:  python -m datos.generar        (la App lo hace sola la primera vez)
La semilla es fija, así que siempre salen las mismas cifras.
"""
import datetime as dt
import os
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

RUTA = Path(__file__).resolve().parent / "demo.duckdb"
SEMILLA, DESDE, HASTA, RENGLONES = 2718, dt.date(2023, 1, 1), dt.date(2026, 12, 15), 240_000

# país: (moneda, peso en la venta, unidades de moneda local por peso mexicano)
PAISES = {"México": ("MXN", 0.52, 1.0), "Colombia": ("COP", 0.18, 210.0), "Chile": ("CLP", 0.16, 48.0), "España": ("EUR", 0.14, 0.049)}
CANALES = {"Franquicias": 0.34, "Cadenas comerciales": 0.24, "Mayoristas": 0.20, "Marketplace": 0.12, "Corporativo": 0.07, "Ferias y eventos": 0.03}
REGIONES = {"Norte": 0.24, "Centro": 0.34, "Occidente": 0.17, "Sur": 0.14, "Costa": 0.11}
GIROS = ["Hogar", "Cafeterías", "Hoteles", "Escuelas", "Oficinas", "Viveros", "Clubes deportivos", "Tiendas de regalos"]
# familia: (prefijo, precio base, margen, crecimiento anual, categorías {categoría: productos})
FAMILIAS = {
    "Cocina": ("COC", 420, 0.44, 0.10, {"Café y té": ["Cafetera de goteo", "Prensa francesa", "Molino manual", "Tetera"],
                                        "Utensilios": ["Juego de cuchillos", "Sartén antiadherente", "Tabla de bambú"]}),
    "Jardín": ("JAR", 310, 0.48, 0.16, {"Riego": ["Manguera extensible", "Aspersor", "Regadera"],
                                        "Macetas": ["Maceta de barro", "Maceta colgante", "Jardinera"]}),
    "Descanso": ("DES", 890, 0.41, 0.05, {"Blancos": ["Juego de sábanas", "Edredón", "Toalla"],
                                          "Almohadas": ["Almohada ergonómica", "Cojín decorativo"]}),
    "Aire libre": ("AIR", 1150, 0.37, 0.13, {"Campamento": ["Casa de campaña", "Bolsa de dormir", "Hielera"],
                                             "Senderismo": ["Mochila", "Bastón plegable", "Termo"]}),
    "Papelería": ("PAP", 95, 0.55, -0.04, {"Cuadernos": ["Cuaderno punteado", "Agenda", "Libreta de bolsillo"],
                                           "Escritura": ["Pluma fuente", "Juego de marcadores"]}),
    "Mascotas": ("MAS", 360, 0.46, 0.21, {"Paseo": ["Correa retráctil", "Arnés"],
                                          "Descanso para mascotas": ["Cama para perro", "Rascador", "Comedero"]}),
    "Juegos": ("JUE", 540, 0.39, 0.02, {"Juegos de mesa": ["Ajedrez", "Rompecabezas", "Dominó"],
                                        "Exterior": ["Papalote", "Disco volador"]}),
}
ESTACION = np.array([0.86, 0.84, 0.95, 0.97, 1.10, 0.96, 0.98, 0.95, 0.97, 1.03, 1.18, 1.36])
_NOMBRE_A = ["Casa", "Grupo", "Taller", "Mercado", "Almacén", "Rincón", "Estudio", "Bazar", "Comercial", "Bodega"]
_NOMBRE_B = ["Abedul", "Brisa", "Cometa", "Duna", "Encino", "Faro", "Girasol", "Horizonte", "Ícaro", "Jade", "Kiwi", "Laguna"]


def _catalogos(azar):
    productos = []
    for familia, (prefijo, base, margen, crece, categorias) in FAMILIAS.items():
        n = 100
        for categoria, nombres in categorias.items():
            for nombre in nombres:
                for variante in ("Básico", "Plus", "Pro", "Mini"):
                    n += 1
                    factor = {"Básico": 1.0, "Plus": 1.45, "Pro": 2.1, "Mini": 0.6}[variante] * azar.uniform(0.7, 1.4)
                    productos.append((f"{prefijo}-{n}", f"{nombre} {variante}", familia, nombre, categoria, round(base * factor, 0),
                                      float(np.clip(margen + azar.normal(0, 0.04), 0.15, 0.7)), crece + azar.normal(0, 0.05),
                                      azar.pareto(2.2) + 0.2, bool(azar.random() < 0.12), bool(azar.random() < 0.08)))
    productos = pd.DataFrame(productos, columns=["sku", "producto", "familia", "subfamilia", "categoria_web", "precio", "margen",
                                                 "crece", "peso", "novedad", "edicion_especial"])
    clientes, n = [], 1000
    for a in _NOMBRE_A:
        for b in _NOMBRE_B:
            n += 1
            canal = azar.choice(list(CANALES), p=list(CANALES.values()))
            nombre = f"{n} Franquicia {b} {a}" if canal == "Franquicias" else f"{n} {a} {b}"
            clientes.append((nombre, azar.choice(list(PAISES), p=[p[1] for p in PAISES.values()]), canal, azar.choice(list(REGIONES), p=list(REGIONES.values())),
                             azar.choice(GIROS), azar.pareto(2.6) + 0.35, bool(azar.random() < 0.3)))
    return productos, pd.DataFrame(clientes, columns=["cliente", "pais", "canal", "region", "giro", "peso", "mayoreo"])


def generar(ruta=RUTA):
    azar = np.random.default_rng(SEMILLA)
    productos, clientes = _catalogos(azar)
    dias = pd.date_range(DESDE, HASTA)
    peso_dia = ESTACION[dias.month.to_numpy() - 1] * np.where(dias.dayofweek.to_numpy() >= 5, 1.25, 0.95) * (1 + 0.09 * (dias.year.to_numpy() - DESDE.year))
    dia = azar.choice(len(dias), RENGLONES, p=peso_dia / peso_dia.sum())
    anios = (dia / 365.25)
    # cada familia crece a su ritmo: se reparte la venta con el peso del producto ajustado por año
    prod = np.empty(RENGLONES, dtype=int)
    for a in range(4):
        filas = np.flatnonzero(anios.astype(int) == a)
        w = productos["peso"].to_numpy() * (1 + productos["crece"].to_numpy()) ** a
        prod[filas] = azar.choice(len(productos), len(filas), p=w / w.sum())
    cli = azar.choice(len(clientes), RENGLONES, p=(clientes["peso"] / clientes["peso"].sum()).to_numpy())
    p, c = productos.iloc[prod].reset_index(drop=True), clientes.iloc[cli].reset_index(drop=True)
    cantidad = azar.integers(1, 7, RENGLONES) * np.where(c["mayoreo"], 3, 1)
    cantidad = np.where(azar.random(RENGLONES) < 0.015, -1, cantidad)                       # devoluciones
    precio = p["precio"] * (1.045 ** anios) * azar.uniform(0.86, 1.04, RENGLONES)            # inflación y descuentos
    venta_mxn = precio * cantidad
    margen = p["margen"] + 0.006 * anios + azar.normal(0, 0.02, RENGLONES)

    # tipos de cambio ficticios: camino aleatorio suave alrededor del valor base
    tc = []
    for moneda, base in [(v[0], v[2]) for v in PAISES.values()] + [("USD", 0.055)]:
        ruido = np.zeros(len(dias)) if moneda == "MXN" else np.cumsum(azar.normal(0, 0.0025, len(dias)))
        tc.append(pd.DataFrame({"fecha": dias, "moneda": moneda, "mxn": 1 / (base * np.exp(ruido - ruido.mean()))}))   # pesos por unidad
    tc = pd.concat(tc, ignore_index=True)

    ventas = pd.DataFrame({          # DuckDB lo lee por nombre en el SQL de abajo
        "fecha": dias[dia], "pais": c["pais"], "moneda": c["pais"].map({k: v[0] for k, v in PAISES.items()}), "canal": c["canal"],
        "region": c["region"], "giro": c["giro"], "cliente": c["cliente"], "mayoreo": c["mayoreo"], "familia": p["familia"],
        "subfamilia": p["subfamilia"], "categoria_web": p["categoria_web"], "sku": p["sku"] + " " + p["producto"], "novedad": p["novedad"],
        "edicion_especial": p["edicion_especial"], "cantidad": cantidad, "venta_mxn": venta_mxn, "costo_mxn": venta_mxn * (1 - margen)})

    temporal = Path(f"{ruta}.{os.getpid()}.tmp")
    temporal.unlink(missing_ok=True)
    with duckdb.connect() as con:
        # formato compatible con el DuckDB que corre en el navegador
        con.execute(f"ATTACH '{temporal.as_posix()}' AS demo (STORAGE_VERSION 'v1.0.0')")
        con.execute("CREATE TABLE demo.tc AS SELECT CAST(fecha AS DATE) AS fecha, moneda, mxn FROM tc")
        con.execute("""CREATE TABLE demo.ventas AS
            SELECT CAST(v.fecha AS DATE) AS fecha, year(v.fecha) AS anio, quarter(v.fecha) AS trimestre, month(v.fecha) AS mes,
                   v.* EXCLUDE (fecha, cantidad, venta_mxn, costo_mxn), CAST(cantidad AS DOUBLE) AS cantidad,
                   venta_mxn / l.mxn AS venta, costo_mxn / l.mxn AS costo, l.mxn AS tc_mxn, l.mxn / u.mxn AS tc_usd
            FROM ventas v JOIN tc l ON l.fecha = v.fecha AND l.moneda = v.moneda JOIN tc u ON u.fecha = v.fecha AND u.moneda = 'USD'
            ORDER BY v.fecha""")
    os.replace(temporal, ruta)
    return ruta


if __name__ == "__main__":
    print(generar())
