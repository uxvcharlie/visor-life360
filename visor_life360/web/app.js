// Visor Life360: la página. Habla solo con el servidor local (127.0.0.1),
// nunca con Life360 directamente: el token se queda en el servidor.

"use strict";

// Pasado este tiempo sin actualizar, la ubicación se marca como vieja (gris)
const VIEJO_MIN = 30;
// Cabeceras que el servidor exige en los POST (así otras páginas no pueden mandar nada)
const PROPIAS = { "content-type": "application/json", "x-visor-life360": "1" };
// Quick Notes: van al chat del círculo, en el idioma de la página (i18n.js)
const NOTAS = t("notas");
const OPCIONES_FICHA = { maxWidth: 340, minWidth: 330, className: "popup-ficha", autoPanPadding: [24, 24] };
// Si el sistema pide "reducir movimiento" (se consulta en cada uso, por si cambia)
const MOVIMIENTO_REDUCIDO = matchMedia("(prefers-reduced-motion: reduce)");

const $ = (id) => document.getElementById(id);
traducirPagina(); // los textos fijos de index.html, en el idioma elegido (i18n.js)

// --- Mapa -----------------------------------------------------------------

// Colores de estilos.css: el mapa usa los mismos, así cambian juntos
const token = (nombre) => getComputedStyle(document.documentElement).getPropertyValue(nombre).trim();
const COLOR = { tinta: token("--tinta"), marca: token("--marca"), marcaClara: token("--marca-clara"), dorado: token("--dorado") };

const mapa = L.map("mapa", { zoomControl: false, worldCopyJump: true }).setView([20, 0], 2);
// Leaflet trae los textos en inglés
L.control.zoom({ position: "topright", zoomInTitle: t("mapa.acercar"), zoomOutTitle: t("mapa.alejar") }).addTo(mapa);

// Ancho que tapa el panel flotante por la izquierda (0 en ventanas angostas, donde va abajo).
// Sirve para centrar a las personas en la parte del mapa que sí se ve.
function tapaPanel() {
  const panel = document.querySelector("aside");
  return getComputedStyle(panel).position === "fixed" ? panel.getBoundingClientRect().right : 0;
}
const margenFicha = () => L.point(tapaPanel() + 16, 24);
mapa.on("popupopen", (e) =>
  e.popup.getElement()?.querySelector(".leaflet-popup-close-button")?.setAttribute("aria-label", t("ficha.cerrar")));

// OpenStreetMap: gratis, sin clave y con detalle hasta el zoom 19 (calles con sentido, tiendas,
// iglesias, paradas…). El modo oscuro en índigo es un filtro CSS (estilos.css).
// El zoom se corta en 19, el último que OSM dibuja: más cerca, la imagen solo se estiraría.
L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
  maxNativeZoom: 19,
  maxZoom: 20,
  attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>',
}).addTo(mapa);

const capas = new Map(); // id de la persona -> {marca, radio, punto, m}
const capaLugares = L.layerGroup().addTo(mapa);
// Los nombres de los lugares van debajo de los marcadores (600): una gota nunca queda tapada
mapa.createPane("lugares").style.zIndex = 550;
const capaDistancias = L.layerGroup().addTo(mapa);
const capaAnclas = L.layerGroup().addTo(mapa); // guías finas cuando dos pines coinciden en el mismo punto

// --- Estado de la página --------------------------------------------------

let datos = null;
let circuloSel = vistaGuardada().circulo || null;
let yaEncuadre = false;
let ultimaVersion = null;
let versionWeb = null; // la de los archivos de esta página, para recargar si cambian
let activo = null;
let pendiente = null; // texto del mensaje mientras se confirma
let enviando = false;
let claveLugares = "";
let temporizadorAviso = null;
let pestana = "personas";
let fichaMasAbierta = false; // "Más datos" de la ficha: se recuerda al refrescar
let ultimoMensajeVisto = null; // para el punto de "hay mensajes nuevos"
let bajarChat = false;         // baja al final tras enviar un mensaje nuevo

// --- Utilidades -----------------------------------------------------------

// Escapa texto para meterlo en HTML (nombres, mensajes: nunca se confía en ellos)
function texto(s) {
  const d = document.createElement("div");
  d.textContent = s ?? "";
  return d.innerHTML;
}

// Un ícono del sprite de index.html; toma el color del texto (currentColor)
const icono = (nombre, clase = "") =>
  `<svg class="icono ${clase}" aria-hidden="true"><use href="#i-${nombre}"/></svg>`;

// "hace 2 min"; con corto = true, "2 min" (para espacios chicos)
function haceCuanto(ts, corto = false) {
  if (!ts) return t("hace.sinHora");
  const s = Math.max(0, Date.now() / 1000 - ts);
  if (s < 60) return t("hace.ahora");
  const pre = corto ? "corto" : "hace";
  if (s < 3600) return t(`${pre}.min`, { n: Math.round(s / 60) });
  if (s < 86400) return t(`${pre}.h`, { n: Math.round(s / 3600) });
  return t(`${pre}.d`, { n: Math.round(s / 86400) });
}

const haceCorto = (ts) => haceCuanto(ts, true);

const mesAnio = (ts) => new Date(ts * 1000).toLocaleDateString(IDIOMA, { month: "short", year: "numeric" });

const primerNombre = (nombre) => (nombre || "¿?").split(" ")[0];

function iniciales(nombre) {
  return nombre.split(/\s+/).map((p) => p[0] || "").join("").slice(0, 2).toUpperCase();
}

// Distancia en línea recta (fórmula del haversine), en km
function distanciaKm(a, b) {
  const rad = (g) => (g * Math.PI) / 180;
  const dLat = rad(b.lat - a.lat);
  const dLon = rad(b.lon - a.lon);
  const h = Math.sin(dLat / 2) ** 2 + Math.cos(rad(a.lat)) * Math.cos(rad(b.lat)) * Math.sin(dLon / 2) ** 2;
  return 2 * 6371 * Math.asin(Math.sqrt(h));
}

function distanciaTexto(km) {
  if (km < 1) return `${Math.round(km * 1000)} m`;
  return km < 10 ? `${km.toFixed(1)} km` : `${Math.round(km)} km`;
}

// Sin clase sale como botón; con clase, el enlace toma solo esa (segmento, enlace-accion…)
const enlace = (href, html, clase = "boton") =>
  `<a class="${clase}" href="${texto(href)}" target="_blank" rel="noopener noreferrer">${html}</a>`;

function avisar(msg, mal = false) {
  const t = $("aviso");
  clearTimeout(temporizadorAviso);
  t.classList.remove("saliendo");
  t.innerHTML = `${icono(mal ? "alerta" : "check")}<span>${texto(msg)}</span>`;
  t.classList.toggle("mal", mal);
  t.hidden = true;
  void t.offsetWidth; // reinicia la animación de entrada si ya había un aviso
  t.hidden = false;
  temporizadorAviso = setTimeout(() => {
    // Sale suave en 150 ms. Se espera con setTimeout y no con transitionend:
    // con "reducir movimiento" no hay transiciones y ese evento nunca llegaría.
    t.classList.add("saliendo");
    temporizadorAviso = setTimeout(() => {
      t.hidden = true;
      t.classList.remove("saliendo");
    }, 150);
  }, 4500);
}

// --- Qué está haciendo cada persona ---------------------------------------

// userActivity: Android usa in_vehicle/on_foot/...; iPhone, os_automotive/os_walking/...
// [ícono, clave del texto en i18n.js]
const ACTIVIDADES = {
  vehicle: ["carro", "act.carro"], in_vehicle: ["carro", "act.carro"], os_automotive: ["carro", "act.carro"], automotive: ["carro", "act.carro"],
  on_bicycle: ["bici", "act.bici"], cycling: ["bici", "act.bici"], os_biking: ["bici", "act.bici"],
  running: ["pasos", "act.corriendo"], os_running: ["pasos", "act.corriendo"],
  walking: ["pasos", "act.caminando"], on_foot: ["pasos", "act.caminando"], os_walking: ["pasos", "act.caminando"],
  still: ["pausa", "act.quieto"], os_stationary: ["pausa", "act.quieto"], stationary: ["pausa", "act.quieto"],
};

