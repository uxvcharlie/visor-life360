// Visor Life360: la página. Habla solo con el servidor local (127.0.0.1),
// nunca con Life360 directamente: el token se queda en el servidor.

"use strict";

// Pasado este tiempo sin actualizar, la ubicación se marca como vieja (gris)
const VIEJO_MIN = 30;
// Cabeceras que el servidor exige en los POST (así otras páginas no pueden mandar nada)
const PROPIAS = { "content-type": "application/json", "x-visor-life360": "1" };
// Quick Notes: van al chat del círculo
const NOTAS = ["❤️ ¡Te quiero!", "👋 ¡Hola!", "🏠 Ya llegué", "🚗 Voy en camino", "👍 ¡Ok!", "😘"];
const OPCIONES_FICHA = { maxWidth: 332, minWidth: 300, className: "popup-ficha", autoPanPadding: [24, 24] };
// Si el sistema pide "reducir movimiento" (se consulta en cada uso, por si cambia)
const MOVIMIENTO_REDUCIDO = matchMedia("(prefers-reduced-motion: reduce)");

const $ = (id) => document.getElementById(id);

// --- Mapa -----------------------------------------------------------------

// Colores de estilos.css: el mapa usa los mismos, así cambian juntos
const token = (nombre) => getComputedStyle(document.documentElement).getPropertyValue(nombre).trim();
const COLOR = { tinta: token("--tinta"), vino: token("--vino"), vinoClaro: token("--vino-claro"), dorado: token("--dorado") };

const mapa = L.map("mapa", { zoomControl: false, worldCopyJump: true }).setView([20, 0], 2);
// Leaflet trae los textos en inglés
L.control.zoom({ position: "topright", zoomInTitle: "Acercar", zoomOutTitle: "Alejar" }).addTo(mapa);

// Ancho que tapa el panel flotante por la izquierda (0 en ventanas angostas, donde va abajo).
// Sirve para centrar a las personas en la parte del mapa que sí se ve.
function tapaPanel() {
  const panel = document.querySelector("aside");
  return getComputedStyle(panel).position === "fixed" ? panel.getBoundingClientRect().right : 0;
}
const margenFicha = () => L.point(tapaPanel() + 16, 24);
mapa.on("popupopen", (e) =>
  e.popup.getElement()?.querySelector(".leaflet-popup-close-button")?.setAttribute("aria-label", "Cerrar ficha"));

// OpenStreetMap: gratis y sin clave. El modo oscuro es un filtro CSS.
L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
  maxZoom: 19,
  attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>',
}).addTo(mapa);

const capas = new Map(); // id de la persona -> {marca, radio, m}
const capaLugares = L.layerGroup().addTo(mapa);
// Los nombres de los lugares van debajo de los marcadores (600): una gota nunca queda tapada
mapa.createPane("lugares").style.zIndex = 550;
const capaDistancias = L.layerGroup().addTo(mapa);

// --- Estado de la página --------------------------------------------------

let datos = null;
let circuloSel = vistaGuardada().circulo || null;
let yaEncuadre = false;
let ultimaVersion = null;
let activo = null;
let pendiente = null; // texto del mensaje mientras se confirma
let enviando = false;
let destino = ""; // "" = todo el círculo; si no, id de la persona
let claveDestinos = "";
let claveLugares = "";
let temporizadorAviso = null;
let pestana = "personas";
let ultimoMensajeVisto = null; // para el punto de "hay mensajes nuevos"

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

function haceCuanto(ts) {
  if (!ts) return "sin hora";
  const s = Math.max(0, Date.now() / 1000 - ts);
  if (s < 60) return "ahora";
  if (s < 3600) return `hace ${Math.round(s / 60)} min`;
  if (s < 86400) return `hace ${Math.round(s / 3600)} h`;
  return `hace ${Math.round(s / 86400)} d`;
}

const mesAnio = (ts) => new Date(ts * 1000).toLocaleDateString("es", { month: "short", year: "numeric" });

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

