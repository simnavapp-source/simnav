/* Suporte do SimNav: conversa direta com a equipe, com anexos.
   Módulo isolado para não acoplar ao app.js. */
(function () {
  "use strict";

  /* O backend fica no Render e usa o mesmo bot do Telegram; o usuário
     conversa aqui sem precisar abrir o Telegram. */
  var CHAT_BASE =
    (typeof window !== "undefined" && window.SIMNAV_CHAT_BASE) ||
    "https://simnav-bot-1ik4.onrender.com";
  var CHAT_STORAGE_KEY = "simnav_chat_conversation";
  var CHAT_POLL_MS = 5000;
  var FILE_LIMIT = 20 * 1024 * 1024;
  var BOT_NAME = "Alex";
  var BOT_AVATAR = "assets/icons/avatar-alex-sm.png?v=20261209d";
  var BOT_AVATAR_FULL = "assets/icons/avatar-alex.png?v=20261209d";

  var overlay = null;
  var els = {};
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

  function build() {
    if (overlay) return;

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

    var chatPane = el("section", { class: "support-pane", "data-pane": "chat" }, [
      els.chatProtocol,
      els.chatLog,
      el("div", { class: "support-actions" }, [els.chatAttach, els.chatFile]),
      el("div", { class: "support-ask-row" }, [els.chatInput, els.chatSend]),
      els.chatStatus,
      el("p", { class: "support-hint", text: "Imagens, vídeos e arquivos vão direto para a equipe. Limite de 20 MB por arquivo." }),
    ]);

    els.close = el("button", { class: "support-modal__close", type: "button", "aria-label": "Fechar", text: "×" });

    var modal = el("div", { class: "support-modal", role: "dialog", "aria-modal": "true", "aria-label": "Suporte SimNav" }, [
      el("header", { class: "support-modal__head" }, [
        el("img", { class: "support-modal__icon support-modal__avatar", src: BOT_AVATAR, "data-fullsrc": BOT_AVATAR_FULL, alt: "" }),
        el("div", { class: "support-modal__titles" }, [
          el("h2", { class: "support-modal__title", text: "Suporte SimNav" }),
          el("p", { class: "support-modal__sub", text: "Fale com Alex e a equipe de suporte" }),
        ]),
        els.close,
      ]),
      el("div", { class: "support-body" }, [chatPane]),
    ]);

    overlay = el("div", { class: "support-overlay", "aria-hidden": "true" }, [modal]);
    document.body.appendChild(overlay);

    els.chatPane = chatPane;

    els.close.addEventListener("click", close);
    overlay.addEventListener("mousedown", function (event) {
      if (event.target === overlay) close();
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
    var bubble = el("div", {
      class: "support-msg support-msg--" + (kind || "bot"),
      text: text,
    });
    return chatAppendRow(bubble, kind);
  }

  function chatAvatarNode() {
    var wrap = el("span", { class: "support-avatar", "aria-hidden": "true" });
    wrap.appendChild(el("img", {
      class: "support-avatar__img",
      src: BOT_AVATAR,
      "data-fullsrc": BOT_AVATAR_FULL,
      alt: "",
    }));
    return wrap;
  }

  function chatAppendRow(bubble, kind) {
    var row = bubble;
    if ((kind || "bot") === "bot") {
      row = el("div", { class: "support-row support-row--bot" }, [
        chatAvatarNode(),
        el("div", { class: "support-row__content" }, [
          el("span", { class: "support-row__name", text: BOT_NAME }),
          bubble,
        ]),
      ]);
    }
    els.chatLog.appendChild(row);
    els.chatLog.scrollTop = els.chatLog.scrollHeight;
    return row;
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
    return chatAppendRow(node, kind);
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
    try {
      var conv = await chatEnsureConversation();
      for (var i = 0; i < files.length; i++) {
        var file = files[i];
        if (file.size > FILE_LIMIT) {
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
      throw new Error("Conversa expirada. Abra o suporte novamente.");
    }
    if (!response.ok) return;
    var data = await response.json().catch(function () { return {}; });
    els.chatLog.innerHTML = "";
    chatLastId = 0;
    (data.messages || []).forEach(chatAppend);
    if (!data.messages || !data.messages.length) {
      chatBubble(
        "Olá, tudo bem? Meu nome é " + BOT_NAME + ", assistente de suporte do SimNav. " +
          "Estou fazendo o pré-atendimento do seu chamado." +
          "\n\nPara ajudar a equipe a continuar mais rápido, descreva o máximo de " +
          "detalhes: o que aconteceu, o que você esperava que acontecesse, quando " +
          "ocorreu e em qual tela. Se puder, anexe prints, vídeos, logs ou o " +
          "arquivo relacionado." +
          "\n\nAssim que possível, um desenvolvedor da nossa equipe vai assumir " +
          "esta conversa por aqui e continuar o atendimento.",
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
      els.chatProtocol.textContent = "Protocolo de atendimento: " + conv.protocol;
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

  function open() {
    build();
    lastFocus = document.activeElement;
    overlay.classList.add("is-open");
    overlay.setAttribute("aria-hidden", "false");
    chatActivate();
    setTimeout(function () { els.chatInput.focus(); }, 30);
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
