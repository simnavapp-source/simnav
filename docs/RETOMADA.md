# Retomada do SimNav — estado em 2026-12-09

Documento de passagem para continuar o trabalho depois de formatar o Windows ou
em uma nova sessão. Não contém segredos: apenas onde eles ficam.

## Contas

- GitHub: `simnavapp-source`
  - App (público): https://github.com/simnavapp-source/simnav
  - Bot (privado): https://github.com/simnavapp-source/simnav-bot
- Render: conta criada com o GitHub `simnavapp-source` (e-mail `simnav.app@gmail.com`)
  - Bot: https://simnav-bot-1ik4.onrender.com
- Conta antiga: GitHub `maiquelbruno` (repositórios apagados) e Render antigo
  (serviço `simnav-bot.onrender.com` **suspenso**; `spectra-bank-bot` intacto).

## App

- Versão atual publicada: **0.1.13** (`SimNav-0.1.13-Setup.exe`), release assinada
  em `https://github.com/simnavapp-source/simnav/releases/tag/v0.1.13`.
- Manifesto de atualização: `releases/latest/download/latest.json`.
- URLs do bot usadas pelo app:
  - `simnav/static/support.js` → `CHAT_BASE = https://simnav-bot-1ik4.onrender.com`
  - `simnav/static/help.js` → `AI_BASE = https://simnav-bot-1ik4.onrender.com`
- Instalação no piloto: `%LOCALAPPDATA%\Programs\SimNav` (dados em `%LOCALAPPDATA%\SimNav`).
- Atualizações pelo GitHub ficam ligadas (`updates.check_on_start = true`): o app
  avisa ao abrir e instala pelo card de Configurações → Atualizações. Releases
  públicos não usam cota do Git LFS; o limite é 2 GiB por arquivo.
- Rodar a partir do código:
  ```
  start.bat            # servidor + navegador (desenvolvimento)
  start-launcher.bat   # janela desktop (pywebview/WebView2)
  ```

## Bot

- Blueprint: `render.yaml` no repositório.
- Variáveis no Render: `SIMNAV_TELEGRAM_BOT_TOKEN`, `SIMNAV_GEMINI_API_KEY`,
  `DATABASE_URL` (Aiven), `OBJECT_STORAGE_*`, `SIMNAV_WEBHOOK_SECRET`,
  `SIMNAV_SUPPORT_CHAT_ID`.
- Telegram: bot `@simnav_bot`; grupo de suporte "SimNav Suporte".
- Webhook: `https://simnav-bot-1ik4.onrender.com/telegram`.
- IA em streaming: `/api/support/ask/stream` e `/api/glossary/explain/stream`
  (SSE). O app mostra o texto enquanto chega; os endpoints antigos continuam
  como fallback. Um `httpx.AsyncClient` é reutilizado entre as chamadas.
- Monitor UptimeRobot (`simnav.app@gmail.com`): `SimNav bot` chama `/health`
  a cada 5 min, mantendo o Render acordado sem consumir a cota do Gemini.
- Clone local usado antes: `E:\Projetos\simnav-bot`.

## Arquivos que só existem nesta máquina (backup obrigatório)

| Arquivo | Por quê |
| --- | --- |
| `E:\Projetos\simnav\build\keys\private.b64` | Assinatura Ed25519 das atualizações. **Sem ela não há release que o app instalado aceite.** |
| `E:\Projetos\simnav\build\keys\public.b64` | Par público usado na validação. |
| `E:\Projetos\simnav\config.local.json` | Chave local da REDEMET. |
| `E:\Projetos\simnav\config.json` | Preferências locais do app. |
| `C:\Users\maiqu\.local\share\opencode` | Banco/sessões do OpenCode (opcional; ver nota abaixo). |
| `C:\Users\maiqu\.config\opencode` | Configuração do OpenCode. |

`build/keys/` e `config.local.json` são ignorados pelo Git (`.gitignore`), então
não estão no GitHub.

## Alterações ainda não publicadas (em 2026-12-09)

- Logo transparente (`logo-simnav.png`) vinda de `E:\Arquivos SimNav\Logo\logo_transparente.png`.
- Logo otimizada para relatórios: `logo-simnav-sm.png`.
- Avatares de Alex/Marina no cabeçalho das janelas: 60px → 88px.
- Relatório do FDR com logo no cabeçalho, sem marca d'água (`ARTIFACTS_VERSION = 9`).
- Planejamento de traslado e ficha de aeronave com logo.
- Impressão de OFP/traslado/ficha movida para um iframe interno
  (`simnavPrintHtml`), corrigindo o erro do Windows
  "não há um app para abrir este link" causado por `window.open("")`.
