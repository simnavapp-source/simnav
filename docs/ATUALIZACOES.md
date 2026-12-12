# Atualizações do SimNav

Este documento registra a arquitetura escolhida para o SimNav desktop e o
mecanismo de atualização automática. A implementação segue esta ordem:
**launcher e layout de dados primeiro, updater depois, build final por último.**

## Decisões aprovadas

| Item | Decisão |
| --- | --- |
| Distribuição final | Aplicativo Windows com janela própria (WebView2), sem depender do navegador |
| Hospedagem | GitHub Releases |
| Pacote | Zip completo ou delta por arquivo (reaproveita a versão instalada) |
| Integridade | SHA-256 + assinatura Ed25519 do manifesto |
| Instalação | Por usuário, sem exigir administrador |
| Dados do usuário | Fora da pasta versionada, preservados em todas as atualizações |

## Por que o launcher vem antes do updater

O updater não é só “baixar um zip”. Ele depende de:

- onde o código fica e onde o usuário pode gravar;
- como o processo é iniciado e reiniciado;
- como uma versão nova é ativada e como voltar para a anterior;
- como dados de voo, configurações e banco sobrevivem à troca.

Se o updater for construído em cima do modelo atual (`start.bat` → `run.py`),
todo esse trabalho será descartado quando o aplicativo virar executável. Por
isso, o primeiro passo é criar o esqueleto do launcher e separar os dados. O
updater é implementado em cima desse layout definitivo. O build/instalador fica
para o fim.

Durante o desenvolvimento o navegador continua funcionando normalmente. O
launcher é um segundo ponto de entrada, usando o mesmo backend e a mesma
interface.

## Estrutura instalada

Instalação por usuário:

```text
%LOCALAPPDATA%\Programs\SimNav\
  SimNav.exe                  # launcher + updater (pequeno, raramente muda)
  app\
    current.json              # {"version":"0.2.0","previous":"0.1.0"}
    versions\
      0.1.0\                  # pacote completo da versão
      0.2.0\
  uninstall.exe               # opcional
```

Dados do usuário, nunca sobrescritos:

```text
%LOCALAPPDATA%\SimNav\
  config.json
  config.local.json
  navdata\
  cache\
  recordings\
  simnav.db
  logs\
    simnav.log
  simnav.lock               # instância única
  updates\
    SimNav-0.2.0-win64.zip
    staging\
    backup\
```

O backend recebe o diretório de dados por `SIMNAV_DATA_DIR` e o diretório do
código ativo por `SIMNAV_CODE_DIR` (`simnav/paths.py`). Na janela própria o
servidor escuta apenas em `127.0.0.1`; o modo navegador/tablet continua usando
`0.0.0.0`. Em desenvolvimento, sem essas variáveis, a raiz do repositório é
tanto código quanto dados, como antes.

## Versões e rollback

- Cada versão é extraída em `app\versions\<versao>`; nada é sobrescrito em uso.
- `current.json` é gravado de forma atômica (arquivo temporário + `replace`).
- A versão anterior permanece instalada para rollback.
- Se a versão nova não responder a `GET /api/app/version` em até 90 s, o
  launcher volta o `current.json` para a versão anterior e reinicia.
- Limpeza: manter as duas últimas versões e apagar as demais depois de uma
  inicialização saudável.

## Manifesto

URL estável:

```text
https://github.com/<org>/<repo>/releases/latest/download/latest.json
```

Formato:

```json
{
  "schema": 2,
  "version": "0.2.0",
  "channel": "stable",
  "published_at": "2026-12-20T12:00:00Z",
  "notes": "Correções e melhorias.",
  "min_version": "0.1.0",
  "platforms": {
    "windows-x64": {
      "package": {
        "url": "https://github.com/<org>/<repo>/releases/download/v0.2.0/SimNav-0.2.0-win64.zip",
        "sha256": "<hex>",
        "size": 12345678,
        "format": "zip",
        "mode": "frozen",
        "entry": "SimNavApp.exe"
      }
    }
  },
  "signature": {
    "alg": "ed25519",
    "key_id": "simnav-2026",
    "value": "<base64>"
  }
}
```

Regras:

- `signature.value` assina o JSON canônico do manifesto **sem** o campo
  `signature`: chaves ordenadas, separadores `,` e `:`, UTF-8, sem espaços.