const enlace = (href, html, clase = "") =>
  `<a class="boton ${clase}" href="${texto(href)}" target="_blank" rel="noopener noreferrer">${html}</a>`;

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
const ACTIVIDADES = {
  in_vehicle: ["carro", "En carro"], os_automotive: ["carro", "En carro"], automotive: ["carro", "En carro"],
  on_bicycle: ["bici", "En bici"], cycling: ["bici", "En bici"], os_biking: ["bici", "En bici"],
  running: ["pasos", "Corriendo"], os_running: ["pasos", "Corriendo"],
  walking: ["pasos", "Caminando"], on_foot: ["pasos", "Caminando"], os_walking: ["pasos", "Caminando"],
  still: ["pausa", "Quieto"], os_stationary: ["pausa", "Quieto"], stationary: ["pausa", "Quieto"],
};

// Avisos que manda Life360 (en inglés) y cómo se muestran
const AVISOS = {
  "Location Services Off": "Tiene la ubicación apagada en el teléfono",
  "Location Permissions Off": "Le quitó el permiso de ubicación a Life360",
  "Background Location Off": "La ubicación en segundo plano está apagada",
  "Low Power Mode": "Teléfono en ahorro de batería",
  "Logged Out": "Cerró sesión en Life360",
};

function movimiento(m) {
  if (!m.comparte || m.lat == null) return null;
  const kmh = m.velocidad != null && m.velocidad >= 0 ? Math.round(m.velocidad * 3.6) : null;
  const vel = kmh ? ` · ${kmh} km/h` : "";
  if (m.manejando) return { icono: "carro", texto: "Manejando" + vel, mueve: true };
  const act = ACTIVIDADES[m.actividad];
  if (act) return { icono: act[0], texto: act[1] + vel, mueve: act[1] !== "Quieto" };
  if (m.en_transito || (kmh && kmh >= 3)) return { icono: "flecha", texto: "En movimiento" + vel, mueve: true };
  if (m.lugar && m.desde) {
    const desde = haceCuanto(m.desde);
    const txt = desde === "ahora" ? `Acaba de llegar a ${m.lugar}` : `En ${m.lugar} desde ${desde}`;
    return { icono: "casa", texto: txt, mueve: false };
  }
  if (kmh === 0) return { icono: "pausa", texto: "Quieto", mueve: false };
  return null;
}

function avisos(m) {
  const lista = [];
  if (m.desconectado) lista.push("Teléfono desconectado de Life360");
  if (m.aviso) lista.push(AVISOS[m.aviso] || m.aviso);
  if (circuloActual()?.bateria_baja?.includes(m.id)) lista.push("Life360 avisa batería baja");
  return lista;
}

function lineaLugar(m) {
  if (!m.comparte) return "No está compartiendo su ubicación";
  if (m.lat == null) return "Sin ubicación todavía";
  return m.lugar || m.direccion || `${m.lat.toFixed(5)}, ${m.lon.toFixed(5)}`;
}

const esVieja = (m) => !m.ts || (Date.now() / 1000 - m.ts) / 60 > VIEJO_MIN;
const tieneUbicacion = (m) => m.comparte && m.lat != null;

// --- Círculo actual -------------------------------------------------------

const circuloActual = () => datos?.circulos.find((c) => c.id === circuloSel);
const otrosDe = (circulo) => circulo.miembros.filter((m) => m.id !== datos.yo);
const yoEn = (circulo) => circulo?.miembros.find((m) => m.id === datos.yo);
// Con 2 personas (tú + 1), un privado y un mensaje al círculo llegan a la misma persona
const privadoPermitido = (circulo) => otrosDe(circulo).length <= 1 || datos.privados;
const AVISO_PRIVADOS = "Primero comprueba los privados: manda uno en un círculo de 2 personas.";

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

