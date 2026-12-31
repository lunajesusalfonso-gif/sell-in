/* =============================================================================
   Motor de interacción (sin dependencias)
   1. Pulso: la venta de los últimos 24 meses como forma de onda luminosa en <canvas id="pulso-onda">
      (se dibuja de izquierda a derecha al llegar los datos, con ecos, una chispa que recorre la señal,
      el último punto latiendo y lectura al pasar el cursor). Datos: callback "pulso-datos" -> window.senal.pulso().
   2. Cifras que cuentan hasta su valor (.cuenta y celdas .kpi-valor) cada vez que cambian.
   3. Luz que sigue al cursor (.luz) e inclinación 3D (.inclina).
   4. Revelado orquestado de secciones, dock con lupa y sección activa, cajón de filtros (Esc / velo).
   5. Paleta de comandos (Ctrl/⌘ K): secciones, páginas y acciones.
   Todo respeta prefers-reduced-motion. Nunca reescribe nodos que maneja React (las cifras animan un nodo
   temporal y al final devuelven el original).
   ========================================================================== */
(function () {
  "use strict";
  var reducido = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  var finoPuntero = window.matchMedia && window.matchMedia("(pointer: fine)").matches;
  if (/Mac|iPhone|iPad/.test(navigator.platform || navigator.userAgent)) document.documentElement.classList.add("mac");

  function css(nombre) { return getComputedStyle(document.documentElement).getPropertyValue(nombre).trim(); }
  function alfa(hex, a) {
    var h = (hex || "#A78BFA").replace("#", "");
    if (h.length === 3) h = h.split("").map(function (c) { return c + c; }).join("");
    var n = parseInt(h.slice(0, 6), 16);
    return "rgba(" + ((n >> 16) & 255) + "," + ((n >> 8) & 255) + "," + (n & 255) + "," + a + ")";
  }

  // ---------------------------------------------------------------------------
  // Acciones: data-destino (ir a una sección) y data-accion (filtros, tema, paleta, limpiar)
  // ---------------------------------------------------------------------------
  var abridorCajon = null;
  function ir(id) {
    var el = document.getElementById(id);
    if (el) el.scrollIntoView({ behavior: reducido ? "auto" : "smooth", block: "start" });
  }
  function cajonAbierto() {
    var app = document.getElementById("app-raiz");
    return !!(app && document.querySelector(".cajon") && !app.classList.contains("filtros-ocultos"));
  }
  function accion(a, origen) {
    if (a === "filtros") {
      var abierto = cajonAbierto();
      var b = document.getElementById("btn-filtros");
      if (b) b.click();
      if (!abierto) {
        abridorCajon = origen || document.activeElement;
        setTimeout(function () { var f = document.querySelector(".cajon .filtro-boton"); if (f) f.focus(); }, 120);
      } else if (abridorCajon && abridorCajon.focus) {
        setTimeout(function () { abridorCajon.focus(); abridorCajon = null; }, 60);
      }
    } else if (a === "tema") {
      var t = document.getElementById("btn-modo"); if (t) t.click();
    } else if (a === "paleta") {
      alternarPaleta();
    } else if (a === "limpiar") {
      var l = document.querySelector(".chip-limpiar"); if (l) l.click();
    }
  }
  document.addEventListener("click", function (e) {
    if (!e.target.closest) return;
    var d = e.target.closest("[data-destino]");
    if (d) { e.preventDefault(); ir(d.getAttribute("data-destino")); return; }
    var a = e.target.closest("[data-accion]");
    if (a) { e.preventDefault(); accion(a.getAttribute("data-accion"), a); }
  });
  document.addEventListener("keydown", function (e) {
    if ((e.ctrlKey || e.metaKey) && (e.key === "k" || e.key === "K")) { e.preventDefault(); alternarPaleta(); return; }
    if (e.key === "Escape" && !paleta && cajonAbierto() && !document.querySelector("details.filtro[open], details.ayuda-pop[open]")) { accion("filtros"); }
  });

  // ---------------------------------------------------------------------------
  // Paleta de comandos
  // ---------------------------------------------------------------------------
  var paleta = null;
  function sinAcentos(t) { return (t || "").toLowerCase().normalize("NFD").replace(/[̀-ͯ]/g, ""); }
  function opciones() {
    var o = [];
    document.querySelectorAll(".dock [data-destino]").forEach(function (b) {
      var id = b.getAttribute("data-destino"), et = (b.querySelector(".dock-etiqueta") || b).textContent;
      o.push({ grupo: "Ir a", texto: et, hacer: function () { ir(id); } });
    });
    document.querySelectorAll(".pestanas a").forEach(function (a) {
      o.push({ grupo: "Páginas", texto: "Abrir " + a.textContent, hacer: function () { a.click(); } });
    });
    var bf = document.getElementById("btn-filtros");
    if (document.querySelector(".cajon") || (bf && bf.offsetParent !== null)) {
      o.push({ grupo: "Acciones", texto: cajonAbierto() ? "Cerrar filtros" : "Abrir filtros", hacer: function () { accion("filtros"); } });
    }
    if (document.querySelector(".chip-limpiar")) o.push({ grupo: "Acciones", texto: "Limpiar filtros", hacer: function () { accion("limpiar"); } });
    o.push({ grupo: "Acciones", texto: document.documentElement.classList.contains("noche") ? "Cambiar a tema claro" : "Cambiar a tema oscuro",
             hacer: function () { accion("tema"); } });
    return o;
  }
  function alternarPaleta() { if (paleta) cerrarPaleta(); else abrirPaleta(); }
  function abrirPaleta() {
    var previo = document.activeElement, todas = opciones(), items = [], activo = 0;
    paleta = document.createElement("div");
    paleta.className = "paleta";
    paleta.setAttribute("role", "dialog");
    paleta.setAttribute("aria-modal", "true");
    paleta.setAttribute("aria-label", "Buscar o ir a");
    paleta.innerHTML = '<div class="paleta-caja"><input class="paleta-entrada" type="text" autocomplete="off" spellcheck="false" ' +
      'placeholder="Escribe una sección o una acción…" aria-label="Buscar una sección o una acción" aria-controls="paleta-lista">' +
      '<ul class="paleta-lista" id="paleta-lista" role="listbox"></ul>' +
      '<p class="paleta-pie"><kbd>↑</kbd><kbd>↓</kbd> moverte <kbd>Enter</kbd> abrir <kbd>Esc</kbd> cerrar</p></div>';
    document.body.appendChild(paleta);
    var entrada = paleta.querySelector("input"), lista = paleta.querySelector("ul");
    function marcar() {
      lista.querySelectorAll(".paleta-item").forEach(function (li) {
        var on = +li.getAttribute("data-i") === activo;
        li.classList.toggle("activo", on);
        li.setAttribute("aria-selected", on ? "true" : "false");
        if (on) { entrada.setAttribute("aria-activedescendant", li.id); li.scrollIntoView({ block: "nearest" }); }
      });
    }
    function pintar() {
      var t = sinAcentos(entrada.value);
      items = todas.filter(function (o) { return sinAcentos(o.texto + " " + o.grupo).indexOf(t) >= 0; });
      activo = Math.min(activo, Math.max(items.length - 1, 0));
      lista.innerHTML = "";
      if (!items.length) {
        lista.innerHTML = '<li class="paleta-vacio">Nada coincide. Prueba con “filtros”, “tema” o el nombre de una sección.</li>';
        return;
      }
      var grupo = null;
      items.forEach(function (o, i) {
        if (o.grupo !== grupo) {
          grupo = o.grupo;
          var g = document.createElement("li");
          g.className = "paleta-grupo"; g.setAttribute("role", "presentation"); g.textContent = grupo;
          lista.appendChild(g);
        }
        var li = document.createElement("li");
        li.className = "paleta-item"; li.id = "paleta-op-" + i; li.setAttribute("role", "option"); li.setAttribute("data-i", i);
        li.textContent = o.texto;
        li.addEventListener("mousemove", function () { if (activo !== i) { activo = i; marcar(); } });
        li.addEventListener("click", function () { elegir(i); });
        lista.appendChild(li);
      });
      marcar();
    }
    function elegir(i) { var o = items[i]; cerrarPaleta(true); if (o) setTimeout(o.hacer, 40); }
    entrada.addEventListener("input", function () { activo = 0; pintar(); });
    entrada.addEventListener("keydown", function (e) {
      if (e.key === "ArrowDown") { activo = Math.min(activo + 1, items.length - 1); marcar(); e.preventDefault(); }
      else if (e.key === "ArrowUp") { activo = Math.max(activo - 1, 0); marcar(); e.preventDefault(); }
      else if (e.key === "Enter") { elegir(activo); e.preventDefault(); }
      else if (e.key === "Escape") { cerrarPaleta(); e.preventDefault(); e.stopPropagation(); }
      else if (e.key === "Tab") { e.preventDefault(); }
    });
    paleta.addEventListener("mousedown", function (e) { if (e.target === paleta) cerrarPaleta(); });
    paleta._previo = previo;
    pintar();
    requestAnimationFrame(function () { if (paleta) { paleta.classList.add("abierta"); entrada.focus(); } });
  }
  function cerrarPaleta(sinFoco) {
    if (!paleta) return;
    var p = paleta, previo = p._previo;
    paleta = null;
    p.classList.remove("abierta");
    setTimeout(function () { p.remove(); }, reducido ? 0 : 200);
    if (!sinFoco && previo && previo.focus) previo.focus();
  }

  // ---------------------------------------------------------------------------
  // Cifras que cuentan
  // ---------------------------------------------------------------------------
  var NUM = /-?\d[\d,]*(?:\.\d+)?/;
  var ultimos = {};
  function clave(el) {
    if (el.getAttribute("data-clave")) return el.getAttribute("data-clave");
    var p = el.closest("[id]");
    return (p ? p.id : "x") + ":" + Array.prototype.indexOf.call(el.parentNode.children, el);
  }
  function contar(el) {
    if (el._contando) return;
    var nodo = el.firstChild;
    if (!nodo || nodo.nodeType !== 3 || el.childNodes.length !== 1) return;
    var texto = nodo.nodeValue;
    if (el._visto === texto) return;
    el._visto = texto;
    var m = texto.match(NUM), k = clave(el);
    if (!m) { ultimos[k] = null; return; }
    var fin = parseFloat(m[0].replace(/,/g, "")), dec = (m[0].split(".")[1] || "").length;
    var ini = ultimos[k];
    ultimos[k] = fin;
    if (reducido) return;
    if (ini === undefined || ini === null) ini = fin * 0.62;
    if (ini === fin) return;
    var pre = texto.slice(0, m.index), post = texto.slice(m.index + m[0].length), t0 = performance.now(), dur = 1200;
    var temp = document.createTextNode(texto);
    el.replaceChild(temp, nodo);
    el._contando = true;
    el.classList.add("contando");
    function fmt(v) { return v.toLocaleString("en-US", { minimumFractionDigits: dec, maximumFractionDigits: dec }); }
    function paso(t) {
      var p = Math.min(1, (t - t0) / dur), e = p >= 1 ? 1 : 1 - Math.pow(2, -10 * p);
      temp.nodeValue = pre + fmt(ini + (fin - ini) * e) + post;
      if (p < 1) { requestAnimationFrame(paso); return; }
      if (temp.parentNode === el) el.replaceChild(nodo, temp);   // devuelve el nodo de React (con su valor vigente)
      el._contando = false;
      el._visto = nodo.nodeValue;
      el.classList.remove("contando");
    }
    requestAnimationFrame(paso);
  }

  // ---------------------------------------------------------------------------
  // Luz que sigue al cursor + inclinación 3D
  // ---------------------------------------------------------------------------
  if (finoPuntero) {
    document.addEventListener("pointermove", function (e) {
      var c = e.target.closest && e.target.closest(".luz");
      if (!c) return;
      var r = c.getBoundingClientRect();
      c.style.setProperty("--mx", (e.clientX - r.left).toFixed(0) + "px");
      c.style.setProperty("--my", (e.clientY - r.top).toFixed(0) + "px");
      if (!reducido && c.classList.contains("inclina")) {
        var px = (e.clientX - r.left) / r.width - 0.5, py = (e.clientY - r.top) / r.height - 0.5;
        c.style.setProperty("--rx", (-py * 7).toFixed(2) + "deg");
        c.style.setProperty("--ry", (px * 9).toFixed(2) + "deg");
      }
    }, { passive: true });
    document.addEventListener("pointerout", function (e) {
      var c = e.target.closest && e.target.closest(".inclina");
      if (c && !c.contains(e.relatedTarget)) { c.style.setProperty("--rx", "0deg"); c.style.setProperty("--ry", "0deg"); }
    });
  }

  // ---------------------------------------------------------------------------
  // Revelado de secciones, sección activa del dock y lupa del dock
  // ---------------------------------------------------------------------------
  var revelador = ("IntersectionObserver" in window) ? new IntersectionObserver(function (es) {
    es.forEach(function (e) {
      if (!e.isIntersecting) return;
      var s = e.target;
      s.classList.add("a-la-vista");
      revelador.unobserve(s);
      setTimeout(function () { s.classList.add("asentada"); }, 1500);
    });
  }, { rootMargin: "0px 0px -8% 0px", threshold: 0.06 }) : null;

  var espia = ("IntersectionObserver" in window) ? new IntersectionObserver(function (es) {
    es.forEach(function (e) {
      if (!e.isIntersecting) return;
      document.querySelectorAll(".dock [data-destino]").forEach(function (b) {
        var on = b.getAttribute("data-destino") === e.target.id;
        b.classList.toggle("activo", on);
        if (on) b.setAttribute("aria-current", "true"); else b.removeAttribute("aria-current");
      });
    });
  }, { rootMargin: "-40% 0px -55% 0px" }) : null;

  function lupa(dock) {
    if (dock._lupa || !finoPuntero || reducido) return;
    dock._lupa = true;
    var items = function () { return dock.querySelectorAll(".dock-item"); };
    dock.addEventListener("pointermove", function (e) {
      items().forEach(function (it) {
        var r = it.getBoundingClientRect(), d = Math.abs(e.clientX - (r.left + r.width / 2));
        it.style.setProperty("--s", (1 + 0.5 * Math.max(0, 1 - d / 120)).toFixed(3));
      });
    });
    dock.addEventListener("pointerleave", function () { items().forEach(function (it) { it.style.setProperty("--s", "1"); }); });
  }

  function preparar() {
    document.documentElement.classList.add("senal-listo");
    document.querySelectorAll(".revelar:not([data-obs])").forEach(function (s) {
      s.setAttribute("data-obs", "1");
      s.querySelectorAll(".seccion-rejilla > *").forEach(function (h, i) { h.style.setProperty("--i", i); });
      if (revelador && !reducido) revelador.observe(s); else s.classList.add("a-la-vista", "asentada");
      if (espia && s.id) espia.observe(s);
    });
    var heroe = document.getElementById("pulso");
    if (heroe && !heroe._espiado && espia) { heroe._espiado = true; espia.observe(heroe); }
    var dock = document.querySelector(".dock");
    if (dock) lupa(dock);
    document.querySelectorAll(".cuenta, .kpi-celda.kpi-valor").forEach(contar);
    if (document.getElementById("pulso-onda")) asegurar();
  }
  var pendiente = 0;
  new MutationObserver(function () {
    if (pendiente) return;
    pendiente = requestAnimationFrame(function () { pendiente = 0; preparar(); });
  }).observe(document.documentElement, { childList: true, subtree: true, characterData: true });

  // ---------------------------------------------------------------------------
  // Pulso: forma de onda en canvas
  // ---------------------------------------------------------------------------
  var P = { datos: null, t0: 0, prog: 0, raf: 0, visible: true, hover: -1, onda: null, ctx: null, w: 0, h: 0, dpr: 1, k: null };
  function colores() {
    return { s: css("--senal") || "#A78BFA", s2: css("--senal-2") || "#DCD1FF", t: css("--texto-suave") || "#A9A3BD",
             f: css("--texto") || "#F1EEFA", sup: css("--superficie-solida") || "#171326", g: css("--texto") || "#F1EEFA",
             fuente: css("--fuente-ui") || "sans-serif" };
  }
  new MutationObserver(function () { P.k = colores(); if (reducido) dibujar(performance.now()); })
    .observe(document.documentElement, { attributes: true, attributeFilter: ["class"] });

  window.senal = {
    pulso: function (d) {
      P.datos = d && d.valores && d.valores.length ? d : null;
      P.t0 = performance.now();
      P.prog = reducido ? 1 : 0;
      asegurar();
    }
  };

  function asegurar() {
    var c = document.getElementById("pulso-onda");
    if (!c) return;
    if (c !== P.onda) {
      P.onda = c;
      P.ctx = c.getContext("2d");
      medir();
      if (window.ResizeObserver) new ResizeObserver(medir).observe(c);
      var zona = c.parentElement;
      zona.addEventListener("pointermove", sobre);
      zona.addEventListener("pointerleave", function () { P.hover = -1; if (reducido) dibujar(performance.now()); });
      if ("IntersectionObserver" in window) {
        new IntersectionObserver(function (es) { P.visible = es[0].isIntersecting; if (P.visible) arrancar(); }).observe(c);
      }
    }
    P.k = colores();
    arrancar();
  }
  function medir() {
    var c = P.onda;
    if (!c) return;
    var r = c.getBoundingClientRect();
    P.dpr = Math.min(window.devicePixelRatio || 1, 2);
    P.w = r.width; P.h = r.height;
    c.width = Math.max(1, Math.round(r.width * P.dpr));
    c.height = Math.max(1, Math.round(r.height * P.dpr));
    dibujar(performance.now());
  }
  function arrancar() { if (!P.raf) P.raf = requestAnimationFrame(cuadro); }
  function cuadro(t) {
    P.raf = 0;
    if (!P.onda || !document.body.contains(P.onda)) { P.onda = null; return; }
    dibujar(t);
    if (!reducido && P.visible && !document.hidden) P.raf = requestAnimationFrame(cuadro);
  }
  document.addEventListener("visibilitychange", function () { if (!document.hidden) arrancar(); });

  function geometria() {
    var v = P.datos.valores, n = v.length, ancho = P.w < 640;
    var izq = ancho ? 20 : Math.max(32, P.w * 0.05), der = ancho ? 20 : Math.max(40, P.w * 0.06);
    var arriba = ancho ? P.h - 200 : P.h * 0.44, abajo = ancho ? P.h - 52 : P.h * 0.84;
    var min = Math.min.apply(null, v), max = Math.max.apply(null, v);
    if (max === min) { max += Math.abs(max) * 0.1 + 1; }
    var bajo = min - (max - min) * 0.18;
    return v.map(function (x, i) {
      return { x: izq + (n === 1 ? 0.5 : i / (n - 1)) * (P.w - izq - der), y: abajo - (x - bajo) / (max - bajo) * (abajo - arriba) };
    });
  }
  function camino(ctx, ps, desplaza) {
    var off = desplaza || function () { return 0; };
    ctx.beginPath();
    ctx.moveTo(ps[0].x, ps[0].y + off(0));
    for (var i = 0; i < ps.length - 1; i++) {
      var p0 = ps[i - 1] || ps[i], p1 = ps[i], p2 = ps[i + 1], p3 = ps[i + 2] || p2;
      var o1 = off(i), o2 = off(i + 1);
      ctx.bezierCurveTo(p1.x + (p2.x - p0.x) / 6, p1.y + o1 + (p2.y - p0.y) / 6,
                        p2.x - (p3.x - p1.x) / 6, p2.y + o2 - (p3.y - p1.y) / 6, p2.x, p2.y + o2);
    }
  }
  function enCurva(ps, f) {
    var i = Math.max(0, Math.min(Math.floor(f), ps.length - 2)), s = f - i;
    var p0 = ps[i - 1] || ps[i], p1 = ps[i], p2 = ps[i + 1], p3 = ps[i + 2] || p2;
    function c(a, b, d, e) { return 0.5 * (2 * b + (-a + d) * s + (2 * a - 5 * b + 4 * d - e) * s * s + (-a + 3 * b - 3 * d + e) * s * s * s); }
    return { x: c(p0.x, p1.x, p2.x, p3.x), y: c(p0.y, p1.y, p2.y, p3.y) };
  }
  function sobre(e) {
    if (!P.datos || !P.onda) return;
    var r = P.onda.getBoundingClientRect(), x = e.clientX - r.left, y = e.clientY - r.top;
    if (y < (P.w < 640 ? P.h - 230 : P.h * 0.36)) { P.hover = -1; return; }
    var ps = geometria(), mejor = -1, dist = 1e9;
    ps.forEach(function (p, i) { var d = Math.abs(p.x - x); if (d < dist) { dist = d; mejor = i; } });
    P.hover = dist < 48 ? mejor : -1;
    if (reducido) dibujar(performance.now());
  }
  function etiqueta(ctx, x, y, texto, k, alinear) {
    ctx.font = "600 13px " + k.fuente;
    var w = ctx.measureText(texto).width + 20, h = 28, bx = alinear === "der" ? x - w : alinear === "centro" ? x - w / 2 : x;
    bx = Math.max(8, Math.min(P.w - w - 8, bx));
    ctx.fillStyle = alfa(k.sup, 0.92);
    ctx.strokeStyle = alfa(k.s, 0.45);
    ctx.lineWidth = 1;
    ctx.beginPath();
    if (ctx.roundRect) ctx.roundRect(bx, y - h, w, h, 10); else ctx.rect(bx, y - h, w, h);
    ctx.fill(); ctx.stroke();
    ctx.fillStyle = k.f;
    ctx.textAlign = "left"; ctx.textBaseline = "middle";
    ctx.fillText(texto, bx + 10, y - h / 2 + 1);
  }
  function dibujar(t) {
    var ctx = P.ctx, k = P.k || colores();
    if (!ctx || !P.w) return;
    ctx.setTransform(P.dpr, 0, 0, P.dpr, 0, 0);
    ctx.clearRect(0, 0, P.w, P.h);
    if (!P.datos) {             // sin datos todavía: una portadora tenue que respira
      ctx.beginPath();
      for (var x = 0; x <= P.w; x += 6) {
        var y = P.h * 0.7 + Math.sin(x / 60 + t / 700) * 10 * Math.sin(t / 1600);
        if (x === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
      }
      ctx.strokeStyle = alfa(k.s, 0.35); ctx.lineWidth = 1.5; ctx.stroke();
      return;
    }
    var d = P.datos, ps = geometria(), n = ps.length;
    if (!reducido) P.prog = Math.min(1, (t - P.t0) / 1800);
    var e = 1 - Math.pow(1 - P.prog, 3), xFin = ps[0].x + (ps[n - 1].x - ps[0].x) * e;
    var base = P.w < 640 ? P.h - 16 : P.h * 0.93, techo = P.w < 640 ? P.h - 230 : P.h * 0.36;

    // Retícula: cortes de año y meses
    ctx.save();
    ctx.font = "500 11px " + k.fuente; ctx.textAlign = "center"; ctx.textBaseline = "alphabetic";
    for (var i = 0; i < n; i++) {
      if (d.meses[i] === "Ene" && i > 0) {
        var xs = (ps[i].x + ps[i - 1].x) / 2;
        ctx.strokeStyle = alfa(k.g, 0.10); ctx.setLineDash([2, 5]); ctx.lineWidth = 1;
        ctx.beginPath(); ctx.moveTo(xs, techo); ctx.lineTo(xs, base - 34); ctx.stroke(); ctx.setLineDash([]);
        ctx.fillStyle = alfa(k.s, 0.95); ctx.textAlign = "left"; ctx.font = "700 12px " + k.fuente;
        ctx.fillText(String(d.anios[i]), xs + 6, base - 20);
        ctx.font = "500 11px " + k.fuente; ctx.textAlign = "center";
      }
      if (P.w > 640 || i % 3 === (n - 1) % 3) { ctx.fillStyle = alfa(k.t, i === P.hover ? 1 : 0.6); ctx.fillText(d.meses[i], ps[i].x, base); }
    }
    ctx.restore();

    ctx.save();
    ctx.beginPath(); ctx.rect(0, 0, xFin + 2, P.h); ctx.clip();
    // Área bajo la señal
    var fondo = ctx.createLinearGradient(0, P.h * 0.4, 0, P.h * 0.9);
    fondo.addColorStop(0, alfa(k.s, 0.26)); fondo.addColorStop(1, alfa(k.s, 0));
    camino(ctx, ps); ctx.lineTo(ps[n - 1].x, P.h * 0.9); ctx.lineTo(ps[0].x, P.h * 0.9); ctx.closePath();
    ctx.fillStyle = fondo; ctx.fill();
    // Ecos (la señal "vibra")
    if (!reducido) {
      for (var j = 1; j <= 3; j++) {
        (function (j) {
          var fase = t / 1000 * (0.5 + j * 0.18);
          camino(ctx, ps, function (q) { return Math.sin(q * 0.8 + fase + j * 1.7) * j * 3.4; });
        })(j);
        ctx.strokeStyle = alfa(k.s, 0.20 / j); ctx.lineWidth = 1.2; ctx.stroke();
      }
    }
    // Trazo principal con brillo
    var trazo = ctx.createLinearGradient(ps[0].x, 0, ps[n - 1].x, 0);
    trazo.addColorStop(0, alfa(k.s, 0.25)); trazo.addColorStop(0.55, k.s); trazo.addColorStop(1, k.s2);
    camino(ctx, ps);
    ctx.strokeStyle = trazo; ctx.lineWidth = 2.8; ctx.lineCap = "round";
    ctx.shadowColor = k.s; ctx.shadowBlur = 22; ctx.stroke();
    ctx.shadowBlur = 0;
    ctx.restore();

    // Punta del trazo mientras se dibuja
    if (P.prog < 1) {
      var punta = enCurva(ps, (n - 1) * e);
      ctx.fillStyle = k.s2; ctx.shadowColor = k.s; ctx.shadowBlur = 24;
      ctx.beginPath(); ctx.arc(punta.x, punta.y, 4, 0, Math.PI * 2); ctx.fill(); ctx.shadowBlur = 0;
      return;
    }
    // Chispa que recorre la señal (con estela)
    if (!reducido) {
      var u = ((t - P.t0) / 5200) % 1, cabeza = (n - 1) * u;
      for (var s = 14; s >= 0; s--) {
        var f = cabeza - s * 0.06;
        if (f < 0) continue;
        var p = enCurva(ps, f), a = (1 - s / 14);
        ctx.fillStyle = alfa(k.s2, a * 0.9);
        ctx.beginPath(); ctx.arc(p.x, p.y, 1 + a * 2.6, 0, Math.PI * 2); ctx.fill();
      }
      var ch = enCurva(ps, cabeza);
      ctx.shadowColor = k.s; ctx.shadowBlur = 26; ctx.fillStyle = "#FFFFFF";
      ctx.beginPath(); ctx.arc(ch.x, ch.y, 2.6, 0, Math.PI * 2); ctx.fill(); ctx.shadowBlur = 0;
    }
    // Último punto latiendo + su lectura
    var ult = ps[n - 1], fase2 = reducido ? 0.35 : ((t / 1500) % 1);
    ctx.strokeStyle = alfa(k.s, 1 - fase2); ctx.lineWidth = 2;
    ctx.beginPath(); ctx.arc(ult.x, ult.y, 6 + fase2 * 16, 0, Math.PI * 2); ctx.stroke();
    ctx.fillStyle = k.s2; ctx.shadowColor = k.s; ctx.shadowBlur = 18;
    ctx.beginPath(); ctx.arc(ult.x, ult.y, 5, 0, Math.PI * 2); ctx.fill(); ctx.shadowBlur = 0;
    if (P.hover < 0) etiqueta(ctx, ult.x - 14, ult.y - 18, d.meses[n - 1] + " " + d.anios[n - 1] + (d.parcial || "") + "   " + d.textos[n - 1], k, "der");

    // Lectura al pasar el cursor
    if (P.hover >= 0) {
      var ph = ps[P.hover];
      var linea = ctx.createLinearGradient(0, techo, 0, base - 16);
      linea.addColorStop(0, alfa(k.s, 0)); linea.addColorStop(0.5, alfa(k.s, 0.7)); linea.addColorStop(1, alfa(k.s, 0));
      ctx.strokeStyle = linea; ctx.lineWidth = 1;
      ctx.beginPath(); ctx.moveTo(ph.x, techo); ctx.lineTo(ph.x, base - 16); ctx.stroke();
      ctx.fillStyle = k.f; ctx.shadowColor = k.s; ctx.shadowBlur = 16;
      ctx.beginPath(); ctx.arc(ph.x, ph.y, 5.5, 0, Math.PI * 2); ctx.fill(); ctx.shadowBlur = 0;
      etiqueta(ctx, ph.x, ph.y - 16, d.meses[P.hover] + " " + d.anios[P.hover] + "   " + d.textos[P.hover], k,
               ph.x > P.w * 0.7 ? "der" : "centro");
    }
  }

  if (document.readyState !== "loading") preparar(); else document.addEventListener("DOMContentLoaded", preparar);
})();