- A chave pública é embutida no backend (`simnav/update_keys.py`) no build de
  release, indexada por `key_id`.
- A chave privada fica apenas nos secrets do GitHub Actions.
- O app recusa pacote sem assinatura válida, tamanho divergente ou SHA-256
  diferente.
- Versão comparada numericamente (`0.10.0` > `0.9.0`).
- `min_version` impede pular uma atualização estrutural.

### Atualização incremental

A primeira instalação continua baixando o pacote completo. Para as versões
seguintes, o manifesto pode trazer um delta por versão de origem:

```json
"platforms": {
  "windows-x64": {
    "package": { "...": "pacote completo, usado como fallback" },
    "incremental": {
      "0.1.29": {
        "from": "0.1.29",
        "url": "https://github.com/<org>/<repo>/releases/download/v0.1.30/SimNav-0.1.30-from-0.1.29.zip",
        "sha256": "<hex>",
        "size": 45678901,
        "format": "zip",
        "mode": "frozen",
        "entry": "SimNavApp.exe",
        "delete": ["simnav/static/arquivo-removido.js"]
      }
    }
  }
}
```

O updater:

1. só usa o delta quando a versão em execução é exatamente a chave `from`;
2. baixa o zip pequeno, confere SHA-256 e valida a assinatura do manifesto;
3. monta a versão nova reaproveitando a pasta atual por **hardlink** (o pacote
   de cartas de ~1,5 GB não é copiado nem baixado de novo);
4. sobrescreve os arquivos alterados e remove os listados em `delete`;
5. valida a versão nova e segue o fluxo normal de ativação/rollback.

Se o delta estiver indisponível, falhar ou a versão de origem não existir, o
updater cai automaticamente no pacote completo.

No modo de desenvolvimento o manifesto pode trazer `mode: "python"` e
`entry: "run.py"`; o mesmo updater baixa, valida e instala, mas inicia o backend
com o Python do sistema.

## Fluxo de atualização

1. O launcher abre a versão atual e carrega a interface.
2. Em segundo plano verifica o manifesto (na abertura e a cada 6 h).
3. Se houver versão nova, a interface mostra um aviso discreto com versão,
   notas e o botão **Atualizar agora**.
4. Ao confirmar:
   - usa o delta da versão atual quando existir; senão baixa o pacote completo;
   - baixa o zip para `updates\` com progresso;
   - confere tamanho e SHA-256;
   - valida a assinatura do manifesto;
   - no delta, monta o staging a partir da versão atual por hardlink, aplica
     as alterações e remove os arquivos listados;
   - no pacote completo, extrai para `updates\staging\<versao>` com proteção
     contra path traversal;
   - valida `version.json`, ponto de entrada e arquivos obrigatórios.
5. O launcher fecha o backend atual.
6. Ativa a nova versão (rename atômico para `app\versions\<versao>`).
7. Sobe a nova versão e aguarda `/api/app/version` responder a versão esperada.
8. A janela recarrega e mostra “Atualizado para vX”.
9. Se algo falhar, restaura a versão anterior e mostra o erro.

A interface exibe as fases: verificando, baixando (%), verificando integridade,
extraindo, reiniciando e concluído.

## Publicação no GitHub Releases

Workflow disparado por tag `v*`:

1. roda os testes;
2. gera o build limpo (sem banco, userpoints, config, cache, navdata ou
   gravações do desenvolvedor);
3. empacota o zip da versão;
4. quando configurado, gera o delta comparando com a versão anterior;
5. calcula SHA-256 e tamanho;
6. assina o manifesto com a chave Ed25519 do secret;
7. cria a release e anexa `latest.json` e os zips.

Assets por release:

```text
latest.json
SimNav-<versao>-win64.zip                    # pacote completo (fallback)
SimNav-<versao>-from-<origem>.zip            # delta incremental (opcional)
SimNav-<versao>-portable.zip                 # instalação portátil completa
SimNav-<versao>-Setup.exe                    # instalador Inno Setup
```

Para gerar o delta no build local:

```powershell
python build\build_release.py --version 0.1.30 `
  --base-url https://github.com/<org>/<repo>/releases/download/v0.1.30 `
  --delta-from 0.1.29 --delta-dir "E:\SimNav\app\versions\0.1.29" `
  --private-key build\keys\private.b64
```

