// Visor Life360: la página. Habla solo con el servidor local (127.0.0.1),
// nunca con Life360 directamente: el token se queda en el servidor.

"use strict";

// Pasado este tiempo sin actualizar, la ubicación se marca como vieja (gris)
const VIEJO_MIN = 30;
// Cabeceras que el servidor exige en los POST (así otras páginas no pueden mandar nada)
const PROPIAS = { "content-type": "application/json", "x-visor-life360": "1" };
// Quick Notes: van al chat del círculo
const NOTAS = ["❤️ ¡Te quiero!", "👋 ¡Hola!", "🏠 Ya llegué", "🚗 Voy en camino", "👍 ¡Ok!", "😘"];

const $ = (id) => document.getElementById(id);

// --- Mapa -----------------------------------------------------------------

const mapa = L.map("mapa", { zoomControl: true, worldCopyJump: true }).setView([20, 0], 2);

// OpenStreetMap: gratis y sin clave. El modo oscuro es un filtro CSS.
L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
  maxZoom: 19,
  attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>',
}).addTo(mapa);

const capas = new Map(); // id de la persona -> {marca, radio, m}
const capaLugares = L.layerGroup().addTo(mapa);

// --- Estado de la página --------------------------------------------------

let datos = null;
let circuloSel = null;
let yaEncuadre = false;
let ultimaVersion = null;
let activo = null;
let pendiente = null; // texto del mensaje mientras se confirma
let enviando = false;
let destino = ""; // "" = todo el círculo; si no, id de la persona
let claveDestinos = "";
let claveLugares = "";
let temporizadorAviso = null;

// --- Utilidades -----------------------------------------------------------

// Escapa texto para meterlo en HTML (nombres, mensajes: nunca se confía en ellos)
function texto(s) {
  const d = document.createElement("div");
  d.textContent = s ?? "";
  return d.innerHTML;
}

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
  return km < 1 ? `${Math.round(km * 1000)} m` : `${km.toFixed(1)} km`;
}

const enlace = (href, txt) =>
  `<a class="btn" href="${texto(href)}" target="_blank" rel="noopener noreferrer">${txt}</a>`;

function avisar(msg, mal = false) {
  const t = $("aviso");
  t.textContent = msg;
  t.classList.toggle("mal", mal);
  t.hidden = false;
  clearTimeout(temporizadorAviso);
  temporizadorAviso = setTimeout(() => (t.hidden = true), 4500);
}

// --- Qué está haciendo cada persona ---------------------------------------

