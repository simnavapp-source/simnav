# SimNav

Aplicativo de planejamento de voo e mapa móvel para **simuladores de voo**, no estilo
ForeFlight, porém **gratuito** e rodando no **navegador** — inclusive no **tablet**.

- Telemetria ao vivo do simulador (altitude, velocidades, combustível, posição, vento...)
- Mapa móvel (moving map) com a posição da aeronave
- Planejamento de rota com distância, proa, tempo estimado (ETE) e combustível
- Base de navegação (navaids, waypoints, aeroportos) lida do **AIRAC do próprio X-Plane**
- Busca de aeroportos no **mundo todo por ICAO, cidade ou nome** (índice OurAirports, domínio público)
- **Cartas aeronáuticas exibidas dentro do app** (visualizador PDF embutido), agregadas de fontes gratuitas

Funciona com **Microsoft Flight Simulator** (via SimConnect) e **X-Plane** (via UDP/RREF).
Também inclui um **simulador interno (mock)** para testar sem nenhum simulador aberto.

## Requisitos

- Python 3.10+ (testado no 3.12)
- (Opcional) X-Plane 11 ou 12 instalado, com AIRAC atualizado via Navigraph
- (Opcional) MSFS + pacote `SimConnect` do Python

## Instalação

```powershell
cd "C:\Users\maiqu\Documents\Default Project\simnav"
python -m pip install -r requirements.txt
```

Para usar MSFS, instale o pacote opcional:

```powershell
python -m pip install SimConnect
```

## Execução

```powershell
python run.py
```

Na inicialização o programa mostra os endereços:

```
  No computador : http://127.0.0.1:8000
  No tablet     : http://192.168.x.x:8000
```

Abra o endereço do tablet no navegador do tablet (mesma rede Wi-Fi). Dica:
adicione à tela de início para abrir em tela cheia. No Windows, autorize o
Python no firewall quando ele perguntar.

## Launcher desktop

O SimNav também pode abrir em uma janela própria, sem navegador, como um
aplicativo Windows (WebView2). Durante o desenvolvimento:

```powershell
python launcher.py             # janela própria
python launcher.py --browser   # navegador padrão
start-launcher.bat             # instala as dependências e abre a janela
```

O launcher separa o código dos dados do piloto. Quando o app é instalado, os
dados ficam em `%LOCALAPPDATA%\SimNav` (configuração, navdata, cache, gravações
e banco) e o código em `app\versions\<versão>`, permitindo atualizar sem
sobrescrever nada do usuário. Rodando do repositório, a própria raiz é usada
como pasta de dados, então o perfil do navegador é o mesmo.

Detalhes da arquitetura de atualização: [`docs/ATUALIZACOES.md`](docs/ATUALIZACOES.md).

## Atualizações

Quando `updates.manifest_url` aponta para um `latest.json`, o cartão
**Configurações → Atualizações** mostra a versão nova, as notas e o botão
**Atualizar agora**. O app baixa o pacote, confere SHA-256 e assinatura, prepara
a versão em `app/versions` e o launcher reinicia na versão nova. Se a versão
nova não subir, ele volta automaticamente para a anterior.

A partir da 0.1.30, o manifesto pode trazer um pacote **incremental** por
versão de origem. Nesse caso o app baixa apenas os arquivos alterados e
reaproveita as cartas já instaladas por hardlink; se o delta não existir ou
falhar, ele usa o pacote completo.

Para testar o fluxo sem publicar uma release, aponte `manifest_url` para um
servidor local e use `updates.allow_http: true` apenas em ambiente de teste.

## Build do aplicativo

O build gera dois executáveis: o backend (`SimNavApp.exe`, one-folder) e o
launcher (`SimNav.exe`, one-file).

```powershell
python -m pip install -r requirements-build.txt
python tools\make_update_key.py --out build\keys   # primeira vez
python build\build_app.py --private-key build\keys\private.b64
python build\build_launcher.py
python build\build_release.py --version 0.1.0 --base-url https://... --installer
```

Para gerar também o pacote incremental, informe a versão anterior e a pasta
dela:

```powershell
python build\build_release.py --version 0.1.30 --base-url https://... `
  --delta-from 0.1.29 --delta-dir "E:\SimNav\app\versions\0.1.29" --installer