// Avisos que manda Life360 (en inglés) y la clave de su texto en i18n.js
const AVISOS = {
  "Location Services Off": "aviso.ubicacionApagada",
  "Location Permissions Off": "aviso.sinPermiso",
  "Background Location Off": "aviso.segundoPlano",
  "Low Power Mode": "aviso.ahorro",
  "Logged Out": "aviso.cerroSesion",
};

function movimiento(m) {
  if (!m.comparte || m.lat == null) return null;
  const kmh = m.velocidad != null && m.velocidad >= 0 ? Math.round(m.velocidad * 3.6) : null;
  const vel = kmh ? t("mov.velocidad", { kmh }) : "";
  if (m.manejando) return { icono: "carro", texto: t("mov.manejando") + vel, mueve: true };
  const act = ACTIVIDADES[m.actividad];
  if (act) return { icono: act[0], texto: t(act[1]) + vel, mueve: act[1] !== "act.quieto" };
  if (m.en_transito || (kmh && kmh >= 3)) return { icono: "flecha", texto: t("mov.enMovimiento") + vel, mueve: true };
  if (m.lugar && m.desde) {
    const txt = Date.now() / 1000 - m.desde < 60 ? t("mov.acabaDeLlegar", { lugar: m.lugar })
      : t("mov.enLugar", { lugar: m.lugar, hace: haceCuanto(m.desde), corto: haceCorto(m.desde) });
    return { icono: "casa", texto: txt, mueve: false };
  }
  if (kmh === 0) return { icono: "pausa", texto: t("act.quieto"), mueve: false };
  return null;
}

function avisos(m) {
  const lista = [];
  if (m.desconectado) lista.push(t("aviso.desconectado"));
  if (m.aviso) lista.push(AVISOS[m.aviso] ? t(AVISOS[m.aviso]) : m.aviso);
  if (circuloActual()?.bateria_baja?.includes(m.id)) lista.push(t("aviso.bateriaBaja"));
  return lista;
}

function lineaLugar(m) {
  if (!m.comparte) return t("lugar.noComparte");
  if (m.lat == null) return t("lugar.sinUbicacion");
  return m.lugar || m.direccion || `${m.lat.toFixed(5)}, ${m.lon.toFixed(5)}`;
}

const esVieja = (m) => !m.ts || (Date.now() / 1000 - m.ts) / 60 > VIEJO_MIN;
const tieneUbicacion = (m) => m.comparte && m.lat != null;

// --- Círculo actual -------------------------------------------------------

const circuloActual = () => datos?.circulos.find((c) => c.id === circuloSel);
const otrosDe = (circulo) => circulo.miembros.filter((m) => m.id !== datos.yo);
const yoEn = (circulo) => circulo?.miembros.find((m) => m.id === datos.yo);
// Life360 no tiene mensajes privados: lo que entra al chat le llega a todo el círculo.
// Para escribirle solo a alguien se usa el círculo donde están solo ustedes dos.
const circuloDeDos = (id) => datos.circulos.find((c) => {
  const otros = otrosDe(c);
  return otros.length === 1 && otros[0].id === id;
});

// Kilómetros entre tú y esa persona, o null si alguno no tiene ubicación
function kmDeTi(m) {
  const yo = yoEn(circuloActual());
  if (!yo || yo.id === m.id || !tieneUbicacion(yo) || !tieneUbicacion(m)) return null;
  return distanciaKm(yo, m);
}

// --- Piezas que se repiten ------------------------------------------------

function avatarHTML(m, clase = "") {
  const div = document.createElement("div");
  div.className = `avatar ${clase}` + (esVieja(m) ? " viejo" : "");
  if (m.avatar) div.style.backgroundImage = `url("${m.avatar}")`;
  else div.textContent = iniciales(m.nombre);
  return div.outerHTML;
}

// Medidor segmentado de 5 barras según la carga: verde, dorado (≤ 50 %) o rojo (≤ 20 %)
function bateriaHTML(m, sinNumero = false) {
  if (m.bateria == null) return "";
  const pct = Math.max(0, Math.min(100, Math.round(m.bateria)));
  const nivel = pct <= 20 ? " baja" : pct <= 50 ? " media" : "";
  const encendidas = pct === 0 ? 0 : Math.max(1, Math.round(pct / 20));
  const barras = Array.from({ length: 5 }, (_, i) => `<i${i < encendidas ? ' class="on"' : ""}></i>`).join("");
  return `<span class="dato bateria${nivel}" title="${t("lista.bateria", { pct })}"><span class="barra">${barras}</span>` +
    `${sinNumero ? "" : pct + "%"}${m.cargando && !sinNumero ? icono("rayo") : ""}</span>`;
}

// --- Tarjetas de la lista -------------------------------------------------

// Qué tan urgente es mirar a esta persona (arriba de la lista van las de más puntaje)
const puntaje = (m) => (avisos(m).length ? 3 : movimiento(m)?.mueve ? 2 : m.id === datos.yo ? 1 : 0);

// Los avisos van en su propio bloque, encima de la línea de datos, para que salten a la vista
function alertasFilaHTML(m) {
  const lista = avisos(m);
  if (!lista.length) return "";
  return `<div class="alertas-fila">` +
    lista.map((a) => `<span class="alerta">${icono("alerta")}<span>${texto(a)}</span></span>`).join("") +
    `</div>`;
}

// "15% de batería, cargando, con WiFi": una frase, no datos sueltos separados por puntos
function datosHTML(m) {
  const frase = [];
  if (m.bateria != null) frase.push(t("lista.bateriaFrase", { pct: Math.round(m.bateria) }));
  if (m.cargando) frase.push(t("lista.cargando"));
  if (m.wifi) frase.push(t("lista.wifiFrase"));
  if (!frase.length) return "";
  const nivel = m.bateria == null ? "" : m.bateria <= 20 ? " baja" : m.bateria <= 50 ? " media" : "";
  return `<span class="bateria${nivel}">${bateriaHTML(m, true).replace("dato bateria", "solo-barra")}${texto(frase.join(", "))}</span>`;
}

// Lo principal en una línea (qué hace o dónde está); si además se sabe el lugar, va debajo, apagado
function dondeHTML(m) {
  const mv = movimiento(m);
  const enLugar = mv && !mv.mueve && mv.icono === "casa"; // "En Casa desde hace 2 h" ya dice dónde
  if (!mv) return `<div class="donde">${icono("pin")}<span>${texto(lineaLugar(m))}</span></div>`;
  const principal = `<div class="donde${mv.mueve ? " mov" : ""}">${icono(mv.icono)}<span>${texto(mv.texto)}</span></div>`;
  return enLugar ? principal : principal + `<div class="aqui">${texto(lineaLugar(m))}</div>`;
}

function tarjeta(m) {
  const li = document.createElement("li");
  const mv = movimiento(m);
  const esYo = m.id === datos.yo;
  const km = kmDeTi(m);
  const estado = esVieja(m) ? " viejo" : mv?.mueve ? " mueve" : "";
  li.className = "persona" + estado + (avisos(m).length ? " atencion" : "") + (m.id === activo ? " activo" : "");
  li.dataset.id = m.id;
  const arriba = esYo ? `<span class="tu">${t("tu")}</span>` : km != null ? `<span class="distancia" title="${t("lista.distancia")}">${distanciaTexto(km)}</span>` : "";
  const hora = m.ts ? `<span class="hora${esVieja(m) ? " vieja" : ""}" title="${t("lista.ultima")}">${haceCuanto(m.ts)}</span>` : "";
  const boton = esYo ? "" :
    `<button type="button" class="boton-icono accion" data-escribir aria-label="${texto(t("lista.mensajeA", { nombre: primerNombre(m.nombre) }))}">${icono("chat")}</button>`;
  li.innerHTML =
    `<div class="avatar-caja">${avatarHTML(m)}</div>` +
    // El nombre es un botón que cubre toda la tarjeta: así se llega con Tab y se abre con Enter
    `<div class="persona-cuerpo"><button type="button" class="nombre abrir">${texto(m.nombre)}</button>` +
    `${dondeHTML(m)}${alertasFilaHTML(m)}<div class="datos">${datosHTML(m)}</div></div>` +
    `<div class="lado">${arriba}${hora}${boton}</div>`;
  li.onclick = (e) => {
    if (!e.target.closest("[data-escribir]")) return enfocar(m);
    escribirA(m.id);
  };
  return li;
}