// userActivity: Android usa in_vehicle/on_foot/...; iPhone, os_automotive/os_walking/...
const ACTIVIDADES = {
  in_vehicle: ["🚗", "En carro"], os_automotive: ["🚗", "En carro"], automotive: ["🚗", "En carro"],
  on_bicycle: ["🚲", "En bici"], cycling: ["🚲", "En bici"], os_biking: ["🚲", "En bici"],
  running: ["🏃", "Corriendo"], os_running: ["🏃", "Corriendo"],
  walking: ["🚶", "Caminando"], on_foot: ["🚶", "Caminando"], os_walking: ["🚶", "Caminando"],
  still: ["⏸", "Quieto"], os_stationary: ["⏸", "Quieto"], stationary: ["⏸", "Quieto"],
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
  if (m.manejando) return { icono: "🚗", texto: "Manejando" + vel, mueve: true };
  const act = ACTIVIDADES[m.actividad];
  if (act) return { icono: act[0], texto: act[1] + vel, mueve: act[1] !== "Quieto" };
  if (m.en_transito || (kmh && kmh >= 3)) return { icono: "➜", texto: "En movimiento" + vel, mueve: true };
  if (m.lugar && m.desde) {
    const desde = haceCuanto(m.desde);
    const txt = desde === "ahora" ? `Acaba de llegar a ${m.lugar}` : `En ${m.lugar} desde ${desde}`;
    return { icono: "📍", texto: txt, mueve: false };
  }
  if (kmh === 0) return { icono: "⏸", texto: "Quieto", mueve: false };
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

// --- Círculo actual -------------------------------------------------------

const circuloActual = () => datos?.circulos.find((c) => c.id === circuloSel);
const otrosDe = (circulo) => circulo.miembros.filter((m) => m.id !== datos.yo);
// Con 2 personas (tú + 1), un privado y un mensaje al círculo llegan a la misma persona
const privadoPermitido = (circulo) => otrosDe(circulo).length <= 1 || datos.privados;
const AVISO_PRIVADOS = "Primero comprueba los privados: manda uno en un círculo de 2 personas.";

// --- Tarjetas de la lista -------------------------------------------------

function avatarHTML(m) {
  const viejo = !m.ts || (Date.now() / 1000 - m.ts) / 60 > VIEJO_MIN;
  const div = document.createElement("div");
  div.className = "avatar" + (viejo ? " viejo" : "");
  if (m.avatar) div.style.backgroundImage = `url("${m.avatar}")`;
  else div.textContent = iniciales(m.nombre);
  return div.outerHTML;
}

function metaHTML(m) {
  const partes = [`<span>${haceCuanto(m.ts)}</span>`];
  if (m.bateria != null) {
    const baja = m.bateria <= 20 ? " baja" : "";
    partes.push(`<span class="bateria${baja}">🔋 ${Math.round(m.bateria)}%${m.cargando ? " ⚡" : ""}</span>`);
  }
  if (m.wifi) partes.push(`<span>📶 WiFi</span>`);
  return partes.join("");
}

function movHTML(m) {
  const mv = movimiento(m);
  const av = avisos(m).map((a) => `<div class="aviso">⚠ ${texto(a)}</div>`).join("");
  return (mv ? `<div class="mov${mv.mueve ? "" : " quieto"}">${mv.icono} ${texto(mv.texto)}</div>` : "") + av;
}

function tarjeta(m) {
  const li = document.createElement("li");
  li.dataset.id = m.id;
  li.classList.toggle("activo", m.id === activo);
  const boton = m.id !== datos.yo ? `<button type="button" class="privar" data-privado>✉ Mensaje</button>` : "";
  li.innerHTML =
    `${avatarHTML(m)}<div><div class="nombre">${texto(m.nombre)}</div>` +
    `<div class="lugar">${texto(lineaLugar(m))}</div>${movHTML(m)}` +
    `<div class="meta">${metaHTML(m)}</div>${boton}</div>`;
  li.onclick = (e) => {
    if (!e.target.closest("[data-privado]")) return enfocar(m);
    if (!privadoPermitido(circuloActual())) return avisar(AVISO_PRIVADOS, true);
    elegirDestino(m.id);
  };
  return li;
}

// --- Ficha (al tocar el ícono, como la tarjeta de la app) -----------------

function fichaHTML(m) {
  const yo = circuloActual()?.miembros.find((x) => x.id === datos.yo);
  const filas = [];
  const fila = (icono, html) => html && filas.push(`<div class="fila"><span>${icono}</span><span>${html}</span></div>`);

  fila("📍", texto(lineaLugar(m)) + (m.lugar && m.direccion ? `<br><small>${texto(m.direccion)}</small>` : ""));
  const mv = movimiento(m);
  if (mv) fila(mv.icono, texto(mv.texto));
  if (yo && yo.lat != null && m.id !== yo.id) {
    fila("📏", `A ${distanciaTexto(distanciaKm(yo, m))} de ti (en línea recta)`);
  }
  fila("🕒", `Ubicación ${haceCuanto(m.ts)}` + (m.precision ? ` · ±${Math.round(m.precision)} m` : ""));
  if (m.bateria != null) {
    fila("🔋", `${Math.round(m.bateria)}%${m.cargando ? " · cargando" : ""} · ${m.wifi ? "con WiFi" : "sin WiFi"}`);
  }
  for (const a of avisos(m)) fila("⚠", `<span class="rojo">${texto(a)}</span>`);
  if (m.telefono) fila("📞", texto(m.telefono));
  if (m.correo) fila("✉️", texto(m.correo));
  const cuenta = [m.admin ? "Admin del círculo" : "", m.cuenta_desde ? `En Life360 desde ${mesAnio(m.cuenta_desde)}` : ""];
  fila("👤", cuenta.filter(Boolean).join(" · "));
  fila("🌐", `<code>${m.lat.toFixed(6)}, ${m.lon.toFixed(6)}</code>`);

  return `<div class="ficha"><div class="cabeza">${avatarHTML(m)}<b>${texto(m.nombre)}</b></div>` +
         `${filas.join("")}<div class="botones">${botonesFicha(m).join("")}</div></div>`;
}

function botonesFicha(m) {
  const botones = [
    enlace(`https://waze.com/ul?ll=${m.lat},${m.lon}&navigate=yes`, "🚙 Waze"),
    enlace(`https://www.google.com/maps/dir/?api=1&destination=${m.lat},${m.lon}`, "🗺️ Google Maps"),
  ];
  const digitos = (m.telefono || "").replace(/\D/g, "");
  if (digitos) botones.push(enlace(`tel:+${digitos}`, "📞 Llamar"), enlace(`https://wa.me/${digitos}`, "💬 WhatsApp"));
  if (m.id !== datos.yo) {
    botones.push(`<button type="button" class="btn" data-privado-id="${texto(m.id)}">✉ Mensaje</button>`);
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

// --- Marcadores -----------------------------------------------------------

function marcaHTML(m) {
  const mv = movimiento(m);
  return avatarHTML(m) + (mv && mv.mueve ? `<span class="insignia">${mv.icono}</span>` : "");
}

function pintarMarcador(m) {
  const mueve = movimiento(m)?.mueve;
  const icono = L.divIcon({
    className: "marca" + (mueve ? " moviendo" : ""),
    html: marcaHTML(m),
    iconSize: [40, 40],
    iconAnchor: [20, 20],
  });
  let capa = capas.get(m.id);
  if (!capa) {
    capa = {
      radio: L.circle([m.lat, m.lon], { radius: m.precision || 0, color: "#8e3b50", weight: 1, fillOpacity: 0.12 }).addTo(mapa),
      marca: L.marker([m.lat, m.lon], { icon: icono, title: m.nombre }).addTo(mapa),
    };
    // Leaflet ya abre la ficha al hacer clic en el ícono. Un segundo manejador
    // de clic la abría y Leaflet la volvía a cerrar al instante.
    capa.marca.bindPopup("", { maxWidth: 320, minWidth: 260, className: "popup-ficha" });
    capa.marca.on("popupopen", () => marcarActivo(capa.m.id));
    capas.set(m.id, capa);
  } else {
    capa.marca.setLatLng([m.lat, m.lon]).setIcon(icono);
    capa.radio.setLatLng([m.lat, m.lon]).setRadius(m.precision || 0);
  }
  capa.m = m;
  // setPopupContent actualiza la ficha abierta en vez de crear otra encima
  capa.marca.setPopupContent(fichaHTML(m));
}

function marcarActivo(id) {
  activo = id;
  document.querySelectorAll("li").forEach((li) => li.classList.toggle("activo", li.dataset.id === id));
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
  mapa.flyTo([m.lat, m.lon], Math.max(mapa.getZoom(), 16), { duration: 0.8 });
}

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
      radius: radio, color: "#c9a45c", weight: 1.5, dashArray: "5 5", fillOpacity: 0.06, interactive: false,
    }).addTo(capaLugares);
    // La etiqueta va en el borde de arriba para no tapar a quien esté adentro (1° de latitud ≈ 111 320 m)
    L.tooltip({ permanent: true, direction: "top", className: "etiqueta-lugar", interactive: false })
      .setLatLng([p.lat + radio / 111320, p.lon])
      .setContent(`🏠 ${texto(p.nombre)}`)
      .addTo(capaLugares);
  }
}

