# Ajuda do SimNav

Este documento é a base de conhecimento do assistente de ajuda do SimNav.
Ele explica **como usar** o aplicativo. O assistente não responde perguntas
sobre código-fonte, implementação interna ou arquitetura.

## Visão geral do SimNav

O SimNav é um aplicativo para planejar e acompanhar voos em simuladores como
X-Plane e Microsoft Flight Simulator. Ele recebe a posição da aeronave, monta o
plano de voo, mostra cartas e dados meteorológicos, calcula estimativas de
combustível e relevo, e pode gravar o voo em uma caixa preta (FDR).

As telas principais são: Início, Mapa, Plano de Voo, Painel de Voo, METEO,
Configurações e Suporte.

## Primeiros passos do planejamento

Para montar um voo do zero:

1. Em **Configurações → Geral → Simulador de voo**, escolha a conexão
   **Automática** e abra o simulador.
2. Em **Configurações → Geral → SimBrief**, clique em **Definir Pilot ID** e
   informe o seu Pilot ID. O SimNav importa o último OFP gerado.
3. Em **Configurações → Geral → Aeronaves → Perfis de aeronave**, selecione ou
   crie o perfil da aeronave que você vai voar.
4. Abra **Plano de Voo**, informe origem e destino, escolha o nível de cruzeiro
   e monte a rota com waypoints, aerovias e procedimentos.
5. Confira as cartas em **Pesquisar** e o METAR/TAF em **METEO**.
6. Use o **Painel de Voo** para acompanhar a telemetria e, se quiser, inicie o
   **FDR** para gravar o voo.

Você pode começar sem o SimBrief: o plano funciona com a rota digitada e com o
perfil de aeronave. O OFP apenas preenche os dados do voo automaticamente.

## Tela inicial

A tela inicial reúne os atalhos das telas e alguns cartões de estado.

- **Mapa**: posição da aeronave, aeroportos, navaids, fixes e camadas.
- **Plano de Voo**: rota, procedimentos, combustível, relevo e OFP.
- **Painel de Voo**: widgets de telemetria, METAR, cartas e mapas auxiliares.
- **Pesquisar**: cartas de aeródromos por país e por tipo.
- **METEO**: METAR/TAF e o mapa meteorológico do Windy.
- **Configurações**: conexão, SimBrief, aeronaves, aparência, base de
  navegação, AIRAC e suporte.
- **Suporte**: conversa com o **Alex** e a equipe de suporte.

Os cartões mostram, por exemplo, a versão do app, o ciclo AIRAC e o estado da
base de navegação. Se um cartão indicar base vencida, abra **Base de navegação**
ou **AIRAC** para atualizar.

## Conectar o simulador

Abra **Configurações → Geral → Simulador de voo** e escolha a conexão:

- **Automática**: reconhece X-Plane (Web API/UDP) e MSFS (SimConnect).
- **X-Plane (Web API)** ou **X-Plane (UDP)**: force um dos modos do X-Plane.
- **MSFS (SimConnect)**: para Microsoft Flight Simulator.
- **Simulador interno (teste)**: aeronave virtual, sem simulador.

A conexão automática é a recomendada. Se a aeronave não aparecer no mapa,
confira se o simulador está aberto e voando, e use o diagnóstico em
**Configurações → Avançado → Diagnóstico da conexão**.

## Importar o OFP do SimBrief

Em **Configurações → Geral → SimBrief**, clique em **Definir Pilot ID** e
informe o seu Pilot ID do SimBrief. Depois de salvo, o ID não fica visível na
tela. O SimNav importa o último OFP gerado para montar o plano de voo.

Se o OFP não aparecer, confira se você gerou um OFP no site do SimBrief e se o
Pilot ID está correto.

## Perfis de aeronave

Em **Configurações → Geral → Aeronaves → Perfis de aeronave**, você pode criar,
editar e escolher perfis. O perfil guarda dados como pesos, combustível,
velocidades de subida/cruzeiro/descida e consumo. Esses dados alimentam as
estimativas de tempo, combustível e alternativas.

A opção **Preferir TOC/TOD do perfil** usa os pontos de subida e descida do
perfil quando disponíveis. A estimativa é simples: velocidades e razões médias,
sem degraus de subida nem efeito de peso/ISA.

## Mapa

O mapa mostra a aeronave, aeroportos, navaids, fixes e aerovias conforme as
camadas ativas. Use a busca para localizar aeroportos, navaids ou fixes.

- **Régua de zoom**: em **Configurações → Mapa e dados → Régua de zoom**, você
  liga ou desliga a exibição de ZOOM, escala e tamanho do ícone no topo do mapa.