// La lista: primero los que necesitan atención (con rótulo), luego los demás por cercanía
function filasDeLista(miembros) {
  if (!miembros.length) {
    const vacio = document.createElement("li");
    vacio.className = "estado-vacio";
    vacio.innerHTML = `<div class="estado-vacio-icono">${icono("gente")}</div>` +
      `<strong>${texto(t("lista.vaciaTitulo"))}</strong><p>${texto(t("lista.vaciaSub"))}</p>`;
    return [vacio];
  }
  const orden = [...miembros].sort((a, b) =>
    puntaje(b) - puntaje(a) || (kmDeTi(a) ?? Infinity) - (kmDeTi(b) ?? Infinity));
  const urgentes = orden.filter((m) => avisos(m).length);
  if (!urgentes.length || urgentes.length === orden.length) return orden.map(tarjeta);
  const rotulo = (txt, clase = "") => Object.assign(document.createElement("li"), { className: `grupo ${clase}`, textContent: txt });
  return [
    rotulo(t("lista.atencion", { n: urgentes.length }), "atencion"), ...urgentes.map(tarjeta),
    rotulo(t("lista.resto")), ...orden.filter((m) => !avisos(m).length).map(tarjeta),
  ];
}

// Mientras llega la primera respuesta de Life360
function esqueletos() {
  return Array.from({ length: 3 }, () =>
    `<li class="persona esqueleto" aria-hidden="true"><div class="avatar-caja"><div class="avatar"></div></div>` +
    `<div class="persona-cuerpo"><div class="barra-gris" style="width:60%"></div><div class="barra-gris" style="width:85%"></div>` +
    `<div class="barra-gris" style="width:40%"></div></div><span></span></li>`).join("");
}

// --- Ficha (al tocar el ícono, como la tarjeta de la app) -----------------

// "A 1.0 km de ti. Batería al 54%. Visto hace 2 min." (lo que estaba en tres casillas)
function resumenFicha(m) {
  const km = kmDeTi(m);
  const frases = [];
  if (m.id !== datos.yo && km != null) frases.push(texto(t("ficha.aKm", { km: distanciaTexto(km) })));
  if (m.bateria != null) {
    const pct = Math.round(m.bateria);
    const bat = t("ficha.bateriaFrase", { pct }) + (m.cargando ? t("ficha.cargando") : "") + ".";
    frases.push(pct <= 20 ? `<span class="rojo">${texto(bat)}</span>` : texto(bat));
  }
  if (m.ts) {
    const visto = texto(t("ficha.vistoFrase", { hace: haceCuanto(m.ts) }));
    frases.push(esVieja(m) ? `<span class="viejo">${visto}</span>` : visto);
  }
  return frases.length ? `<p class="ficha-resumen">${frases.join(" ")}</p>` : "";
}

function fichaHTML(m) {
  const mv = movimiento(m);
  const sub = mv ? `<p class="${mv.mueve ? "mov" : ""}">${icono(mv.icono)}${texto(mv.texto)}</p>` : `<p>${icono("pin")}${texto(lineaLugar(m))}</p>`;
  const admin = m.admin ? `<span class="etiqueta-admin">Admin</span>` : "";

  const alertas = avisos(m).map((a) => `<div class="ficha-alerta">${icono("alerta")}<span>${texto(a)}</span></div>`).join("");
  const ubicacionCaja = `<div class="ficha-ubicacion-caja"><div class="ficha-lugar">${icono("pin")}<div><strong>${texto(lineaLugar(m))}</strong>` +
    (m.lugar && m.direccion ? `<span>${texto(m.direccion)}</span>` : "") + `</div></div>${viajeHTML(m)}</div>`;

  const masFilas = [];
  const fila = (nombreIcono, html) => masFilas.push(`<li>${icono(nombreIcono)}<span>${html}</span></li>`);
  if (m.telefono) fila("telefono", texto(m.telefono));
  if (m.correo) fila("correo", texto(m.correo));
  if (m.cuenta_desde) fila("usuario", texto(t("ficha.desdeLife360", { fecha: mesAnio(m.cuenta_desde) })));
  fila("wifi", t(m.wifi ? "lista.conWifi" : "ficha.sinWifi"));
  fila("mira", m.precision ? t("ficha.precision", { m: Math.round(m.precision) }) : t("ficha.precisionNo"));
  fila("pin", `<code>${m.lat.toFixed(6)}, ${m.lon.toFixed(6)}</code>`);
  const mas = `<details class="ficha-mas"${fichaMasAbierta ? " open" : ""}><summary>${t("ficha.mas")}${icono("abajo")}</summary>` +
    `<ul class="ficha-lista">${masFilas.join("")}</ul></details>`;

  const { ruta, contacto, principal } = botonesFicha(m);
  return `<div class="ficha">` +
    `<div class="ficha-cabeza${esVieja(m) ? " viejo" : mv?.mueve ? " mueve" : ""}">${avatarHTML(m)}<div><h2>${texto(m.nombre)}${admin}</h2>${sub}</div></div>` +
    `<div class="ficha-cuerpo">` + resumenFicha(m) +
    alertas + ubicacionCaja + distanciasHTML(m) +
    `<div class="ficha-acciones"><div class="ruta"><span>${t("ficha.comoLlegar")}</span><div class="segmentos">${ruta.join("")}</div></div>` +
    (contacto.length ? `<div class="contacto">${contacto.join("")}</div>` : "") + `</div>${principal}${mas}</div></div>`;
}

// Distancia de esta persona a cada una de las demás (la más cerca, primero)
function distanciasHTML(m) {
  const otros = (circuloActual()?.miembros || [])
    .filter((o) => o.id !== m.id && tieneUbicacion(o))
    .map((o) => ({ o, km: distanciaKm(m, o) }))
    .sort((a, b) => a.km - b.km);
  if (!otros.length) return "";
  const chips = otros.map(({ o, km }) =>
    `<span class="chip-persona">${avatarHTML(o, "mini")}${o.id === datos.yo ? t("tu") : texto(primerNombre(o.nombre))}<b>${distanciaTexto(km)}</b></span>`);
  return `<div class="ficha-cerca"><h3>${t("ficha.cerca")}</h3><div class="ficha-chips">${chips.join("")}</div></div>`;
}

// Tu ubicación según Life360, o sea, la de tu celular. Sin ella, Waze y Maps arrancan la ruta
// donde el navegador cree que está la compu, que se ubica por IP y puede caer a kilómetros.
function miUbicacion() {
  for (const c of datos.circulos) {
    const yo = c.miembros.find((x) => x.id === datos.yo);
    if (yo && tieneUbicacion(yo)) return yo;
  }
  return null;
}

// Rutas desde tu celular hasta esa persona (si no se sabe dónde estás, desde donde diga la app)
function enlacesRuta(m) {
  const desde = m.id === datos.yo ? null : miUbicacion();
  const hasta = `${m.lat},${m.lon}`;
  if (!desde) {
    return [`https://waze.com/ul?ll=${hasta}&navigate=yes`, `https://www.google.com/maps/dir/?api=1&destination=${hasta}`];
  }
  const origen = `${desde.lat},${desde.lon}`;
  return [
    `https://www.waze.com/live-map/directions?navigate=yes&from=ll.${encodeURIComponent(origen)}&to=ll.${encodeURIComponent(hasta)}`,
    `https://www.google.com/maps/dir/?api=1&origin=${origen}&destination=${hasta}`,
  ];
}

// Por para qué sirven: cómo llegar (Waze o Maps, pegados), contactar (solo si hay teléfono) y,
// aparte, el botón principal: lo único que se hace dentro del visor
function botonesFicha(m) {
  const [waze, maps] = enlacesRuta(m);
  const ruta = [enlace(waze, "Waze", "segmento"), enlace(maps, "Maps", "segmento")];
  const contacto = [];
  const digitos = (m.telefono || "").replace(/\D/g, "");
  if (digitos) {
    contacto.push(enlace(`tel:+${digitos}`, `${icono("telefono")}${t("ficha.llamar")}`, "enlace-accion"),
      enlace(`https://wa.me/${digitos}`, `${icono("chat")}WhatsApp`, "enlace-accion"));
  }
  const principal = m.id === datos.yo ? "" :
    `<button type="button" class="boton primario" data-escribir-id="${texto(m.id)}">${icono("enviar")}${t("ficha.mandar")}</button>`;
  return { ruta, contacto, principal };
}

