"""Conexión a la base ficticia (DuckDB, solo lectura) y caché de resultados."""
import sys
import threading
from concurrent.futures import ThreadPoolExecutor

import duckdb
import pandas as pd
from cachetools import LRUCache

from .generar import RUTA, generar

_candado, _cache, _base = threading.Lock(), LRUCache(maxsize=1024), {}


def _conexion():
    with _candado:
        if "con" not in _base:
            if not RUTA.exists():
                generar()
            _base["con"] = duckdb.connect(str(RUTA), read_only=True)
        return _base["con"].cursor()      # un cursor por consulta: DuckDB no comparte conexión entre hilos


def consultar(sql, params=None) -> pd.DataFrame:
    """Ejecuta SQL parametrizado ($nombre). Los datos no cambian, así que el resultado se guarda en memoria."""
    params = params or {}
    clave = (sql, tuple(sorted(params.items())))
    with _candado:
        if clave in _cache:
            return _cache[clave].copy()
    cursor = _conexion()
    try:
        df = cursor.execute(sql, params).df()
    finally:
        cursor.close()
    with _candado:
        _cache[clave] = df
    return df.copy()


def paralelo(*funciones):
    if sys.platform == "emscripten":          # en el navegador no hay hilos
        return [f() for f in funciones]
    with ThreadPoolExecutor(max_workers=len(funciones)) as grupo:
        return list(grupo.map(lambda f: f(), funciones))
