// Tela "Sobre o SimNav": card em Miscelâneos, rota própria, identidade,
// licença, avisos de navdata e atalhos para suporte, termos e atualizações.
const assert = require('assert');
const fs = require('fs');
const path = require('path');

const root = path.join(__dirname, '..');
const app = fs.readFileSync(path.join(root, 'simnav', 'static', 'app.js'), 'utf8');
const html = fs.readFileSync(path.join(root, 'simnav', 'static', 'index.html'), 'utf8');
const css = fs.readFileSync(path.join(root, 'simnav', 'static', 'style.css'), 'utf8');

let checks = 0;
function ok(condition, message) {
  assert.ok(condition, message);
  checks += 1;
}

ok(html.includes('id="view-sobre"'), 'tela Sobre precisa existir no index');
ok(html.includes("navigate('#/sobre')"), 'card de Miscelâneos precisa abrir a tela Sobre');
ok(app.includes('"#/sobre": "sobre"'), 'a rota #/sobre precisa mapear para a view sobre');
ok(html.includes('>Sobre o SimNav<'), 'card e título precisam usar "Sobre o SimNav"');

ok(html.includes('De <b>Piloto</b> para <b>Piloto</b>'),
  'a frase de identidade precisa destacar "De Piloto para Piloto"');
ok(html.includes('class="about-claim"'), 'a frase de identidade precisa de destaque visual');
ok(css.includes('.about-claim b'), 'o destaque de Piloto precisa de estilo próprio');

ok(html.includes('não é gratuito') && html.includes('licença') && html.includes('trial'),
  'a tela Sobre precisa deixar claro que o app é licenciado, não gratuito');
ok(html.includes('beta testers'), 'a fase de teste da licença precisa ser mencionada');
ok(html.includes('não vende, não distribui e não redistribui'),
  'o aviso de navdata precisa ficar visível na tela Sobre');
ok(html.includes('responsável por possuir a licença dos dados'),
  'o usuário precisa ser responsabilizado pela licença dos dados');
ok(html.includes('Não use como fonte única ou para navegação real'),
  'o limite de uso real precisa estar explícito');
ok(html.includes('não é afiliado') && html.includes('ANAC') && html.includes('FAA') &&
  html.includes('EASA') && html.includes('Navigraph'),
  'o aviso de não afiliação precisa citar as entidades e provedores');

ok(html.includes('id="about-version"') && html.includes('id="about-version-foot"') &&
  html.includes('id="about-platform"'),
  'a tela Sobre precisa mostrar versão e plataforma reais');
ok(app.includes('about-version-foot') && app.includes('about-platform') &&
  app.includes('Windows 64 bits'),
  'loadAppVersion precisa preencher versão e plataforma da tela Sobre');

ok(html.includes('id="about-support"') && app.includes('about-support') &&
  app.includes('getElementById("support-open")'),
  'Fale conosco precisa reutilizar o suporte existente');
ok(html.includes('id="about-terms"') && app.includes('about-terms') &&
  app.includes('overlay.classList.remove("hidden")'),
  'Termos e condições precisa abrir o modal existente');
ok(html.includes('id="about-updates"') && app.includes('about-updates') &&
  app.includes('checkAppUpdate') && app.includes('cfg-card-updates'),
  'Verificar atualizações precisa reutilizar o fluxo de Configurações');

ok(html.includes('href="#/sobre"'), 'Configurações precisa ter um link discreto para Sobre');
ok(html.includes('id="about-support"') && html.includes('Fale conosco'),
  'a tela precisa do botão Fale conosco');
ok(html.includes('Feito de Piloto para Piloto'),
  'o rodapé precisa reforçar a identidade do app');

ok(css.includes('.about-hero') && css.includes('.about-legal') && css.includes('.about-actions'),
  'a tela Sobre precisa de estilos próprios');
ok(html.includes('sobre1') && /style\.css\?[^"]*sobre1/.test(html) && /app\.js\?[^"]*sobre1/.test(html),
  'cache-bust precisa incluir a tela Sobre em CSS e JS');

console.log(`about_screen: ok (${checks} verificações)`);
