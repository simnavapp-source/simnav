# Suporte e IA de ajuda

O SimNav tem um cartão **Suporte** em **Configurações** com duas frentes:

1. **Relato/sugestão** com anexos (prints, vídeos, logs, arquivos).
2. **Dúvida de uso** respondida por IA, restrita à documentação de ajuda.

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

## Bot do Telegram (comandos)

No app, o cartão **Suporte** abre a aba **Telegram** com o link
`https://t.me/simnav_bot?start=app`. O usuário fala direto com o bot no privado;
o grupo de suporte funciona como a caixa de entrada do atendente.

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

### Relatos criados pelo app

Quando o bot está no Render (webhook), ele não enxerga a pasta local do app. Para
os relatos do botão **Relatar pelo app** chegarem ao grupo, rode na máquina do
app um vigia local:

```powershell
python scripts/run_telegram_bot.py --watch-only
```

O `--watch-only` **não usa getUpdates**, então não conflita com o webhook do
Render. Ele só observa `recordings/support/reports/` e encaminha os relatos novos.

Alternativa: configurar o servidor do app com `SIMNAV_TELEGRAM_BOT_TOKEN` e
`SIMNAV_TELEGRAM_CHAT_ID` para o próprio app enviar ao Telegram (exige reiniciar
o servidor do app). Nesse caso o vigia local não é necessário.

## IA de dúvidas de uso

A IA usa **RAG lexical** sobre `docs/AJUDA_SIMNAV.md`: a pergunta é comparada
com as seções do documento e só esses trechos vão para o modelo. Se nada casar,
ela responde que não encontrou e sugere o suporte humano.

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

Se o Gemini falhar, o app tenta a Groq. Sem nenhuma chave, a aba de IA mostra
“IA não configurada” e o relato continua funcionando.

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

## Testes

```powershell
python -m pytest tests/test_support.py -q
```
