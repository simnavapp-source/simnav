// Foto de perfil de Alex/Marina expandível, como no WhatsApp: clique abre a
// versão grande nos avatares do suporte e da ajuda.
const assert = require("assert");
const fs = require("fs");
const path = require("path");

const root = path.join(__dirname, "..");
const css = fs.readFileSync(path.join(root, "simnav", "static", "style.css"), "utf8");
const html = fs.readFileSync(path.join(root, "simnav", "static", "index.html"), "utf8");
const zoom = fs.readFileSync(path.join(root, "simnav", "static", "avatar-zoom.js"), "utf8");

let checks = 0;
function ok(condition, message) {
  assert.ok(condition, message);
  checks += 1;
}

ok(html.includes('src="avatar-zoom.js'), "script do zoom de avatar não carregado");
ok(zoom.includes("assets\\/icons\\/avatar-") || zoom.includes("assets/icons/avatar-"),
  "zoom não reconhece os avatares do app");
ok(zoom.includes('addEventListener("click"') && zoom.includes("preventDefault"),
  "clique no avatar não é interceptado");
ok(zoom.includes("Escape") && zoom.includes("closeZoom"),
  "fechamento por Esc ausente");
ok(zoom.includes('aria-modal') && zoom.includes('role", "dialog"'),
  "visualização do avatar sem semântica de diálogo");
ok(css.includes(".avatar-zoom") && css.includes(".avatar-zoom__img") &&
  css.includes(".avatar-zoom__close"),
  "estilo da foto ampliada ausente");
ok(css.includes("cursor: zoom-in"), "avatar não indica que é clicável");
ok(zoom.includes("width: min(70vw") === false, "tamanho deve ficar no CSS");
ok(css.includes("width: min(70vw, 70vh, 520px)"), "foto ampliada sem tamanho máximo");

console.log(`avatar_zoom: ok (${checks} verificações)`);