- Route Finder abre via página local `/api/routefinder/open`, que envia o
  formulário preenchido ao ASALaS.
- Testes ajustados: `tests/ofp_print.test.js`, `tests/ferry_ui.test.js`,
  `tests/profile_simbrief.test.js`.

### Novidades da 0.1.2

- Botão "Copiar diagnóstico" removido do rodapé do plano de voo.
- Vento do HUD e do indicador do mapa agora usam a mesma direção magnética;
  o rótulo do indicador ficou centralizado com a seta.
- Foto de Alex/Marina amplia ao clique (cabeçalho e bolhas), como no WhatsApp
  (`simnav/static/avatar-zoom.js`). A miniatura usa `avatar-*-sm.png` e o zoom
  carrega a original em 1024 px; se faltar `data-fullsrc`, o zoom deriva a
  original do nome da miniatura. A foto ampliada fica acima das janelas de
  ajuda/suporte.
- Boas-vindas do Alex explicam que ele faz o pré-atendimento, pede o máximo de
  detalhes e avisa que um desenvolvedor da equipe continuará a conversa.
- Toolbar de camadas fixada não recolhe mais ao arrastar ou clicar no mapa;
  isso mantém a fita métrica utilizável sem reabrir a barra a cada ajuste.
- Glossário com pesquisa avançada: o card abre a definição completa, consulta
  a IA (Marina) e oferece "Pesquisar na web" como alternativa.
- Seletor de mapa básico reduzido a OpenStreetMap e OpenTopoMap; temas escuros
  e satélite não aparecem mais na lista (as cartas AISWEB/FAA/Europa continuam).

### Novidades da 0.1.3 a 0.1.5

- O build congelado passou a incluir `SimConnect.dll`; a telemetria do MSFS
  voltou a conectar no app instalado (antes dava "Failed to load dynlib/dll").
- Corrigido o `ReferenceError` do vento no HUD avançado que interrompia a
  telemetria: o HUD atualizava, mas o avião não aparecia no mapa.
- O zoom dos avatares abre em ~860 px (quase 1:1 com a foto original de 1024 px).

- O zoom dos avatares abre sempre a foto original em 1024 px, inclusive nos
  balões da Ajuda; se faltar `data-fullsrc`, o zoom deriva a original.
- Reabrir o app logo depois de fechar não mostra mais "O SimNav já está aberto":
  o launcher espera a instância anterior liberar a trava (até 15 s) e inicia
  normalmente.
- Atualizações automáticas pelo GitHub religadas.

### Novidades da 0.1.6

- HUD e indicador do mapa mostram a direção do vento na mesma referência do
  simulador (MSFS: verdadeira; X-Plane: magnética). O tooltip mostra também o
  equivalente magnético, para conferência.
- TOC e TOD continuam visíveis na fita depois de ultrapassados, esmaecidos e
  com o texto "passou", em vez de sumirem de repente. Os marcadores do mapa
  continuam sendo removidos ao passar pelo ponto, como antes.

### Novidades da 0.1.13

- Instalação limpa: o Setup agora verifica o **Microsoft Edge WebView2** e,
  se faltar, instala o runtime oficial em silêncio (pede UAC só nesse caso).
- Instalador em **português do Brasil**, com ícone do SimNav, metadados e
  `SetupLogging` para diagnóstico.
- Se o WebView2 falhar, o app mostra uma mensagem clara; não abre mais o
  navegador padrão em produção (o `--browser` continua para desenvolvimento).
- Requisito mínimo declarado: Windows 10 1809 x64.
- Ainda **sem assinatura Authenticode**: nesta fase alfa o Windows pode exibir
  SmartScreen; orientar o grupo a clicar em "Mais informações" → "Executar
  assim mesmo".

### Novidades da 0.1.12

- Ajuda com IA e "Explicar com a IA" do glossário agora respondem em
  **streaming**: o texto aparece em ~1–1,5 s, em vez de esperar a resposta
  inteira (~2–4 s). Se o streaming falhar, o app usa o endpoint antigo.
- O bot reaproveita a conexão HTTP com Gemini/Groq, economizando o handshake
  TLS a cada pergunta.
- Endpoints novos: `/api/support/ask/stream` e `/api/glossary/explain/stream`
  (Server-Sent Events). Os endpoints antigos continuam funcionando.

### Novidades da 0.1.11

