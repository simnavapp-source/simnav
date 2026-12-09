// Mensagem de boas-vindas do Alex: deixa claro que é um pré-atendimento e que
// a equipe assume a conversa depois.
const assert = require("assert");
const fs = require("fs");
const path = require("path");

const root = path.join(__dirname, "..");
const support = fs.readFileSync(path.join(root, "simnav", "static", "support.js"), "utf8");

let checks = 0;
function ok(condition, message) {
  assert.ok(condition, message);
  checks += 1;
}

ok(support.includes("pré-atendimento"), "boas-vindas não menciona o pré-atendimento");
ok(support.includes("descreva o máximo de") && support.includes("detalhes"),
  "boas-vindas não pede o máximo de detalhes");
ok(support.includes("desenvolvedor") && support.includes("continuar o atendimento"),
  "boas-vindas não avisa que a equipe continuará o atendimento");
ok(support.includes("Assim que possível"), "boas-vindas não promete retorno da equipe");

console.log(`support_welcome: ok (${checks} verificações)`);