// Pila con el relleno según la carga: verde, dorado (≤ 50 %) o rojo (≤ 20 %)
function bateriaHTML(m) {
  if (m.bateria == null) return "";
  const pct = Math.max(0, Math.min(100, Math.round(m.bateria)));
  const nivel = pct <= 20 ? " baja" : pct <= 50 ? " media" : "";
  const ancho = Math.max(1.5, (15 * pct) / 100).toFixed(1);
  return `<span class="bateria${nivel}" title="Batería ${pct}%">` +
    `<svg viewBox="0 0 24 14" aria-hidden="true"><rect class="caja" x="1" y="1.5" width="19" height="11" rx="3"/>` +
    `<rect class="nivel" x="3" y="3.5" width="${ancho}" height="7" rx="1.5"/>` +
    `<rect x="21" y="5" width="2" height="4" rx="1" fill="currentColor"/></svg>` +
    `${pct}%${m.cargando ? icono("rayo") : ""}</span>`;
}

// --- Tarjetas de la lista -------------------------------------------------

function metaHTML(m) {
  const partes = [`<span>${icono("reloj")}${haceCuanto(m.ts)}</span>`];
  const bateria = bateriaHTML(m);
  if (bateria) partes.push(bateria);
  if (m.wifi) partes.push(`<span title="Con WiFi">${icono("wifi")}WiFi</span>`);
  return partes.join("");
}

function lineasHTML(m) {
  const mv = movimiento(m);
  // "En Casa desde hace 2 h" ya dice dónde está: no se repite "Casa" en la línea de arriba
  const enLugar = mv && !mv.mueve && mv.icono === "casa";
  const lineas = enLugar ? [] : [`<div class="linea">${icono("pin")}<span>${texto(lineaLugar(m))}</span></div>`];
  if (mv) {
    lineas.push(`<div class="linea mov${mv.mueve ? "" : " quieto"}">${icono(mv.icono)}<span>${texto(mv.texto)}</span></div>`);
  }
  for (const a of avisos(m)) lineas.push(`<div class="linea alerta">${icono("alerta")}<span>${texto(a)}</span></div>`);
  return lineas.join("");
}

function tarjeta(m) {
  const li = document.createElement("li");
  const mv = movimiento(m);
  const esYo = m.id === datos.yo;
  const km = kmDeTi(m);
  li.className = "persona" + (m.id === activo ? " activo" : "");
  li.dataset.id = m.id;
  const lado = esYo ? `<span class="tu">Tú</span>` : km != null ? `<span class="distancia" title="Distancia a ti">${distanciaTexto(km)}</span>` : "";
  const estado = esVieja(m) ? " viejo" : mv?.mueve ? " mueve" : "";
  const boton = esYo ? "<span></span>" :
    `<button type="button" class="boton-icono accion" data-privado aria-label="Mensaje a ${texto(primerNombre(m.nombre))}">${icono("chat")}</button>`;
  li.innerHTML =
    `<div class="avatar-caja">${avatarHTML(m)}${tieneUbicacion(m) ? `<span class="estado-persona${estado}"></span>` : ""}</div>` +
    // El nombre es un botón que cubre toda la tarjeta: así se llega con Tab y se abre con Enter
    `<div class="persona-cuerpo"><div class="persona-arriba"><button type="button" class="nombre abrir">${texto(m.nombre)}</button>${lado}</div>` +
    `${lineasHTML(m)}<div class="meta">${metaHTML(m)}</div></div>${boton}`;
  li.onclick = (e) => {
    if (!e.target.closest("[data-privado]")) return enfocar(m);
    if (!privadoPermitido(circuloActual())) return avisar(AVISO_PRIVADOS, true);
    elegirDestino(m.id);
  };
  return li;
}

// Mientras llega la primera respuesta de Life360
function esqueletos() {
  return Array.from({ length: 3 }, () =>
    `<li class="persona esqueleto" aria-hidden="true"><div class="avatar-caja"><div class="avatar"></div></div>` +
    `<div class="persona-cuerpo"><div class="barra-gris" style="width:60%"></div><div class="barra-gris" style="width:85%"></div>` +
    `<div class="barra-gris" style="width:40%"></div></div><span></span></li>`).join("");
}

// --- Ficha (al tocar el ícono, como la tarjeta de la app) -----------------

function recuadro(etiqueta, nombreIcono, valor, clase = "") {
  return `<div class="recuadro"><small>${icono(nombreIcono)}${etiqueta}</small><b class="${clase}">${valor}</b></div>`;
}