// "toggle" no sube por el árbol: se escucha en la captura
mapa.getContainer().addEventListener("toggle", (e) => {
  if (!e.target.matches?.(".ficha-mas")) return;
  fichaMasAbierta = e.target.open;
  // La ficha creció o se encogió: Leaflet vuelve a medirla y la acomoda dentro del mapa
  capas.get(activo)?.marca.getPopup()?.update();
}, true);

mapa.getContainer().addEventListener("click", (e) => {
  const b = e.target.closest("[data-escribir-id]");
  if (!b) return;
  mapa.closePopup();
  escribirA(b.dataset.escribirId);
});

// --- Tiempo de viaje (OSRM) -----------------------------------------------
// Cuánto tardas en carro desde tu celular hasta esa persona. Lo calcula el servidor público de
// OSRM (gratis y sin clave, pero solo para uso ligero): se pide solo con la ficha abierta, se
// guarda 5 min y, si falla o tarda, la línea simplemente no sale.

const viajes = new Map();       // "lat,lon,lat,lon" -> {estado: "pidiendo" | "listo" | "error", seg, km, ts}
const ultimoViaje = new Map();  // id de la persona -> último resultado bueno (mientras se recalcula)
const claveViaje = (a, b) => [a.lat, a.lon, b.lat, b.lon].map((x) => x.toFixed(4)).join(",");

function duracionTexto(seg) {
  const min = Math.max(1, Math.round(seg / 60));
  if (min < 60) return `${min} min`;
  return t("viaje.horas", { h: Math.floor(min / 60), min: String(min % 60).padStart(2, "0") });
}

function viajeHTML(m) {
  const desde = m.id === datos.yo ? null : miUbicacion();
  if (!desde || !tieneUbicacion(m)) return "";
  let v = viajes.get(claveViaje(desde, m));
  if (v?.estado === "pidiendo" && ultimoViaje.has(m.id)) v = ultimoViaje.get(m.id);
  if (!v || v.estado === "error") return "";
  const pidiendo = v.estado === "pidiendo";
  const txt = pidiendo ? t("viaje.calculando") : t("viaje.tiempo", { tiempo: duracionTexto(v.seg), km: distanciaTexto(v.km) });
  return `<div class="ficha-viaje${pidiendo ? " pidiendo" : ""}">${icono("carro")}<span>${texto(txt)}</span></div>`;
}

async function pedirViaje(m) {
  const desde = m.id === datos.yo ? null : miUbicacion();
  if (!desde || !tieneUbicacion(m)) return;
  const clave = claveViaje(desde, m);
  const previo = viajes.get(clave);
  if (previo && (previo.estado === "pidiendo" || Date.now() - previo.ts < 5 * 60 * 1000)) return;
  viajes.set(clave, { estado: "pidiendo", ts: Date.now() });
  refrescarFicha(m.id);
  try {
    const url = `https://router.project-osrm.org/route/v1/driving/${desde.lon},${desde.lat};${m.lon},${m.lat}?overview=false`;
    const r = await fetch(url, { signal: AbortSignal.timeout(8000) });
    const res = await r.json();
    const ruta = res.routes?.[0];
    if (!r.ok || res.code !== "Ok" || !ruta) throw new Error(res.code);
    const listo = { estado: "listo", seg: ruta.duration, km: ruta.distance / 1000, ts: Date.now() };
    viajes.set(clave, listo);
    ultimoViaje.set(m.id, listo);
  } catch {
    viajes.set(clave, { estado: "error", ts: Date.now() });
  }
  refrescarFicha(m.id);
}

// Vuelve a dibujar la ficha abierta de esa persona (si está abierta)
function refrescarFicha(id) {
  const capa = capas.get(id);
  if (capa?.marca.isPopupOpen()) capa.marca.setPopupContent(fichaHTML(capa.m));
}

// --- Líneas con la distancia entre personas -------------------------------

// Al abrir la ficha de alguien, una línea punteada hasta cada uno de los demás
function mostrarDistancias(m) {
  capaDistancias.clearLayers();
  for (const o of circuloActual()?.miembros || []) {
    if (o.id === m.id || !tieneUbicacion(o)) continue;
    const tramo = [[m.lat, m.lon], [o.lat, o.lon]];
    // Borde oscuro debajo para que la línea se lea sobre cualquier parte del mapa
    L.polyline(tramo, { color: COLOR.tinta, weight: 6, opacity: 0.55, interactive: false }).addTo(capaDistancias);
    L.polyline(tramo, {
      color: COLOR.marcaClara, weight: 2.5, opacity: 1, dashArray: "6 7", lineCap: "round", interactive: false,
    }).addTo(capaDistancias);
    L.tooltip({ permanent: true, direction: "center", className: "etiqueta-distancia", interactive: false })
      .setLatLng([(m.lat + o.lat) / 2, (m.lon + o.lon) / 2])
      .setContent(`${texto(o.id === datos.yo ? t("tu") : primerNombre(o.nombre))} <b>${distanciaTexto(distanciaKm(m, o))}</b>`)
      .addTo(capaDistancias);
  }
}

// --- Marcadores -----------------------------------------------------------

// Gota con la foto y, debajo, el primer nombre (o "Tú"). Envuelta en .marcador-interior para el abanico.
function marcaHTML(m) {
  const mv = movimiento(m);
  const insignia = mv && mv.mueve ? `<span class="insignia">${icono(mv.icono)}</span>` : "";
  const nombre = m.id === datos.yo ? t("tu") : texto(primerNombre(m.nombre));
  return `<div class="marcador-interior"><div class="pin">${avatarHTML(m)}${insignia}</div><span class="pin-nombre">${nombre}</span></div>`;
}

// Si varias personas caen exactamente en el mismo punto (< 18 px en pantalla),
// las separa lo justo y dibuja una línea fina hacia su coordenada GPS real.
function separarMarcadoresJuntos() {
  capaAnclas.clearLayers();
  const entradas = [...capas.values()].filter((c) => c.m && tieneUbicacion(c.m));
  const visitados = new Set();
  for (const base of entradas) {
    if (visitados.has(base.m.id)) continue;
    const pBase = mapa.latLngToLayerPoint([base.m.lat, base.m.lon]);
    const grupo = entradas.filter((otro) =>
      !visitados.has(otro.m.id) && pBase.distanceTo(mapa.latLngToLayerPoint([otro.m.lat, otro.m.lon])) < 18);
    grupo.forEach((c) => visitados.add(c.m.id));
    grupo.forEach((c, idx) => {
      let dx = 0, dy = 0;
      if (grupo.length === 2) {
        dx = idx === 0 ? -18 : 18;
        dy = -6;
      } else if (grupo.length >= 3) {
        const angulo = (2 * Math.PI * idx) / grupo.length - Math.PI / 2;
        dx = Math.round(Math.cos(angulo) * 22);
        dy = Math.round(Math.sin(angulo) * 22);
      }
      const el = c.marca.getElement();
      el?.style.setProperty("--dx", `${dx}px`);
      el?.style.setProperty("--dy", `${dy}px`);
      if (dx !== 0 || dy !== 0) {
        const pReal = mapa.latLngToLayerPoint([c.m.lat, c.m.lon]);
        const pVisual = mapa.layerPointToLatLng(pReal.add([dx, dy]));
        L.polyline([[c.m.lat, c.m.lon], pVisual], {
          color: COLOR.marcaClara, weight: 1.5, opacity: 0.75, dashArray: "2 3", interactive: false,
        }).addTo(capaAnclas);
      }
    });
  }
}
mapa.on("zoomend", separarMarcadoresJuntos);

function clasesMarca(m) {
  return "marcador" + (movimiento(m)?.mueve ? " moviendo" : "") + (esVieja(m) ? " viejo" : "") + (m.id === activo ? " activo" : "");
}

function colorEstado(m) {
  return movimiento(m)?.mueve ? COLOR.dorado : esVieja(m) ? "#8d8392" : COLOR.marcaClara;
}

// Caja de 96 × 78 px; la punta inferior de .pin::after (48, 48) cae exactamente en [lat, lon]
const ICONO = { iconSize: [96, 78], iconAnchor: [48, 48], popupAnchor: [0, -52] };