function pintarInfoCirculo(circulo) {
  const i = circulo?.info || {};
  const partes = [];
  if (circulo) partes.push(`${circulo.miembros.length} miembros`);
  if (circulo?.lugares?.length) partes.push(`${circulo.lugares.length} lugares`);
  if (i.creado) partes.push(`creado ${mesAnio(i.creado)}`);
  if (i.premium) partes.push("Premium");
  if (i.sin_leer) partes.push(`${i.sin_leer} sin leer`);
  $("infoCirculo").textContent = partes.join(" · ");
  $("infoCirculo").style.borderColor = i.color || "transparent";
}

// --- Chat -----------------------------------------------------------------

const SOLO_EMOJI = /^[\p{Extended_Pictographic}\p{Emoji_Component}‍️\s]+$/u;

function mensajeHTML(x) {
  const emoji = SOLO_EMOJI.test(x.texto) && !/^\d+$/.test(x.texto.trim()) ? " emoji" : "";
  const cuerpo = x.texto || (x.foto ? "📷 Foto" : "");
  const privado = x.para?.length ? `<span class="privado">🔒 a ${texto(x.para.join(", "))}</span>` : "";
  return `<div class="msg"><b>${texto(x.autor || "¿?")}</b>${privado}<span class="cuando">${haceCuanto(x.ts)}</span>` +
         `<div class="txt${emoji}">${texto(cuerpo)}</div></div>`;
}

function pintarMensajes(circulo) {
  const msgs = circulo?.mensajes || [];
  pintarNotas(circulo);
  $("mensajes").innerHTML = msgs.length ? msgs.map(mensajeHTML).join("") : `<div class="msg vacio">Sin mensajes todavía</div>`;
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
      `<option value="${texto(m.id)}" ${permitido ? "" : "disabled"}>🔒 Solo ${texto(m.nombre)}` +
      `${permitido ? "" : " (falta comprobar)"}</option>`).join("");
  if (!otros.some((m) => m.id === destino) || !permitido) destino = "";
  $("destino").value = destino;
}

