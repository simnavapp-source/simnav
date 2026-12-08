# Suporte

O SimNav tem um cartão **Suporte** em **Configurações** com uma janela de
conversa direta com a equipe:

1. **Conversar** — chat interno com o suporte, com anexos (prints, vídeos, logs
   e arquivos).

O Telegram deixou de ser uma aba do app: ele continua apenas como canal interno
da equipe de atendimento. A IA de dúvidas de uso será integrada diretamente nas
telas do SimNav (botão de ajuda), fora da janela de suporte.

Os segredos ficam em **variáveis de ambiente**, nunca no código nem no
`config.json` versionado.

## Relatos

Todo relato é salvo localmente em `recordings/support/reports/<protocolo>/`
(`report.json` + anexos), mesmo que o envio falhe. Limites: 25 MB por arquivo e
50 MB no total.

### Enviar para o Telegram (modo simples)

1. Crie um bot com o **@BotFather** e copie o token.
2. Adicione o bot ao grupo/chat de suporte e envie uma mensagem nele.
3. Descubra o `chat_id` do grupo (ex.: abra
   `https://api.telegram.org/bot<TOKEN>/getUpdates` depois de uma mensagem).
4. Defina as variáveis antes de iniciar o servidor:

```powershell
$env:SIMNAV_TELEGRAM_BOT_TOKEN = "123456:ABC..."
$env:SIMNAV_TELEGRAM_CHAT_ID   = "-1001234567890"
python -u run.py
```

O app envia a mensagem e os anexos (`sendMessage` + `sendDocument`).

### Relay central (recomendado para distribuir o app)

Para não embutir o token em cada instalação, aponte o app para um relay seu:

```powershell
$env:SIMNAV_SUPPORT_RELAY_URL = "https://suporte.seudominio.com/report"
```

O relay recebe o mesmo `multipart/form-data` e é o único que conhece o token do
bot. O app nunca vê o token. O relay também pode manter o mapeamento
`protocolo -> chat_id` para o atendimento continuar no DM do usuário
(`/start <protocolo>` no bot e `/reply <protocolo> <texto>` no grupo).

## Chat de suporte dentro do app

A janela do cartão **Suporte** permite falar com o atendimento sem abrir
o Telegram. O usuário digita no app; a mensagem vai para o backend no Render,
que guarda no Postgres (Aiven) e avisa o grupo **SimNav Suporte** no Telegram.
O atendente responde pelo botão **Responder no app** (ou `/reply <protocolo>`)
e a resposta aparece na conversa do app em poucos segundos.

Como funciona:

- O app cria a conversa em `POST /api/chat/conversations` e guarda no navegador
  (`localStorage`) apenas o `id` e um token secreto. O banco guarda o hash do
  token, não o token.
- Envio: `POST /api/chat/conversations/<id>/messages` com
  `Authorization: Bearer <token>`.
- Leitura: `GET /api/chat/conversations/<id>/messages?after=<id>` (o app consulta
  a cada 5 s enquanto a janela de suporte está aberta).
- Cada mensagem nova do usuário gera um aviso no grupo com o botão
  **Responder no app** (`callback_data = appchat:<id>`). A resposta digitada no
  grupo é gravada como mensagem `admin` e aparece no app.
- Quem não tem o token do dispositivo não consegue ler a conversa.

### Anexos (imagens, vídeos e arquivos)

A janela de suporte aceita anexos de até **20 MB** por arquivo. O app envia o
arquivo para `POST /api/chat/conversations/<id>/attachments`; o backend guarda
em um bucket S3-compatível e repassa ao grupo (foto, vídeo ou documento). O
atendente também pode responder com anexo pelo botão **Responder no app**.

Recomendado: **Backblaze B2** (10 GB grátis, sem cartão, API S3). O Cloudflare
R2 também funciona, mas exige cartão para ativar o R2.

Variáveis do bucket (definidas no Render, nunca no repositório):

| Variável | Exemplo |
|---|---|
| `OBJECT_STORAGE_ENDPOINT` | `https://s3.us-west-004.backblazeb2.com` |
| `OBJECT_STORAGE_REGION` | `us-west-004` |
| `OBJECT_STORAGE_BUCKET` | `simnav-chat` |
| `OBJECT_STORAGE_KEY_ID` | keyID da Application Key |
| `OBJECT_STORAGE_APP_KEY` | applicationKey (segredo) |
| `OBJECT_STORAGE_PREFIX` | `chat` (opcional) |

