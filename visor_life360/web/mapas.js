// Los mapas de fondo: de día, de noche y satélite. Los tres son gratis y sin clave.
//
// Día y noche salen de OpenFreeMap (datos de OpenStreetMap). Son vectoriales: llegan las formas y el
// navegador las dibuja con los colores de aquí abajo, nítidas a cualquier zoom. Los dibuja MapLibre,
// que pesa ~1 MB: se baja aparte, después de la página, y no se baja si usas el satélite.
// Si algo falla (sin WebGL, el servidor no contesta), queda el mapa normal de OpenStreetMap.

"use strict";

const CDN = "https://cdn.jsdelivr.net/npm/";
// Con integrity, el navegador rechaza el archivo si no es exactamente el que se revisó
const MAPLIBRE = [
  ["maplibre-gl@5.24.2/dist/maplibre-gl.js", "sha384-X6kbdejl82fAIaiA17OIV7LfhWyT6rQvwuUjE6h1+vcrMM+DMjVkzy6lgHDrNksF"],
  ["@maplibre/maplibre-gl-leaflet@0.1.4/leaflet-maplibre-gl.js", "sha384-tXYNKOHx4T02jMP7YYCtBxPIv1B5gaA5mcVPBzqMp6d7VzWzxJgI2aWF/nJLrQdS"],
];
const ESTILO_BASE = "https://tiles.openfreemap.org/styles/bright";
const CREDITO_OSM = '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>';

// Lo que el estilo base trae de más para ver personas: cada parada de bus y las flechas de sentido
// desde lejos. Quedan las estaciones y aeropuertos, y las flechas de cerca.
const AJUSTES = {
  poi_transit: { filter: ["match", ["get", "class"], ["airport", "rail"], true, false] },
  road_oneway: { minzoom: 17 },
  road_oneway_opposite: { minzoom: 17 },
};

const COLORES_MAPA = {
  // Como el de la app: suelo casi blanco, calles blancas, carreteras amarillas, parques menta
  colores: {
    suelo: "#f4f5f3", barrio: "#eff1f0", edificio: "#e7e9ec", bordeEdificio: "#d8dce1",
    parque: "#cfeecb", bosque: "#c2e5be", agua: "#9ad7ee", arena: "#f5edd3", salud: "#fbe8ea", escuela: "#eceffa",
    calle: "#ffffff", bordeCalle: "#d6dbe1", avenida: "#ffffff", bordeAvenida: "#c2cad4",
    carretera: "#ffe29a", bordeCarretera: "#eec25f", sendero: "#cdbfa9", riel: "#c3c9d1", limite: "#a9b1bd",
    texto: "#36404e", textoSuave: "#5f6b7b", textoAgua: "#2b7596", halo: "#ffffff", iconos: 1,
  },
  // Azul pizarra, no negro: las calles son más claras que el suelo y los parques siguen verdes
  noche: {
    suelo: "#242b39", barrio: "#272f3e", edificio: "#2e3748", bordeEdificio: "#39445a",
    parque: "#25453d", bosque: "#223e38", agua: "#173a57", arena: "#3a3a3c", salud: "#3a2f3d", escuela: "#2e3550",
    calle: "#3d485d", bordeCalle: "#1f2532", avenida: "#4d5a74", bordeAvenida: "#1f2532",
    carretera: "#80704a", bordeCarretera: "#262b36", sendero: "#55607a", riel: "#48546c", limite: "#6b7892",
    texto: "#dbe3ef", textoSuave: "#a3b0c5", textoAgua: "#86bfe4", halo: "#1f2532", iconos: 0.8,
  },
};

