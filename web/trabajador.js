/* Python dentro del navegador: carga la App con Pyodide y responde los callbacks de Dash. */
const VERSION = "0.27.7";
importScripts(`https://cdn.jsdelivr.net/pyodide/v${VERSION}/full/pyodide.js`);
const avisar = (texto) => postMessage({ estado: texto });

async function preparar(base) {
  avisar("Descargando Python…");
  const bajar = (nombre) => fetch(base + nombre).then((r) => { if (!r.ok) throw new Error(nombre + ": " + r.status); return r.arrayBuffer(); });
  const [py, codigo, datos] = await Promise.all([loadPyodide(), bajar("codigo.zip"), bajar("demo.duckdb")]);
  avisar("Preparando los datos…");
  await py.loadPackage(["numpy", "pandas", "duckdb", "cachetools", "micropip"]);
  py.unpackArchive(codigo, "zip", { extractDir: "/home/pyodide/app" });
  py.FS.writeFile("/home/pyodide/app/datos/demo.duckdb", new Uint8Array(datos));
  py.globals.set("BASE", base);
  await py.runPythonAsync(`
import os, sys, micropip
await micropip.install(["dash==2.18.2", "plotly==5.24.1"])
os.environ["RUTA_BASE"] = BASE
sys.path.insert(0, "/home/pyodide/app")
from app import server
cliente = server.test_client()

def responder(cuerpo):
    r = cliente.post(BASE + "_dash-update-component", data=cuerpo.encode(), content_type="application/json")
    return [r.status_code, r.get_data(as_text=True)]
`);
  return py.globals.get("responder");
}

let responder = null;
onmessage = async ({ data }) => {
  if (data.base) {
    responder = preparar(data.base);
    responder.then(() => postMessage({ listo: true }), (e) => postMessage({ fallo: String(e) }));
    return;
  }
  try {
    const r = (await responder)(data.cuerpo);
    const [status, texto] = r.toJs();
    r.destroy();
    postMessage({ id: data.id, status, texto });
  } catch (e) {
    postMessage({ id: data.id, status: 500, texto: String(e) });
  }
};