```

Sem `--private-key`, o build sai sem chave pública e recusa atualizações
assinadas. A chave privada nunca deve ser versionada; o workflow usa o secret
`SIMNAV_UPDATE_PRIVATE_KEY`.

A instalação portátil fica em `build\release\SimNav`; o instalador Inno Setup é
gerado com `--installer` (requer `iscc.exe`). Releases são publicadas pelo
workflow `.github/workflows/release.yml` a partir de uma tag `v*`. A tag precisa
ser igual a `__version__` em `simnav/__init__.py`.

## AIRAC (dados de navegação)

O SimNav detecta a instalação na abertura do app e preenche sozinho os caminhos
em **Configurações → Avançado**. Não é preciso informar raiz, `Custom Data` nem
`apt.dat` em uma instalação padrão.

Com o X-Plane, a leitura é direta da pasta `Custom Data`:

```
X-Plane 12\Custom Data\
├── earth_nav.dat     (navaids: VOR, NDB, ILS, DME)
├── earth_fix.dat     (waypoints / interseções)
└── ...
```

`apt.dat` (aeroportos e pistas) é lido de:

```
X-Plane 12\Resources\default scenery\default apt dat\Earth nav data\apt.dat
```

A raiz vem do arquivo que o próprio X-Plane grava (`x-plane_install_12.txt`),
com fallback para `XPLANE_PATH` e para as pastas de instalação usuais. Assim você
instala o **AIRAC uma única vez no X-Plane** (ex.: Navigraph) e ele serve tanto
para o simulador quanto para o SimNav. A leitura do `apt.dat` é cacheada em
`cache/` para iniciar rápido nas próximas vezes.

O MSFS 2020/2024 também é detectado: o app localiza `UserCfg.opt`, a pasta
`Community`, os pacotes Navigraph e o ciclo AIRAC. O navdata do MSFS vem em
**BGL**, e o SimNav converte esses arquivos para os mesmos `.dat` usados pelo
X-Plane. O resultado fica em cache local (`cache/msfs/`), sem copiar nem
redistribuir dados licenciados. Se houver base `.dat` do X-Plane/FMS Data, ela
tem prioridade; se não houver nenhuma das duas, o aviso pede a importação da
base em **Configurações → Base de navegação**.

### Sobrescrever caminhos (exceção)

Os campos continuam editáveis para instalações fora do padrão. Ao editar um
deles, o app marca os caminhos como manuais e a detecção automática deixa de
sobrescrever o que você informou. O botão **Detectar novamente** volta ao modo
automático. Em `config.json`, isso equivale a:

```json
"navdata": {
  "manual_paths": true,
  "xplane_root": "D:\\X-Plane 12"
}
```

`manual_paths` é `false` por padrão e não precisa ser escrito na config.

## X-Plane (telemetria)

1. Em X-Plane: `Settings > Network`, confirme a porta **"Port we receive on (legacy)" = 49000**.
2. Com o SimNav rodando e o X-Plane aberto, a telemetria conecta sozinha.

O SimNav usa o protocolo **RREF** — ele se inscreve nos datarefs por conta própria,
sem precisar ativar "Data Output" no simulador.

## MSFS (telemetria)

1. Instale o pacote: `python -m pip install SimConnect`.
2. Mantenha o MSFS aberto. A fonte é detectada automaticamente (ou selecione
   *MSFS (SimConnect)* em Configurações → **Simulador de voo**).

## Testar sem simulador

Na aba **Config**, em **Simulador de voo**, selecione a fonte
**"Simulador interno (teste)"**. O SimNav gera um voo fictício para você ver o
mapa e os instrumentos funcionando.

## Como usar

### Abertura e navegação

Ao abrir o app, um vídeo curto de introdução cobre a tela enquanto a configuração,
os planos e a tela de **Plano de Voo** carregam em segundo plano. Quando o vídeo
termina, a **tela inicial** aparece; o botão **Pular introdução** revela o app na
hora. A introdução só roda no carregamento completo da página, nunca ao trocar de
tela por hash.

A tela inicial e a navegação vertical usam a mesma sequência de uso:
**Pesquisar**, **Mapa**, **Plano de Voo**, **Painel de Voo**, **Início** e
**Configurações**. O mapa vem antes do plano porque é a tela mais usada no voo.

O clima fica dentro da **Pesquisar**: no card do aeródromo, o botão
**METAR decodificado** abre a tela de METAR já carregada com o ICAO consultado, e
o botão **Vento** abre o Windy centrado no aeródromo. O botão *Voltar* dessa tela
retorna à Pesquisar. No Windy, os atalhos do plano centralizam o mapa no
aeródromo correspondente, e **Abrir METAR** leva ao METAR decodificado. O botão
**Mais camadas** abre camadas adicionais gratuitas, como **Gelo**, turbulência,
tipo de precipitação, CAPE, visibilidade, base/topo das nuvens, neblina, ponto
de orvalho e nível de congelamento.

No Brasil, o METAR/TAF passa a vir da **REDEMET/DECEA** quando há chave de API
disponível; fora do Brasil, ou se a REDEMET não responder, o SimNav continua com
**AWC/NOAA**. O painel mostra `Fonte: REDMET` ou `Fonte: AWC/NOAA`. A chave fica
fora do repositório: use a variável de ambiente `REDEMET_API_KEY` ou um arquivo
local `config.local.json` com `weather.redemet.api_key` (o arquivo é ignorado pelo
Git). Não coloque a chave no `config.json`.

Em **Configurações**, os ajustes ficam em cartões compactos agrupados por
**Geral**, **Mapa e dados** e **Aeronave e gravação**.
O Pilot ID do SimBrief fica oculto: o cartão mostra apenas se há um ID salvo e
abre uma janela para editar. O seletor do ícone da aeronave começa recolhido e
expande a lista completa de modelos; ao escolher, ele recolhe e mantém somente
o modelo ativo. O cartão do ícone ocupa meia largura. O cartão **Painel de Voo**
escolhe o perfil de layout ativo e oferece atalhos para o editor de widgets e
para a tela cheia (espelho). A **Régua de zoom** tem um cartão próprio. Salvar
preferências que não mudam os caminhos do navdata é imediato, sem recarregar a
base.

O **Flight Data Recorder (FDR)** fica ao lado do ícone da aeronave e também como
botão no mapa, abaixo da mira de centralizar. A gravação é opt-in: o botão inicia
e encerra a coleta no servidor, que continua gravando mesmo se a tela for
fechada. A cada segundo são registrados posição, altitude, velocidades, atitude,
combustível, motor, temperatura, vento e QNH. Ao encerrar, o voo gera um **KML**
para o Google Earth (trajetória com horários e altitudes), um **CSV** completo e
um **relatório HTML**. No relatório, o cabeçalho traz voo, aeronave, matrícula,
operador, fonte e AIRAC separados por uma linha; origem e destino aparecem lado a
lado em cartões próprios, com horário de decolagem/pouso e elevação. Depois vêm
resumo, perfis e tabela de telemetria. Os arquivos ficam em `recordings/` e podem
ser abertos em **Configurações → Abrir FDR**.

O relatório também registra o **toque no solo**: horário UTC, aeroporto de
destino (ou o aeroporto mais próximo do ponto de toque), pista provável pelo
rumo, razão vertical no toque (FPM da última amostra em voo), vento, IAS/GS,
proa, atitude, temperatura, QNH e maior fator de carga. A transição de solo é
vigiada a cada 0,2 s, então o horário do toque não fica limitado ao intervalo de
1 s da telemetria normal.

Depois do pouso, a gravação se encerra sozinha em 20 s (uma arremetida cancela
o encerramento). Se o servidor reiniciar no meio do voo — por exemplo durante
uma atualização — a gravação recente e ainda no ar é **retomada** na mesma
pasta quando a telemetria volta, em vez de virar um relatório interrompido. O
KML ganha um ponto **Pouso** com os dados do toque.

## Base de navegação

O SimNav não embute, não baixa e não redistribui dados licenciados. Ele lê a
base que o usuário já tem instalada no simulador (`Custom Data` do X-Plane e
`apt.dat`). Sem uma base instalada, o planejamento IFR fica limitado; aeroportos
e pistas podem vir do OurAirports.

A fonte padrão é o **servidor na rede**: no tablet, abra o endereço do PC na
mesma rede e o app usa a base do simulador que está no PC. O PC continua sendo a
única fonte dos dados licenciados do próprio usuário. Se o servidor for outro
computador da rede, o processo é o mesmo: o tablet lê via LAN.

Para usar o tablet longe do PC, o cartão **Configurações → Base de navegação**
permite importar manualmente os arquivos que o usuário já possui e licencia:
`earth_nav.dat`, `earth_fix.dat`, `earth_awy.dat`, `apt.dat`, a pasta `CIFP` ou
um `.zip` com eles. A base fica em `navdata/imported/`, no dispositivo onde o
servidor está rodando, e **não entra no Git**. O app não envia esses arquivos
para nenhum servidor do SimNav.

A base importada vale por um ciclo AIRAC de 28 dias. Quando vence, o app mostra
**“Base local vencida”** e pede para conectar ao servidor da rede ou importar
uma base atualizada. O fallback offline nunca é usado escondido: o cartão mostra
a fonte em uso, o ciclo, a validade e a base importada.

O usuário é responsável por possuir a licença de uso da base importada. O SimNav
não é afiliado, patrocinado ou endossado por provedores de dados de navegação.
Para uso comercial com dados embutidos é necessário licenciar a base com um
provedor (Navigraph, Aerosoft ou outro) ou manter uma base própria atualizada a
cada ciclo AIRAC.

Configuração relacionada em `config.json`:

```json
"navdata": {
  "source": "auto",
  "import_dir": "navdata/imported"
}
```

`source: "auto"` prefere a base do simulador/servidor e usa a importada quando
não há base local. `source: "imported"` força o modo offline.

A **base local de relevo** é opcional e separada da base de navegação. Ela usa
os tiles Terrarium em z8 (~600 m) ou z9 (~300 m), fica em
`cache/terrain-base/` e não entra no Git. Para instalar:

```bash
python scripts/install_terrain_base.py --region brazil   # Brasil, ~50 MB em z8
python scripts/install_terrain_base.py                  # mundo, ~2,1 GB em z8
python scripts/install_terrain_base.py --zoom 9         # mundo, ~8,5 GB
python scripts/install_terrain_base.py --polar-only     # GLOBE acima de 84°
```

Em **Configurações → Análise de relevo**, escolha **Automática**, **Somente
local (offline)** ou **Somente online**. No modo automático, a base local tem
prioridade; se faltar um tile de terra, o app consulta os tiles online. O oceano
não é baixado: ele entra como elevação 0. O resumo do perfil mostra a fonte usada
(`base local`, `online`, `GLOBE` ou `Open-Meteo`).

- **Mapa**: posição da aeronave em tempo real, com rota traçada. O ícone fica
  ancorado na linha magenta somente em voo, perto do trecho e com o **track real**
  compatível — é um ajuste visual para o zoom, não uma fixação da aeronave. Ao
  desacoplar o piloto automático, virar para o circuito, sair da rota ou tocar o
  solo, a posição e a rotação do ícone voltam de imediato à telemetria, sem
  esperar a proa suavizada. Botão *Seguir* volta a centralizar na aeronave.
  A fita de telemetria começa **oculta**; o botão
  **HUD**, junto aos chips do topo (aeroportos, camadas e 3D), mostra ou esconde a
  fita. Dentro dela, o botão **+** abre a telemetria avançada em uma única linha,
  começando por **TAS, IAS e GS** em sequência. Os cartões são coloridos por
  categoria e se ajustam à largura; a fita mantém a altura estável e, quando
  precisa rolar, usa uma barra própria que pode ser clicada ou arrastada.
  O indicador de **vento** é fixo e sempre visível no Mapa ao Vivo: o símbolo
  preto fica acima da seta, que gira para a direção de origem do vento. À
  direita, o label mostra a direção em graus magnéticos (`323° M`) e a
  velocidade (`9 kts`), sem painel ou borda. Sem telemetria, os campos aparecem
  como `--° M` e `-- kts`. Por padrão ele usa o compose original em 70%, com o
  símbolo do vento em 80%, e fica centralizado na mesma linha dos chips de
  aeroportos/VOR/aerovias. Em **Configurações → Aeronave e gravação → Indicador
  de vento** é possível ajustar o tamanho geral (40–100%) e, de forma
  independente, o tamanho do símbolo, da seta e do texto do label (50–150%), além
  de uma entre seis posições, deslocamentos horizontais e verticais livres
  (−200 a 200 px, somados à posição escolhida) e as cores da seta, do fundo do
  label e do texto, com prévia e botão para restaurar o padrão.
  Ao passar o mouse sobre a fita, os filtros **NAV, MOTOR, COMBUSTÍVEL e
  AMBIENTE** aparecem **dentro da própria fita**, cobrindo os cartões; **TODAS** é
  o padrão. As categorias podem ser **combinadas**: desmarque **TODAS** e marque,
  por exemplo, **NAV** e **COMBUSTÍVEL** para ver as duas juntas. O painel de
  filtros permanece aberto durante a escolha, e a seleção fica salva no navegador.
  Os cartões das categorias escolhidas são ampliados automaticamente. **TEMPO ROTA**
  aparece ao final de todas as categorias. Navegação (TAS/IAS/GS, altitude, rumo
  magnético, track, rumo verdadeiro, WCA, VS, banco, distância, TOC/TOD, descida,
  ETE/ETA), motor (RPM, MAP, óleo, CHT, EGT, N1), combustível (consumo, quantidade
  e autonomia) e ambiente (OAT, vento, QNH). **HDG MAG, TRK, HDG TRUE e WCA** ficam
  juntos, na ordem em que o piloto os usa. As unidades (kg, kg/h, °C, hPa, kt, ft,
  nm) aparecem no cabeçalho dos cartões; autonomia, ETE e tempo em rota usam
  **h/min** (ex.: `3h35`). O cartão **DESCER** mostra quantos pés ainda faltam
  para chegar à elevação do destino; o tooltip detalha a elevação e o VS
  necessário. O estado da fita, do botão e do filtro fica salvo no navegador;
  distância/ETE/ETA usam o destino do plano ativo e, sem plano, recorrem à
  distância do waypoint GPS do simulador.
- **Painel de Voo**: cada quadro pode receber, entre outros, **Telemetria**,
  **Motor**, **Combustível**, **Sistemas**, METAR/TAF, mapas e perfil vertical.
  Nos widgets de dados, um título no topo identifica o assunto do cartão e
  rótulo e valor ficam na mesma linha curta, com cor por categoria e leitura em
  fonte maior. A distância em **Voo & tempos** é sempre mostrada em milhas
  náuticas inteiras, sem casas decimais. O widget **Motor** mostra os mesmos
  campos do HUD: RPM, MAP, óleo, CHT, EGT e N1. No mapa do painel, a aeronave
  aparece sobre a rota ativa e o botão de mira reenquadra a rota inteira (ou
  centraliza na aeronave quando ainda não há rota) depois de um arraste ou zoom.
- **TOC/TOD**: marcadores no mapa principal (2D e 3D) e no mapa do plano,
  calculados pelo perfil de desempenho da aeronave. O TOC (verde) usa a FPM de
  subida e o TOD (âmbar) usa a **FPM de descida** cadastrada no perfil. Cada ponto
  mostra, no mapa, a distância e o tempo restantes pela posição atual (ou a
  previsão desde a origem quando não há telemetria). Os cartões **TOC** e **TOD**
  da fita seguem a mesma ideia, com a distância e o tempo no mesmo cartão. Ao
  ultrapassar um ponto, ele some do mapa e da fita. Os rótulos ficam ancorados no
  arco de círculo máximo da rota, centralizados sobre o ponto, sem deslocar para
  a direita no zoom; o tooltip traz a FPM, o tempo desde a origem e o perfil usado.
- **Instrumentos**: altitude (MSL/AGL), IAS/TAS/GS, rumo, razão de subida, combustível,
  vento, temperatura, QNH, fator G, fase do voo.
- **Rota**: busque aeroportos/waypoints/VORs, monte a lista e clique em *Calcular rota*.
  Mostra distância, proa, ETE e **plano de combustível** (táxi + subida + cruzeiro +
  contingência + reserva). Em VFR, a reserva final mínima é 30 min de dia e 45 min
  de noite (RBAC 91 §91.151); sem horário confiável, usa 45 min. Trocar motor, regra,
  perfil, TAS ou horário recalcula tempo/combustível sem refazer a rota e sem apagar
  os waypoints já traçados. Aplicar **nível** também só recalcula tempo/combustível:
  o resumo e o navlog passam a mostrar o mesmo nível do formulário e os waypoints
  continuam no lugar. Se o combustível requerido ultrapassar a capacidade do
  tanque no perfil, o plano ainda é gerado, mas recebe um alerta vermelho com o
  déficit em kg e o aviso de que não é aprovável; a decisão é do piloto. Esse
  alerta só aparece depois de um cálculo de combustível válido e some ao limpar
  o plano, para não ficar preso a um resultado antigo.
  No perfil do **RV-10**, o fluxo de cruzeiro é derivado do alcance publicado
  (825 milhas terrestres = 717 NM a 75%/8.000 ft), o que dá cerca de 39 kg/h em
  vez dos 30 kg/h da derivação antiga; perfis já salvos com o valor automático
  antigo são corrigidos ao carregar.
- **Plano de Voo**: no mapa do planejamento, as linhas de **SID/STAR** só aparecem
  quando o procedimento é escolhido no painel. Sem seleção, o mapa não inventa uma
  saída ou chegada a partir do primeiro item da lista do aeroporto. No formulário
  manual, a dica de nível aparece em cartão compacto com rumo, paridade, piso de
  relevo, cruzeiro típico e teto do perfil; **Aplicar sugestão** preenche o campo.
  Com o nível em branco, gerar o plano já preenche a súmula com a sugestão
  (rumo par/ímpar + perfil + relevo), como no SimBrief; VFR usa passos de 500 ft
  (ex.: pico 7.500 ft em rumo ímpar → 9.500 ft) e o teto da aeronave limita o
  valor. Aplicar de novo mantém o mesmo nível; quando a análise de relevo termina,
  só o nível marcado como automático pode ser refinado. O botão **Cartas**
  fica ao lado do nome nos cartões **AEROPORTOS** (origem, destino e alternativa)
  e também sob os campos do formulário manual; abre uma folha com as cartas do
  aeródromo nas mesmas categorias da tela **Pesquisar**, sem trocar de tela.
  No cabeçalho do plano montado no SimNav, o botão **Inverter rota** troca
  origem e destino e mantém só os aeroportos: fixos e aerovias da ida são
  removidos para que o voo de volta seja replanejado. O plano original continua
  em **Meus planos**. No mapa do planejamento, o **botão direito sobre um
  aeroporto** oferece **Inserir na rota** e **Definir como origem, destino ou
  alternativa** — os antigos pinos 📍 foram removidos. No Autoroute VFR,
  **Apontar no mapa** agora captura o clique no mapa visível do plano, mesmo
  quando o Mapa ao Vivo já foi aberto.
  A **fita métrica** do mapa é só uma medição temporária: com ela ativa, o clique
  atravessa aeroportos, fixos, rotas e popups e marca o ponto exatamente sobre a
  marcação; desligada, os marcadores voltam ao comportamento normal.
- **Cartas**: informe um ICAO (ou busque por cidade/nome) para ver as **cartas na própria
  tela** (visualizador PDF embutido, com zoom e troca de página), agrupadas por tipo
  (ADC, SID, STAR, IAC, VAC, ...). Também lista links externos (SkyVector, DECEA/AISWEB, AirNav).
- **Recursos do aeroporto**: ao lado de **Mostrar no mapa**, o card da Pesquisar
  oferece **NOTAMs** e **Portal AIS**. Os dois abrem o mesmo painel retrátil,
  consultado só após o clique, para manter a ficha enxuta:
  - **NOTAMs** destaca a **última NOTAM vigente** e mantém as demais em uma lista
    recolhida. Todas mostram a data como primeira informação: a de publicação
    (`Publicada em ...`) na fonte oficial; quando o feed internacional só informa
    o período, aparece `Vigência ...` para não inventar uma data de publicação.
    No Brasil a fonte é a API oficial **AISWEB/DECEA**; para aeródromos
    internacionais, o fallback é o feed público do **NOTAM Briefer** (derivado da
    FAA), identificado como não oficial na tela.
  - **Portal AIS** informa o país identificado na consulta e abre o portal oficial
    correspondente: **AISWEB/DECEA** no Brasil, **NATS UK AIS** em Heathrow/Reino
    Unido e os demais portais do catálogo local, com fallback para o diretório da
    EUROCONTROL quando o país não tem mapeamento específico.

  Não há mais preview de diagrama na Pesquisar: o layout com pistas e taxiways já
  está disponível em **Mostrar no mapa** e no mapa do planejamento. O backend
  expõe `GET /api/airports/{ICAO}/resources?include=notam|portal` (ou `all`) e
  cacheia cada fonte por alguns minutos. A chave pública da API AISWEB pode ser
  sobrescrita em `config.json` (`charts.aisweb.apiKey` / `apiPass`) ou pelas
  variáveis de ambiente `AISWEB_API_KEY` e `AISWEB_API_PASS`.

### Pontos da rota

Aceita identificadores da base de navegação (ex.: `SBGR`, `SEA`, waypoints) ou
coordenadas no formato `lat,lon` (ex.: `-23.43,-46.47`). Aeroportos do índice mundial
(OurAirports) também podem ser usados direto na rota. Ao enviar ao **SimBrief**,
pontos de usuário/coordenadas viram `DDMMSSNDDDMMSSE` (segundos inteiros, sem
ponto decimal); fixos e aerovias publicados mantêm o identificador.

### Envio para VATSIM e IVAO

O rodapé do Plano de Voo oferece **Enviar ao VATSIM** e **Enviar ao IVAO**, ao
lado do SimBrief. O envio só preenche o formulário da rede: o piloto precisa
estar logado na VATSIM ou na IVAO para revisar e protocolar o plano.

- **VATSIM**: abre `my.vatsim.net/pilots/flightplan` com o FPL ICAO bruto em
  `raw` e a autonomia em `fuel_time` (`HHMM`).
- **IVAO**: abre `fpl.ivao.aero/flight-plans/create` com o objeto JSON da API
  em base64 no parâmetro `flightPlan` (regras, tipo, aeronave, categoria de
  turbulência, equipamentos, transponder, origem/destino/alternativa, hora,
  velocidade/nível, rota, EET, autonomia, POB e item 18).

Os dois lados usam os mesmos dados do plano e do perfil da aeronave: callsign
(número do voo ou matrícula), regras, tipo de voo, tipo ICAO, categoria de
turbulência, equipamento/transponder, PBN, performance, matrícula, operador e
DOF. Rota, EET, autonomia e POB vêm do OFP; sem autonomia o campo é estimado
pelo combustível e consumo do perfil. Se faltar callsign, tipo de aeronave,
velocidade ou nível, o envio é bloqueado com a lista do que completar. Campos
opcionais ausentes usam o default ICAO (`M` para turbulência e `S` para
equipamento/transponder) e o piloto recebe o aviso para conferir na rede.

## Fontes de cartas

As cartas são buscadas **ao vivo** (não há banco de cartas no PC) e agregadas por
**conectores independentes**, selecionados automaticamente pelo prefixo ICAO do
aeroporto. O catálogo de fontes (país, autoridade, restrições, estado da integração)
fica em `catalog/sources.json` e pode ser consultado em `GET /api/charts/catalog`.

### Integração AISWEB / DECEA (Brasil) — referência arquitetural

- **Endpoint**: `GET https://aisweb.decea.mil.br/?i=aerodromos&codigo={ICAO}` —
  página pública do aeródromo; **não exige cadastro nem chave**.
