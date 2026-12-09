/* Foto de perfil expandível: um clique no avatar de Alex/Marina abre a
   versão grande, como no WhatsApp. Funciona nos avatares do suporte e da
   ajuda (cabeçalho e bolhas) sem acoplar os módulos entre si. */
(function () {
  "use strict";

  var overlay = null;
  var imgEl = null;
  var lastFocus = null;

  function isAvatar(img) {
    var src = img.getAttribute("src") || "";
    return /(^|\/)assets\/icons\/avatar-[^/?#]+\.png(?:[?#]|$)/.test(src);
  }

  function build() {
    overlay = document.createElement("div");
    overlay.className = "avatar-zoom";
    overlay.setAttribute("role", "dialog");
    overlay.setAttribute("aria-modal", "true");
    overlay.setAttribute("aria-label", "Foto de perfil ampliada");
    overlay.hidden = true;

    var frame = document.createElement("div");
    frame.className = "avatar-zoom__frame";

    imgEl = document.createElement("img");
    imgEl.className = "avatar-zoom__img";
    imgEl.alt = "";

    var close = document.createElement("button");
    close.type = "button";
    close.className = "avatar-zoom__close";
    close.setAttribute("aria-label", "Fechar");
    close.textContent = "\u00d7";

    frame.appendChild(imgEl);
    frame.appendChild(close);
    overlay.appendChild(frame);

    overlay.addEventListener("click", function (ev) {
      if (ev.target === overlay || ev.target === close) closeZoom();
    });

    document.body.appendChild(overlay);
  }

  function fullSource(img) {
    // Preferência explícita do módulo; se faltar, deriva a original a partir da
    // miniatura (`avatar-alex-sm.png` -> `avatar-alex.png`) para o zoom nunca
    // abrir a versão leve.
    var explicit = img.getAttribute("data-fullsrc");
    if (explicit) return explicit;
    var src = img.currentSrc || img.getAttribute("src") || img.src || "";
    return src.replace(/(-sm)(\.png)([?#].*)?$/i, "$2$3") || src;
  }

  function openZoom(img) {
    if (!overlay) build();
    lastFocus = document.activeElement;
    // O thumbnail pode ser uma versão leve; ao ampliar, usa a foto original.
    imgEl.src = fullSource(img);
    imgEl.alt = img.alt || "";
    overlay.hidden = false;
    document.documentElement.classList.add("avatar-zoom-open");
    window.requestAnimationFrame(function () {
      overlay.classList.add("is-open");
      var close = overlay.querySelector(".avatar-zoom__close");
      if (close) close.focus();
    });
  }

  function closeZoom() {
    if (!overlay || overlay.hidden) return;
    overlay.classList.remove("is-open");
    document.documentElement.classList.remove("avatar-zoom-open");
    window.setTimeout(function () {
      overlay.hidden = true;
      imgEl.removeAttribute("src");
      if (lastFocus && typeof lastFocus.focus === "function") {
        try { lastFocus.focus(); } catch (err) { /* ignora */ }
      }
    }, 160);
  }

  document.addEventListener("click", function (ev) {
    var target = ev.target;
    if (!target || target.tagName !== "IMG" || !isAvatar(target)) return;
    ev.preventDefault();
    openZoom(target);
  });

  document.addEventListener("keydown", function (ev) {
    if (ev.key !== "Escape" || !overlay || overlay.hidden) return;
    // Captura antes dos modais de ajuda/suporte: o Esc fecha só a foto.
    ev.preventDefault();
    ev.stopPropagation();
    closeZoom();
  }, true);
})();