// El color de cada capa del estilo base, según qué dibuja (sus nombres vienen de OpenMapTiles)
function pintarCapa(capa, c) {
  const id = capa.id;
  const p = { ...capa.paint };
  if (capa.type === "background") p["background-color"] = c.suelo;
  if (capa.type === "fill") {
    p["fill-color"] = /water/.test(id) ? c.agua : /wood/.test(id) ? c.bosque
      : /grass|park|cemetery/.test(id) ? c.parque : /sand/.test(id) ? c.arena
      : /building/.test(id) ? c.edificio : /hospital/.test(id) ? c.salud : /school/.test(id) ? c.escuela
      : /highway-area|aeroway/.test(id) ? c.calle : /landuse/.test(id) ? c.barrio : c.suelo;
    delete p["fill-outline-color"];
    if (id === "building-top") p["fill-outline-color"] = c.bordeEdificio;
  }
  if (capa.type === "line") {
    const porClase = (carretera, avenida, calle) => ["match", ["get", "class"], ["motorway", "trunk"], carretera,
      ["primary", "secondary", "tertiary"], avenida, calle];
    p["line-color"] = /water|ferry/.test(id) ? c.agua : /rail|cablecar/.test(id) ? c.riel
      : /boundary/.test(id) ? c.limite : /path-casing|pier/.test(id) ? c.suelo : /path/.test(id) ? c.sendero
      : /casing/.test(id) ? porClase(c.bordeCarretera, c.bordeAvenida, c.bordeCalle)
      : porClase(c.carretera, c.avenida, c.calle);
  }
  const l = { ...capa.layout };
  if (capa.type === "symbol") {
    p["icon-opacity"] = c.iconos;
    if (l["text-field"] && !/shield/.test(id)) {
      p["text-color"] = /water/.test(id) ? c.textoAgua : /^label_(city|town|country)/.test(id) ? c.texto : c.textoSuave;
      p["text-halo-color"] = c.halo;
      p["text-halo-width"] = Math.max(1, typeof p["text-halo-width"] === "number" ? p["text-halo-width"] : 1);
      if (IDIOMA === "es") l["text-field"] = ["coalesce", ["get", "name:es"], l["text-field"]];
    }
  }
  return { ...capa, ...AJUSTES[id], paint: p, layout: l };
}

const bajarScript = ([ruta, integrity]) => new Promise((listo, fallo) => {
  document.head.append(Object.assign(document.createElement("script"),
    { src: CDN + ruta, integrity, crossOrigin: "anonymous", onload: listo, onerror: () => fallo(new Error(ruta)) }));
});

let base = null; // MapLibre y el estilo se bajan una sola vez
function bajarBase() {
  base ??= Promise.all([
    bajarScript(MAPLIBRE[0]).then(() => bajarScript(MAPLIBRE[1])), // en orden: el segundo usa el primero
    fetch(ESTILO_BASE).then((r) => (r.ok ? r.json() : Promise.reject(new Error(`estilo ${r.status}`)))),
  ]).then(([, estilo]) => estilo).catch((e) => { base = null; throw e; });
  return base;
}

async function capaVectorial(cual) {
  const estilo = await bajarBase();
  return L.maplibreGL({
    style: { ...estilo, layers: estilo.layers.map((x) => pintarCapa(x, COLORES_MAPA[cual])) },
    attributionControl: {
      customAttribution: `<a href="https://openfreemap.org">OpenFreeMap</a> <a href="https://www.openmaptiles.org/">&copy; OpenMapTiles</a> ${CREDITO_OSM}`,
    },
  });
}

const capaSimple = () => L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", { maxNativeZoom: 19, maxZoom: 20, attribution: CREDITO_OSM });

// Fotos de Esri y, encima, calles y nombres. En el campo no siempre hay foto de muy cerca: desde el
// zoom 18 se estira la última en vez de dejar cuadros vacíos.
function capaSatelite() {
  const esri = (servicio, extra) => L.tileLayer(
    `https://server.arcgisonline.com/ArcGIS/rest/services/${servicio}/MapServer/tile/{z}/{y}/{x}`, { maxZoom: 20, ...extra });
  return L.layerGroup([
    esri("World_Imagery", {
      maxNativeZoom: 18, zIndex: 1,
      attribution: 'Fotos &copy; <a href="https://www.esri.com">Esri</a>, Maxar, Earthstar Geographics, GIS User Community',
    }),
    esri("Reference/World_Transportation", { maxNativeZoom: 19, zIndex: 2, opacity: 0.8 }),
    esri("Reference/World_Boundaries_and_Places", { maxNativeZoom: 19, zIndex: 3 }),
  ]);
}

let fondo = { cual: null, capa: null };
async function ponerFondo(mapa, cual) {
  if (fondo.cual === cual) return;
  fondo.capa?.remove();
  const este = fondo = { cual, capa: null };
  let capa;
  try {
    capa = cual === "satelite" ? capaSatelite() : await capaVectorial(cual);
    if (fondo !== este) return; // mientras se bajaba, eligió otro
    capa.addTo(mapa);
    // Algunos lugares piden un ícono que el estilo no trae: queda solo el nombre
    const gl = capa.getMaplibreMap?.();
    gl?.on("styleimagemissing", ({ id }) => gl.hasImage(id) || gl.addImage(id, { width: 1, height: 1, data: new Uint8Array(4) }));
  } catch (e) {
    console.warn("Mapa vectorial no disponible, sigo con OpenStreetMap:", e);
    if (fondo !== este) return;
    try { capa?.remove(); } catch { /* quedó a medio poner */ }
    capa = capaSimple().addTo(mapa);
  }
  este.capa = capa;
}
