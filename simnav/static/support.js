/* Suporte do SimNav: relatos com anexos e assistente de dúvidas de uso.
   Módulo isolado para não acoplar ao app.js. */
(function () {
  "use strict";

  var ENDPOINT_STATUS = "/api/support/status";
  var ENDPOINT_REPORT = "/api/support/report";
  var ENDPOINT_ASK = "/api/support/ask";
  var PROVIDER_LABELS = { gemini: "Gemini (gratuito)", groq: "Groq (gratuito)" };
  var BOT_USERNAME = "simnav_bot";
  var TELEGRAM_BOT_URL = "https://t.me/" + BOT_USERNAME + "?start=app";

  /* Chat de suporte dentro do app. O backend fica no Render e usa o mesmo bot
     do Telegram; o usuário conversa aqui sem precisar abrir o Telegram. */
  var CHAT_BASE =
    (typeof window !== "undefined" && window.SIMNAV_CHAT_BASE) ||
    "https://simnav-bot.onrender.com";
  var CHAT_STORAGE_KEY = "simnav_chat_conversation";
  var CHAT_POLL_MS = 5000;

  var overlay = null;
  var els = {};
  var statusInfo = null;
  var chatHistory = [];
  var lastFocus = null;
  var chatConv = null;
  var chatLastId = 0;
  var chatPollTimer = null;
  var chatSending = false;

  function el(tag, attrs, children) {
    var node = document.createElement(tag);
    if (attrs) {
      Object.keys(attrs).forEach(function (key) {
        if (key === "class") node.className = attrs[key];
        else if (key === "text") node.textContent = attrs[key];
        else if (key === "html") node.innerHTML = attrs[key];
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

  function currentContext() {
    var ctx = {
      route: location.hash || "#/",
      url: location.href,
      user_agent: navigator.userAgent || "",
      viewport: window.innerWidth + "x" + window.innerHeight,
      language: navigator.language || "",
      timestamp: new Date().toISOString(),
    };
    try {
      if (typeof cfgState !== "undefined" && cfgState) {
        ctx.config_loaded = !!cfgState.loaded;
        if (cfgState.config && cfgState.config.map) {
          ctx.aircraft_icon = cfgState.config.map.aircraft_icon || null;
        }
      }
    } catch (err) { /* opcional */ }
    return ctx;
  }

  function build() {
    if (overlay) return;

    els.reportStatus = el("div", { class: "support-status" });
    els.reportResult = el("div", { class: "support-result", hidden: "" });
    els.fileChips = el("div", { class: "support-files" });
    els.reportSubmit = el("button", { class: "btn primary", type: "button", text: "Enviar relato" });
    els.fileInput = el("input", {
      type: "file",
      multiple: "",
      accept: "image/*,video/*,.txt,.log,.csv,.json,.pdf,.zip,.kml",
      hidden: "",
    });
    els.filePick = el("button", { class: "btn small", type: "button", text: "Anexar arquivos" });
    els.message = el("textarea", { placeholder: "Descreva o que aconteceu, o que você esperava e como reproduzir. Se puder, inclua o horário." });
    els.kind = el("select", null, [
      el("option", { value: "bug", text: "Problema / bug" }),
      el("option", { value: "sugestao", text: "Sugestão" }),
      el("option", { value: "duvida", text: "Dúvida de uso" }),
      el("option", { value: "outro", text: "Outro" }),
    ]);
    els.contact = el("input", { type: "text", placeholder: "Opcional: @usuario no Telegram ou e-mail" });
    els.diagnostics = el("input", { type: "checkbox", checked: "" });

    els.telegramLink = el("a", {
      class: "btn primary support-telegram__open",
      href: TELEGRAM_BOT_URL,
      target: "_blank",
      rel: "noopener noreferrer",
      text: "Abrir @simnav_bot no Telegram",
    });
    var telegramPane = el("section", { class: "support-pane", "data-pane": "telegram" }, [
      el("p", { class: "support-intro", text: "Fale direto com o suporte pelo Telegram. O bot faz o pré-atendimento, abre um protocolo e a resposta chega no seu privado." }),
      el("div", { class: "support-telegram" }, [
        el("img", { class: "support-telegram__icon", src: "assets/icons/suporte.png", alt: "" }),
        els.telegramLink,
      ]),
      el("p", { class: "support-hint", text: "Você precisa de uma conta no Telegram. Se o aplicativo não estiver instalado, o link abre a versão web." }),
      el("p", { class: "support-hint", text: "O atendimento é privado: você não vê os relatos de outras pessoas. Para acompanhar um protocolo, envie /protocolo <número> ao bot." }),
    ]);

    var reportPane = el("section", { class: "support-pane", "data-pane": "report", hidden: "" }, [
      el("p", { class: "support-intro", text: "Relate um problema, envie uma sugestão ou tire dúvidas de uso. Você pode anexar prints, vídeos e arquivos." }),
      el("label", { class: "support-field" }, [
        el("span", { text: "Tipo" }), els.kind,
      ]),
      el("label", { class: "support-field" }, [
        el("span", { text: "Mensagem" }), els.message,
      ]),
      el("label", { class: "support-field" }, [
        el("span", { text: "Contato (opcional)" }), els.contact,
      ]),
      el("label", { class: "support-check" }, [
        els.diagnostics,
        el("span", { text: "Incluir diagnóstico técnico (versão, tela e navegador; sem dados de voo)." }),
      ]),
      el("div", { class: "support-actions" }, [els.filePick, els.fileInput]),
      els.fileChips,
      el("p", { class: "support-hint", text: "Anexos: prints, vídeos, logs ou arquivos até 25 MB cada (50 MB no total). O relato é salvo neste computador e enviado ao atendimento quando configurado." }),
      el("div", { class: "support-actions" }, [els.reportSubmit, els.reportStatus]),
      els.reportResult,
    ]);

    els.chat = el("div", { class: "support-chat", role: "log", "aria-live": "polite" });
    els.question = el("textarea", { placeholder: "Ex.: como importo o OFP do SimBrief?", rows: "2" });
    els.ask = el("button", { class: "btn primary", type: "button", text: "Perguntar" });
    els.aiStatus = el("div", { class: "support-status" });

    var aiPane = el("section", { class: "support-pane", "data-pane": "ai", hidden: "" }, [
      els.chat,
      el("div", { class: "support-ask-row" }, [els.question, els.ask]),
      els.aiStatus,
      el("p", { class: "support-hint", text: "A IA responde somente dúvidas de uso com base na documentação do SimNav. Ela não explica código nem implementação. Se não souber, abra um relato para falar com uma pessoa." }),
    ]);

    els.chatLog = el("div", { class: "support-chat", role: "log", "aria-live": "polite" });
    els.chatProtocol = el("p", { class: "support-hint", text: "" });
    els.chatInput = el("textarea", { placeholder: "Escreva sua mensagem para o suporte…", rows: "2" });
    els.chatSend = el("button", { class: "btn primary", type: "button", text: "Enviar" });
    els.chatAttach = el("button", { class: "btn small", type: "button", text: "Anexar arquivo" });
    els.chatFile = el("input", {
      type: "file",
      hidden: "",
      multiple: "",
      accept: "image/*,video/*,.pdf,.txt,.log,.csv,.json,.zip,.kml",
    });
    els.chatStatus = el("div", { class: "support-status" });

    var chatPane = el("section", { class: "support-pane", "data-pane": "chat", hidden: "" }, [
      els.chatProtocol,
      els.chatLog,
      el("div", { class: "support-actions" }, [els.chatAttach, els.chatFile]),
      el("div", { class: "support-ask-row" }, [els.chatInput, els.chatSend]),
      els.chatStatus,
      el("p", { class: "support-hint", text: "Converse com o suporte sem abrir o Telegram. Imagens, vídeos e arquivos vão direto para a equipe. Limite de 20 MB por arquivo." }),
    ]);

    els.tabTelegram = el("button", { class: "support-tab is-active", type: "button", text: "Telegram", "data-tab": "telegram" });
    els.tabChat = el("button", { class: "support-tab", type: "button", text: "Conversar", "data-tab": "chat" });
    els.tabReport = el("button", { class: "support-tab", type: "button", text: "Relatar pelo app", "data-tab": "report" });
    els.tabAi = el("button", { class: "support-tab", type: "button", text: "Dúvida (IA)", "data-tab": "ai" });

    els.close = el("button", { class: "support-modal__close", type: "button", "aria-label": "Fechar", text: "×" });

    var modal = el("div", { class: "support-modal", role: "dialog", "aria-modal": "true", "aria-label": "Suporte SimNav" }, [
      el("header", { class: "support-modal__head" }, [
        el("img", { class: "support-modal__icon", src: "assets/icons/suporte.png", alt: "" }),
        el("div", { class: "support-modal__titles" }, [
          el("h2", { class: "support-modal__title", text: "Suporte SimNav" }),
          el("p", { class: "support-modal__sub", text: "Relatos, sugestões e dúvidas de uso" }),
        ]),
        els.close,
      ]),
      el("div", { class: "support-tabs" }, [els.tabTelegram, els.tabChat, els.tabReport, els.tabAi]),
      el("div", { class: "support-body" }, [telegramPane, chatPane, reportPane, aiPane]),
    ]);

    overlay = el("div", { class: "support-overlay", "aria-hidden": "true" }, [modal]);
    document.body.appendChild(overlay);

    els.telegramPane = telegramPane;
    els.chatPane = chatPane;
    els.reportPane = reportPane;
    els.aiPane = aiPane;

    els.filePick.addEventListener("click", function () { els.fileInput.click(); });
    els.fileInput.addEventListener("change", renderFileChips);
    els.reportSubmit.addEventListener("click", submitReport);
    els.close.addEventListener("click", close);
    overlay.addEventListener("mousedown", function (event) {
      if (event.target === overlay) close();
    });
    els.tabTelegram.addEventListener("click", function () { setTab("telegram"); });
    els.tabChat.addEventListener("click", function () { setTab("chat"); });
    els.tabReport.addEventListener("click", function () { setTab("report"); });
    els.tabAi.addEventListener("click", function () { setTab("ai"); });
    els.ask.addEventListener("click", ask);
    els.question.addEventListener("keydown", function (event) {
      if (event.key === "Enter" && !event.shiftKey) {
        event.preventDefault();
        ask();
      }
    });
    els.chatSend.addEventListener("click", chatSend);
    els.chatInput.addEventListener("keydown", function (event) {
      if (event.key === "Enter" && !event.shiftKey) {
        event.preventDefault();
        chatSend();
      }
    });
    els.chatAttach.addEventListener("click", function () { els.chatFile.click(); });
    els.chatFile.addEventListener("change", chatUploadFiles);
    document.addEventListener("keydown", function (event) {
      if (event.key === "Escape" && overlay.classList.contains("is-open")) close();
    });
  }

  function renderFileChips() {
    els.fileChips.innerHTML = "";
    Array.prototype.forEach.call(els.fileInput.files || [], function (file) {
      els.fileChips.appendChild(el("span", { class: "support-file-chip" }, [
        el("b", { text: file.name }),
        el("span", { text: formatBytes(file.size) }),
      ]));
    });
  }

  function formatBytes(bytes) {
    if (!bytes) return "0 B";
    if (bytes < 1024) return bytes + " B";
    if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + " KB";
    return (bytes / (1024 * 1024)).toFixed(1) + " MB";
  }

  function setStatus(node, text, kind) {
    node.textContent = text || "";
    node.className = "support-status" + (kind ? " is-" + kind : "");
  }

  async function submitReport() {
    var message = (els.message.value || "").trim();
    if (!message) {
      setStatus(els.reportStatus, "Escreva a mensagem antes de enviar.", "err");
      els.message.focus();
      return;
    }
    var form = new FormData();
    form.append("kind", els.kind.value);
    form.append("message", message);
    form.append("contact", (els.contact.value || "").trim());
    form.append("include_diagnostics", els.diagnostics.checked ? "true" : "false");
    form.append("context", JSON.stringify(currentContext()));
    Array.prototype.forEach.call(els.fileInput.files || [], function (file) {
      form.append("files", file, file.name);
    });

    els.reportSubmit.disabled = true;
    els.reportResult.hidden = true;
    setStatus(els.reportStatus, "Enviando…", "warn");

    try {
      var response = await fetch(ENDPOINT_REPORT, { method: "POST", body: form });
      var data = await response.json().catch(function () { return {}; });
      if (!response.ok) throw new Error(data.detail || "Falha ao enviar o relato.");
      els.reportResult.hidden = false;
      els.reportResult.innerHTML = "";
      els.reportResult.appendChild(el("div", null, [
        "Recebido. Protocolo: ", el("b", { text: data.id }), ".",
      ]));
      els.reportResult.appendChild(el("div", { text: data.note || "" }));
      if (data.id) {
        els.reportResult.appendChild(el("p", {
          class: "support-hint",
          text: "Para receber a resposta no Telegram, envie /start " + data.id +
            " para @" + BOT_USERNAME + ".",
        }));
      }
      setStatus(els.reportStatus, "Relato registrado.", "ok");
      els.message.value = "";
      els.fileInput.value = "";
      renderFileChips();
    } catch (err) {
      setStatus(els.reportStatus, err.message || "Não foi possível enviar.", "err");
    } finally {
      els.reportSubmit.disabled = false;
    }
  }

  function addMessage(text, kind, sources) {
    var node = el("div", { class: "support-msg support-msg--" + (kind || "bot"), text: text });
    if (sources && sources.length) {
      var list = sources.map(function (s) { return s.title; }).join(" · ");
      node.appendChild(el("p", { class: "support-sources", text: "Fontes: " + list }));
    }
    els.chat.appendChild(node);
    els.chat.scrollTop = els.chat.scrollHeight;
    return node;
  }

  async function ask() {
    var question = (els.question.value || "").trim();
    if (!question) return;
    els.question.value = "";
    addMessage(question, "user");
    chatHistory.push({ role: "user", content: question });
    var pending = addMessage("Consultando a documentação…", "bot");
    els.ask.disabled = true;
    setStatus(els.aiStatus, "", "");

    try {
      var response = await fetch(ENDPOINT_ASK, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ question: question, history: chatHistory.slice(-6) }),
      });
      var data = await response.json().catch(function () { return {}; });
      if (!response.ok) throw new Error(data.detail || "Falha ao consultar a IA.");
      pending.remove();
      var kind = data.available === false ? "err" : "bot";
      addMessage(data.answer || "Sem resposta.", kind, data.sources);
      chatHistory.push({ role: "assistant", content: data.answer || "" });
      if (data.available === false) setStatus(els.aiStatus, "IA não configurada — use o relato para falar com uma pessoa.", "warn");
      else if (data.provider) setStatus(els.aiStatus, "Respondido por " + (PROVIDER_LABELS[data.provider] || data.provider) + ".", "ok");
    } catch (err) {
      pending.remove();
      addMessage(err.message || "Não foi possível consultar a IA.", "err");
      setStatus(els.aiStatus, "Tente novamente ou abra um relato.", "err");
    } finally {
      els.ask.disabled = false;
      els.question.focus();
    }
  }

  function setTab(name) {
    var tabs = {
      telegram: els.tabTelegram,
      chat: els.tabChat,
      report: els.tabReport,
      ai: els.tabAi,
    };
    var panes = {
      telegram: els.telegramPane,
      chat: els.chatPane,
      report: els.reportPane,
      ai: els.aiPane,
    };
    Object.keys(tabs).forEach(function (key) {
      tabs[key].classList.toggle("is-active", key === name);
      panes[key].hidden = key !== name;
    });
    if (name === "chat") {
      chatActivate();
    } else {
      chatStopPolling();
    }
    if (name === "ai") setTimeout(function () { els.question.focus(); }, 30);
    if (name === "report") setTimeout(function () { els.message.focus(); }, 30);
    if (name === "chat") setTimeout(function () { els.chatInput.focus(); }, 30);
    if (name === "telegram") setTimeout(function () { els.telegramLink.focus(); }, 30);
  }

  /* -------------------------------------------------------- chat do app */

  function chatGetStored() {
    try {
      return JSON.parse(localStorage.getItem(CHAT_STORAGE_KEY) || "null");
    } catch (err) {
      return null;
    }
  }

  function chatSetStored(value) {
    try {
      if (value) localStorage.setItem(CHAT_STORAGE_KEY, JSON.stringify(value));
      else localStorage.removeItem(CHAT_STORAGE_KEY);
    } catch (err) { /* armazenamento indisponível */ }
  }

  async function chatEnsureConversation() {
    if (chatConv && chatConv.id && chatConv.token) return chatConv;
    var stored = chatGetStored();
    if (stored && stored.id && stored.token) {
      chatConv = stored;
      return chatConv;
    }
    var response = await fetch(CHAT_BASE + "/api/chat/conversations", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        label: "app",
        meta: {
          user_agent: navigator.userAgent || "",
          route: location.hash || "#/",
        },
      }),
    });
    if (!response.ok) {
      throw new Error(
        response.status === 503
          ? "O chat do suporte ainda não está disponível."
          : "Não foi possível abrir a conversa."
      );
    }
    var data = await response.json();
    chatConv = { id: data.id, token: data.token, protocol: data.protocol };
    chatSetStored(chatConv);
    return chatConv;
  }

  function chatBubble(text, kind) {
    var node = el("div", {
      class: "support-msg support-msg--" + (kind || "bot"),
      text: text,
    });
    els.chatLog.appendChild(node);
    els.chatLog.scrollTop = els.chatLog.scrollHeight;
    return node;
  }

  function chatAttachmentNode(att) {
    var url = att.url || "";
    var ctype = att.content_type || "";
    if (ctype.indexOf("image/") === 0 && url) {
      return el("a", { href: url, target: "_blank", rel: "noopener noreferrer" }, [
        el("img", {
          class: "support-attach-img",
          src: url,
          alt: att.filename || "imagem",
        }),
      ]);
    }
    var label =
      (att.filename || "arquivo") +
      (att.size ? " (" + formatBytes(att.size) + ")" : "");
    return el("a", {
      class: "support-attach-file",
      href: url || "#",
      target: "_blank",
      rel: "noopener noreferrer",
      text: label,
    });
  }

  function chatRenderMessage(message, kind) {
    var node = el("div", {
      class: "support-msg support-msg--" + (kind || "bot"),
    });
    var body = (message.body || "").trim();
    if (body) node.appendChild(document.createTextNode(body));
    (message.attachments || []).forEach(function (att) {
      node.appendChild(chatAttachmentNode(att));
    });
    els.chatLog.appendChild(node);
    els.chatLog.scrollTop = els.chatLog.scrollHeight;
    return node;
  }

  function chatAppend(message) {
    if (!message) return;
    if (message.id && message.id <= chatLastId) return;
    var kind = message.direction === "user" ? "user" : "bot";
    chatRenderMessage(message, kind);
    if (message.id && message.id > chatLastId) chatLastId = message.id;
  }

  async function chatUploadFiles() {
    var files = Array.prototype.slice.call(els.chatFile.files || []);
    els.chatFile.value = "";
    if (!files.length) return;
    var limit = 20 * 1024 * 1024;
    try {
      var conv = await chatEnsureConversation();
      for (var i = 0; i < files.length; i++) {
        var file = files[i];
        if (file.size > limit) {
          setStatus(
            els.chatStatus,
            "“" + file.name + "” passa de 20 MB.",
            "err"
          );
          continue;
        }
        setStatus(els.chatStatus, "Enviando " + file.name + "…", "warn");
        var form = new FormData();
        form.append("file", file, file.name);
        var response = await fetch(
          CHAT_BASE + "/api/chat/conversations/" + conv.id + "/attachments",
          {
            method: "POST",
            headers: { Authorization: "Bearer " + conv.token },
            body: form,
          }
        );
        if (response.status === 401) {
          chatSetStored(null);
          chatConv = null;
          throw new Error("Conversa expirada. Tente enviar de novo.");
        }
        var data = await response.json().catch(function () { return {}; });
        if (!response.ok) {
          throw new Error(data.detail || "Falha ao enviar o anexo.");
        }
        chatAppend(data.message);
        setStatus(
          els.chatStatus,
          data.notified ? "Anexo enviado ao suporte." : "Anexo enviado.",
          data.notified ? "ok" : "warn"
        );
      }
    } catch (err) {
      setStatus(
        els.chatStatus,
        err.message || "Não foi possível enviar o anexo.",
        "err"
      );
    }
    chatPoll();
  }

  async function chatLoadHistory() {
    if (!chatConv) return;
    var response = await fetch(
      CHAT_BASE + "/api/chat/conversations/" + chatConv.id + "/messages?after=0",
      { headers: { Authorization: "Bearer " + chatConv.token } }
    );
    if (response.status === 401) {
      chatSetStored(null);
      chatConv = null;
      throw new Error("Conversa expirada. Abra a aba novamente.");
    }
    if (!response.ok) return;
    var data = await response.json().catch(function () { return {}; });
    els.chatLog.innerHTML = "";
    chatLastId = 0;
    (data.messages || []).forEach(chatAppend);
    if (!data.messages || !data.messages.length) {
      chatBubble(
        "Olá! Escreva sua mensagem para falar com o suporte do SimNav. Você não precisa do Telegram.",
        "bot"
      );
    }
  }

  async function chatActivate() {
    if (!chatConv) {
      setStatus(els.chatStatus, "Conectando ao suporte…", "warn");
    }
    try {
      var conv = await chatEnsureConversation();
      els.chatProtocol.textContent =
        "Atendimento interno · protocolo " + conv.protocol;
      await chatLoadHistory();
      setStatus(els.chatStatus, "", "");
      chatStartPolling();
    } catch (err) {
      setStatus(
        els.chatStatus,
        err.message || "Chat indisponível.",
        "err"
      );
    }
  }

  async function chatSend() {
    var text = (els.chatInput.value || "").trim();
    if (!text || chatSending) return;
    chatSending = true;
    els.chatSend.disabled = true;
    setStatus(els.chatStatus, "Enviando…", "warn");
    try {
      var conv = await chatEnsureConversation();
      var response = await fetch(
        CHAT_BASE + "/api/chat/conversations/" + conv.id + "/messages",
        {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
            Authorization: "Bearer " + conv.token,
          },
          body: JSON.stringify({ text: text }),
        }
      );
      if (response.status === 401) {
        chatSetStored(null);
        chatConv = null;
        throw new Error("Conversa expirada. Envie a mensagem novamente.");
      }
      var data = await response.json().catch(function () { return {}; });
      if (!response.ok) throw new Error(data.detail || "Falha ao enviar.");
      els.chatInput.value = "";
      chatAppend(data.message);
      setStatus(
        els.chatStatus,
        data.notified
          ? "Enviado ao suporte."
          : "Enviado. O suporte verá assim que possível.",
        data.notified ? "ok" : "warn"
      );
      chatPoll();
    } catch (err) {
      setStatus(
        els.chatStatus,
        err.message || "Não foi possível enviar.",
        "err"
      );
    } finally {
      chatSending = false;
      els.chatSend.disabled = false;
      els.chatInput.focus();
    }
  }

  async function chatPoll() {
    if (!chatConv || !chatConv.id) return;
    if (!overlay || !overlay.classList.contains("is-open")) return;
    if (els.chatPane && els.chatPane.hidden) return;
    try {
      var response = await fetch(
        CHAT_BASE +
          "/api/chat/conversations/" +
          chatConv.id +
          "/messages?after=" +
          chatLastId,
        { headers: { Authorization: "Bearer " + chatConv.token } }
      );
      if (response.status === 401) {
        chatSetStored(null);
        chatConv = null;
        return;
      }
      if (!response.ok) return;
      var data = await response.json().catch(function () { return {}; });
      (data.messages || []).forEach(chatAppend);
    } catch (err) { /* tenta de novo no próximo ciclo */ }
  }

  function chatStartPolling() {
    chatStopPolling();
    chatPollTimer = setInterval(chatPoll, CHAT_POLL_MS);
  }

  function chatStopPolling() {
    if (chatPollTimer) {
      clearInterval(chatPollTimer);
      chatPollTimer = null;
    }
  }

  async function loadStatus() {
    try {
      var response = await fetch(ENDPOINT_STATUS);
      statusInfo = await response.json();
    } catch (err) {
      statusInfo = null;
    }
    if (!statusInfo) return;
    if (statusInfo.ai_configured) {
      setStatus(els.aiStatus, "IA disponível via " + (PROVIDER_LABELS[statusInfo.ai_provider] || statusInfo.ai_provider) + ".", "ok");
    } else {
      setStatus(els.aiStatus, "IA ainda não configurada. Use o relato para falar com uma pessoa.", "warn");
    }
  }

  function open() {
    build();
    lastFocus = document.activeElement;
    overlay.classList.add("is-open");
    overlay.setAttribute("aria-hidden", "false");
    setTab("telegram");
    loadStatus();
  }

  function close() {
    if (!overlay) return;
    chatStopPolling();
    overlay.classList.remove("is-open");
    overlay.setAttribute("aria-hidden", "true");
    if (lastFocus && lastFocus.focus) lastFocus.focus();
  }

  function init() {
    var button = document.getElementById("support-open");
    if (!button) return;
    button.addEventListener("click", open);
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