- **Rumo e vento**: o ícone da aeronave gira conforme o rumo. O indicador de
  vento pode ser ajustado em **Configurações → Aeronave e gravação →
  Indicador de vento**.
- **Head-up**: em **Configurações → Avançado**, a opção Head-up mantém a
  aeronave no topo do mapa. Arraste o mapa para soltar o seguimento.
- **Modo de teste**: em **Configurações → Avançado**, a aeronave virtual
  percorre o plano ativo sem simulador. A velocidade é ajustável ao vivo.

### Camadas e ícones do mapa

No topo direito do mapa ficam os chips das camadas. Um chip aceso mostra a
camada; clicar de novo desliga.

- **Aeroportos**, **VOR/NDB**, **Fixos** e **Aerovias** ligam os símbolos e
  nomes correspondentes.
- **Espaço Aéreo** mostra a estrutura ATS do Brasil; o chip **Classe** mostra a
  classe do espaço aéreo na posição atual.
- Os ícones de engrenagem ao lado de **Aeroportos**, **VOR/NDB** e **Espaço
  Aéreo** abrem filtros de tipo e de alcance.
- **HUD** mostra ou oculta a fita de telemetria no rodapé.
- O seletor **N** volta o mapa para o norte; os botões de mapa base e 3D mudam
  o fundo e o relevo.

O ícone da aeronave segue o rumo. O indicador de vento pode ser movido em
**Configurações → Aeronave e gravação → Indicador de vento**. Para centralizar
de novo na aeronave, arraste o mapa para soltar o seguimento e use o botão de
centralizar; no modo head-up a aeronave fica presa no topo.

## Plano de Voo

Na tela **Plano de Voo** você monta a rota, adiciona waypoints, aerovias e
procedimentos (SID, STAR e aproximação), e acompanha as estimativas.

- **Rota**: adicione origens, destinos e waypoints na ordem do voo. O plano
  pode ser salvo, exportado e importado.
- **Aerovias**: expanda aerovias para incluir os fixes intermediários.
- **Procedimentos**: escolha SID/STAR/aproximação por aeroporto. O overlay mostra
  o procedimento no mapa.
- **Combustível**: o resumo considera táxi, subida, cruzeiro, descida, reserva e
  contingência, conforme o perfil de aeronave.
- **Relevo**: a análise de relevo estima altitudes mínimas na faixa lateral do
  plano. Não substitui MORA/MEA oficiais. Em **Configurações → Análise de
  relevo** você escolhe entre a base automática, a base local offline e a
  consulta online. Para instalar a base local, use
  `python scripts/install_terrain_base.py --region brazil` (Brasil) ou
  `python scripts/install_terrain_base.py` (mundo). A opção `--polar` inclui
  os tiles GLOBE para latitudes acima de 84°. O resumo do perfil mostra qual
  fonte foi usada.
- **OFP**: o painel de detalhes mostra o OFP importado e permite imprimir.

## Painel de Voo

O **Painel de Voo** mostra widgets configuráveis, como dados do voo, METAR,
cartas e mapas auxiliares. O painel começa com quatro quadros vazios.

- Clique em **Editar** para abrir o editor e escolher os widgets de cada quadro.
- Cada quadro pode ter várias páginas; os pontinhos embaixo alternam entre elas.
- **Salvar** confirma as escolhas e fecha o catálogo do quadro.
- Em **Configurações → Mapa e dados → Painel de Voo**, o seletor **Layout do
  painel** escolhe o layout ativo. O perfil **Padrão** vem de fábrica; os outros
  são criados por você.
- **Editar layout** abre o editor e **Abrir em tela cheia** esconde o menu e
  mostra só o painel, útil em um segundo monitor.

Os widgets de telemetria só mostram números quando o simulador está conectado ou
quando o **modo de teste** está ligado em **Configurações → Avançado**. Sem
telemetria, os campos aparecem como `--`, o que é normal. Os widgets de METAR e
de cartas dependem de internet.

## METEO

A tela **METEO** reúne METAR/TAF, pesquisas de clima e camadas do Windy. Os
dados são consultados pela internet. Se uma consulta falhar, tente novamente;
o app não altera o plano por causa de falha de rede.

### METAR e TAF

Escolha o cartão **METAR**, digite o ICAO no campo de busca e confirme. O
resultado mostra as condições, o vento, a visibilidade e as pistas. Use
**METAR** e **TAF** para alternar entre a observação e a previsão.

### Windy e camadas do tempo

