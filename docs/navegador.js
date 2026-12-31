/* Versión sin servidor (GitHub Pages). Dash pide el diseño y los callbacks por fetch: aquí se responden con
   1) las respuestas iniciales ya calculadas (inicio.json), para pintar de inmediato, y
   2) Python en un Web Worker (trabajador.js) para todo lo demás. */
(function () {
  var BASE = document.currentScript.getAttribute("data-base");
  var red = window.fetch.bind(window), pendientes = {}, turno = 0;
  var inicio = red(BASE + "inicio.json").then(function (r) { return r.json(); });
  var trabajador = new Worker(BASE + "trabajador.js");
  var aviso = document.createElement("div");
  aviso.className = "aviso-carga";
  aviso.setAttribute("role", "status");
  aviso.textContent = "Preparando la interacción…";
  document.addEventListener("DOMContentLoaded", function () { document.body.appendChild(aviso); });

  trabajador.onmessage = function (e) {
    var d = e.data;
    if (d.estado) aviso.textContent = d.estado;
    else if (d.listo) { aviso.remove(); document.documentElement.setAttribute("data-python", "listo"); }
    else if (d.fallo) { aviso.textContent = "No se pudo activar la interacción. Recarga la página."; console.error(d.fallo); }
    else { pendientes[d.id](d); delete pendientes[d.id]; }
  };
  trabajador.postMessage({ base: BASE });

  function json(texto, status) {
    return new Response(status === 204 ? null : texto, { status: status || 200, headers: { "Content-Type": "application/json" } });
  }
  window.fetch = function (recurso, opciones) {
    var ruta = String(recurso && recurso.url || recurso);
    if (ruta.indexOf("_dash-update-component") >= 0) {
      return inicio.then(function (datos) {
        var guardada = datos.respuestas[opciones.body];
        if (guardada) return json(guardada[1], guardada[0]);
        return new Promise(function (listo) {
          var id = ++turno;
          pendientes[id] = function (d) { listo(json(d.texto, d.status)); };
          trabajador.postMessage({ id: id, cuerpo: opciones.body });
        });
      });
    }
    if (ruta.indexOf("_dash-layout") >= 0) return inicio.then(function (d) { return json(d.layout); });
    if (ruta.indexOf("_dash-dependencies") >= 0) return inicio.then(function (d) { return json(d.dependencias); });
    return red(recurso, opciones);
  };
})();