function paraQuien(circulo) {
  if (!destino) return `a todo «${circulo.nombre.trim()}»`;
  const m = circulo.miembros.find((x) => x.id === destino);
  return `solo a ${primerNombre(m?.nombre)} 🔒`;
}

function pintarNotas(circulo) {
  if (!circulo || !datos) return;
  pintarDestinos(circulo);
  const apagado = datos.envio === false ? " apagado" : "";
  $("botonesNotas").innerHTML = `<div class="reacciones${apagado}">` +
    NOTAS.map((n, i) => `<button type="button" data-accion="elegir" data-i="${i}">${texto(n)}</button>`).join("") + `</div>`;
  $("botonesNotas").hidden = $("formLibre").hidden = !!pendiente;
  $("confirmacion").innerHTML = !pendiente ? "" :
    `<div class="confirmar"><span>Enviar <b>${texto(pendiente)}</b> ${texto(paraQuien(circulo))}</span>` +
    `<button type="button" data-accion="enviar" ${enviando ? "disabled" : ""}>${enviando ? "Enviando…" : "Enviar"}</button>` +
    `<button type="button" data-accion="cancelar" class="sec">Cancelar</button></div>`;
}

function elegirDestino(id) {
  destino = id;
  claveDestinos = "";
  pintarNotas(circuloActual());
  $("textoLibre").focus();
}

async function enviarMensaje(nota) {
  enviando = true;
  pintar();
  const aQuien = paraQuien(circuloActual());
  try {
    const r = await fetch("/api/mensaje", {
      method: "POST",
      headers: PROPIAS,
      body: JSON.stringify({ circulo: circuloSel, texto: nota, para: destino ? [destino] : [] }),
    });
    const res = await r.json().catch(() => ({}));
    if (!r.ok) avisar(res.error || `No se pudo enviar (${r.status})`, true);
    else if (res.comprobacion === true) avisar("Privado enviado y comprobado ✓: ya puedes mandar privados en cualquier círculo");
    else if (res.comprobacion === false) avisar("Se envió, pero Life360 ignoró el destinatario: los privados quedan bloqueados", true);
    else avisar(`«${nota}» enviado ${aQuien}`);
    if (r.ok) $("textoLibre").value = "";
  } catch {
    avisar("El visor no responde: ábrelo otra vez", true);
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
  if (accion === "elegir") pendiente = NOTAS[+boton.dataset.i];
  else if (accion === "cancelar") pendiente = null;
  else if (accion === "enviar") return enviarMensaje(pendiente);
  pintarNotas(circuloActual());
};

// --- Pintar todo ----------------------------------------------------------

function pintarSelectorCirculos() {
  const sel = $("circulo");
  sel.hidden = datos.circulos.length < 2;
  if (sel.options.length !== datos.circulos.length) {
    sel.innerHTML = datos.circulos.map((c) => `<option value="${texto(c.id)}">${texto(c.nombre)}</option>`).join("");
    if (circuloSel) sel.value = circuloSel;
  }
  circuloSel = sel.value || datos.circulos[0]?.id;
}

function pintar() {
  if (!datos) return;
  pintarSelectorCirculos();
  const circulo = circuloActual();
  const miembros = circulo ? circulo.miembros : [];
  pintarMensajes(circulo);
  pintarLugares(circulo);
  pintarInfoCirculo(circulo);

  const lista = $("lista");
  lista.replaceChildren(...miembros.map(tarjeta));

  const vistos = new Set();
  for (const m of miembros) {
    if (m.lat == null || !m.comparte) continue;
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
  if (!yaEncuadre && vistos.size) {
    const puntos = miembros.filter((m) => vistos.has(m.id)).map((m) => [m.lat, m.lon]);
    mapa.fitBounds(puntos, { padding: [60, 60], maxZoom: 15 });
    yaEncuadre = true;
  }
}

function pintarEstado() {
  const err = $("error");
  err.hidden = !datos?.error;
  err.textContent = datos?.error || "";
  $("punto").classList.toggle("mal", !!datos?.error);
  $("demo").hidden = !datos?.demo;
  $("version").textContent = datos?.version ? `v${datos.version}` : "";
  if (!datos?.actualizado) {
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
    if (datos.actualizado !== ultimaVersion) {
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
  pintar();
};

$("recargar").onclick = async () => {
  $("textoEstado").textContent = "Pidiendo a Life360…";
  await fetch("/api/recargar", { method: "POST", headers: PROPIAS, body: "{}" }).catch(() => {});
};

sondear();
setInterval(sondear, 5000);