function pintarMarcador(m) {
  const divIcono = L.divIcon({ className: clasesMarca(m), html: marcaHTML(m), ...ICONO });
  const col = colorEstado(m);
  let capa = capas.get(m.id);
  if (!capa) {
    capa = {
      radio: L.circle([m.lat, m.lon], {
        radius: m.precision || 0, color: col, weight: 1, opacity: 0.45, fillColor: col, fillOpacity: 0.09, interactive: false,
      }).addTo(mapa),
      punto: L.circleMarker([m.lat, m.lon], {
        radius: 3, weight: 1.5, color: COLOR.tinta, fillColor: col, fillOpacity: 1, interactive: false,
      }).addTo(mapa),
      marca: L.marker([m.lat, m.lon], { icon: divIcono, title: m.nombre, riseOnHover: true }).addTo(mapa),
    };
    // Leaflet ya abre la ficha al hacer clic en el ícono. Un segundo manejador
    // de clic la abría y Leaflet la volvía a cerrar al instante.
    capa.marca.bindPopup("", { ...OPCIONES_FICHA, autoPanPaddingTopLeft: margenFicha() });
    capa.marca.on("popupopen", () => {
      marcarActivo(capa.m.id);
      mostrarDistancias(capa.m);
      pedirViaje(capa.m);
    });
    capa.marca.on("popupclose", () => capaDistancias.clearLayers());
    capas.set(m.id, capa);
  } else {
    capa.marca.setLatLng([m.lat, m.lon]).setIcon(divIcono);
    capa.radio.setLatLng([m.lat, m.lon]).setRadius(m.precision || 0).setStyle({ color: col, fillColor: col });
    capa.punto.setLatLng([m.lat, m.lon]).setStyle({ fillColor: col });
  }
  capa.m = m;
  // Con iniciales, el lector de pantalla leería "BR" en vez del nombre (el title no cuenta)
  capa.marca.getElement()?.setAttribute("aria-label", t("ficha.ver", { nombre: m.nombre }));
  // setPopupContent actualiza la ficha abierta en vez de crear otra encima
  capa.marca.setPopupContent(fichaHTML(m));
}

function marcarActivo(id) {
  activo = id;
  document.querySelectorAll(".persona").forEach((li) => li.classList.toggle("activo", li.dataset.id === id));
  for (const [cid, capa] of capas) capa.marca.getElement()?.classList.toggle("activo", cid === id);
}

// Desde la lista: vuela hasta la persona y abre su ficha al llegar
function enfocar(m) {
  const capa = capas.get(m.id);
  marcarActivo(m.id);
  if (!capa) return;
  let abierta = false;
  const abrir = () => {
    if (!abierta) capa.marca.openPopup();
    abierta = true;
  };
  mapa.once("moveend", abrir);
  setTimeout(abrir, 1000); // por si el mapa ya estaba ahí y no se mueve
  const zoom = Math.max(mapa.getZoom(), 16);
  // El centro se corre a la izquierda la mitad de lo que tapa el panel (la persona queda
  // en el medio de lo que se ve) y un cuarto del alto hacia arriba (la ficha cabe encima)
  const corrimiento = [tapaPanel() / 2, mapa.getSize().y * 0.25];
  const punto = mapa.unproject(mapa.project([m.lat, m.lon], zoom).subtract(corrimiento), zoom);
  // El vuelo lo anima Leaflet desde JS: la regla de CSS de "reducir movimiento" no lo alcanza
  if (MOVIMIENTO_REDUCIDO.matches) mapa.setView(punto, zoom, { animate: false });
  else mapa.flyTo(punto, zoom, { duration: 0.8 });
}

// Si la ventana cambia de tamaño, las fichas vuelven a calcular cuánto tapa el panel
window.addEventListener("resize", () => {
  for (const capa of capas.values()) capa.marca.getPopup().options.autoPanPaddingTopLeft = margenFicha();
});

// --- Lugares guardados ----------------------------------------------------

function pintarLugares(circulo) {
  const lugares = (circulo?.lugares || []).filter((p) => p.lat != null);
  const clave = circulo?.id + JSON.stringify(lugares);
  if (clave === claveLugares) return;
  claveLugares = clave;
  capaLugares.clearLayers();
  for (const p of lugares) {
    const radio = p.radio || 100;
    L.circle([p.lat, p.lon], {
      radius: radio, color: COLOR.dorado, weight: 1.5, dashArray: "5 5", fillOpacity: 0.06, interactive: false,
    }).addTo(capaLugares);
    // La etiqueta va en el borde derecho: arriba está la gota de quien esté adentro y abajo su nombre.
    // 1° de latitud ≈ 111 320 m; uno de longitud, eso por el coseno de la latitud.
    const grados = radio / (111320 * Math.cos((p.lat * Math.PI) / 180));
    L.tooltip({ permanent: true, direction: "right", className: "etiqueta-lugar", interactive: false, pane: "lugares" })
      .setLatLng([p.lat, p.lon + grados])
      .setContent(`${icono("casa")}${texto(p.nombre)}`)
      .addTo(capaLugares);
  }
}

function pintarInfoCirculo(circulo) {
  const i = circulo?.info || {};
  let frase = "";
  if (circulo) {
    // "4 personas y 2 lugares, desde dic 2024." Con un solo círculo no hay selector: el nombre va delante
    const personas = t("info.personas", { n: circulo.miembros.length });
    frase = circulo.lugares?.length ? t("info.yLugares", { personas, lugares: t("info.lugares", { n: circulo.lugares.length }) }) : personas;
    if (i.creado) frase += `, ${t("info.desde", { fecha: mesAnio(i.creado) })}`;
    frase = texto(frase + ".") + (i.premium ? ` ${texto(t("info.premium"))}` : "");
    if (datos.circulos.length < 2) frase = `<b>${texto(circulo.nombre)}</b>: ${frase}`;
  }
  $("infoCirculo").innerHTML = frase;
  $("sinLeer").textContent = i.sin_leer || "";
  $("sinLeer").title = i.sin_leer ? t("info.sinLeer", { n: i.sin_leer }) : "";
  // La muestra del selector toma el color del círculo
  $("selectorCirculo").style.setProperty("--color", i.color || COLOR.marca);
}

// --- Chat -----------------------------------------------------------------

const SOLO_EMOJI = /^[\p{Extended_Pictographic}\p{Emoji_Component}‍️\s]+$/u;

// Seguido = misma persona, mismo destinatario y menos de 5 min después del anterior
function esSeguido(x, anterior) {
  return !!anterior && anterior.autor_id === x.autor_id && anterior.mio === x.mio &&
    (anterior.para || []).join() === (x.para || []).join() &&
    Math.abs((x.ts || 0) - (anterior.ts || 0)) < 300;
}

function mensajeHTML(x, anterior) {
  const emoji = SOLO_EMOJI.test(x.texto) && !/^\d+$/.test(x.texto.trim()) ? " emoji" : "";
  const cuerpo = x.texto || (x.foto ? t("chat.foto") : "");
  const privado = x.para?.length ? `<span class="privado">${icono("candado")}${texto(t("chat.privadoA", { nombres: x.para.join(", ") }))}</span>` : "";
  const autor = x.mio ? t("tu") : texto(x.autor || "¿?");
  const seguido = esSeguido(x, anterior);
  const cabeza = seguido ? "" :
    `<div class="burbuja-cabeza"><b>${autor}</b>${privado}<span>${haceCuanto(x.ts)}</span></div>`;
  const burbuja = `<div class="burbuja${x.mio ? " mia" : ""}${seguido ? " seguido" : ""}">${cabeza}` +
    `<div class="txt${emoji}">${texto(cuerpo)}</div></div>`;
  if (x.mio) return burbuja;
  // La foto de quien escribe, solo en el primero de cada tanda (sin gris de "ubicación vieja")
  const persona = circuloActual()?.miembros.find((p) => p.id === x.autor_id) || { nombre: x.autor || "¿?" };
  const foto = seguido ? `<span class="hueco"></span>` : avatarHTML({ ...persona, ts: Date.now() / 1000 }, "mini");
  return `<div class="fila-msg${seguido ? " seguido" : ""}">${foto}${burbuja}</div>`;
}

// Orden cronológico (más viejo arriba, más nuevo abajo), sin confiar en el orden de Life360
function mensajesOrdenados(circulo) {
  return [...(circulo?.mensajes || [])]
    .reverse()
    .sort((a, b) => {
      const ta = a.ts ?? null, tb = b.ts ?? null;
      if (ta === tb) return 0;
      if (ta === null) return -1;
      if (tb === null) return 1;
      return ta - tb;
    });
}

