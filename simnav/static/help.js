/* Ajuda com IA do SimNav: botão "?" flutuante em todas as telas.
   O assistente recebe o contexto da tela atual e responde com base na
   documentação de ajuda (RAG no backend do Render). */
(function () {
  "use strict";

  var AI_BASE =
    typeof window !== "undefined" && window.SIMNAV_AI_BASE !== undefined
      ? window.SIMNAV_AI_BASE
      : "https://simnav-bot-1ik4.onrender.com";
  var ASK_TIMEOUT_MS = 70000;
  var SLOW_NOTICE_MS = 9000;
  var HELP_ICON = "assets/icons/ajuda.png";
  var HELP_AVATAR = "assets/icons/avatar-marina-sm.png?v=20261209d";
  var HELP_AVATAR_FULL = "assets/icons/avatar-marina.png?v=20261209d";
  // O suporte humano se chama Alex; a assistente virtual tem nome próprio
  // (Marina) para o piloto saber com quem está falando em cada janela.
  var BOT_NAME = "Marina";

  var SCREENS = {
    "#/": {
      name: "Início",
      tips: [
        "Como começo um planejamento de voo?",
        "Como conecto o simulador?",
        "O que tem em cada tela?",
      ],
    },
    "#/mapa": {
      name: "Mapa",
      tips: [
        "A aeronave não aparece no mapa",
        "Como ligo as camadas do mapa?",
        "Como funciona o indicador de vento?",
      ],
    },
    "#/plano-voo": {
      name: "Plano de Voo",
      tips: [
        "Como importo o OFP do SimBrief?",
        "Como adiciono um waypoint na rota?",
        "Como exporto para VATSIM ou IVAO?",
      ],
    },
    "#/painel-voo": {
      name: "Painel de Voo",
      tips: [
        "Como configuro os widgets do painel?",
        "O painel não mostra os dados do voo",
        "Como abro o painel em tela cheia?",
      ],
    },
    "#/dados-voo": {
      name: "Painel de Voo",
      tips: [
        "Como configuro os widgets do painel?",
        "O painel não mostra os dados do voo",
        "Como abro o painel em tela cheia?",
      ],
    },
    "#/miscelaneos": {
      name: "Miscelâneos",
      tips: [
        "O que tem em Miscelâneos?",
        "Como abro o Conversor Aeronáutico?",
        "Como consulto o Glossário Aeronáutico?",
      ],
    },
    "#/conversoes": {
      name: "Conversor Aeronáutico",
      tips: [
        "Como converter kg de combustível em litros?",
        "Quanto é 1013 hPa em inHg?",
        "Como converter nós em km/h?",
      ],
    },
    "#/glossario": {
      name: "Glossário Aeronáutico",
      tips: [
        "Como busco um termo ou sigla?",
        "O que significa QNH?",
        "Como encontro os códigos de transponder?",
      ],
    },
    "#/pesquisar": {
      name: "Pesquisar cartas",
      tips: [
        "Como encontro as cartas de um aeroporto?",
        "A carta não abre",
        "Como filtro por tipo de carta?",
      ],
    },
    "#/clima": {
      name: "METEO",
      tips: [
        "Como vejo o METAR e o TAF?",
        "O mapa de vento não carrega",
        "Como escolho as camadas do tempo?",
      ],
    },
    "#/config": {
      name: "Configurações",
      tips: [
        "Como configuro a base de navegação?",
        "Como troco o ícone da aeronave?",
        "O que é o AIRAC?",
      ],
    },
  };

  var overlay = null;
  var fab = null;
  var els = {};
  var history = [];
  var sending = false;
  var lastFocus = null;
  var activeController = null;

  function el(tag, attrs, children) {
    var node = document.createElement(tag);
    if (attrs) {
      Object.keys(attrs).forEach(function (key) {
        if (key === "class") node.className = attrs[key];
        else if (key === "text") node.textContent = attrs[key];
        else if (key.slice(0, 2) === "on") node.addEventListener(key.slice(2), attrs[key]);
        else node.setAttribute(key, attrs[key]);
      });
    }
    (children || []).forEach(function (child) {
      if (child == null) return;
      node.appendChild(typeof child === "string" ? document.createTextNode(child) : child);
    });
    return node;
  }

  // A tela ativa é a fonte da verdade: alguns atalhos internos (tiles da tela
  // inicial) trocam de view sem mudar o hash da URL.
  var VIEW_SCREENS = {
    "view-launcher": "#/",
    "view-home": "#/",
    "view-map": "#/mapa",
    "view-route": "#/plano-voo",
    "view-instr": "#/painel-voo",
    "view-miscelaneos": "#/miscelaneos",
    "view-conversoes": "#/conversoes",
    "view-glossario": "#/glossario",
    "view-charts": "#/pesquisar",
    "view-clima": "#/clima",
    "view-settings": "#/config",
  };

  function routeKey() {
    var active = document.querySelector(".view.active");
    if (active && VIEW_SCREENS[active.id]) return VIEW_SCREENS[active.id];
    var hash = (location.hash || "#/").toLowerCase();
    return SCREENS[hash] ? hash : "#/";
  }

  function screenInfo() {
    return SCREENS[routeKey()] || SCREENS["#/"];
  }

  function setStatus(text, kind) {
    els.status.textContent = text || "";
    els.status.className = "help-status" + (kind ? " is-" + kind : "");
  }

  function build() {
    if (overlay) return;

    els.chat = el("div", { class: "help-chat", role: "log", "aria-live": "polite" });
    els.tips = el("div", { class: "help-tips" });
    els.screen = el("p", { class: "help-screen" });
    els.input = el("textarea", {
      placeholder: "Descreva o problema ou o que você quer fazer nesta tela…",
      rows: "2",
    });
    els.send = el("button", { class: "btn primary", type: "button", text: "Perguntar" });
    els.status = el("div", { class: "help-status" });
    els.supportLink = el("button", {
      class: "help-support-link",
      type: "button",
      text: "fale com o suporte",
    });
    els.close = el("button", {
      class: "help-modal__close",
      type: "button",
      "aria-label": "Fechar",
      text: "×",
    });

    var modal = el("div", {
      class: "help-modal",
      role: "dialog",
      "aria-modal": "true",
      "aria-label": "Ajuda com IA",
    }, [
      el("header", { class: "help-head" }, [
        el("img", { class: "help-head__icon help-head__avatar", src: HELP_AVATAR, "data-fullsrc": HELP_AVATAR_FULL, alt: "" }),
        el("div", { class: "help-head__titles" }, [
          el("h2", { class: "help-head__title", text: "Ajuda com IA" }),
          el("p", { class: "help-head__sub", text: BOT_NAME + " responde sobre esta tela" }),
        ]),
        els.close,
      ]),
      els.screen,
      el("div", { class: "help-body" }, [els.chat, els.tips]),
      el("div", { class: "help-compose" }, [els.input, els.send]),
      els.status,
      el("p", { class: "help-hint" }, [
        "A " + BOT_NAME + " é a assistente virtual e responde com base na documentação. " +
          "Para falar com o Alex e a equipe humana, ",
        els.supportLink,
        ".",
      ]),
    ]);

    overlay = el("div", { class: "help-overlay", "aria-hidden": "true" }, [modal]);
    document.body.appendChild(overlay);

    els.close.addEventListener("click", close);
    overlay.addEventListener("mousedown", function (event) {
      if (event.target === overlay) close();
    });
    els.send.addEventListener("click", function () { ask(els.input.value); });
    els.supportLink.addEventListener("click", openSupport);
    els.input.addEventListener("keydown", function (event) {
      if (event.key === "Enter" && !event.shiftKey) {
        event.preventDefault();
        ask(els.input.value);
      }
    });
    document.addEventListener("keydown", function (event) {
      if (event.key === "Escape" && overlay.classList.contains("is-open")) close();
    });
  }

  function botRow(bubble) {
    return el("div", { class: "help-row help-row--bot" }, [
      // Avatar da Marina (IA), distinto do headset do suporte humano do Alex.
      el("img", {
        class: "help-avatar",
        src: HELP_AVATAR,
        "data-fullsrc": HELP_AVATAR_FULL,
        alt: "",
      }),
      bubble,
    ]);
  }

  function addBot(text, kind, sources) {
    var bubble = el("div", {
      class: "help-msg help-msg--" + (kind || "bot"),
      text: text,
    });
    if (sources && sources.length) {
      bubble.appendChild(el("p", {
        class: "help-sources",
        text: "Fontes: " + sources.map(function (s) { return s.title; }).join(" · "),
      }));
    }
    var row = botRow(bubble);
    els.chat.appendChild(row);
    els.chat.scrollTop = els.chat.scrollHeight;
    return row;
  }

  function addUser(text) {
    var bubble = el("div", { class: "help-msg help-msg--user", text: text });
    els.chat.appendChild(bubble);
    els.chat.scrollTop = els.chat.scrollHeight;
    return bubble;
  }

  function renderTips(info) {
    els.tips.innerHTML = "";
    (info.tips || []).forEach(function (text) {
      var chip = el("button", {
        class: "help-tip",
        type: "button",
        text: text,
        onclick: function () { ask(text); },
      });
      els.tips.appendChild(chip);
    });
  }

  function welcome() {
    var info = screenInfo();
    els.tips.hidden = false;
    addBot(
      "Olá! Sou a " + BOT_NAME + ", assistente virtual do SimNav. Estou vendo a tela " +
        info.name + ". Descreva o problema ou o que você quer fazer nessa tela " +
        "que eu tento ajudar."
    );
    renderTips(info);
  }

  function syncScreen() {
    var info = screenInfo();
    els.screen.textContent = "Tela atual: " + info.name;
    if (!els.tips.hidden) renderTips(info);
  }

  // Na tela de Configurações o rodapé com Salvar/Descartar ocupa o canto
  // inferior direito. No mapa, a fita HUD ocupa o rodapé inteiro e tem o
  // botão + no canto. Sobe o "?" para não cobrir nenhum dos dois.
  function updateFabPosition() {
    if (!fab) return;
    var route = routeKey();
    fab.classList.toggle("help-fab--raised", route === "#/config");
    var hud = document.getElementById("map-hud");
    var hudVisible = route === "#/mapa" && hud && !hud.classList.contains("hud--hidden");
    fab.classList.toggle("help-fab--hud", !!hudVisible);
  }

  function clearChat() {
    els.chat.innerHTML = "";
    els.tips.innerHTML = "";
    els.tips.hidden = false;
  }

  async function requestAnswer(payload) {
    var bases = AI_BASE ? [AI_BASE, ""] : [""];
    var lastError = null;
    for (var i = 0; i < bases.length; i++) {
      var controller =
        typeof AbortController !== "undefined" ? new AbortController() : null;
      activeController = controller;
      var timer = controller
        ? setTimeout(function () { controller.abort(); }, ASK_TIMEOUT_MS)
        : null;
      try {
        var response = await fetch(bases[i] + "/api/support/ask", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(payload),
          signal: controller ? controller.signal : undefined,
        });
        var data = await response.json().catch(function () { return {}; });
        if (!response.ok) {
          throw new Error(data.detail || "Falha ao consultar a ajuda.");
        }
        return data;
      } catch (err) {
        lastError = err;
        // Só tenta o backend local quando o serviço remoto não respondeu
        // (rede/CORS). Erros de validação não devem ser repetidos.
        if (err && err.name === "AbortError") break;
        if (err && err.message && err.message !== "Failed to fetch") break;
      } finally {
        if (timer) clearTimeout(timer);
        activeController = null;
      }
    }
    throw lastError || new Error("Não foi possível consultar a ajuda.");
  }

  async function requestAnswerStream(payload, onDelta) {
    var bases = AI_BASE ? [AI_BASE, ""] : [""];
    var lastError = null;
    for (var i = 0; i < bases.length; i++) {
      var controller =
        typeof AbortController !== "undefined" ? new AbortController() : null;
      activeController = controller;
      var timer = controller
        ? setTimeout(function () { controller.abort(); }, ASK_TIMEOUT_MS)
        : null;
      var emitted = false;
      try {
        var response = await fetch(bases[i] + "/api/support/ask/stream", {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
            Accept: "text/event-stream",
          },
          body: JSON.stringify(payload),
          signal: controller ? controller.signal : undefined,
        });
        if (!response.ok || !response.body || !response.body.getReader) {
          throw new Error("stream indisponível");
        }
        var reader = response.body.getReader();
        var decoder = new TextDecoder("utf-8");
        var buffer = "";
        var done = null;
        while (!done) {
          var chunk = await reader.read();
          if (chunk.done) break;
          buffer = (buffer + decoder.decode(chunk.value, { stream: true }))
            .replace(/\r\n/g, "\n");
          var idx;
          while ((idx = buffer.indexOf("\n\n")) >= 0) {
            var block = buffer.slice(0, idx);
            buffer = buffer.slice(idx + 2);
            var lines = block.split("\n");
            for (var j = 0; j < lines.length; j++) {
              var line = lines[j];
              if (line.indexOf("data:") !== 0) continue;
              var raw = line.slice(5).trim();
              if (!raw) continue;
              var ev;
              try { ev = JSON.parse(raw); } catch (e) { continue; }
              if (ev.type === "delta" && ev.text) {
                emitted = true;
                onDelta(ev.text);
              } else if (ev.type === "done") {
                done = ev;
              }
            }
            if (done) break;
          }
        }
        if (done) return done;
        throw new Error("stream sem resposta");
      } catch (err) {
        lastError = err;
        // Se já mostramos texto, repetir no outro backend duplicaria a resposta.
        if (emitted) break;
        if (err && err.name === "AbortError") break;
        if (err && err.message && err.message !== "Failed to fetch") break;
      } finally {
        if (timer) clearTimeout(timer);
        activeController = null;
      }
    }
    throw lastError || new Error("Não foi possível consultar a ajuda.");
  }

  async function ask(rawQuestion) {
    var question = (rawQuestion || "").trim();
    if (!question || sending) return;
    var info = screenInfo();

    sending = true;
    els.send.disabled = true;
    els.input.value = "";
    els.tips.hidden = true;
    addUser(question);
    var pending = addBot("Consultando a documentação…", "pending");
    setStatus("Consultando…", "warn");
    var slowTimer = setTimeout(function () {
      if (sending && !streamed) {
        setStatus(
          "O assistente pode estar acordando (até 1 minuto no primeiro acesso)…",
          "warn"
        );
      }
    }, SLOW_NOTICE_MS);
    var payload = {
      question: question,
      history: history.slice(-6),
      context: { screen: info.name, route: routeKey() },
    };
    var streamed = "";
    var bubble = null;

    function paintDelta(text) {
      streamed += text;
      if (!bubble) {
        pending.remove();
        bubble = addBot(streamed, "bot");
      } else {
        var liveMsg = bubble.querySelector(".help-msg");
        if (liveMsg) liveMsg.textContent = streamed;
        els.chat.scrollTop = els.chat.scrollHeight;
      }
      setStatus("", "");
    }

    try {
      var data;
      try {
        data = await requestAnswerStream(payload, paintDelta);
      } catch (streamErr) {
        if (streamed) {
          // A conexão caiu no meio do texto: mantém o que já apareceu.
          data = { available: true, answer: streamed, partial: true };
        } else {
          data = await requestAnswer(payload);
        }
      }

      if (!streamed) {
        pending.remove();
        var kind = data.available === false ? "err" : "bot";
        addBot(data.answer || "Sem resposta.", kind, data.sources);
      } else {
        var finalMsg = bubble ? bubble.querySelector(".help-msg") : null;
        if (finalMsg) {
          finalMsg.textContent = data.answer || streamed;
          if (data.sources && data.sources.length) {
            finalMsg.appendChild(el("p", {
              class: "help-sources",
              text: "Fontes: " + data.sources.map(function (s) {
                return s.title;
              }).join(" · "),
            }));
          }
          els.chat.scrollTop = els.chat.scrollHeight;
        } else {
          addBot(data.answer || streamed, "bot", data.sources);
        }
      }

      history.push({ role: "user", content: question });
      history.push({ role: "assistant", content: data.answer || streamed || "" });
      if (data.available === false) {
        setStatus("IA não configurada — use o suporte.", "warn");
      } else if (data.fallback) {
        setStatus("Resposta da documentação local (IA indisponível).", "warn");
      } else {
        setStatus("", "");
      }
    } catch (err) {
      pending.remove();
      var message =
        err && err.name === "AbortError"
          ? "O assistente demorou para responder (o serviço pode estar acordando). Tente de novo."
          : err && err.message
          ? err.message
          : "Não consegui consultar a ajuda agora.";
      addBot(message + " Se preferir, fale com o suporte.", "err");
      setStatus("Falha ao consultar a IA.", "err");
    } finally {
      clearTimeout(slowTimer);
      sending = false;
      els.send.disabled = false;
      els.input.focus();
    }
  }

  function openSupport() {
    close();
    var button = document.getElementById("support-open");
    if (button) button.click();
  }

  function open() {
    build();
    lastFocus = document.activeElement;
    syncScreen();
    if (!els.chat.children.length) {
      welcome();
    }
    overlay.classList.add("is-open");
    overlay.setAttribute("aria-hidden", "false");
    setStatus("", "");
    setTimeout(function () { els.input.focus(); }, 40);
  }

  function close() {
    if (!overlay) return;
    if (activeController) {
      try { activeController.abort(); } catch (err) { /* ignora */ }
      activeController = null;
    }
    overlay.classList.remove("is-open");
    overlay.setAttribute("aria-hidden", "true");
    if (lastFocus && lastFocus.focus) lastFocus.focus();
  }

  function init() {
    fab = el("button", {
      id: "help-open",
      class: "help-fab",
      type: "button",
      "aria-label": "Ajuda com IA",
      title: "Ajuda com IA",
      onclick: open,
    }, [
      el("img", { class: "help-fab__icon", src: HELP_ICON, alt: "" }),
    ]);
    document.body.appendChild(fab);
    updateFabPosition();

    if (typeof MutationObserver !== "undefined") {
      var observer = new MutationObserver(function () {
        updateFabPosition();
        if (overlay && overlay.classList.contains("is-open")) syncScreen();
      });
      document.querySelectorAll(".view").forEach(function (view) {
        observer.observe(view, { attributes: true, attributeFilter: ["class"] });
      });
      // O HUD pode ser mostrado/ocultado pelo botão HUD sem trocar de tela.
      var hud = document.getElementById("map-hud");
      if (hud) observer.observe(hud, { attributes: true, attributeFilter: ["class"] });
    }
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