Escolha o cartão **Windy** para abrir o mapa meteorológico. Os chips acima do
mapa escolhem o produto (vento, temperatura, chuva etc.) e o nível de altitude.
Os chips do plano usam a rota ativa para levar o mapa ao trecho do voo. O Windy
carrega em um painel separado e precisa de internet; se ficar em
**Carregando Windy...**, confira a conexão e tente reabrir a tela.

## Cartas

Abra **Pesquisar** pelo menu lateral ou pela tela inicial. Digite o ICAO do
aeródromo e confirme para ver as cartas disponíveis.

- Use os filtros por tipo para separar **SID**, **STAR**, **aproximação** (IAC),
  **aeródromo** (VAC) e outras cartas.
- Clique em uma carta para abrir o visualizador; nele você imprime, salva em PDF
  ou abre o portal do provedor.
- As cartas vêm de provedores por país e dependem de internet. Se uma carta não
  abrir, tente novamente ou abra o portal do provedor pelo próprio cartão.
- Se o aeródromo não aparecer, confira o ICAO e se o país tem cobertura na lista
  de provedores.

## Base de navegação

Em **Configurações → Mapa e dados → Base de navegação** o app mostra a fonte em
uso, o ciclo AIRAC, a validade e a base importada.

- O SimNav usa a base do servidor na rede (PC) quando disponível.
- Se o servidor não estiver acessível, usa a base importada no dispositivo.
- A importação é manual: você seleciona os arquivos que já possui e licencia.
- A base importada vale por um ciclo AIRAC (28 dias). Quando vence, o app avisa.
- Arquivos aceitos: `earth_nav.dat`, `earth_fix.dat`, `earth_awy.dat`,
  `apt.dat`, a pasta `CIFP` ou um `.zip` com eles.

O SimNav não fornece, vende, baixa ou redistribui bases de navegação. O usuário
é responsável por possuir a licença de uso.

## AIRAC

O cartão **AIRAC** mostra o ciclo atual e as datas. A opção **Verificar e
recarregar automaticamente** detecta uma base nova no simulador e recarrega
sozinha. Use **Verificar agora** para forçar a checagem e **Recarregar** para
aplicar a base.

Se o ciclo estiver vencido, conecte-se ao servidor da rede ou importe uma base
atualizada em **Base de navegação**.

## Ícone da aeronave

Em **Configurações → Aeronave e gravação → Ícone da aeronave** você escolhe o
modelo, a cor e o tamanho do ícone no mapa. A cor vale somente para o modelo
selecionado; cada modelo mantém a sua. Use **Girar prévia** para testar a
rotação e veja a pré-visualização sobre fundo claro e escuro.

## Indicador de vento

Em **Configurações → Aeronave e gravação → Indicador de vento** você ajusta a
posição no mapa, as cores da seta e do label, os tamanhos e os deslocamentos
horizontal/vertical. **Restaurar padrão** volta aos valores originais.

## Flight Data Recorder (FDR)

O **FDR** grava posição, altitude, velocidades, atitude, combustível, motor e
vento a cada segundo. Nada é gravado sem você iniciar.

- Use **Iniciar gravação** para começar e **Encerrar gravação** para parar.
- Ao encerrar, o FDR gera KML para Google Earth, CSV e o relatório do voo.
- **Abrir FDR** lista os voos gravados e mostra os detalhes.
- O botão do FDR também aparece no mapa, abaixo da mira da aeronave.

### Replay do voo (mapa)

Ao abrir um voo gravado, o FDR mostra um **replay no mapa**, parecido com o
FlightRadar24: o avião percorre a rota gravada e você acompanha hora UTC,
altitude, GS, IAS, razão vertical (VS), proa, combustível e o percentual do voo.

- Use **▶/❚❚** para reproduzir ou pausar.
- Arraste a **linha do tempo** para voltar ou avançar no voo.
- Escolha a velocidade de reprodução (1x, 5x, 20x, 60x ou 120x).
- **Seguir** mantém o mapa centralizado no avião; arraste o mapa para soltar.
- A linha do trajeto muda de cor conforme a altitude (verde no solo, amarelo na
  subida, laranja no médio e magenta no cruzeiro).

### KML no Google Earth (3D)

O KML gerado usa altitude absoluta e desenha a trajetória em 3D, com uma
**cortina vertical até o solo** e trechos coloridos por altitude. Também inclui
pontos a cada ~5 minutos com hora UTC, altitude, GS, IAS, VS e proa. Assim o
voo tem volume, em vez de aparecer como uma linha reta colada no chão.

### Relatório do voo