- **Método**: o SimNav extrai a seção `id="cartas"` do HTML e agrupa os links por
  categoria (`<h4>`): ADC, VAC, SID, STAR, IAC, AOC, AGMC, PDC, APDC, MIN.
- Os PDFs são servidos por links públicos de download (`/download/?arquivo=...`)
  publicados na própria página; o SimNav **não armazena cópias** — os documentos
  passam ao vivo pelo proxy local `/api/charts/proxy` (origens permitidas em
  `charts.proxy.allow`).
- Cobertura: ICAOs iniciando com `S` (América do Sul). Testado ao vivo (SBGR, 62 cartas)
  e por teste unitário (`tests/test_charts.py::test_aisweb_parse`, com HTML real).

### FAA d-TPP (Estados Unidos)

Sem chave: baixa o metafile do ciclo AIRAC atual de `aeronav.faa.gov` (cache em disco)
e serve cartas IAC/SID/STAR/APD/MIN. Cobertura: prefixos `K`/`P`.

### Catálogo mundial de fontes

`catalog/sources.json` registra, por país/território: autoridade responsável, portal
oficial, tipos de cartas, conector correspondente, necessidade de autenticação,
restrições de uso, ciclo de atualização, última verificação e **estado da integração**
(`available`, `partial`, `unavailable`, `not_verified`). Novos países entram
cadastrando uma entrada no catálogo mais um conector — sem alterar o núcleo.
A cobertura mundial é construída **progressivamente**, com fontes verificadas, sem
prometer disponibilidade gratuita onde ela não existir.