function fichaHTML(m) {
  const mv = movimiento(m);
  const km = kmDeTi(m);
  const esYo = m.id === datos.yo;
  const sub = mv ? `<p class="mov">${icono(mv.icono)}${texto(mv.texto)}</p>` : `<p>${icono("pin")}${texto(lineaLugar(m))}</p>`;
  const admin = m.admin ? `<span class="etiqueta-admin">Admin</span>` : "";

  const pct = m.bateria != null ? Math.round(m.bateria) : null;
  const datosFicha =
    recuadro("Distancia", "regla", esYo ? "Tú" : km != null ? distanciaTexto(km) : "—") +
    recuadro("Batería", "rayo", pct != null ? `${pct}%${m.cargando ? " <span>cargando</span>" : ""}` : "—", pct != null && pct <= 20 ? "rojo" : "") +
    recuadro("Actualizado", "reloj", haceCuanto(m.ts)) +
    recuadro("Precisión", "mira", m.precision ? `±${Math.round(m.precision)} m` : "—");

  const filas = [];
  const fila = (nombreIcono, html, clase = "") => filas.push(`<li class="${clase}">${icono(nombreIcono)}<span>${html}</span></li>`);
  fila("pin", `<strong>${texto(lineaLugar(m))}</strong>` + (m.lugar && m.direccion ? `<br>${texto(m.direccion)}` : ""));
  for (const a of avisos(m)) fila("alerta", texto(a), "rojo");
  if (m.telefono) fila("telefono", texto(m.telefono));
  if (m.correo) fila("correo", texto(m.correo));
  if (m.cuenta_desde) fila("usuario", `En Life360 desde ${mesAnio(m.cuenta_desde)}`);
  fila("wifi", m.wifi ? "Con WiFi" : "Sin WiFi (datos móviles)");
  fila("mira", `<code>${m.lat.toFixed(6)}, ${m.lon.toFixed(6)}</code>`);

  return `<div class="ficha">` +
    `<div class="ficha-cabeza${esVieja(m) ? " viejo" : mv?.mueve ? " mueve" : ""}">${avatarHTML(m)}<div><h2>${texto(m.nombre)}${admin}</h2>${sub}</div></div>` +
    `<div class="ficha-datos">${datosFicha}</div>` +
    `<ul class="ficha-lista">${filas.join("")}</ul>` +
    distanciasHTML(m) +
    `<div class="ficha-acciones">${botonesFicha(m).join("")}</div></div>`;
}

// Distancia de esta persona a cada una de las demás (la más cerca, primero)
function distanciasHTML(m) {
  const otros = (circuloActual()?.miembros || [])
    .filter((o) => o.id !== m.id && tieneUbicacion(o))
    .map((o) => ({ o, km: distanciaKm(m, o) }))
    .sort((a, b) => a.km - b.km);
  if (!otros.length) return "";
  const filas = otros.map(({ o, km }) =>
    `<li>${avatarHTML(o, "mini")}<span>${o.id === datos.yo ? "Tú" : texto(primerNombre(o.nombre))}</span><b>${distanciaTexto(km)}</b></li>`);
  return `<div class="ficha-distancias"><h3>${icono("gente")}Distancia a los demás</h3><ul>${filas.join("")}</ul></div>`;
}

function botonesFicha(m) {
  const botones = [
    enlace(`https://waze.com/ul?ll=${m.lat},${m.lon}&navigate=yes`, `${icono("navegar")}Waze`),
    enlace(`https://www.google.com/maps/dir/?api=1&destination=${m.lat},${m.lon}`, `${icono("mapa")}Google Maps`),
  ];
  const digitos = (m.telefono || "").replace(/\D/g, "");
  if (digitos) {
    botones.push(enlace(`tel:+${digitos}`, `${icono("telefono")}Llamar`), enlace(`https://wa.me/${digitos}`, `${icono("chat")}WhatsApp`));
  }
  if (m.id !== datos.yo) {
    // Un solo botón principal (vino): lo que se hace dentro del visor. Los demás abren otras apps.
    botones.push(`<button type="button" class="boton primario ancho" data-privado-id="${texto(m.id)}">${icono("enviar")}Mandarle un mensaje</button>`);
  }
  return botones;
}

