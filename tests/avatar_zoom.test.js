// Foto de perfil de Alex/Marina expandível, como no WhatsApp: clique abre a
// versão grande nos avatares do suporte e da ajuda.
const assert = require("assert");
const fs = require("fs");
const path = require("path");

const root = path.join(__dirname, "..");
const css = fs.readFileSync(path.join(root, "simnav", "static", "style.css"), "utf8");
const html = fs.readFileSync(path.join(root, "simnav", "static", "index.html"), "utf8");
const zoom = fs.readFileSync(path.join(root, "simnav", "static", "avatar-zoom.js"), "utf8");
const help = fs.readFileSync(path.join(root, "simnav", "static", "help.js"), "utf8");
const support = fs.readFileSync(path.join(root, "simnav", "static", "support.js"), "utf8");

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
// A foto ampliada precisa ficar acima da ajuda (9200) e do suporte (9000).
ok(css.includes("z-index: 9500"), "foto ampliada pode ficar atrás das janelas");
ok(zoom.includes("data-fullsrc"), "zoom não usa a foto original");
ok(help.includes("avatar-marina-sm.png") && help.includes("avatar-marina.png") &&
  help.includes("data-fullsrc"),
  "ajuda deve usar miniatura leve e a foto original ao ampliar");
ok(support.includes("avatar-alex-sm.png") && support.includes("avatar-alex.png") &&
  support.includes("data-fullsrc"),
  "suporte deve usar miniatura leve e a foto original ao ampliar");

console.log(`avatar_zoom: ok (${checks} verificações)`);