### ChartFox (desativado)

A API do ChartFox exige cadastro/autenticação (OAuth). Como o projeto prioriza
independência e fontes oficiais gratuitas diretas, o conector `chartfox` permanece
**desativado por padrão** e serve apenas como referência até ser substituído por
conectores nacionais próprios.

- **Personalizado** (`custom`) — dados por **templates de URL** ou por ICAO.

Links externos (SkyVector, AirNav, AIP:Aero) aparecem apenas como **alternativa de
contingência**, nunca como fluxo normal.

### Configurar fontes de cartas

```json
"charts": {
  "aisweb": { "enabled": true, "restrict_to": ["S"] },
  "faa": { "enabled": true, "restrict_to": ["K", "P"], "refresh_days": 20 },
  "custom": {
    "templates": [
      { "name": "AIP {icao}", "type": "OTHER", "url": "https://exemplo.com/{icao_lower}.pdf" }
    ],
    "by_icao": {
      "SBGR": [ { "name": "Aeródromo", "type": "ADC", "url": "https://exemplo.com/sbgr_ad.pdf" } ]
    }
  }
}
```

### Papéis de pista (dep/arr)

Em **Config → Papéis de pista**, informe um ICAO, carregue as pistas e defina cada uma
como **departure** ou **arrival** (ou auto). O papel acompanha a pista física e sua
recíproca, e é exibido junto da sugestão de pista conforme o vento.