// Como en cualquier chat: lo más nuevo abajo
function pintarMensajes(circulo) {
  const caja = $("mensajes");
  const msgs = mensajesOrdenados(circulo);
  pintarNotas(circulo);
  $("nombreChat").textContent = circulo ? circulo.nombre : "";
  const abajo = caja.scrollHeight - caja.scrollTop - caja.clientHeight < 40;
  caja.innerHTML = msgs.length ? msgs.map((x, i) => mensajeHTML(x, msgs[i - 1])).join("") : `<div class="estado-vacio"><div class="estado-vacio-icono">${icono("chat")}</div>` +
    `<strong>${texto(t("chat.vacio"))}</strong><p>${texto(t("chat.vacioSub"))}</p></div>`;
  if (abajo || bajarChat) caja.scrollTop = caja.scrollHeight;
  // Punto en la pestaña Chat si llegó algo que no has visto
  const ultimo = msgs[msgs.length - 1];
  if (pestana === "chat" || !ultimo) marcarChatVisto();
  else if (ultimoMensajeVisto === null) ultimoMensajeVisto = ultimo.id;
  else $("nuevoChat").hidden = ultimo.id === ultimoMensajeVisto || ultimo.mio;
}

// --- Mandar mensajes ------------------------------------------------------

// A quién le llega lo que escribas: siempre a todos los del círculo
function paraQuien(circulo) {
  const otros = otrosDe(circulo);
  if (otros.length === 1) return t("chat.paraDos", { nombre: primerNombre(otros[0].nombre) });
  const nombres = otros.map((m) => primerNombre(m.nombre)).join(", ") || t("chat.nadie");
  return t("chat.paraTodos", { circulo: circulo.nombre.trim(), nombres });
}

function pintarPara(circulo) {
  const otros = otrosDe(circulo);
  $("destino").textContent = otros.length === 1
    ? t("chat.destinoDos", { nombre: otros[0].nombre })
    : t("chat.destinoTodos", { nombres: otros.map((m) => primerNombre(m.nombre)).join(", ") || t("chat.nadie") });
}

function pintarNotas(circulo) {
  if (!circulo || !datos) return;
  pintarPara(circulo);
  const apagado = datos.envio === false ? " apagado" : "";
  $("botonesNotas").innerHTML = `<div class="chips${apagado}">` +
    NOTAS.map((n, i) => `<button type="button" class="chip" data-accion="elegir" data-i="${i}">${texto(n)}</button>`).join("") + `</div>`;
  $("botonesNotas").hidden = $("formLibre").hidden = !!pendiente;
  $("confirmacion").innerHTML = !pendiente ? "" :
    `<div class="confirmar"><div>${t("chat.confirmar", { texto: texto(pendiente), para: texto(paraQuien(circulo)) })}</div>` +
    `<div class="botones"><button type="button" class="boton fantasma" data-accion="cancelar">${t("chat.cancelar")}</button>` +
    `<button type="button" class="boton primario" data-accion="enviar" ${enviando ? "disabled" : ""}>` +
    `${icono("enviar")}${enviando ? t("chat.enviando") : t("enviar")}</button></div></div>`;
}

// "Mandarle un mensaje": abre el chat del círculo donde están solo tú y esa persona
function escribirA(id) {
  const m = circuloActual()?.miembros.find((x) => x.id === id);
  const nombre = primerNombre(m?.nombre);
  const deDos = circuloDeDos(id);
  if (!deDos) {
    return avisar(t("chat.sinPrivados", { nombre }), true);
  }
  if (deDos.id !== circuloSel) {
    cambiarCirculo(deDos.id);
    avisar(t("chat.abri", { circulo: deDos.nombre.trim(), nombre }));
  }
  mostrarPestana("chat");
  $("textoLibre").focus();
}

// --- Pestañas -------------------------------------------------------------

function mostrarPestana(nombre) {
  pestana = nombre;
  const chat = nombre === "chat";
  $("tabPersonas").setAttribute("aria-selected", String(!chat));
  $("tabChat").setAttribute("aria-selected", String(chat));
  $("tabChat").parentElement.dataset.vista = nombre; // mueve el subrayado (estilos.css)
  // Solo la pestaña activa entra en el orden de Tab; entre ellas se pasa con las flechas
  $("tabPersonas").tabIndex = chat ? -1 : 0;
  $("tabChat").tabIndex = chat ? 0 : -1;
  $("lista").hidden = chat;
  $("chat").hidden = !chat;
  if (chat) {
    marcarChatVisto();
    const caja = $("mensajes");
    caja.scrollTop = caja.scrollHeight;
  }
  guardarVista();
}

// Flechas, Inicio y Fin cambian de pestaña (patrón de pestañas de WAI-ARIA)
$("tabPersonas").parentElement.addEventListener("keydown", (e) => {
  if (!["ArrowLeft", "ArrowRight", "Home", "End"].includes(e.key)) return;
  e.preventDefault();
  const otra = e.key === "Home" ? "personas" : e.key === "End" ? "chat" : pestana === "chat" ? "personas" : "chat";
  mostrarPestana(otra);
  $(otra === "chat" ? "tabChat" : "tabPersonas").focus();
});

// --- Recordar el círculo y la pestaña ---------------------------------------
// En la URL (#circulo=…&vista=chat) para que F5 vuelva a lo mismo, y en el navegador
// para cuando se abre de nuevo desde el menú, que llega sin nada en la URL.

function vistaGuardada() {
  const url = new URLSearchParams(location.hash.slice(1));
  let guardada = {};
  try {
    guardada = JSON.parse(localStorage.getItem("visor-life360-vista") || "{}");
  } catch { /* sin almacenamiento: solo la URL */ }
  // Si la URL trae algo, manda ella completa (sin "vista" = Personas); si no, lo guardado
  if (url.has("circulo")) return { circulo: url.get("circulo"), vista: url.get("vista") };
  return { circulo: guardada.circulo, vista: guardada.vista };
}

function guardarVista() {
  const vista = { circulo: circuloSel, vista: pestana === "chat" ? "chat" : undefined };
  const url = new URLSearchParams();
  if (vista.circulo) url.set("circulo", vista.circulo);
  if (vista.vista) url.set("vista", vista.vista);
  const q = url.toString();
  history.replaceState(null, "", q ? `#${q}` : location.pathname);
  try {
    localStorage.setItem("visor-life360-vista", JSON.stringify(vista));
  } catch { /* sin almacenamiento: solo la URL */ }
}

function marcarChatVisto() {
  ultimoMensajeVisto = mensajesOrdenados(circuloActual()).at(-1)?.id ?? null;
  $("nuevoChat").hidden = true;
}

$("tabPersonas").onclick = () => mostrarPestana("personas");
$("tabChat").onclick = () => mostrarPestana("chat");

// El servidor manda los errores con una clave (err.* en i18n.js) y sus datos; así salen en
// el idioma de la página. Si la clave no se conoce, se muestra el texto que mandó.
function textoError(r) {
  const clave = r?.error_clave ?? r?.clave;
  if (clave && hayTexto(`err.${clave}`)) return t(`err.${clave}`, r.error_datos ?? r.datos ?? {});
  return r?.error || "";
}

// Los problemas al enviar salen debajo del campo, donde estás mirando; "" lo quita
function errorDeEnvio(msg) {
  const caja = $("errorEnvio");
  caja.innerHTML = msg ? `${icono("alerta")}<span>${texto(msg)}</span>` : "";
  caja.hidden = !msg;
}

function actualizarContador() {
  const n = $("textoLibre").value.length;
  const c = $("contadorTexto");
  c.hidden = n < 160;
  c.textContent = `${n}/200`;
  c.classList.toggle("lleno", n >= 200);
}

$("textoLibre").addEventListener("input", () => {
  actualizarContador();
  errorDeEnvio("");
});

async function enviarMensaje(nota) {
  enviando = true;
  errorDeEnvio("");
  pintar();
  const aQuien = paraQuien(circuloActual());
  try {
    const r = await fetch("/api/mensaje", {
      method: "POST",
      headers: PROPIAS,
      body: JSON.stringify({ circulo: circuloSel, texto: nota }),
    });
    const res = await r.json().catch(() => ({}));
    if (!r.ok) errorDeEnvio(textoError(res) || t("chat.noSePudo", { status: r.status }));
    else avisar(t("chat.enviado", { nota, para: aQuien }));
    if (r.ok) {
      bajarChat = true;
      $("textoLibre").value = "";
      actualizarContador();
    }
  } catch {
    errorDeEnvio(t("chat.noResponde"));
  }
  enviando = false;
  pendiente = null;
  pintar();
}

