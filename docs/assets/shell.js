/* Callbacks de cliente del shell (sin viaje al servidor):
   - modo dia / noche: clase "noche" en <html> y en el contenedor .app (los tokens se redefinen en .noche);
   - boton unico Mostrar / Ocultar filtros: clase "filtros-ocultos" (la banda se oculta con CSS, sin desmontar).
   Dash sirve automaticamente todo .js de assets/. */
window.dash_clientside = Object.assign({}, window.dash_clientside, {
  pulso: {
    alternarModo: function (n, modo) {
      if (!n) return window.dash_clientside.no_update;
      return modo === "noche" ? "dia" : "noche";
    },

    alternarFiltros: function (n, visibles) {
      if (!n) return window.dash_clientside.no_update;
      var actual = (visibles === null || visibles === undefined) ? false : !!visibles;
      return !actual;
    },

    aplicarShell: function (modo, visibles) {
      var noche = modo === "noche";
      document.documentElement.classList.toggle("noche", noche);
      // Sin preferencia guardada: filtros visibles en desktop.
      var vis = (visibles === null || visibles === undefined) ? false : !!visibles;
      var destino = noche ? "Cambiar a modo día" : "Cambiar a modo noche";
      return [
        "app" + (noche ? " noche" : "") + (vis ? "" : " filtros-ocultos"),
        noche ? "Tema claro" : "Tema oscuro",
        noche ? "true" : "false",
        destino,
        destino,
        vis ? "Ocultar filtros" : "Mostrar filtros",
        vis ? "true" : "false"
      ];
    },

    marcarPestana: function (ruta) {
      // aria-current="page" en la pestaña activa (accesibilidad: no solo por color); dcc.Link no tiene esa prop.
      var limpia = function (r) { return (r || "/").replace(/\/+$/, "") || "/"; };
      var actual = limpia(ruta);
      setTimeout(function () {
        document.querySelectorAll(".pestanas a").forEach(function (a) {
          if (limpia(a.getAttribute("href")) === actual) { a.setAttribute("aria-current", "page"); }
          else { a.removeAttribute("aria-current"); }
        });
      }, 0);
      return actual;
    }
  }
});