### Índice de aeroportos (OurAirports)

Na primeira execução o SimNav baixa os CSVs do **OurAirports** (domínio público) e os
guarda em `cache/ourairports/` (revalidados a cada `airports.ourairports.refresh_days`,
padrão 30 dias). Para forçar a atualização use a aba **Config** ou `POST /api/airports/update`.

O mesmo aeródromo pode ter dois códigos: o **ICAO atual** (vida real/AISWEB) e o
**ident antigo que o simulador ainda usa**. É o caso de SBNV/SWNV em Goiânia. A
busca encontra pelos dois, mostra o código atual com o alias do simulador e, quando
o código existe em dois aeródromos diferentes (SWNV também é o ICAO atual da
Fazenda Baile, no MS), pede que o piloto escolha em vez de trocar um pelo outro.
Na **Pesquisar**, `SBNV` abre Goiânia com o METAR de `SBNV`; `SWNV` mostra as duas
opções, identificando a Fazenda Baile pelo alias `BR-1505` e Goiânia pelo alias
`sim SWNV`. No plano, o código do simulador alimenta o FMS/PLN e a navegação; o
ICAO atual alimenta o FPL ICAO e a ficha de vida real.

## Desempenho da aeronave

Na aba **Config** ajuste TAS de cruzeiro, consumo de cruzeiro, combustível de
subida/táxi, reserva e contingência. Esses valores alimentam o cálculo de rota
e de combustível.