$("formLibre").onsubmit = (e) => {
  e.preventDefault();
  const t = $("textoLibre").value.trim();
  if (!t || enviando) return;
  pendiente = t;
  pintarNotas(circuloActual());
};

$("notas").onclick = (e) => {
  const boton = e.target.closest("[data-accion]");
  if (!boton || enviando) return;
  const accion = boton.dataset.accion;
  errorDeEnvio("");
  if (accion === "elegir") pendiente = NOTAS[+boton.dataset.i];
  else if (accion === "cancelar") pendiente = null;
  else if (accion === "enviar") return enviarMensaje(pendiente);
  pintarNotas(circuloActual());
};

// --- Pintar todo ----------------------------------------------------------

function pintarSelectorCirculos() {
  const sel = $("circulo");
  $("selectorCirculo").hidden = datos.circulos.length < 2;
  if (sel.options.length !== datos.circulos.length) {
    sel.innerHTML = datos.circulos.map((c) => `<option value="${texto(c.id)}">${texto(c.nombre)}</option>`).join("");
    if (circuloSel) sel.value = circuloSel;
  }
  const antes = circuloSel;
  circuloSel = sel.value || datos.circulos[0]?.id;
  if (circuloSel !== antes) guardarVista(); // el guardado ya no existe: se anota el que quedó
}

function pintar() {
  if (!datos) return;
  pintarSelectorCirculos();
  const circulo = circuloActual();
  const miembros = circulo ? circulo.miembros : [];
  pintarMensajes(circulo);
  pintarLugares(circulo);
  pintarInfoCirculo(circulo);
  $("contador").textContent = miembros.length || "";

  const lista = $("lista");
  // Al rehacer la lista no se pierde el foco del teclado: se vuelve al mismo botón
  const enfocado = document.activeElement?.closest?.(".persona");
  const claseFoco = document.activeElement?.classList.contains("accion") ? ".accion" : ".abrir";
  const anilloVisible = !!enfocado && document.activeElement.matches(":focus-visible");
  if (!datos.actualizado && !datos.error) lista.innerHTML = esqueletos();
  else lista.replaceChildren(...filasDeLista(miembros));
  if (enfocado) {
    lista.querySelector(`.persona[data-id="${CSS.escape(enfocado.dataset.id)}"] ${claseFoco}`)
      ?.focus({ preventScroll: true, focusVisible: anilloVisible });
  }

  const vistos = new Set();
  for (const m of miembros) {
    if (!tieneUbicacion(m)) continue;
    vistos.add(m.id);
    pintarMarcador(m);
  }
  for (const [id, capa] of capas) {
    if (!vistos.has(id)) {
      capa.marca.remove();
      capa.radio.remove();
      capa.punto.remove();
      capas.delete(id);
    }
  }
  separarMarcadoresJuntos(); // con todos ya pintados se ve quién tapa a quién
  // Si hay una ficha abierta, las líneas siguen a las personas
  const abierta = capas.get(activo);
  if (abierta?.marca.isPopupOpen()) {
    mostrarDistancias(abierta.m);
    pedirViaje(abierta.m); // si alguien se movió, se recalcula (si no, sale de lo guardado)
  } else capaDistancias.clearLayers();

  if (!yaEncuadre && vistos.size) {
    const puntos = miembros.filter((m) => vistos.has(m.id)).map((m) => [m.lat, m.lon]);
    // A la izquierda se suma lo que tapa el panel, para que nadie quede debajo
    mapa.fitBounds(puntos, { paddingTopLeft: [tapaPanel() + 60, 90], paddingBottomRight: [60, 60], maxZoom: 15 });
    yaEncuadre = true;
  }
}

function actualizarLogo(vivo) {
  const img = $("logoApp");
  if (!img) return;
  const destino = vivo ? "/icono-animado.svg" : "/icono.svg";
  if (!img.getAttribute("src").endsWith(destino)) img.setAttribute("src", destino);
}

function pintarEstado() {
  $("error").hidden = !datos?.error;
  $("textoError").textContent = textoError(datos) || "";
  const sinDatos = !datos?.actualizado;
  $("punto").classList.toggle("mal", !!datos?.error);
  $("punto").classList.toggle("espera", sinDatos && !datos?.error);
  $("demo").hidden = !datos?.demo;
  $("version").textContent = datos?.version ? `v${datos.version}` : "";
  actualizarLogo((sinDatos && !datos?.error) || $("recargar").classList.contains("girando"));
  if (sinDatos) {
    $("textoEstado").textContent = t(datos?.error ? "estado.sinDatos" : "estado.pidiendo");
    return;
  }
  // Al abrir se ve lo último guardado en disco mientras llega lo nuevo
  $("textoEstado").textContent = t(datos.guardado && !datos.error ? "estado.guardado" : "estado.actualizado",
    { hace: haceCuanto(datos.actualizado) });
}

// --- Avisos del navegador -------------------------------------------------
// Se comparan los datos nuevos con los de la vuelta anterior: quién llegó a un lugar guardado o
// salió de él, a quién le bajó la batería del 20 % y qué mensajes llegaron. Solo se avisa si no
// estás mirando la pestaña (si la estás mirando, ya lo ves en el mapa).

const CLAVE_AVISOS = "visor-life360-avisos";
let avisosActivos = (() => {
  try { return localStorage.getItem(CLAVE_AVISOS) === "1"; } catch { return false; }
})();
let anteriorParaAvisos = null;
const puedeAvisar = () => "Notification" in window && Notification.permission === "granted";

function pintarBotonAvisos() {
  const encendido = avisosActivos && puedeAvisar();
  const b = $("avisos");
  b.setAttribute("aria-pressed", String(encendido));
  b.title = t(encendido ? "avisos.apagar" : "avisos.activar");
  b.innerHTML = `${icono(encendido ? "campana" : "campana-no")}${texto(t(encendido ? "avisos.estadoOn" : "avisos.estadoOff"))}`;
  b.classList.toggle("encendido", encendido);
}

$("avisos").onclick = async () => {
  if (!("Notification" in window)) return avisar(t("avisos.noSoporta"), true);
  if (avisosActivos && puedeAvisar()) {
    avisosActivos = false;
    avisar(t("avisos.off"));
  } else {
    const permiso = Notification.permission === "default" ? await Notification.requestPermission() : Notification.permission;
    avisosActivos = permiso === "granted";
    avisar(t(avisosActivos ? "avisos.on" : "avisos.bloqueados"), !avisosActivos);
  }
  try { localStorage.setItem(CLAVE_AVISOS, avisosActivos ? "1" : "0"); } catch { /* sin almacenamiento */ }
  pintarBotonAvisos();
};

// Lo que importa para avisar, de todos los círculos (cada persona una sola vez)
function fotoParaAvisos(d) {
  const personas = new Map();
  const mensajes = new Map();
  for (const c of d.circulos) {
    for (const m of c.miembros) {
      if (m.id !== d.yo && !personas.has(m.id)) personas.set(m.id, { ...m, circulo: c.id });
    }
    for (const x of c.mensajes || []) mensajes.set(x.id, { ...x, circulo: c });
  }
  return { personas, mensajes };
}

function revisarAvisos() {
  // La foto guardada en disco no cuenta: lo que cambió desde entonces no pasó "recién"
  if (!datos?.actualizado || datos.guardado) {
    anteriorParaAvisos = null;
    return;
  }
  const ahora = fotoParaAvisos(datos);
  const antes = anteriorParaAvisos;
  anteriorParaAvisos = ahora;
  if (!antes || !avisosActivos || !puedeAvisar()) return;
  if (document.visibilityState === "visible" && document.hasFocus()) return;
  for (const [id, p] of ahora.personas) {
    const a = antes.personas.get(id);
    if (!a) continue;
    const nombre = primerNombre(p.nombre);
    if (p.lugar && p.lugar !== a.lugar) notificar(t("avisos.llego", { nombre, lugar: p.lugar }), `lugar-${id}`, p.circulo, id);
    else if (!p.lugar && a.lugar) notificar(t("avisos.salio", { nombre, lugar: a.lugar }), `lugar-${id}`, p.circulo, id);
    if (p.bateria != null && a.bateria != null && p.bateria <= 20 && a.bateria > 20 && !p.cargando) {
      notificar(t("avisos.bateria", { nombre, pct: Math.round(p.bateria) }), `bateria-${id}`, p.circulo, id);
    }
  }
  for (const [id, x] of ahora.mensajes) {
    if (antes.mensajes.has(id) || x.mio) continue;
    notificar(t("avisos.mensaje", { autor: x.autor || "¿?", circulo: x.circulo.nombre.trim() }), `msg-${id}`,
      x.circulo.id, null, x.texto || t("chat.foto"));
  }
}

