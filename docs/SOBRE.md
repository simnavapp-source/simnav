# SimNav — levantamento para a tela “Sobre”

Documento de trabalho para alinhar o conteúdo, o tom e os limites da tela **Sobre o SimNav** antes da implementação.

> **Status:** aprovado e implementado na versão **0.1.30**. A tela fica em **Miscelâneos → Sobre o SimNav** e na rota `#/sobre`.

## 1. Objetivo

Reunir, em um só lugar:

- o que é o SimNav;
- para quem ele existe;
- o que já está implementado;
- o que é diferencial;
- o que significa ser uma versão alfa;
- os limites legais e operacionais (principalmente navdata e uso real);
- a proposta de texto e de layout da tela “Sobre”.

## 2. Identidade

**Nome:** SimNav

**O que é:** aplicativo de planejamento e acompanhamento de voo para simuladores, com mapa móvel, cartas, clima, telemetria e geração de OFP. Roda como aplicativo Windows (WebView2) e também pode ser aberto no navegador de um tablet na mesma rede.

**Para quem:** pilotos e entusiastas de simulação que querem planejar, acompanhar e revisar o voo em um só lugar, com uma rotina próxima da aviação real.

**Origem:** desenvolvido por piloto para piloto. A proposta é somar ao que já existe no mercado, trazendo recursos que faltavam na rotina diária de quem voa em simulador.

**Status:** versão **alfa**. Há recursos em evolução, mudanças frequentes e possibilidade de erros. A participação da comunidade é parte do processo: sugestões, relatos e críticas ajudam a definir o que vem depois.

**Modelo de uso:** licença com período de teste (trial) de 30 dias, conforme os termos atuais. A versão alfa é distribuída para testes.

**Plataforma:** Windows 10 1809 ou superior, 64 bits. O instalador cuida do WebView2. O acesso pelo tablet é feito pelo navegador, na mesma rede Wi-Fi.

## 3. Inventário de recursos

### Planejamento e OFP

- Rota manual, autoroute e importação do SimBrief.
- Waypoints, aerovias, SID/STAR, procedimentos e corredores VFR.
- Distância, rumo, ETE, altitude e nível de cruzeiro.
- Combustível com regras ANAC, FAA e EASA; VFR e IFR; alternativa, reserva final, contingência e extra.
- Perfis de aeronave com pesos, consumo, TAS e capacidade.
- Payload por PAX/bagagem/carga, OEW, ZFW, TOW e LDW.
- OFP local, impressão, download, exportação PLN e envio para SimBrief, VATSIM e IVAO.
- Análise de relevo, TOC/TOD e sugestão de nível.

### Navegação e mapa

- Mapa ao vivo com posição, rota e telemetria.
- Mapa do plano com régua, botão direito, inserção de pontos e edição da rota.
- Camadas de cartas, satélite, relevo, espaço aéreo, aeroportos, navaids e aerovias.
- Vento no mapa, HUD, fita de telemetria e modo 3D.
- Detecção automática de X-Plane e MSFS.

### Cartas e procedimentos

- Visualizador de cartas dentro do app.
- Busca de aeroportos e cartas por ICAO, cidade ou nome.
- Fontes gratuitas e oficiais, incluindo FAA d-TPP, NAV CANADA, DECEA/AISWEB e catálogo mundial.
- Papéis de pista, cartas de saída/chegada e pinagem de cartas no plano.
- Procedimentos sugeridos a partir do OFP.

### Clima

- METAR e TAF com decodificação.
- Estações próximas, radar e informações de vento.
- Integração com fontes públicas de meteorologia.

### Telemetria e Painel de Voo

- Telemetria MSFS (SimConnect) e X-Plane (Web API/UDP).
- Simulador interno (mock) para testar sem simulador.
- Painel de Voo com widgets configuráveis.
- Gravação e reprodução de voo.
- HUD e fita de telemetria configuráveis.

### Ferramentas e dados

- Glossário aeronáutico com busca.
- Conversor de unidades.
- Perfis de aeronave e ficha de desempenho.
- Base de navegação lida do simulador ou importada.
- Índice mundial de aeroportos OurAirports.
- Atualizações pelo próprio aplicativo.
- Suporte por chat dentro do app.

## 4. Diferenciais

- **De piloto para piloto:** nasceu da rotina de quem voa, não de uma lista genérica de funcionalidades.
- **Tudo em um só lugar:** planejamento, cartas, mapa, clima, telemetria e OFP no mesmo aplicativo.
- **Foco no Brasil e no mundo:** cartas e dados brasileiros convivendo com fontes internacionais.
- **Dados locais:** o app lê a base que já existe na máquina do usuário e não redistribui navdata.
- **Evolução contínua:** versão alfa com atualizações frequentes e espaço para sugestões da comunidade.
- **Atualização incremental:** a partir da próxima versão, os updates devem baixar apenas os arquivos alterados, reaproveitando o pacote de cartas.

## 5. Versão alfa e roadmap

A versão alfa significa:

- recursos podem mudar de lugar, de nome ou de comportamento;
- podem existir erros e indisponibilidades;
- o app ainda não substitui documentos, cartas ou dados oficiais;
- sugestões e relatos têm peso real no desenvolvimento.

Próximos passos já mapeados:

