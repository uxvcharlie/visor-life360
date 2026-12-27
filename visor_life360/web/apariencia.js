// Colores del visor y tipo de mapa. Va en el <head>, antes de pintar nada: así la página abre
// de una vez con lo que elegiste, sin un destello con los colores de siempre.
// Los colores de cada paleta están en estilos.css; aquí solo se elige cuál.

"use strict";

const PALETAS = ["ciruela", "oceano", "selva", "atardecer", "neon", "clara"];
const MAPAS = ["noche", "colores", "satelite"];
const CLAVE_PALETA = "visor-life360-paleta";
const CLAVE_MAPA = "visor-life360-mapa";

const Apariencia = (() => {
  const leer = (clave, validos) => {
    try {
      const v = localStorage.getItem(clave);
      return validos.includes(v) ? v : null;
    } catch { return null; /* sin almacenamiento */ }
  };
  const guardar = (clave, valor) => {
    try { localStorage.setItem(clave, valor); } catch { /* sin almacenamiento */ }
  };
  let paleta = leer(CLAVE_PALETA, PALETAS) || "ciruela";
  let mapa = leer(CLAVE_MAPA, MAPAS); // null = no ha elegido: depende de la paleta

  const mapaActual = () => mapa || (paleta === "clara" ? "colores" : "noche");
  function aplicar() {
    document.documentElement.dataset.paleta = paleta;
    document.documentElement.dataset.mapa = mapaActual();
  }
  aplicar();

  return {
    get paleta() { return paleta; },
    get mapa() { return mapaActual(); },
    elegirPaleta(v) { if (PALETAS.includes(v)) { paleta = v; guardar(CLAVE_PALETA, v); aplicar(); } },
    elegirMapa(v) { if (MAPAS.includes(v)) { mapa = v; guardar(CLAVE_MAPA, v); aplicar(); } },
  };
})();