// Al tocar el aviso, la pestaña vuelve al frente con esa persona (o el chat) a la vista
function notificar(titulo, etiqueta, circuloId, personaId, cuerpo = "") {
  try {
    const n = new Notification(titulo, { body: cuerpo, tag: etiqueta, icon: "/icono.svg" });
    n.onclick = () => {
      window.focus();
      if (circuloId && circuloId !== circuloSel) cambiarCirculo(circuloId);
      const m = personaId && circuloActual()?.miembros.find((x) => x.id === personaId);
      if (m) enfocar(m);
      else mostrarPestana("chat");
      n.close();
    };
  } catch { /* algunos navegadores solo avisan desde un service worker: ahí no sale y ya */ }
}

// --- Cuenta de Life360 (el token, sin terminal) ---------------------------

const ERRORES_DE_TOKEN = ["sin_token", "token_malo", "token_vencido"];
let tokenCerradoCon = null; // si la cerraste a mano, no se vuelve a abrir sola por el mismo error

function abrirToken() {
  const d = $("token");
  $("tokenYa").hidden = !datos?.token;
  mostrarEstadoToken("");
  if (!d.open) d.showModal();
  $("campoToken").focus();
}

function revisarToken() {
  $("abrirToken").hidden = !!datos?.demo; // en el demo no hay cuenta que conectar
  if (!datos || datos.demo) return;
  const falta = ERRORES_DE_TOKEN.includes(datos.error_clave);
  $("arreglarToken").hidden = !falta;
  if (falta && tokenCerradoCon !== datos.error_clave && !$("token").open) abrirToken();
}

function mostrarEstadoToken(msg, clase = "") {
  $("estadoToken").textContent = msg;
  $("estadoToken").className = `estado-token ${clase}`;
}

$("token").addEventListener("close", () => {
  tokenCerradoCon = datos?.error_clave ?? null;
  $("campoToken").value = "";
});
$("abrirToken").onclick = abrirToken;
$("arreglarToken").onclick = abrirToken;

// Pasos según el navegador: se elige solo el que estás usando, y se puede cambiar
function elegirNavegador(nombre) {
  for (const b of document.querySelectorAll("[data-nav]")) b.setAttribute("aria-selected", String(b.dataset.nav === nombre));
  for (const el of document.querySelectorAll("[data-nav-texto]")) el.hidden = el.dataset.navTexto !== nombre;
}
document.querySelector(".navegadores").onclick = (e) => {
  const b = e.target.closest("[data-nav]");
  if (b) elegirNavegador(b.dataset.nav);
};
elegirNavegador(/firefox/i.test(navigator.userAgent) ? "firefox" : "chrome");

$("formToken").onsubmit = async (e) => {
  e.preventDefault();
  const valor = $("campoToken").value.trim();
  if (!valor) return;
  const boton = $("formToken").querySelector("button");
  boton.disabled = true;
  mostrarEstadoToken(t("token.probando"));
  try {
    const r = await fetch("/api/token", { method: "POST", headers: PROPIAS, body: JSON.stringify({ token: valor }) });
    const res = await r.json().catch(() => ({}));
    if (r.ok) {
      $("campoToken").value = "";
      mostrarEstadoToken(res.nombre ? t("token.listo", { nombre: res.nombre }) : t("token.listoSinNombre"), "bien");
      setTimeout(() => $("token").close(), 1500);
    } else {
      mostrarEstadoToken(textoError(res) || t("chat.noSePudo", { status: r.status }), "mal");
    }
  } catch {
    mostrarEstadoToken(t("chat.noResponde"), "mal");
  }
  boton.disabled = false;
};

// Retención de seguridad (1.2 s, 12 segmentos LED) para olvidar el token sin borrados accidentales
{
  const boton = $("olvidarToken");
  const segs = [...document.querySelectorAll("#segMedidor i")];
  let temporizador = null, paso = 0, enCurso = false;
  async function ejecutarOlvido() {
    const r = await fetch("/api/olvidar", { method: "POST", headers: PROPIAS, body: "{}" }).catch(() => null);
    if (r?.ok) mostrarEstadoToken(t("token.olvidado"), "bien");
    else mostrarEstadoToken(t("chat.noResponde"), "mal");
    setTimeout(() => {
      segs.forEach((s) => s.classList.remove("on"));
      enCurso = false;
    }, 900);
  }
  function iniciarRetencion() {
    if (enCurso) return;
    clearInterval(temporizador);
    paso = 0;
    boton.classList.add("sosteniendo");
    temporizador = setInterval(() => {
      if (paso < segs.length) segs[paso++].classList.add("on");
      if (paso >= segs.length) {
        clearInterval(temporizador);
        enCurso = true;
        boton.classList.remove("sosteniendo");
        ejecutarOlvido();
      }
    }, 100);
  }
  function cancelarRetencion() {
    if (enCurso) return;
    clearInterval(temporizador);
    boton.classList.remove("sosteniendo");
    segs.forEach((s) => s.classList.remove("on"));
  }
  boton.addEventListener("pointerdown", iniciarRetencion);
  boton.addEventListener("pointerup", cancelarRetencion);
  boton.addEventListener("pointerleave", cancelarRetencion);
  boton.addEventListener("pointercancel", cancelarRetencion);
  boton.addEventListener("keydown", (e) => { if ((e.key === " " || e.key === "Enter") && !e.repeat) { e.preventDefault(); iniciarRetencion(); } });
  boton.addEventListener("keyup", (e) => { if (e.key === " " || e.key === "Enter") cancelarRetencion(); });
}

$("idioma").onclick = cambiarIdioma;

// --- Arranque -------------------------------------------------------------

const dormir = (ms) => new Promise((listo) => setTimeout(listo, ms));

// Long polling: con ?rev= el servidor contesta apenas hay algo nuevo (o a los
// 25 s si no pasó nada), así cada cambio se ve al instante sin preguntar seguido.
async function sondear() {
  for (;;) {
    try {
      const r = await fetch(ultimaVersion === null ? "/api/estado" : `/api/estado?rev=${ultimaVersion}`, { cache: "no-store" });
      datos = await r.json();
      // ¿Se actualizó la página (app.js, estilos…)? Se recarga sola para no seguir con lo
      // viejo, salvo que estés escribiendo un mensaje: entonces espera a que termines.
      versionWeb ??= datos.web;
      if (datos.web !== versionWeb && !pendiente && !enviando && !$("textoLibre").value.trim()) {
        return location.reload();
      }
      if (datos.rev !== ultimaVersion) {
        $("recargar").classList.remove("girando");
        ultimaVersion = datos.rev;
        pintar();
        bajarChat = false;
        revisarAvisos();
      }
      pintarEstado();
      revisarToken();
    } catch {
      datos = { error: t("estado.cerrado"), circulos: [] };
      pintarEstado();
      await dormir(3000);
    }
  }
}

function cambiarCirculo(id) {
  circuloSel = id;
  $("circulo").value = id;
  yaEncuadre = false;
  pendiente = null;
  ultimoMensajeVisto = null;
  mapa.closePopup();
  guardarVista();
  pintar();
}

$("circulo").onchange = () => cambiarCirculo($("circulo").value);


$("recargar").onclick = async () => {
  const boton = $("recargar");
  boton.classList.add("girando");
  actualizarLogo(true);
  setTimeout(() => { boton.classList.remove("girando"); actualizarLogo(false); }, 15000);
  $("textoEstado").textContent = t("estado.pidiendo");
  await fetch("/api/recargar", { method: "POST", headers: PROPIAS, body: "{}" }).catch(() => {});
};

if (vistaGuardada().vista === "chat") mostrarPestana("chat");
pintarBotonAvisos();
sondear();
setInterval(pintarEstado, 20000); // el "hace X min" avanza aunque no llegue nada