O caminho `releases/latest/download/latest.json` nunca muda, então o launcher
não precisa de configuração por versão.

## Assinatura

- Algoritmo: Ed25519.
- Dependência Python: `cryptography`.
- Chave privada: secret `SIMNAV_UPDATE_PRIVATE_KEY` no GitHub Actions.
- Chave pública: derivada da privada no build e embutida em
  `simnav/update_keys.py`; também pode vir de `updates.public_key` ou de
  `SIMNAV_UPDATE_PUBLIC_KEY` em testes.
- Rotação: novo `key_id`, mantendo a chave antiga no app por uma versão.
- O manifesto assinado cobre o SHA-256 do pacote; portanto, alterar o zip sem
  refazer a assinatura invalida a atualização.

Para criar o par de chaves:

```powershell
python tools\make_update_key.py --out build\keys
```

O arquivo `build\keys\private.b64` deve ser copiado para o secret
`SIMNAV_UPDATE_PRIVATE_KEY` e guardado em backup seguro; sem ele não é possível
assinar novas atualizações para instalações existentes. A chave pública fica em
`build\keys\public.b64`.

## Atualização do próprio launcher

O launcher é pequeno e fica fora das versões. Quando ele precisar mudar:

1. baixa o novo `SimNav.exe` para `updates\`;
2. valida assinatura e hash;
3. copia um helper temporário para `%TEMP%`;
4. o helper espera o launcher fechar, substitui o executável e reabre.

Isso é raro e não bloqueia a primeira entrega.

## Fases

### Fase 1 — base portátil ✅ implementada

- separar `data_dir` de `code_dir` (`simnav/paths.py`);
- launcher de desenvolvimento (`launcher.py`) com janela WebView2 ou navegador;
- layout `app\versions` + `current.json` lido pelo launcher;
- instância única (`simnav.lock`) e logs em `<dados>\logs\simnav.log`;
- manter `start.bat`/navegador para desenvolvimento.

Como usar durante o desenvolvimento:

```powershell
python launcher.py             # janela própria (pywebview/WebView2)
python launcher.py --browser   # abre no navegador padrão
start-launcher.bat             # instala dependências e abre a janela
```

O `start.bat` (navegador) continua funcionando e usa o mesmo perfil. Para testar
uma instalação "de usuário novo", aponte outra pasta de dados:

```powershell
$env:SIMNAV_DATA_DIR = "$env:TEMP\simnav-profile"
python launcher.py
```

Quando `app\current.json` existe e aponta para `app\versions\<versao>`, o
launcher usa esse código e a pasta `%LOCALAPPDATA%\SimNav` para os dados. Sem
`current.json`, o launcher roda do próprio repositório e usa a raiz como pasta
de dados (mesmo perfil do navegador).

### Fase 2 — updater ✅ implementada

- manifesto schema 2 + verificação Ed25519 (`simnav/updates.py`);
- download com progresso, SHA-256 e extração segura (`simnav/updater.py`);
- instalação versionada, health check e rollback;
- API de status e interface de atualização;
- testes com servidor HTTP local e releases falsas.

Fluxo implementado:

1. `GET /api/app/update` verifica o manifesto e informa versão, notas, SHA-256,
   modo e se a assinatura está presente.
2. `POST /api/app/update/start` baixa para `<dados>\updates\`, confere tamanho e
   SHA-256, valida a assinatura, extrai para `app\versions\.staging-<versão>` e
   grava `<dados>\updates\pending.json`.
3. O launcher recebe a solicitação de reinício, fecha a janela, ativa a versão
   com `os.replace` para `app\versions\<versão>`, grava `current.json` de forma
   atômica e reabre o app com o código novo.
4. Se a versão nova não responder a `GET /api/app/version` em 90 s, o launcher
   volta para `previous` e reabre a versão anterior.
5. Sem launcher (modo navegador), a atualização fica preparada em
   `pending.json` e é aplicada na próxima abertura do launcher.

Configuração em `updates`:

| Campo | Uso |
| --- | --- |
| `manifest_url` | URL fixa do `latest.json` |
| `public_key` | chave pública Ed25519 em base64 |
| `key_id` | identificador da chave (rotação) |
| `verify_signature` | `null` = obrigatória quando empacotado, opcional em dev |
| `allow_http` | só para servidor local de testes |

O pacote pode incluir um `version.json` na raiz; quando presente, a versão
precisa coincidir com a do manifesto. O `entry` do manifesto (`run.py` em modo
python, `SimNavApp.exe` em modo frozen) precisa existir no zip.

Testes: `tests/test_updater.py` cobre manifesto schema 2, assinatura válida e
adulterada, path traversal, SHA-256 divergente, download, staging, aplicação,
`current.json` e rollback.

Para ensaiar uma atualização real sem publicar no GitHub:

```powershell
python tools\make_update.py --version 0.2.0 --out dist `
    --base-url http://127.0.0.1:9000
python -m http.server 9000 -d dist
```

