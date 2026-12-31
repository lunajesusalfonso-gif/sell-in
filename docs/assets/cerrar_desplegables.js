/* Filtros (details.filtro) y ayudas (details.ayuda-pop): uno abierto a la vez; un clic fuera o Escape lo cierra. */
(function () {
  var SELECTOR = "details.filtro[open], details.ayuda-pop[open]";

  function cerrarTodos(excepto) {
    document.querySelectorAll(SELECTOR).forEach(function (d) { if (d !== excepto) d.removeAttribute("open"); });
  }

  document.addEventListener("click", function (e) {
    cerrarTodos(e.target.closest ? e.target.closest("details.filtro, details.ayuda-pop") : null);
  }, true);

  document.addEventListener("toggle", function (e) {
    if (e.target.matches && e.target.matches(SELECTOR)) cerrarTodos(e.target);
  }, true);

  document.addEventListener("keydown", function (e) {
    var abierto = e.key === "Escape" && document.querySelector(SELECTOR);
    if (!abierto) return;
    abierto.removeAttribute("open");
    var boton = abierto.querySelector("summary");
    if (boton) boton.focus();
  });
})();
