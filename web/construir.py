"""Construye docs/: la App como sitio estático para GitHub Pages (Python corre en el navegador con Pyodide).

Uso:  pip install playwright && python web/construir.py
Levanta la App, recorre sus páginas en los dos temas y guarda los archivos servidos y las respuestas iniciales.
"""
import json
import os
import shutil
import sys
import threading
import zipfile
from pathlib import Path
from urllib.parse import urlparse

RAIZ = Path(__file__).resolve().parent.parent
DOCS, BASE, PUERTO = RAIZ / "docs", os.getenv("RUTA_BASE", "/sell-in/"), 8219
os.environ["RUTA_BASE"] = BASE
sys.path.insert(0, str(RAIZ))
os.chdir(RAIZ)

from playwright.sync_api import sync_playwright  # noqa: E402
from werkzeug.serving import make_server  # noqa: E402

from app import PAGINAS, server  # noqa: E402

ORIGEN = f"http://127.0.0.1:{PUERTO}"


def main():
    shutil.rmtree(DOCS, ignore_errors=True)
    DOCS.mkdir()
    servidor = make_server("127.0.0.1", PUERTO, server, threaded=True)
    threading.Thread(target=servidor.serve_forever, daemon=True).start()
    respuestas, vistas = {}, []

    with sync_playwright() as p:
        navegador = p.chromium.launch(channel=os.getenv("NAVEGADOR") or ("msedge" if os.name == "nt" else None))
        for tema in ("noche", "dia"):
            for ruta in PAGINAS:
                contexto = navegador.new_context(viewport={"width": 1440, "height": 900})
                contexto.add_init_script(f"localStorage.getItem('modo') || localStorage.setItem('modo', '\"{tema}\"')")
                pagina = contexto.new_page()
                pagina.on("response", vistas.append)
                pagina.goto(ORIGEN + BASE + ruta.strip("/"), wait_until="networkidle")
                pagina.wait_for_timeout(1500)
                for r in vistas:
                    camino = urlparse(r.url).path
                    if not r.url.startswith(ORIGEN) or r.status >= 400 and "favicon" in camino:
                        continue
                    if camino.endswith("_dash-update-component"):
                        respuestas[r.request.post_data] = [r.status, "" if r.status == 204 else r.text()]
                    elif "/_dash-component-suites/" in camino or "/assets/" in camino:
                        destino = DOCS / camino[len(BASE):]
                        destino.parent.mkdir(parents=True, exist_ok=True)
                        destino.write_bytes(r.body())
                vistas.clear()
                contexto.close()
        navegador.close()

    cliente = server.test_client()
    texto = lambda ruta: cliente.get(BASE + ruta).get_data(as_text=True)
    html = texto("").replace("<body>", f'<body><script src="{BASE}navegador.js" data-base="{BASE}"></script>')
    for ruta in PAGINAS:
        carpeta = DOCS / ruta.strip("/")
        carpeta.mkdir(exist_ok=True)
        (carpeta / "index.html").write_text(html, encoding="utf-8")
    datos = {"layout": texto("_dash-layout"), "dependencias": texto("_dash-dependencies"), "respuestas": respuestas}
    (DOCS / "inicio.json").write_text(json.dumps(datos, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    for nombre in ("navegador.js", "trabajador.js"):
        shutil.copy(RAIZ / "web" / nombre, DOCS)
    shutil.copy(RAIZ / "datos" / "demo.duckdb", DOCS)
    with zipfile.ZipFile(DOCS / "codigo.zip", "w", zipfile.ZIP_DEFLATED) as z:
        for f in [RAIZ / "app.py", *(RAIZ / "assets").glob("*"), *(a for c in ("componentes", "datos", "paginas") for a in (RAIZ / c).glob("*.py"))]:
            z.write(f, f.relative_to(RAIZ))
    (DOCS / ".nojekyll").touch()          # GitHub Pages omite las carpetas que empiezan con "_" sin este archivo
    servidor.shutdown()
    print(f"{len(respuestas)} respuestas iniciales, {sum(f.stat().st_size for f in DOCS.rglob('*') if f.is_file()) / 1e6:.1f} MB en {DOCS}")


if __name__ == "__main__":
    main()
