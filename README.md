# Sell In

Tablero interactivo de ventas a canales y clientes, hecho con Dash, Plotly y DuckDB.

**[Abrir la aplicación](https://lunajesusalfonso-gif.github.io/sell-in/)**. No hay que instalar nada: Python corre dentro del navegador. El tablero aparece en unos segundos y los filtros se activan cuando desaparece el aviso de carga.

![Página principal](capturas/inicio.png)

> **Todos los datos son ficticios.** La "Empresa ABC", sus productos, clientes, franquiciatarios, importes y tipos de cambio salen de un generador con semilla fija ([datos/generar.py](datos/generar.py)).

## Qué incluye

- **Sell In:** venta, costo, utilidad y margen contra el periodo anterior, evolución mensual, canales, extremos y tabla dinámica.
- **Comparativo:** dos periodos libres frente a frente, con ranking, variaciones y detalle.
- **Filtros cruzados:** un clic en una barra, punto o celda filtra todo el tablero.
- Tres divisas, tema claro y oscuro, versión móvil y paleta de comandos (`Ctrl K`).

![Evolución](capturas/evolucion.png)

## Decisiones de diseño

- Cada gráfica dice su hallazgo junto al título.
- Año actual en color sólido y anterior en gris; nunca dos escalas en la misma gráfica.
- El mes que no ha cerrado se marca con línea punteada y su día de corte.
- Verde y rojo solo para variaciones, siempre con flecha y signo. Que suba el costo se marca en rojo.

## Correr en tu equipo

```bash
python -m venv .venv
.venv\Scripts\activate        # en macOS o Linux: source .venv/bin/activate
pip install -r requirements.txt
python app.py
```

Abre <http://127.0.0.1:8050>. La base ficticia se genera sola la primera vez.

## Actualizar la versión web

GitHub Pages sirve la carpeta `docs/`. Después de cambiar el código, reconstrúyela:

```bash
pip install playwright && playwright install chromium
python web/construir.py
```

`construir.py` guarda las respuestas iniciales para pintar de inmediato; lo demás lo calcula Python con [Pyodide](https://pyodide.org) en un Web Worker.

## Estructura

| Carpeta | Contenido |
|---|---|
| `datos/` | Generador de la base, consultas y métricas |
| `componentes/` | Gráficas, tablas, filtros y tema |
| `paginas/` | Sell In, Comparativo y Glosario |
| `assets/` | Estilos e interacción |
| `web/` | Construcción de la versión para el navegador |
| `docs/` | Sitio publicado (generado) |