Sem as variáveis, os anexos vão para o disco local — bom para teste, mas no
Render free o disco é efêmero (some no restart). Em produção use o bucket.

Configuração do banco (produção):

1. Crie um PostgreSQL gratuito. O recomendado é o **Aiven Free** (1 GB, sem
   prazo e sem cartão): https://aiven.io/free-postgresql-database
2. Copie a **Service URI** (`postgres://...?...sslmode=require`).
3. No Render, defina `DATABASE_URL` com essa URI (é segredo: só no painel).
4. Sem `DATABASE_URL`, o bot usa SQLite em `recordings/support/chat.db` — bom
   para teste local; no Render free o disco é efêmero.

O navegador fala com o backend em `https://simnav-bot-1ik4.onrender.com` (constante
`CHAT_BASE` em `simnav/static/support.js`; pode ser sobrescrita por
`window.SIMNAV_CHAT_BASE`).

Observação: ao rodar o modo webhook com Postgres no **Windows**, o psycopg
assíncrono precisa de um loop `Selector` (use WSL ou ajuste o event loop). No
Render (Linux) funciona normalmente.

Atenção (Aiven Free): o serviço pode ser **desligado automaticamente após longa
inatividade**. A Aiven avisa por e-mail e você religa em **Actions → Power on**.
Para uso contínuo sem esse risco, o plano **Developer (~US$ 5/mês)** não desliga
por inatividade. Alternativa gratuita: um monitor externo (ex.: GitHub Actions
ou cron-job.org) fazendo uma consulta ao banco de tempos em tempos.

## Bot do Telegram (canal interno da equipe)

A janela **Suporte** do app não usa Telegram. O bot continua existindo como
canal interno: o grupo de suporte funciona como a caixa de entrada do atendente
e o bot atende no privado quem preferir falar por lá
(`https://t.me/simnav_bot?start=app`).

Além de receber relatos, o bot pode atender no Telegram em modo **long polling**
(sem servidor público):

```powershell
$env:SIMNAV_TELEGRAM_BOT_TOKEN = "123456:ABC..."
$env:SIMNAV_SUPPORT_CHAT_ID   = "6073256204"   # seu DM ou um grupo de suporte
python scripts/run_telegram_bot.py
```

Comandos públicos:

- `/start [protocolo]` — boas-vindas ou vincula um protocolo a este chat;
- `/report` — relato guiado (problema, sugestão, dúvida ou outro);
- `/duvida [pergunta]` — dúvida de uso respondida pela IA;
- `/protocolo [id]` — consulta o andamento de um protocolo;
- `/contato [texto]` — pede atendimento humano;
- `/manual` — envia o guia de uso em anexo;
- `/privacidade` — como os dados são tratados;
- `/cancelar` — cancela a operação atual.

Comandos de administração (somente no chat de suporte ou em IDs configurados):

- `/reply <protocolo> <texto>` — responde no DM do usuário;
- `/fechar <protocolo>` — encerra o atendimento;
- `/fila` — lista protocolos abertos;
- `/id` — mostra o `chat_id` (útil para configurar grupo/administradores);
- `/ping` — testa o bot.

O runner também vigia `recordings/support/reports/` e encaminha ao chat de suporte
os relatos salvos pelo app, mesmo quando o servidor do app está rodando sem as
variáveis do Telegram.

As chaves também podem vir de arquivo, sem expor no histórico do terminal:

```powershell
python scripts/run_telegram_bot.py `
  --token-file "C:\caminho\bot_token.txt" `
  --gemini-key-file "C:\caminho\gemini_key.txt" `
  --support-chat-id -5369725104 `
  --admin-ids -5369725104
```

## Deixar o bot sempre ligado

O Telegram **não hospeda** o código do bot: ele só entrega e recebe mensagens.
Quem responde é o processo `run_telegram_bot.py`, que precisa estar rodando em
algum computador com internet. Se o seu outro bot continua respondendo com o PC
desligado, é porque ele está hospedado numa VPS/serviço de nuvem, não no Telegram.

O bot tem dois modos:

- **Long polling** (`run_telegram_bot.py`): não precisa de IP público, domínio
  nem porta aberta; basta saída HTTPS para `api.telegram.org`.
- **Webhook** (`run_telegram_webhook.py`): o Telegram entrega as mensagens numa
  URL HTTPS. É o modo indicado para o **Render**, inclusive no plano free, porque
  a própria mensagem acorda o serviço.

Opções, da mais recomendada para a mais simples:

1. **Render (webhook)**: crie um repositório no GitHub só com o bot e conecte ao
   Render como **Blueprint** (`render.yaml`). O Render executa
   `python scripts/run_telegram_webhook.py`, fornece `RENDER_EXTERNAL_URL` e o
   bot registra o webhook sozinho. No plano free o serviço hiberna após 15 min
   e o disco é efêmero; por isso o aviso no grupo tem o botão
   **Responder ao usuário**, que carrega o `chat_id` na própria mensagem e
   continua funcionando após um restart. Para histórico persistente, use um
   disco no plano pago.

2. **VPS ou servidor sempre ligado** (igual ao outro bot): copie o projeto,
   instale `requirements.txt` e rode o runner como serviço. Exemplo com
   `systemd`:

   ```ini
   [Unit]
   Description=SimNav Telegram Bot
   After=network-online.target

   [Service]
   WorkingDirectory=/opt/simnav
   Environment=SIMNAV_TELEGRAM_BOT_TOKEN=...
   Environment=SIMNAV_SUPPORT_CHAT_ID=-5369725104
   Environment=SIMNAV_GEMINI_API_KEY=...
   ExecStart=/usr/bin/python3 scripts/run_telegram_bot.py
   Restart=always
   RestartSec=5

   [Install]
   WantedBy=multi-user.target
   ```

3. **PC/mini-servidor sempre ligado** com o bot iniciando junto com o Windows.
   Use o **Agendador de Tarefas** com gatilho “Ao iniciar o computador” e
   “Executar estando o usuário conectado ou não”. O PC precisa continuar ligado
   e com internet.

4. **Só enquanto esta sessão estiver aberta** (como agora): útil para testar,
   mas o bot para quando o PC desliga.

Atenção: o vigia de relatos lê a pasta `recordings/support/reports/` **da máquina
onde o bot roda**. Se o bot for para a nuvem, relatos criados pelo Telegram
continuam funcionando, mas relatos criados no app rodando em outro PC precisam de
um relay central (`SIMNAV_SUPPORT_RELAY_URL`) ou de rodar o bot na mesma máquina
do app.

### Relatos antigos criados pelo app

O app não tem mais o botão de relato: o atendimento acontece na janela
**Conversar**. O endpoint `/api/support/report` continua existindo para
compatibilidade. Quando o bot está no Render (webhook), ele não enxerga a pasta
local do app; para esses relatos antigos chegarem ao grupo, rode na máquina do
app um vigia local:

```powershell
python scripts/run_telegram_bot.py --watch-only
```

O `--watch-only` **não usa getUpdates**, então não conflita com o webhook do
Render. Ele só observa `recordings/support/reports/` e encaminha os relatos novos.

Alternativa: configurar o servidor do app com `SIMNAV_TELEGRAM_BOT_TOKEN` e
`SIMNAV_TELEGRAM_CHAT_ID` para o próprio app enviar ao Telegram (exige reiniciar
o servidor do app). Nesse caso o vigia local não é necessário.

## Ajuda com IA nas telas

Cada tela tem um botão flutuante **?** no canto inferior direito. Ao clicar, abre
a assistente **Marina**, que responde dúvidas de uso com base em
`docs/AJUDA_SIMNAV.md` e recebe o contexto da tela atual (nome e rota). Assim,
perguntas vagas como "não aparece nada" são interpretadas no contexto da tela.
O suporte humano continua separado: a conversa em **Configurações → Fale
Conosco** é atendida pelo **Alex** e pela equipe.

O app chama `POST /api/support/ask` no backend do Render
(`https://simnav-bot-1ik4.onrender.com`), que guarda a chave do Gemini — nenhuma chave
fica no aplicativo. Se o Render estiver indisponível, o app tenta o endpoint
local (`/api/support/ask`) e, se falhar, oferece o suporte humano.

A IA usa **RAG lexical** sobre `docs/AJUDA_SIMNAV.md`: a pergunta é comparada
com as seções do documento e os trechos mais relevantes vão para o modelo. O
documento inteiro também é enviado quando cabe no limite, para o modelo achar
respostas que o casamento de palavras não ranqueou. Se o provedor de IA estiver
indisponível ou sem chave, a Marina devolve o trecho mais relevante da própria
documentação (resposta local) em vez de apenas dizer que não conseguiu. Se nada
casar, ela responde que não encontrou e sugere o suporte humano.

### Gemini (free tier, sem cartão)

1. Acesse o **Google AI Studio** e crie uma API key.
2. Defina:

```powershell
$env:SIMNAV_GEMINI_API_KEY = "sua-chave"
# opcional: ajuste o modelo disponível na sua conta
$env:SIMNAV_GEMINI_MODEL   = "gemini-3.5-flash-lite"
```

O free tier tem cota (não é ilimitado) e pode usar dados para melhorar o
produto. Envie apenas a pergunta e os trechos da documentação.

### Groq (fallback gratuito)

```powershell
$env:SIMNAV_GROQ_API_KEY = "sua-chave"
$env:SIMNAV_GROQ_MODEL   = "llama-3.1-8b-instant"
```

Se o Gemini falhar, o app tenta a Groq. Sem nenhuma chave, o recurso de ajuda
informa que a IA não está configurada; o chat com a equipe continua funcionando.

### Restrição de escopo

O prompt de sistema proíbe responder sobre código-fonte, arquitetura,
bibliotecas, banco de dados e APIs internas. Há também um guardrail local:
perguntas com termos fortes de implementação são recusadas antes de chamar o
modelo, e termos ambíguos (ex.: “função”) só passam quando há contexto de uso
suficiente na documentação.

## Variáveis de ambiente

| Variável | Padrão | Função |
|---|---|---|
| `SIMNAV_SUPPORT_DIR` | `recordings/support` | pasta dos relatos |
| `SIMNAV_TELEGRAM_BOT_TOKEN` | — | token do bot |
| `SIMNAV_TELEGRAM_CHAT_ID` | — | chat/grupo que recebe relatos |
| `SIMNAV_SUPPORT_CHAT_ID` | — | chat/grupo que recebe relatos no bot (alternativa) |
| `SIMNAV_TELEGRAM_ADMIN_IDS` | — | IDs de admin do bot, separados por vírgula |
| `SIMNAV_TELEGRAM_API_BASE` | `https://api.telegram.org` | base da API |
| `SIMNAV_WEBHOOK_URL` | `RENDER_EXTERNAL_URL` | URL pública do modo webhook |
| `SIMNAV_WEBHOOK_SECRET` | gerado | segredo validado no cabeçalho do webhook |
| `SIMNAV_BOT_STATE_FILE` | `recordings/support/bot_state.json` | estado do bot no modo webhook |
| `DATABASE_URL` | SQLite local | Postgres do chat do app (Aiven/Neon/Supabase) |
| `OBJECT_STORAGE_ENDPOINT` | — | endpoint S3 do bucket (B2/R2) |
| `OBJECT_STORAGE_REGION` | `us-east-1` | região do bucket |
| `OBJECT_STORAGE_BUCKET` | — | nome do bucket de anexos |
| `OBJECT_STORAGE_KEY_ID` | — | chave de acesso do bucket |
| `OBJECT_STORAGE_APP_KEY` | — | segredo do bucket |
| `OBJECT_STORAGE_PREFIX` | `chat` | prefixo das chaves no bucket |
| `SIMNAV_SUPPORT_RELAY_URL` | — | relay central (substitui o envio direto) |
| `SIMNAV_GEMINI_API_KEY` | — | chave do Google AI Studio |
| `SIMNAV_GEMINI_MODEL` | `gemini-3.5-flash-lite` | modelo Gemini |
| `SIMNAV_GROQ_API_KEY` | — | chave da Groq |
| `SIMNAV_GROQ_MODEL` | `llama-3.1-8b-instant` | modelo Groq |
| `SIMNAV_SUPPORT_TIMEOUT_S` | `25` | timeout das chamadas externas |

## Endpoints

- `GET /api/support/status` — o que está configurado.
- `POST /api/support/report` — multipart com `kind`, `message`, `contact`,
  `include_diagnostics`, `context` e `files`.
- `POST /api/support/ask` — JSON `{ "question": "...", "history": [...] }`.

No backend do bot (Render), para o chat do app:

- `POST /api/chat/conversations` — cria a conversa e devolve `id`, `token` e
  `protocolo`.
- `GET /api/chat/conversations/<id>` — dados da conversa (exige token).
- `POST /api/chat/conversations/<id>/messages` — envia mensagem do usuário.
- `POST /api/chat/conversations/<id>/attachments` — envia anexo (multipart `file`).
- `GET /api/chat/conversations/<id>/messages?after=<id>` — lista mensagens.
- `GET /api/chat/files/<key>` — serve anexo local (quando não há bucket).

## Testes

```powershell
python -m pytest tests/test_support.py -q
```
