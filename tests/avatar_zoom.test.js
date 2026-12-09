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
ok(css.includes("width: min(88vw, 88vh, 860px)"), "foto ampliada sem tamanho máximo");
// A foto ampliada precisa ficar acima da ajuda (9200) e do suporte (9000).
ok(css.includes("z-index: 9500"), "foto ampliada pode ficar atrás das janelas");
ok(zoom.includes("data-fullsrc"), "zoom não usa a foto original");
ok(zoom.includes("fullSource") && zoom.includes("(-sm)(\\.png)"),
  "zoom não deriva a foto original quando falta data-fullsrc");
ok(help.includes('class: "help-avatar"') &&
  help.includes('"data-fullsrc": HELP_AVATAR_FULL'),
  "avatar das bolhas da ajuda abriria a miniatura leve");
ok(support.includes("avatar-alex-sm.png") && support.includes("avatar-alex.png") &&
  support.includes("data-fullsrc"),
  "suporte deve usar miniatura leve e a foto original ao ampliar");
// O WebView2 guarda a imagem por URL. Sem um token de versão o zoom continuava
// abrindo uma cópia antiga de 256 px mesmo com a foto de 1024 px em disco.
ok(/avatar-alex\.png\?v=/.test(support) && /avatar-alex-sm\.png\?v=/.test(support),
  "fotos do Alex precisam de token de cache na URL");
ok(/avatar-marina\.png\?v=/.test(help) && /avatar-marina-sm\.png\?v=/.test(help),
  "fotos da Marina precisam de token de cache na URL");

// As fotos originais precisam estar em alta resolução; a miniatura é só para a
// interface. Lê o IHDR do PNG para conferir a largura/altura.
function pngSize(file) {
  const buf = fs.readFileSync(file);
  if (buf.slice(0, 8).toString("hex") !== "89504e470d0a1a0a") return null;
  return { width: buf.readUInt32BE(16), height: buf.readUInt32BE(20) };
}
["avatar-alex.png", "avatar-marina.png"].forEach((name) => {
  const size = pngSize(path.join(root, "simnav", "static", "assets", "icons", name));
  ok(size && size.width >= 900 && size.height >= 900,
    `${name} deveria estar em alta resolução (1024 px)`);
});
["avatar-alex-sm.png", "avatar-marina-sm.png"].forEach((name) => {
  const size = pngSize(path.join(root, "simnav", "static", "assets", "icons", name));
  ok(size && size.width <= 256 && size.height <= 256,
    `${name} deveria continuar sendo miniatura leve`);
});

console.log(`avatar_zoom: ok (${checks} verificações)`);