mapa.getContainer().addEventListener("click", (e) => {
  const b = e.target.closest("[data-privado-id]");
  if (!b) return;
  if (!privadoPermitido(circuloActual())) return avisar(AVISO_PRIVADOS, true);
  mapa.closePopup();
  elegirDestino(b.dataset.privadoId);
});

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
      color: COLOR.vinoClaro, weight: 2.5, opacity: 1, dashArray: "6 7", lineCap: "round", interactive: false,
    }).addTo(capaDistancias);
    L.tooltip({ permanent: true, direction: "center", className: "etiqueta-distancia", interactive: false })
      .setLatLng([(m.lat + o.lat) / 2, (m.lon + o.lon) / 2])
      .setContent(`${texto(o.id === datos.yo ? "Tú" : primerNombre(o.nombre))} · ${distanciaTexto(distanciaKm(m, o))}`)
      .addTo(capaDistancias);
  }
}

// --- Marcadores -----------------------------------------------------------

// Gota con la foto y, debajo, el primer nombre (o "Tú")
function marcaHTML(m) {
  const mv = movimiento(m);
  const insignia = mv && mv.mueve ? `<span class="insignia">${icono(mv.icono)}</span>` : "";
  const nombre = m.id === datos.yo ? "Tú" : texto(primerNombre(m.nombre));
  return `<div class="pin">${avatarHTML(m)}${insignia}</div><span class="pin-nombre">${nombre}</span>`;
}

function clasesMarca(m) {
  return "marcador" + (movimiento(m)?.mueve ? " moviendo" : "") + (esVieja(m) ? " viejo" : "") + (m.id === activo ? " activo" : "");
}

// Caja de 96 × 76 px; el centro de la foto (48, 23: 40 px + aro de 3 px) cae justo en la ubicación
const ICONO = { iconSize: [96, 76], iconAnchor: [48, 23], popupAnchor: [0, -28] };