- **NOTAM em rota** (quando as credenciais e a fonte estiverem disponíveis);
- mais fontes de cartas e cobertura;
- evolução do planejamento, pesos e performance;
- atualização incremental;
- melhorias pedidas pela comunidade.

## 6. Dados de navegação e responsabilidade

Este é o ponto que precisa ficar explícito na tela “Sobre”:

- O SimNav **não vende, não distribui e não redistribui navdata**, cartas, procedimentos ou qualquer material de terceiros.
- O usuário é responsável por manter uma assinatura ou licença válida do provedor de dados que utiliza (por exemplo, Navigraph).
- O SimNav apenas **lê os dados já instalados na máquina** ou importa um pacote fornecido pelo próprio usuário.
- O SimNav **não é afiliado, patrocinado ou endossado** por ANAC, FAA, EASA, Navigraph, Microsoft, Laminar Research ou qualquer fornecedor de dados.
- Hoje o uso é **para simulação**. O app não deve ser usado como fonte única ou para navegação real.
- Uma eventual mudança desse limite depende de empresa constituída, homologação e requisitos regulatórios — não é o cenário atual.

## 7. Proposta de tela “Sobre”

### Onde colocar

1. **Miscelâneos → novo card “Sobre o SimNav”**, junto de Conversor e Glossário.
2. Rota própria `#/sobre`.
3. Link discreto “Sobre” ao lado da versão em **Configurações → Atualizações**.

### Estrutura da tela

1. Cabeçalho: logo/nome, selo **ALFA**, versão e plataforma.
2. “O que é o SimNav”.
3. “Feito de piloto para piloto”.
4. “O que você encontra no app” (lista curta, não o inventário completo).
5. “Versão alfa e evolução”.
6. “Comunidade”.
7. Destaque legal: navdata e responsabilidade.
8. Botões: **Fale conosco**, **Termos e condições**, **Verificar atualizações**.
9. Rodapé: versão, canal, aviso de não afiliação.

### Texto proposto (rascunho)

> **SimNav**
> Planejamento, navegação e acompanhamento de voo para simuladores.
>
> O SimNav é um aplicativo feito de piloto para piloto. Ele reúne planejamento de rota, cartas, mapa móvel, clima, telemetria e OFP em um só lugar, pensando na rotina de quem voa em simulador.
>
> Esta é uma versão **alfa**. Muita coisa ainda vai mudar e melhorar. Atualizações são frequentes e a comunidade participa diretamente com sugestões, relatos e críticas.
>
> **O que você encontra aqui**
> - Planejamento e OFP com combustível ANAC, FAA e EASA.
> - Cartas, procedimentos, mapa móvel e clima.
> - Telemetria de MSFS e X-Plane, além do simulador interno para testes.
> - Glossário, conversor, perfis de aeronave e ferramentas de apoio.
>
> **Dados de navegação**
> O SimNav não vende, não distribui e não redistribui navdata, cartas ou procedimentos. O usuário é responsável por possuir a licença dos dados que utiliza. O app apenas lê a base instalada na máquina ou importa um pacote fornecido pelo usuário.
>
> **Uso**
> Hoje o SimNav é destinado a simulação. Não use como fonte única ou para navegação real. O SimNav não é afiliado à ANAC, FAA, EASA, Navigraph, Microsoft ou Laminar Research.
>
> *Feito por piloto, para piloto. Sempre em evolução.*

## 8. Critérios de aceite

- A tela abre por `#/sobre` e pelo card em Miscelâneos.
- Mostra a versão real do app (`/api/app/version`).
- O texto legal de navdata e uso real fica visível sem precisar abrir os termos.
- Botão “Fale conosco” abre o suporte existente.
- Botão “Termos e condições” abre o modal de termos existente.
- Botão “Verificar atualizações” reutiliza o fluxo de Configurações.
- Layout responsivo, sem dependências novas.
- Teste de fonte/UI cobrindo rota, textos e versão.

## 9. Pendências para confirmar antes de codar

1. **Nome do produto:** usar sempre **SimNav** (o áudio mencionou “Sineve”, mas o app e os documentos usam SimNav).
2. **Modelo:** o README antigo diz “gratuito”, mas os termos atuais falam em licença/trial. A tela “Sobre” deve seguir qual posicionamento? Sugestão: não usar “gratuito”; falar em versão alfa e licença/trial.
3. **Comunidade:** existe um canal oficial além do chat de suporte (Discord, Telegram, formulário)? Se sim, incluir o link; se não, manter “canais oficiais de suporte”.
4. **Roadmap:** confirmar se podemos citar **NOTAM em rota** como próximo passo.
5. **Tom:** mais institucional (“aplicativo de planejamento”) ou mais pessoal (“feito por piloto, para piloto”)? A proposta mistura os dois de propósito.
6. **Versão/build:** mostrar apenas `v0.1.x` ou também canal (`stable`/`alpha`) e plataforma?

## 10. Próximo passo

Depois do aceite deste levantamento:

1. implementar a tela `#/sobre` e o card em Miscelâneos;
2. integrar versão, suporte, termos e verificação de atualização;
3. adicionar testes de fonte/UI;
4. preparar a versão **0.1.30** já com o reaproveitamento do pacote de cartas para o update incremental.
