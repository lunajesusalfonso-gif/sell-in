/* Los menús de filtros y las ayudas se abren hacia la izquierda si no caben a la derecha
   (la rejilla de filtros es fluida y el último de cada fila queda pegado al borde). */
(function () {
  document.addEventListener("toggle", function (e) {
    var d = e.target;
    if (!d || !d.matches || !d.matches("details.filtro, details.ayuda-pop") || !d.open) return;
    var p = d.querySelector(".filtro-panel, .ayuda-cuerpo");
    if (!p) return;
    p.classList.remove("hacia-izq");
    var r = p.getBoundingClientRect();
    if (r.right > window.innerWidth - 8) p.classList.add("hacia-izq");
  }, true);
})();