function pintarMarcador(m) {
  const divIcono = L.divIcon({ className: clasesMarca(m), html: marcaHTML(m), ...ICONO });
  let capa = capas.get(m.id);
  if (!capa) {
    capa = {
      radio: L.circle([m.lat, m.lon], { radius: m.precision || 0, color: COLOR.vino, weight: 1, fillOpacity: 0.12 }).addTo(mapa),
      marca: L.marker([m.lat, m.lon], { icon: divIcono, title: m.nombre, riseOnHover: true }).addTo(mapa),
    };
    // Leaflet ya abre la ficha al hacer clic en el ícono. Un segundo manejador
    // de clic la abría y Leaflet la volvía a cerrar al instante.
    capa.marca.bindPopup("", { ...OPCIONES_FICHA, autoPanPaddingTopLeft: margenFicha() });
    capa.marca.on("popupopen", () => {
      marcarActivo(capa.m.id);
      mostrarDistancias(capa.m);
    });
    capa.marca.on("popupclose", () => capaDistancias.clearLayers());
    capas.set(m.id, capa);
  } else {
    capa.marca.setLatLng([m.lat, m.lon]).setIcon(divIcono);
    capa.radio.setLatLng([m.lat, m.lon]).setRadius(m.precision || 0);
  }
  capa.m = m;
  // Con iniciales, el lector de pantalla leería "BR" en vez del nombre (el title no cuenta)
  capa.marca.getElement()?.setAttribute("aria-label", `${m.nombre}: ver su ficha`);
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
  const zoom = Math.max(mapa.getZoom(), 15);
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
  const partes = [];
  // Con un solo círculo no hay selector: el nombre va al inicio de esta línea
  if (circulo && datos.circulos.length < 2) partes.push(`<span><b>${texto(circulo.nombre)}</b></span>`);
  if (circulo) partes.push(`<span>${circulo.miembros.length} personas</span>`);
  if (circulo?.lugares?.length) partes.push(`<span>${circulo.lugares.length} lugares</span>`);
  if (i.creado) partes.push(`<span>desde ${mesAnio(i.creado)}</span>`);
  if (i.premium) partes.push(`<span>Premium</span>`);
  if (i.sin_leer) partes.push(`<span class="nuevo">${i.sin_leer} sin leer</span>`);
  $("infoCirculo").innerHTML = partes.join("");
  // La muestra del selector toma el color del círculo
  $("selectorCirculo").style.setProperty("--color", i.color || COLOR.vino);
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
  const cuerpo = x.texto || (x.foto ? "📷 Foto" : "");
  const privado = x.para?.length ? `<span class="privado">${icono("candado")}a ${texto(x.para.join(", "))}</span>` : "";
  const autor = x.mio ? "Tú" : texto(x.autor || "¿?");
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

// Como en cualquier chat: lo más nuevo abajo
function pintarMensajes(circulo) {
  const caja = $("mensajes");
  const msgs = [...(circulo?.mensajes || [])].reverse();
  pintarNotas(circulo);
  $("nombreChat").textContent = circulo ? circulo.nombre : "";
  const abajo = caja.scrollHeight - caja.scrollTop - caja.clientHeight < 40;
  caja.innerHTML = msgs.length ? msgs.map((x, i) => mensajeHTML(x, msgs[i - 1])).join("") : `<div class="vacio">Sin mensajes todavía</div>`;
  if (abajo) caja.scrollTop = caja.scrollHeight;
  // Punto en la pestaña Chat si llegó algo que no has visto
  const ultimo = circulo?.mensajes?.[0];
  if (pestana === "chat" || !ultimo) marcarChatVisto();
  else if (ultimoMensajeVisto === null) ultimoMensajeVisto = ultimo.id;
  else $("nuevoChat").hidden = ultimo.id === ultimoMensajeVisto || ultimo.mio;
}

// --- Mandar mensajes ------------------------------------------------------

function pintarDestinos(circulo) {
  const otros = otrosDe(circulo);
  const permitido = privadoPermitido(circulo);
  const clave = circulo.id + otros.map((m) => m.id).join() + permitido;
  if (clave === claveDestinos) return; // no rehacer el select si nada cambió
  claveDestinos = clave;
  const nombres = otros.map((m) => primerNombre(m.nombre)).join(", ");
  $("destino").innerHTML =
    `<option value="">Todo el círculo (${texto(nombres || "nadie")})</option>` +
    otros.map((m) =>
      `<option value="${texto(m.id)}" ${permitido ? "" : "disabled"}>Solo ${texto(m.nombre)}` +
      `${permitido ? "" : " (falta comprobar)"}</option>`).join("");
  if (!otros.some((m) => m.id === destino) || !permitido) destino = "";
  $("destino").value = destino;
}

function paraQuien(circulo) {
  if (!destino) {
    const nombres = otrosDe(circulo).map((m) => primerNombre(m.nombre)).join(", ");
    return `a todo «${circulo.nombre.trim()}» (${nombres || "nadie"})`;
  }
  const m = circulo.miembros.find((x) => x.id === destino);
  return `solo a ${primerNombre(m?.nombre)}`;
}

function pintarNotas(circulo) {
  if (!circulo || !datos) return;
  pintarDestinos(circulo);
  const apagado = datos.envio === false ? " apagado" : "";
  $("botonesNotas").innerHTML = `<div class="chips${apagado}">` +
    NOTAS.map((n, i) => `<button type="button" class="chip" data-accion="elegir" data-i="${i}">${texto(n)}</button>`).join("") + `</div>`;
  $("botonesNotas").hidden = $("formLibre").hidden = !!pendiente;
  $("confirmacion").innerHTML = !pendiente ? "" :
    `<div class="confirmar"><div>Enviar <b>«${texto(pendiente)}»</b> ${texto(paraQuien(circulo))}</div>` +
    `<div class="botones"><button type="button" class="boton fantasma" data-accion="cancelar">Cancelar</button>` +
    `<button type="button" class="boton primario" data-accion="enviar" ${enviando ? "disabled" : ""}>` +
    `${icono("enviar")}${enviando ? "Enviando…" : "Enviar"}</button></div></div>`;
}

function elegirDestino(id) {
  destino = id;
  claveDestinos = "";
  mostrarPestana("chat");
  pintarNotas(circuloActual());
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
  ultimoMensajeVisto = circuloActual()?.mensajes?.[0]?.id ?? null;
  $("nuevoChat").hidden = true;
}

$("tabPersonas").onclick = () => mostrarPestana("personas");
$("tabChat").onclick = () => mostrarPestana("chat");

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
      body: JSON.stringify({ circulo: circuloSel, texto: nota, para: destino ? [destino] : [] }),
    });
    const res = await r.json().catch(() => ({}));
    if (!r.ok) errorDeEnvio(res.error || `No se pudo enviar (${r.status})`);
    else if (res.comprobacion === true) avisar("Privado enviado y comprobado: ya puedes mandar privados en cualquier círculo");
    else if (res.comprobacion === false) errorDeEnvio("Se envió, pero Life360 ignoró el destinatario: los privados quedan bloqueados");
    else avisar(`«${nota}» enviado ${aQuien}`);
    if (r.ok) {
      $("textoLibre").value = "";
      actualizarContador();
    }
  } catch {
    errorDeEnvio("El visor no responde: ábrelo otra vez");
  }
  enviando = false;
  pendiente = null;
  pintar();
}