O relatório HTML (botão **Abrir relatório**) tem cabeçalho, aeroportos,
cartões de **Registro** (início, fim, duração, distância, amostras e status),
resumo, um cartão visual de **Pouso** (razão vertical, IAS/GS, vento, QNH e
demais dados do toque), **mapa da trajetória** com pontos e legenda de altitude,
gráficos de altitude/velocidade/combustível e a tabela de telemetria. Ao imprimir
ou salvar em PDF, o mapa da trajetória também sai na folha.

Na seção **Telemetria** há a caixa **Ocultar na impressão** e o botão
**Imprimir / PDF**. A telemetria continua visível na tela, mas com a caixa marcada
ela não aparece no PDF/impressão. A escolha fica salva no navegador.

## Exportar o plano para VATSIM ou IVAO

No rodapé do **Plano de Voo** há botões para enviar o plano às redes. O SimNav
monta o FPL a partir da rota, aeronave, nível de cruzeiro, TAS e autonomia do
plano.

- **VATSIM**: abre o formulário de prefile do myVATSIM com o FPL bruto e também
  com altitude em pés, TAS e autonomia. Confira os campos no site antes de
  enviar.
- **IVAO**: abre o formulário da IVAO com os dados do plano.
- Se faltar algum dado obrigatório (por exemplo, nível de cruzeiro ou TAS), o
  SimNav avisa antes de abrir o site.

## Introdução (vídeo) e som

A vinheta de abertura tem trilha de áudio (o som do avião passando). Alguns
navegadores bloqueiam som automático até o primeiro clique. Nesse caso o vídeo
começa sem som e aparece o botão **Ativar som** na parte de baixo da vinheta;
clicar em qualquer área da vinheta ou teclar também libera o áudio. A introdução
não tem mais o botão **Pular**: ela faz parte da identidade do app e roda até o
fim antes de abrir a tela inicial.

## Como a assistente Marina encontra as respostas

A **Marina** é a assistente virtual do botão **?**. Ela consulta esta documentação
de ajuda (`AJUDA_SIMNAV.md`) e usa a tela em que você está como contexto. Não
pesquisa na internet, não lê o código-fonte e não inventa telas ou botões.

O suporte humano é separado: a conversa em **Configurações → Suporte** é
atendida pelo **Alex** e pela equipe. Se a Marina não resolver, use o link
**fale com o suporte** dentro da janela de ajuda.

- Perguntas de **uso** têm prioridade: onde fica um botão, como gravar, como
  exportar, o que significa um campo.
- Perguntas de **código, arquitetura ou banco de dados** são recusadas.
- Se a resposta não estiver documentada, ele orienta abrir **Configurações →
  Suporte**. Nesse caso, a melhoria vem de acrescentar o assunto aqui na
  documentação, com as mesmas palavras que os pilotos usam.

## Configurações avançadas

Em **Configurações → Avançado**:

- **Detecção de simuladores**: mostra X-Plane/MSFS encontrados e os caminhos
  detectados. Os campos de caminho são preenchidos sozinhos; edite apenas em
  instalações fora do padrão. **Detectar novamente** volta ao automático.
- **Copiar diagnóstico**: copia um resumo técnico para colar no suporte.
- **Fonte do vento**: usa o vento do simulador para calcular a correção de
  deriva (WCA) com TAS, ou desliga a correção.
- **Diagnóstico da conexão**: registra eventos e mostra valores brutos de
  telemetria. Use apenas quando precisar investigar.

## Atualizações

Em **Configurações** há o cartão **Atualizações**. Ele mostra a **versão** do
SimNav em uso e o botão **Verificar atualizações**. Quando existe uma versão mais
nova no servidor de atualizações, o cartão mostra a versão nova, as notas e um
link **Baixar instalador** (no Android, **Baixar APK**). O app não troca os
arquivos sozinho: ele avisa e o piloto baixa o instalador. Se o build ainda não
tiver servidor configurado, o cartão informa que a verificação não está
configurada.

## Suporte

Na tela **Configurações** há o cartão **Fale Conosco** com uma conversa direta
com o **Alex** e a equipe de suporte. Descreva o problema com o máximo de
detalhes e anexe prints, vídeos ou arquivos (até 20 MB por arquivo). As respostas
aparecem na própria conversa do app.

## Ajuda com IA (botão ?)

Em todas as telas há um botão flutuante **?** no canto inferior direito. Ele abre
a assistente **Marina**, que responde dúvidas de uso com base nesta documentação e
leva em conta a tela em que você está. O botão sobe automaticamente no mapa e em
Configurações para não cobrir a telemetria nem os botões de salvar.

- Descreva o que está tentando fazer ou o problema que está vendo na tela.
- Se a resposta não resolver, use **fale com o suporte** para abrir a conversa
  com a equipe.