Aponte `updates.manifest_url` para `http://127.0.0.1:9000/latest.json` e use
`updates.allow_http: true` apenas nesse teste. O gerador grava `version.json`,
recalcula SHA-256 e, com `--private-key`, assina o manifesto. Ele inclui apenas
arquivos versionados e não versionados não ignorados, excluindo `config.json`,
banco, cache, gravações e `app/`.

### Fase 3 — build e distribuição ✅ implementada

- build PyInstaller one-folder (`SimNavApp.exe` + `_internal`);
- launcher PyInstaller one-file (`SimNav.exe`) que inicia a versão ativa;
- build limpo (sem dados de desenvolvimento);
- instalador/desinstalador Inno Setup;
- GitHub Actions, secrets de assinatura e primeira release;
- teste de atualização real entre duas versões empacotadas, inclusive com
  assinatura obrigatória.

Comandos:

```powershell
python -m pip install -r requirements-build.txt
python tools\make_update_key.py --out build\keys   # só na primeira vez
python build\build_app.py --private-key build\keys\private.b64
python build\build_launcher.py
python build\build_release.py --version 0.1.0 --base-url https://... --installer
```

O `build_app.py` deriva a chave pública da privada e a embute em
`simnav/update_keys.py` durante a compilação, restaurando o arquivo em seguida.
O `build_release.py` monta `build\release\SimNav` (instalação portátil), gera o
zip de atualização, o zip portátil, o `latest.json` e, com `--iscc` disponível,
o `SimNav-<versão>-Setup.exe`.

Use `--manifest-url https://github.com/<org>/<repo>/releases/latest/download/latest.json`
para que o `config.example.json` distribuído já aponte para as atualizações.
O workflow passa essa URL e o `--base-url` da tag automaticamente.

Regras:

- A tag/release precisa bater com `__version__` em `simnav/__init__.py`; o
  script recusa a release se estiver diferente.
- O launcher só muda raramente; a atualização substitui `app\versions\<versão>`.
- O pacote de atualização em modo frozen contém `SimNavApp.exe`, `_internal`,
  `config.example.json` e `version.json` na raiz.
- O instalador é por usuário em `%LOCALAPPDATA%\Programs\SimNav`; os dados em
  `%LOCALAPPDATA%\SimNav` nunca são removidos.

Workflow `.github/workflows/release.yml`:

1. roda os testes do updater/base;
2. compila backend e launcher com a chave pública derivada do secret;
3. assina o manifesto com `SIMNAV_UPDATE_PRIVATE_KEY` (secret, base64/PEM);
4. compila o instalador com Inno Setup;
5. publica `latest.json`, zip de atualização, zip portátil e Setup.exe na
   release da tag.

Validações feitas localmente:

- instalação silenciosa e desinstalação do `Setup.exe` em pasta temporária;
- build 0.1.0 com chave pública → pacote 0.2.0 assinado → download → extração →
  reinício do launcher → 0.2.0 respondendo, com `current.json` em
  `{"version":"0.2.0","previous":"0.1.0","mode":"frozen"}`;
- manifesto adulterado / sem assinatura recusado.

## Segurança

- Somente HTTPS para manifesto e pacote.
- URL do manifesto fixa na configuração distribuída; não aceitar URL arbitrária
  da interface.
- Assinatura Ed25519 obrigatória em produção.
- Nunca executar scripts do zip durante a extração.
- Rejeitar caminhos absolutos, `..`, links simbólicos e arquivos fora do pacote.
- Nunca sobrescrever `config*.json`, `navdata\`, `cache\`, `recordings\`,
  `simnav.db` ou `logs\`.
- Manter backup da versão anterior até o health check passar.
