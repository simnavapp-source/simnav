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
cartas e mapas auxiliares. Em **Configurações → Mapa e dados → Painel de Voo**
você escolhe o perfil de layout, edita os widgets ou abre o painel em tela
cheia (útil para um segundo monitor).

## METEO

A tela **METEO** reúne METAR/TAF, pesquisas de clima e camadas do Windy. Os
dados são consultados pela internet. Se uma consulta falhar, tente novamente;
o app não altera o plano por causa de falha de rede.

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

## Como o assistente Alex encontra as respostas

O **Alex** é o assistente do botão **?**. Ele consulta esta documentação de
ajuda (`AJUDA_SIMNAV.md`) e usa a tela em que você está como contexto. Não
pesquisa na internet, não lê o código-fonte e não inventa telas ou botões.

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

Na tela **Configurações** há o cartão **Suporte** com uma conversa direta com a
equipe. Descreva o problema com o máximo de detalhes e anexe prints, vídeos ou
arquivos (até 20 MB por arquivo). As respostas aparecem na própria conversa do
app.

## Ajuda com IA (botão ?)

Em todas as telas há um botão flutuante **?** no canto inferior direito. Ele abre
o assistente **Alex**, que responde dúvidas de uso com base nesta documentação e
leva em conta a tela em que você está.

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

Abra **Configurações → Suporte** e escreva na conversa. Descreva o problema com
detalhes e anexe prints, vídeos ou arquivos se precisar (até 20 MB por arquivo).
A equipe responde na própria conversa do app.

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

### O Alex não soube responder

O Alex só responde com base na documentação de ajuda. Se a sua dúvida for de uso
e ele não encontrou, reformule com as palavras da tela (por exemplo, “FDR”,
“KML”, “VATSIM”, “indicador de vento”). Se continuar sem resposta, envie a
pergunta pelo **Suporte** para que o assunto seja documentado.

### O VATSIM acusa altitude ou velocidade de cruzeiro

Use o botão de exportação do **Plano de Voo** depois de preencher nível de
cruzeiro e TAS no plano. O link atual envia altitude em pés, TAS, autonomia e o
FPL bruto; confira esses campos no myVATSIM antes de confirmar o prefile.