- A IA responde apenas sobre o uso do SimNav; não responde sobre código,
  arquitetura ou implementação interna.

## Perguntas frequentes

### A aeronave não aparece no mapa

Confira se o simulador está aberto e em voo, se a conexão em Configurações está
em **Automática** e se o diagnóstico da conexão não mostra erro. No modo de
teste, a aeronave virtual só se move quando o modo de teste está ligado.

### O plano não mostra as cartas

As cartas dependem de internet e do provedor do país. Tente novamente; se o
provedor estiver fora do ar, o app avisa. Você também pode abrir o portal do
provedor pelo próprio cartão da carta.

### A carta não abre

Confira a internet e tente reabrir a carta. Alguns provedores exigem abrir o
portal externo; use o botão do cartão da carta. Se o aeródromo não aparecer na
busca, confira o ICAO e se o país tem cobertura na lista de provedores.

### O mapa de vento não carrega

O Windy abre em um painel separado e precisa de internet. Se ficar em
**Carregando Windy...**, confira a conexão, feche e abra o cartão **Windy** de
novo. As camadas e o nível de altitude são escolhidos nos chips acima do mapa.

### O Painel de Voo está vazio ou mostra apenas --

O painel começa com quatro quadros vazios. Clique em **Editar** e escolha os
widgets. Os números de telemetria só aparecem com o simulador conectado ou com o
**modo de teste** ligado; sem isso, os campos ficam em `--`. Os widgets de METAR
e cartas também dependem de internet.

### O SimBrief não importa

Gere um OFP no SimBrief e confira o Pilot ID em Configurações. O SimNav usa o
último OFP disponível.

### Aparece aviso de AIRAC vencido

A base importada vale por 28 dias. Conecte-se ao servidor da rede ou importe
uma base atualizada em **Base de navegação** e use **Recarregar**.

### O ícone ou o vento ficaram estranhos

Use **Restaurar padrão** no indicador de vento e confira a pré-visualização do
ícone da aeronave. O tamanho e a cor são salvos por modelo.

### Como falo com uma pessoa?

Abra **Configurações → Fale Conosco** e escreva na conversa com o **Alex** e a
equipe. Descreva o problema com detalhes e anexe prints, vídeos ou arquivos se
precisar (até 20 MB por arquivo). A equipe responde na própria conversa do app.

### O som da introdução não toca

O navegador pode ter bloqueado o áudio automático. Clique em **Ativar som** na
parte de baixo da vinheta, ou clique em qualquer área do vídeo/tecle durante a
abertura. Em navegadores que exigem gesto, o som só entra depois desse primeiro
toque; em aplicativos empacotados (Android/desktop) ele toca direto. Nas próximas
aberturas o SimNav tenta tocar com som novamente.

### O KML aparece como uma linha reta no chão

Baixe o KML de novo pelo FDR depois de encerrar a gravação. A versão atual usa
altitude absoluta, cortina vertical e cores por altitude; o Google Earth precisa
estar com o terreno/edifícios 3D ativados para dar a sensação de volume.

### A rota cruza a linha internacional de data (ex.: UHMA → PAOM)

O SimNav mantém o traçado contínuo pelo caminho mais curto e enquadra só o
trecho, sem dar a volta no mundo. Se a linha no mapa ainda saltar ou o mapa
abrir no mundo inteiro, recarregue o app (Ctrl+F5) para pegar a versão atual.

### O replay do FDR não aparece

O replay precisa de pelo menos duas posições válidas gravadas e de conexão com o
simulador durante o voo. Abra **Abrir FDR**, escolha o voo e use **▶** para
reproduzir. Se o mapa ficar em branco, confira a internet (as imagens do mapa
vêm do OpenStreetMap) e tente reabrir o voo.

### A Marina não soube responder

A Marina só responde com base na documentação de ajuda. Se a sua dúvida for de uso
e ela não encontrou, reformule com as palavras da tela (por exemplo, “FDR”,
“KML”, “VATSIM”, “indicador de vento”). Se continuar sem resposta, envie a
pergunta pelo **Suporte** para que o assunto seja documentado.

Quando a IA está indisponível, a Marina ainda tenta responder com o trecho mais
relevante desta documentação. Nesse caso a resposta aparece marcada como
“Resposta da documentação local”.

### O VATSIM acusa altitude ou velocidade de cruzeiro

Use o botão de exportação do **Plano de Voo** depois de preencher nível de
cruzeiro e TAS no plano. O link atual envia altitude em pés, TAS, autonomia e o
FPL bruto; confira esses campos no myVATSIM antes de confirmar o prefile.
