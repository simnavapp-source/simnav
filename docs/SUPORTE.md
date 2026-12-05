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
$env:SIMNAV_GEMINI_MODEL   = "gemini-2.5-flash"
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
| `SIMNAV_SUPPORT_RELAY_URL` | — | relay central (substitui o envio direto) |
| `SIMNAV_GEMINI_API_KEY` | — | chave do Google AI Studio |
| `SIMNAV_GEMINI_MODEL` | `gemini-2.5-flash` | modelo Gemini |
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