O cadastro da aeronave consulta a ficha pública pelo ICAO e preenche pesos,
desempenho e limites. A busca também roda ao abrir um perfil novo já com ICAO
(por exemplo, criado a partir do plano) ou um perfil antigo sem pesos. Quando o
tipo existe no catálogo público do SimBrief, os pesos (OEW, MZFW, MTOW e MLW) e
a capacidade de combustível do SimBrief prevalecem, para o perfil ficar coerente
com o OFP importado; as demais fontes completam o que faltar.

## Estrutura do projeto

```
simnav/
├── run.py                    # ponto de entrada
├── requirements.txt
├── config.example.json
├── catalog/
│   └── sources.json          # catálogo mundial de fontes de cartas (§6.2)
├── simnav/
│   ├── config.py             # configuração + detecção do X-Plane
│   ├── main.py               # app FastAPI
│   ├── api/routes.py         # REST + WebSocket
│   ├── navdata/              # parser do AIRAC (nav/fix/apt)
│   ├── charts/               # conectores de cartas (AISWEB, FAA, custom) + catálogo
│   ├── airports/             # índice mundial OurAirports
│   ├── telemetry/            # xplane.py, msfs.py, mock.py, manager.py
│   ├── flight/               # geo.py (geometria), route.py (plano de voo)
│   └── static/               # interface web (HTML/CSS/JS + Leaflet + pdf.js)
└── tests/
```

## Testes

```powershell
python -m unittest discover -s tests -t .
```
