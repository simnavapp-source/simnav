// Toolbar de camadas fixada (pino) não pode ser recolhida por um arrasto no
// mapa. A fita métrica precisa ajustar o mapa sem reabrir a barra a cada vez.
const assert = require("assert");
const fs = require("fs");
const path = require("path");

const root = path.join(__dirname, "..");
const app = fs.readFileSync(path.join(root, "simnav", "static", "app.js"), "utf8");

let checks = 0;
function ok(condition, message) {
  assert.ok(condition, message);
  checks += 1;
}

const dock = app.slice(
  app.indexOf("function setupMapToolbarDock("),
  app.indexOf("// ---------- Espaços aéreos do Brasil")
);
ok(dock.length > 0, "setupMapToolbarDock não encontrada");
ok(dock.includes("let pressStart = null;"), "início do gesto não é registrado");
ok(dock.includes("document.addEventListener(\"pointerdown\""),
  "pointerdown fora da toolbar não é observado");
ok(dock.includes("Math.hypot(ev.clientX - pressStart.x, ev.clientY - pressStart.y) > 8"),
  "arrasto no mapa não é distinguido de um clique");
ok(dock.includes("if (dragged) return;"),
  "clique sintetizado do arrasto ainda solta o pino");
ok(dock.includes('ev.target.closest(".leaflet-container")'),
  "clique/zoom no mapa ainda solta o pino da toolbar");
ok(dock.includes("host._maptoolPinned = true;") &&
  dock.includes("setMapToolbarOpen(host, true);"),
  "toggle da toolbar não fixa/abre a barra");

console.log(`maptool_lock: ok (${checks} verificações)`);