$("destino").onchange = () => {
  destino = $("destino").value;
  pintarNotas(circuloActual());
};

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
  else lista.replaceChildren(...miembros.map(tarjeta));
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
      capas.delete(id);
    }
  }
  // Si hay una ficha abierta, las líneas siguen a las personas
  const abierta = capas.get(activo);
  if (abierta?.marca.isPopupOpen()) mostrarDistancias(abierta.m);
  else capaDistancias.clearLayers();

  if (!yaEncuadre && vistos.size) {
    const puntos = miembros.filter((m) => vistos.has(m.id)).map((m) => [m.lat, m.lon]);
    // A la izquierda se suma lo que tapa el panel, para que nadie quede debajo
    mapa.fitBounds(puntos, { paddingTopLeft: [tapaPanel() + 60, 90], paddingBottomRight: [60, 60], maxZoom: 15 });
    yaEncuadre = true;
  }
}

function pintarEstado() {
  $("error").hidden = !datos?.error;
  $("textoError").textContent = datos?.error || "";
  const sinDatos = !datos?.actualizado;
  $("punto").classList.toggle("mal", !!datos?.error);
  $("punto").classList.toggle("espera", sinDatos && !datos?.error);
  $("demo").hidden = !datos?.demo;
  $("version").textContent = datos?.version ? `v${datos.version}` : "";
  if (sinDatos) {
    $("textoEstado").textContent = datos?.error ? "Sin datos" : "Pidiendo a Life360…";
    return;
  }
  $("textoEstado").textContent = `Actualizado ${haceCuanto(datos.actualizado)}`;
}

// --- Arranque -------------------------------------------------------------

async function sondear() {
  try {
    const r = await fetch("/api/estado", { cache: "no-store" });
    datos = await r.json();
    if (datos.actualizado !== ultimaVersion || ultimaVersion === null) {
      if (datos.actualizado !== ultimaVersion) $("recargar").classList.remove("girando");
      ultimaVersion = datos.actualizado;
      pintar();
    }
  } catch {
    datos = { error: "El visor se cerró. Ábrelo otra vez (iniciar.bat en Windows, ./iniciar.sh en Linux).", circulos: [] };
  }
  pintarEstado();
}

$("circulo").onchange = () => {
  circuloSel = $("circulo").value;
  yaEncuadre = false;
  pendiente = null;
  destino = "";
  ultimoMensajeVisto = null;
  mapa.closePopup();
  guardarVista();
  pintar();
};

$("recargar").onclick = async () => {
  const boton = $("recargar");
  boton.classList.add("girando");
  setTimeout(() => boton.classList.remove("girando"), 15000);
  $("textoEstado").textContent = "Pidiendo a Life360…";
  await fetch("/api/recargar", { method: "POST", headers: PROPIAS, body: "{}" }).catch(() => {});
};

if (vistaGuardada().vista === "chat") mostrarPestana("chat");
sondear();
setInterval(sondear, 5000);