- Glossário ganhou 14 termos da segunda leva: **pouso de barriga**, **pane
  seca**, **pirata** (sinônimo de TACA), **rasante**, **balão** (curva de
  retorno agrícola), **bandeirinha**, **DGPS**, **calda**, **BIC** (horas na
  caneta), **jump seat**, **trolley**, **finger**, **deadhead** e **pernoite**.
- "Balão" registra o sentido agrícola e a ressalva de que, em outras
  operações, também pode significar flutuar no flare.

### Novidades da 0.1.10

- Glossário ganhou os termos que faltavam do dia a dia: **GPS**, **TAXIWAY/TWY**,
  **GALLEY**, **CAVAG**, **PAGA** e **PAGH**.
- Duas gírias novas: **Sarcófago** (compartimento de descanso da tripulação em
  voos longos) e **Badeco** (ajudante de solo da aviação agrícola; também
  chamado de "secreta", "tuco" ou "técnico" conforme a região).
- **Bird strike** já existia no glossário e foi mantido como estava.

### Novidades da 0.1.9

- Glossário: a IA só é consultada quando o piloto escolhe. Antes, abrir o card
  já disparava a consulta e deixava o botão "Explicar com a IA" sem função;
  agora o card mostra a definição, o foco vai para os dois botões e nada sai
  na rede até a escolha ("Explicar com a IA" ou "Pesquisar na web").
- Nova categoria "Gíria de hangar" com 17 termos: manicaca, TACA/taquinha,
  manivela, pano preto, voar no pau/braço, vaca, perna-de-pau, galinhar, céu
  de brigadeiro, voar no bagaço, cheque/recheque, quebrar a asa, bater o ferro,
  sopa, colado na raiz do capim e catrapo.
- TACA está definido como **Táxi Aéreo Clandestino** (Resolução ANAC 472/2018),
  não como sigla de treinamento.

### Novidades da 0.1.8

- Desenho da pista na Pesquisar agora usa textura de pavimento: asfalto,
  concreto, pavimentado, cascalho, grama, terra, areia, água, neve/gelo e
  material artificial. Pista de areia/neve usa número escuro para continuar
  legível.
- Os 571 códigos de superfície do OurAirports passam por um agrupamento
  canônico, então `GRVL`, `GRAVEL` e `GVL` ficam iguais e o rótulo vira
  "cascalho" em vez de aparecer cru. Código desconhecido (8% da base, em geral
  vazio ou uma letra solta) mantém o preenchimento sólido de antes.
- Texturas normalizadas em 512 px (710 KB no total) por
  `build/import_surface_textures.py`; manifesto em
  `simnav/static/assets/surfaces/surface-textures.json`.

### Novidades da 0.1.7

- Avatares de Alex/Marina com URL versionada: o WebView2 mantinha no cache uma
  cópia antiga de 256 px e o zoom abria borrado, mesmo com a foto original de
  1024 px em disco. Agora o zoom carrega a versão correta (1024 px).

## Próximos passos

1. Texturas de pista: piloto aprovou a 0.1.8 no card do PAFA e vai conferir mais
   aeroportos. Se precisar ajustar, os botões são `TARGET_LUM` (brilho),
   `TILE` 256→192 (grão mais fino) e o recorte em `airportRunwayDiagram`; as
   texturas originais não precisam ser geradas de novo.
2. Testar no app instalado: glossário (IA e web), zoom dos avatares, impressão
   (OFP, traslado, ficha), Route Finder e a toolbar fixa com a fita métrica.
3. Apagar o serviço suspenso antigo no Render.
4. Se o erro de instalação do Windows voltar, tratar separadamente.

## Como retomar depois de formatar

1. Instalar Python 3.12 + Git + (para buildar) Inno Setup e `gh`.
2. Clonar os dois repositórios.
3. Restaurar `build/keys/private.b64`, `build/keys/public.b64` e `config.local.json`.
4. No app: `python -m pip install -r requirements.txt` e
   `python -m pip install -r requirements-launcher.txt`; rodar `start-launcher.bat`.
5. `gh auth login` na conta `simnavapp-source` para publicar releases.
6. Recriar/confirmar as variáveis no Render (os valores ficam no painel do Render,
   não neste documento).

### Sobre a sessão do OpenCode

A conversa fica em `C:\Users\maiqu\.local\share\opencode` (`opencode.db` + WAL).
Copiar essa pasta preserva o histórico, mas a restauração depende da mesma versão
do OpenCode. O caminho mais seguro é manter este documento e os repositórios:
o trabalho real (código, releases, bot e Render) está no GitHub/Render, não na
conversa.
