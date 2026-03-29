/**
 * NaijaRentPay Chat Widget
 * ─────────────────────────────────────────────────────────────────────────────
 * Embeddable chat widget — drop one <script> tag into any HTML page.
 *
 * USAGE:
 *   <script>
 *     window.NRPChat = window.NRPChat || {};
 *     window.NRPChat.siteKey = "YOUR_SITE_KEY";
 *     window.NRPChat.serverUrl = "https://your-chatbot-server.com";
 *   </script>
 *   <script src="https://your-chatbot-server.com/widget/chat.js" async></script>
 *
 * OR single-line (like tawk.to):
 *   <script>
 *     (function(w,d,s,k,u){w.NRPChat=w.NRPChat||{};w.NRPChat.siteKey=k;
 *     w.NRPChat.serverUrl=u;var t=d.createElement(s);t.async=1;
 *     t.src=u+'/widget/chat.js';(d.head||d.body).appendChild(t);
 *     })(window,document,'script','YOUR_SITE_KEY','https://your-server.com');
 *   </script>
 */
(function (window, document) {
  "use strict";

  // ── Config ─────────────────────────────────────────────────────────────────
  var cfg = window.NRPChat || {};
  var SERVER_URL = (cfg.serverUrl || "").replace(/\/$/, "");
  var SITE_KEY = cfg.siteKey || "default";
  var PRIMARY_COLOR = cfg.primaryColor || "#006400";   // NaijaRentPay green
  var BOT_NAME = cfg.botName || "NaijaRentPay Assistant";
  var WELCOME_MSG = cfg.welcomeMessage || "Hi! \uD83D\uDC4B How can I help you with rent today?";
  var POSITION = cfg.position || "bottom-right";       // bottom-right | bottom-left
  var SOUND_ENABLED = cfg.sound !== false;

  if (!SERVER_URL) {
    console.warn("[NRPChat] serverUrl is not set.");
    return;
  }

  // ── State ──────────────────────────────────────────────────────────────────
  var state = {
    isOpen: false,
    isOnline: true,
    sessionId: null,
    ws: null,
    messages: [],
    unreadCount: 0,
    visitorName: "",
    visitorEmail: "",
    preChatDone: false,
    typingTimer: null,
    reconnectAttempts: 0,
    maxReconnect: 5,
  };

  // ── SVG Icons ──────────────────────────────────────────────────────────────
  var ICON_CHAT = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="28" height="28"><path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/></svg>';
  var ICON_CLOSE = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" width="22" height="22"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>';
  var ICON_SEND = '<svg viewBox="0 0 24 24" fill="currentColor" width="20" height="20"><path d="M2.01 21L23 12 2.01 3 2 10l15 2-15 2z"/></svg>';
  var ICON_STAR = '<svg viewBox="0 0 24 24" width="20" height="20" fill="currentColor"><path d="M12 2l3.09 6.26L22 9.27l-5 4.87 1.18 6.88L12 17.77l-6.18 3.25L7 14.14 2 9.27l6.91-1.01L12 2z"/></svg>';

  // ── CSS ────────────────────────────────────────────────────────────────────
  function injectStyles() {
    var css = '\
      #nrp-chat-root*{box-sizing:border-box;font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif}\
      #nrp-chat-root{position:fixed;z-index:999999;' + (POSITION === "bottom-left" ? "left:20px" : "right:20px") + ';bottom:20px}\
      #nrp-chat-btn{width:58px;height:58px;border-radius:50%;background:' + PRIMARY_COLOR + ';border:none;cursor:pointer;display:flex;align-items:center;justify-content:center;color:#fff;box-shadow:0 4px 16px rgba(0,0,0,.25);transition:transform .2s,box-shadow .2s}\
      #nrp-chat-btn:hover{transform:scale(1.08);box-shadow:0 6px 20px rgba(0,0,0,.3)}\
      #nrp-chat-badge{position:absolute;top:-4px;right:-4px;background:#e53e3e;color:#fff;border-radius:50%;width:20px;height:20px;font-size:11px;font-weight:700;display:flex;align-items:center;justify-content:center;display:none}\
      #nrp-chat-window{position:absolute;bottom:70px;' + (POSITION === "bottom-left" ? "left:0" : "right:0") + ';width:360px;max-width:calc(100vw - 40px);height:520px;max-height:calc(100vh - 120px);background:#fff;border-radius:16px;box-shadow:0 8px 40px rgba(0,0,0,.18);display:flex;flex-direction:column;overflow:hidden;transform:scale(.9) translateY(20px);opacity:0;pointer-events:none;transition:all .25s cubic-bezier(.175,.885,.32,1.275)}\
      #nrp-chat-window.nrp-open{transform:scale(1) translateY(0);opacity:1;pointer-events:all}\
      #nrp-chat-header{background:' + PRIMARY_COLOR + ';color:#fff;padding:14px 16px;display:flex;align-items:center;gap:10px}\
      #nrp-chat-header-avatar{width:38px;height:38px;border-radius:50%;background:rgba(255,255,255,.25);display:flex;align-items:center;justify-content:center;font-weight:700;font-size:16px;flex-shrink:0}\
      #nrp-chat-header-info{flex:1;min-width:0}\
      #nrp-chat-header-name{font-weight:700;font-size:15px}\
      #nrp-chat-header-status{font-size:11px;opacity:.85;display:flex;align-items:center;gap:4px}\
      .nrp-status-dot{width:7px;height:7px;border-radius:50%;background:#4caf50;display:inline-block}\
      .nrp-status-dot.offline{background:#9e9e9e}\
      #nrp-chat-close-btn{background:none;border:none;color:#fff;cursor:pointer;padding:4px;border-radius:6px;opacity:.8;display:flex}\
      #nrp-chat-close-btn:hover{opacity:1;background:rgba(255,255,255,.15)}\
      #nrp-chat-messages{flex:1;overflow-y:auto;padding:16px;display:flex;flex-direction:column;gap:10px;scroll-behavior:smooth}\
      #nrp-chat-messages::-webkit-scrollbar{width:4px}\
      #nrp-chat-messages::-webkit-scrollbar-thumb{background:#ccc;border-radius:4px}\
      .nrp-msg{max-width:80%;padding:10px 14px;border-radius:16px;font-size:14px;line-height:1.5;word-wrap:break-word}\
      .nrp-msg.bot{background:#f0f4f0;color:#333;border-bottom-left-radius:4px;align-self:flex-start}\
      .nrp-msg.user{background:' + PRIMARY_COLOR + ';color:#fff;border-bottom-right-radius:4px;align-self:flex-end}\
      .nrp-msg-time{font-size:10px;opacity:.55;margin-top:4px}\
      .nrp-product-urls{margin-top:8px;display:flex;flex-direction:column;gap:4px}\
      .nrp-product-url{font-size:12px;color:' + PRIMARY_COLOR + ';text-decoration:none;padding:4px 8px;background:#f0f4f0;border-radius:6px;overflow:hidden;white-space:nowrap;text-overflow:ellipsis;display:block}\
      .nrp-product-url:hover{text-decoration:underline}\
      .nrp-typing{display:flex;gap:4px;align-items:center;padding:10px 14px;background:#f0f4f0;border-radius:16px;border-bottom-left-radius:4px;align-self:flex-start}\
      .nrp-typing span{width:7px;height:7px;background:#aaa;border-radius:50%;animation:nrp-bounce .9s infinite}\
      .nrp-typing span:nth-child(2){animation-delay:.15s}\
      .nrp-typing span:nth-child(3){animation-delay:.3s}\
      @keyframes nrp-bounce{0%,60%,100%{transform:translateY(0)}30%{transform:translateY(-6px)}}\
      #nrp-canned-responses{padding:4px 12px;display:flex;flex-wrap:wrap;gap:6px;border-top:1px solid #f0f0f0}\
      .nrp-canned-btn{background:#f0f4f0;border:none;border-radius:12px;padding:5px 10px;font-size:12px;cursor:pointer;color:#333;transition:background .15s}\
      .nrp-canned-btn:hover{background:#e0ece0}\
      #nrp-chat-input-area{padding:12px;border-top:1px solid #f0f0f0;display:flex;gap:8px;align-items:flex-end}\
      #nrp-chat-input{flex:1;border:1.5px solid #e0e0e0;border-radius:22px;padding:9px 14px;font-size:14px;outline:none;resize:none;max-height:90px;min-height:38px;line-height:1.4;font-family:inherit;transition:border .2s}\
      #nrp-chat-input:focus{border-color:' + PRIMARY_COLOR + '}\
      #nrp-chat-send{width:38px;height:38px;background:' + PRIMARY_COLOR + ';border:none;border-radius:50%;color:#fff;cursor:pointer;display:flex;align-items:center;justify-content:center;flex-shrink:0;transition:background .2s}\
      #nrp-chat-send:hover{filter:brightness(1.1)}\
      #nrp-chat-send:disabled{background:#ccc;cursor:not-allowed}\
      #nrp-pre-chat-form{flex:1;padding:20px;display:flex;flex-direction:column;gap:14px}\
      #nrp-pre-chat-form h3{margin:0 0 4px;font-size:15px;color:#333}\
      #nrp-pre-chat-form p{margin:0;font-size:13px;color:#666}\
      .nrp-form-field{display:flex;flex-direction:column;gap:4px}\
      .nrp-form-field label{font-size:12px;color:#555;font-weight:600}\
      .nrp-form-field input{border:1.5px solid #e0e0e0;border-radius:8px;padding:9px 12px;font-size:14px;outline:none;transition:border .2s;font-family:inherit}\
      .nrp-form-field input:focus{border-color:' + PRIMARY_COLOR + '}\
      .nrp-form-submit{background:' + PRIMARY_COLOR + ';color:#fff;border:none;border-radius:10px;padding:12px;font-size:14px;font-weight:700;cursor:pointer;margin-top:4px;transition:filter .2s}\
      .nrp-form-submit:hover{filter:brightness(1.1)}\
      #nrp-rating-panel{padding:20px;text-align:center;display:none}\
      #nrp-rating-panel h4{margin:0 0 12px;font-size:15px;color:#333}\
      .nrp-stars{display:flex;justify-content:center;gap:8px;margin-bottom:14px}\
      .nrp-star-btn{background:none;border:none;color:#ddd;cursor:pointer;font-size:26px;transition:color .15s;padding:0}\
      .nrp-star-btn.active,.nrp-star-btn:hover~.nrp-star-btn,.nrp-stars:hover .nrp-star-btn:hover,.nrp-stars:hover .nrp-star-btn:hover~.nrp-star-btn{color:#ddd}\
      .nrp-stars:hover .nrp-star-btn,.nrp-stars .nrp-star-btn.active{color:#f6c90e}\
      .nrp-stars .nrp-star-btn:hover~*{color:#ddd!important}\
      #nrp-rating-comment{width:100%;border:1.5px solid #e0e0e0;border-radius:8px;padding:8px;font-size:13px;resize:none;height:60px;font-family:inherit;outline:none}\
      #nrp-rating-submit{background:' + PRIMARY_COLOR + ';color:#fff;border:none;border-radius:8px;padding:10px 20px;cursor:pointer;font-size:14px;font-weight:600;margin-top:8px}\
      .nrp-branding{text-align:center;padding:6px;font-size:10px;color:#bbb}\
      .nrp-branding a{color:#bbb;text-decoration:none}\
      @media(max-width:420px){#nrp-chat-window{width:calc(100vw - 20px);' + (POSITION === "bottom-left" ? "left:0" : "right:0") + ';border-radius:12px}}\
    ';
    var style = document.createElement("style");
    style.id = "nrp-chat-styles";
    style.textContent = css;
    document.head.appendChild(style);
  }

  // ── DOM Build ──────────────────────────────────────────────────────────────
  function buildWidget() {
    var root = document.createElement("div");
    root.id = "nrp-chat-root";
    root.innerHTML = '\
      <div id="nrp-chat-window" role="dialog" aria-label="' + BOT_NAME + ' chat window">\
        <div id="nrp-chat-header">\
          <div id="nrp-chat-header-avatar">N</div>\
          <div id="nrp-chat-header-info">\
            <div id="nrp-chat-header-name">' + _esc(BOT_NAME) + '</div>\
            <div id="nrp-chat-header-status"><span class="nrp-status-dot"></span> <span id="nrp-status-txt">Online — replies instantly</span></div>\
          </div>\
          <button id="nrp-chat-close-btn" aria-label="Close chat">' + ICON_CLOSE + '</button>\
        </div>\
        <div id="nrp-pre-chat-form" style="display:none">\
          <h3>Start a Conversation</h3>\
          <p>Tell us a bit about yourself to begin.</p>\
          <div class="nrp-form-field"><label>Your Name *</label><input id="nrp-pre-name" type="text" placeholder="e.g. Chidi Okonkwo" maxlength="80" /></div>\
          <div class="nrp-form-field"><label>Email Address</label><input id="nrp-pre-email" type="email" placeholder="you@example.com" /></div>\
          <div class="nrp-form-field"><label>Phone (optional)</label><input id="nrp-pre-phone" type="tel" placeholder="+234 800 000 0000" /></div>\
          <button class="nrp-form-submit" id="nrp-pre-submit">Start Chatting</button>\
        </div>\
        <div id="nrp-chat-messages" role="log" aria-live="polite"></div>\
        <div id="nrp-canned-responses"></div>\
        <div id="nrp-rating-panel">\
          <h4>How was your experience?</h4>\
          <div class="nrp-stars" id="nrp-stars">\
            <button class="nrp-star-btn" data-val="1">&#9733;</button>\
            <button class="nrp-star-btn" data-val="2">&#9733;</button>\
            <button class="nrp-star-btn" data-val="3">&#9733;</button>\
            <button class="nrp-star-btn" data-val="4">&#9733;</button>\
            <button class="nrp-star-btn" data-val="5">&#9733;</button>\
          </div>\
          <textarea id="nrp-rating-comment" placeholder="Optional comment..."></textarea>\
          <button id="nrp-rating-submit">Submit Rating</button>\
        </div>\
        <div id="nrp-chat-input-area">\
          <textarea id="nrp-chat-input" placeholder="Type a message..." rows="1" maxlength="2000" aria-label="Chat message"></textarea>\
          <button id="nrp-chat-send" aria-label="Send message">' + ICON_SEND + '</button>\
        </div>\
        <div class="nrp-branding" id="nrp-branding">Powered by <a href="https://naijarentpay.com" target="_blank">NaijaRentPay</a></div>\
      </div>\
      <button id="nrp-chat-btn" aria-label="Open chat" aria-expanded="false">' + ICON_CHAT + '</button>\
      <span id="nrp-chat-badge" aria-hidden="true">0</span>\
    ';
    document.body.appendChild(root);
  }

  // ── Widget Config Fetch ────────────────────────────────────────────────────
  function fetchWidgetConfig(cb) {
    var xhr = new XMLHttpRequest();
    xhr.open("GET", SERVER_URL + "/api/widget-config/" + encodeURIComponent(SITE_KEY) + "/", true);
    xhr.onload = function () {
      if (xhr.status === 200) {
        try {
          var data = JSON.parse(xhr.responseText);
          cb(data);
        } catch (_) { cb(null); }
      } else { cb(null); }
    };
    xhr.onerror = function () { cb(null); };
    xhr.send();
  }

  // ── Session ────────────────────────────────────────────────────────────────
  function createSession(name, email, phone, cb) {
    var xhr = new XMLHttpRequest();
    xhr.open("POST", SERVER_URL + "/api/sessions/", true);
    xhr.setRequestHeader("Content-Type", "application/json");
    xhr.onload = function () {
      if (xhr.status === 201) {
        try { cb(null, JSON.parse(xhr.responseText)); }
        catch (e) { cb(e); }
      } else { cb(new Error("Failed to create session")); }
    };
    xhr.onerror = function () { cb(new Error("Network error")); };
    xhr.send(JSON.stringify({
      site_key: SITE_KEY,
      visitor_name: name || "Visitor",
      visitor_email: email || "",
      visitor_phone: phone || "",
      page_url: window.location.href,
    }));
  }

  // ── WebSocket ──────────────────────────────────────────────────────────────
  function connectWS(sessionId) {
    var wsProtocol = SERVER_URL.startsWith("https") ? "wss" : "ws";
    var wsHost = SERVER_URL.replace(/^https?/, "");
    var url = wsProtocol + wsHost + "/ws/chat/" + sessionId + "/";
    var ws = new WebSocket(url);

    ws.onopen = function () {
      state.reconnectAttempts = 0;
    };

    ws.onmessage = function (e) {
      try {
        var data = JSON.parse(e.data);
        handleWSMessage(data);
      } catch (_) {}
    };

    ws.onclose = function () {
      if (state.reconnectAttempts < state.maxReconnect) {
        state.reconnectAttempts++;
        setTimeout(function () { connectWS(sessionId); }, 2000 * state.reconnectAttempts);
      }
    };

    ws.onerror = function () { ws.close(); };
    state.ws = ws;
  }

  function handleWSMessage(data) {
    if (data.type === "message" && data.role === "assistant") {
      removeTypingIndicator();
      appendBotMessage(data.text, data.product_urls || []);
      playNotificationSound();
      if (!state.isOpen) bumpUnread();
    } else if (data.type === "typing") {
      if (data.sender === "bot" && data.is_typing) {
        showTypingIndicator();
      } else if (data.sender === "bot" && !data.is_typing) {
        removeTypingIndicator();
      }
    } else if (data.type === "error") {
      console.warn("[NRPChat WS]", data.message);
    }
  }

  // ── REST fallback send ─────────────────────────────────────────────────────
  function sendViaREST(text) {
    var xhr = new XMLHttpRequest();
    xhr.open("POST", SERVER_URL + "/api/sessions/" + state.sessionId + "/message/", true);
    xhr.setRequestHeader("Content-Type", "application/json");
    xhr.onload = function () {
      removeTypingIndicator();
      if (xhr.status === 200) {
        try {
          var d = JSON.parse(xhr.responseText);
          appendBotMessage(d.reply, d.product_urls || []);
        } catch (_) {
          appendBotMessage("Sorry, something went wrong. Please try again.");
        }
      } else {
        appendBotMessage("Sorry, I couldn't process that. Please try again.");
      }
    };
    xhr.onerror = function () {
      removeTypingIndicator();
      appendBotMessage("Network error. Please check your connection.");
    };
    xhr.send(JSON.stringify({ text: text }));
  }

  function sendMessage(text) {
    if (!text.trim()) return;
    appendUserMessage(text);

    // Try WebSocket first, fallback to REST
    if (state.ws && state.ws.readyState === WebSocket.OPEN) {
      state.ws.send(JSON.stringify({ type: "message", text: text }));
    } else {
      showTypingIndicator();
      sendViaREST(text);
    }
  }

  // ── DOM Helpers ────────────────────────────────────────────────────────────
  function appendUserMessage(text) {
    var el = document.createElement("div");
    el.className = "nrp-msg user";
    el.innerHTML = _esc(text) + '<div class="nrp-msg-time">' + _time() + '</div>';
    _msgContainer().appendChild(el);
    scrollToBottom();
  }

  function appendBotMessage(text, productUrls) {
    var el = document.createElement("div");
    el.className = "nrp-msg bot";
    var html = _esc(text).replace(/\n/g, "<br>");
    if (productUrls && productUrls.length) {
      html += '<div class="nrp-product-urls"><strong style="font-size:12px;color:#555">Top properties:</strong>';
      for (var i = 0; i < productUrls.length && i < 5; i++) {
        html += '<a class="nrp-product-url" href="' + _esc(productUrls[i]) + '" target="_blank" rel="noopener noreferrer">' + _esc(_shortenUrl(productUrls[i])) + '</a>';
      }
      html += '</div>';
    }
    html += '<div class="nrp-msg-time">' + _time() + '</div>';
    el.innerHTML = html;
    _msgContainer().appendChild(el);
    scrollToBottom();
  }

  function showTypingIndicator() {
    if (document.getElementById("nrp-typing")) return;
    var el = document.createElement("div");
    el.id = "nrp-typing";
    el.className = "nrp-typing";
    el.innerHTML = "<span></span><span></span><span></span>";
    _msgContainer().appendChild(el);
    scrollToBottom();
  }

  function removeTypingIndicator() {
    var el = document.getElementById("nrp-typing");
    if (el) el.parentNode.removeChild(el);
  }

  function scrollToBottom() {
    var msgs = _msgContainer();
    msgs.scrollTop = msgs.scrollHeight;
  }

  function bumpUnread() {
    state.unreadCount++;
    var badge = document.getElementById("nrp-chat-badge");
    badge.textContent = state.unreadCount;
    badge.style.display = "flex";
  }

  function clearUnread() {
    state.unreadCount = 0;
    var badge = document.getElementById("nrp-chat-badge");
    badge.style.display = "none";
  }

  function _msgContainer() {
    return document.getElementById("nrp-chat-messages");
  }

  function _esc(s) {
    return String(s)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  function _time() {
    var now = new Date();
    return now.getHours().toString().padStart(2, "0") + ":" + now.getMinutes().toString().padStart(2, "0");
  }

  function _shortenUrl(url) {
    try {
      var u = new URL(url);
      return u.hostname + u.pathname.substring(0, 30) + (u.pathname.length > 30 ? "…" : "");
    } catch (_) { return url.substring(0, 50); }
  }

  // ── Canned Responses ───────────────────────────────────────────────────────
  function loadCannedResponses() {
    var xhr = new XMLHttpRequest();
    xhr.open("GET", SERVER_URL + "/api/canned/", true);
    xhr.onload = function () {
      if (xhr.status === 200) {
        try {
          var items = JSON.parse(xhr.responseText);
          renderCannedResponses(items.slice(0, 4));
        } catch (_) {}
      }
    };
    xhr.send();
  }

  function renderCannedResponses(items) {
    var container = document.getElementById("nrp-canned-responses");
    container.innerHTML = "";
    items.forEach(function (item) {
      var btn = document.createElement("button");
      btn.className = "nrp-canned-btn";
      btn.textContent = item.shortcut;
      btn.title = item.message;
      btn.addEventListener("click", function () {
        sendMessage(item.message);
        container.innerHTML = "";
      });
      container.appendChild(btn);
    });
  }

  // ── Star Rating ────────────────────────────────────────────────────────────
  function showRatingPanel() {
    var panel = document.getElementById("nrp-rating-panel");
    var inputArea = document.getElementById("nrp-chat-input-area");
    var canned = document.getElementById("nrp-canned-responses");
    if (panel) {
      panel.style.display = "block";
      if (inputArea) inputArea.style.display = "none";
      if (canned) canned.style.display = "none";
    }
  }

  function initStarRating() {
    var stars = document.querySelectorAll(".nrp-star-btn");
    var selectedRating = 0;
    stars.forEach(function (btn) {
      btn.addEventListener("click", function () {
        selectedRating = parseInt(btn.dataset.val, 10);
        stars.forEach(function (s) {
          s.classList.toggle("active", parseInt(s.dataset.val, 10) <= selectedRating);
        });
      });
    });
    var submitBtn = document.getElementById("nrp-rating-submit");
    if (submitBtn) {
      submitBtn.addEventListener("click", function () {
        if (!selectedRating || !state.sessionId) return;
        var comment = document.getElementById("nrp-rating-comment").value;
        if (state.ws && state.ws.readyState === WebSocket.OPEN) {
          state.ws.send(JSON.stringify({ type: "rate_session", rating: selectedRating, comment: comment }));
        }
        document.getElementById("nrp-rating-panel").innerHTML = "<p style='color:#006400;font-weight:600;margin:20px'>Thank you for your feedback! \u2764\uFE0F</p>";
      });
    }
  }

  // ── Notification Sound ─────────────────────────────────────────────────────
  function playNotificationSound() {
    if (!SOUND_ENABLED) return;
    try {
      var ctx = new (window.AudioContext || window.webkitAudioContext)();
      var osc = ctx.createOscillator();
      var gain = ctx.createGain();
      osc.connect(gain);
      gain.connect(ctx.destination);
      osc.frequency.setValueAtTime(880, ctx.currentTime);
      osc.frequency.exponentialRampToValueAtTime(440, ctx.currentTime + 0.1);
      gain.gain.setValueAtTime(0.15, ctx.currentTime);
      gain.gain.exponentialRampToValueAtTime(0.001, ctx.currentTime + 0.3);
      osc.start(ctx.currentTime);
      osc.stop(ctx.currentTime + 0.3);
    } catch (_) {}
  }

  // ── Open / Close ───────────────────────────────────────────────────────────
  function openChat() {
    state.isOpen = true;
    document.getElementById("nrp-chat-window").classList.add("nrp-open");
    document.getElementById("nrp-chat-btn").setAttribute("aria-expanded", "true");
    clearUnread();

    if (!state.sessionId) {
      startSession();
    } else {
      document.getElementById("nrp-chat-input").focus();
    }
  }

  function closeChat() {
    state.isOpen = false;
    document.getElementById("nrp-chat-window").classList.remove("nrp-open");
    document.getElementById("nrp-chat-btn").setAttribute("aria-expanded", "false");
  }

  function startSession() {
    // If pre-chat form needed, show it first
    fetchWidgetConfig(function (config) {
      if (config) {
        if (config.primary_color) applyColor(config.primary_color);
        if (config.bot_name) document.getElementById("nrp-chat-header-name").textContent = config.bot_name;
        if (config.welcome_message) { WELCOME_MSG = config.welcome_message; }
        if (!config.is_online) setOffline(config.offline_message);
        if (config.pre_chat_form) { showPreChatForm(); return; }
      }
      initSession("Visitor", "", "");
    });
  }

  function showPreChatForm() {
    document.getElementById("nrp-pre-chat-form").style.display = "flex";
    document.getElementById("nrp-chat-messages").style.display = "none";
    document.getElementById("nrp-chat-input-area").style.display = "none";
    document.getElementById("nrp-canned-responses").style.display = "none";
    document.getElementById("nrp-pre-name").focus();
  }

  function initSession(name, email, phone) {
    document.getElementById("nrp-pre-chat-form").style.display = "none";
    document.getElementById("nrp-chat-messages").style.display = "flex";
    document.getElementById("nrp-chat-input-area").style.display = "flex";
    document.getElementById("nrp-canned-responses").style.display = "flex";

    createSession(name, email, phone, function (err, data) {
      if (err || !data) {
        appendBotMessage("Unable to connect right now. Please try again shortly.");
        return;
      }
      state.sessionId = data.session_id;
      connectWS(state.sessionId);
      appendBotMessage(WELCOME_MSG, []);
      loadCannedResponses();
      document.getElementById("nrp-chat-input").focus();
    });
  }

  function setOffline(offlineMsg) {
    state.isOnline = false;
    document.querySelector(".nrp-status-dot").classList.add("offline");
    document.getElementById("nrp-status-txt").textContent = "Currently offline";
    document.getElementById("nrp-chat-input-area").innerHTML = '\
      <div style="width:100%;padding:8px 0;text-align:center">\
        <p style="font-size:13px;color:#666;margin:0 0 10px">' + _esc(offlineMsg || "We are offline. Leave a message!") + '</p>\
        <button onclick="NRPChat._openOfflineForm()" style="background:' + PRIMARY_COLOR + ';color:#fff;border:none;border-radius:8px;padding:10px 20px;cursor:pointer;font-weight:600">Leave a Message</button>\
      </div>';
  }

  function applyColor(color) {
    // Dynamically update the CSS custom color (simplified)
    var styleEl = document.getElementById("nrp-chat-styles");
    if (styleEl) {
      styleEl.textContent = styleEl.textContent.replace(new RegExp(_esc(PRIMARY_COLOR), "g"), color);
    }
  }

  // ── Offline Form ───────────────────────────────────────────────────────────
  function openOfflineForm() {
    var messages = _msgContainer();
    messages.innerHTML = '\
      <div style="padding:16px">\
        <h3 style="margin:0 0 14px;font-size:15px">Leave a Message</h3>\
        <div class="nrp-form-field" style="margin-bottom:10px"><label>Name *</label><input id="nrp-off-name" type="text" class="nrp-form-field input" style="border:1.5px solid #e0e0e0;border-radius:8px;padding:9px;font-size:14px;width:100%;outline:none" /></div>\
        <div class="nrp-form-field" style="margin-bottom:10px"><label>Email *</label><input id="nrp-off-email" type="email" style="border:1.5px solid #e0e0e0;border-radius:8px;padding:9px;font-size:14px;width:100%;outline:none" /></div>\
        <div class="nrp-form-field" style="margin-bottom:10px"><label>Message *</label><textarea id="nrp-off-msg" style="border:1.5px solid #e0e0e0;border-radius:8px;padding:9px;font-size:14px;width:100%;outline:none;resize:none;height:80px;font-family:inherit"></textarea></div>\
        <button id="nrp-off-submit" style="background:' + PRIMARY_COLOR + ';color:#fff;border:none;border-radius:10px;padding:12px;font-size:14px;font-weight:700;cursor:pointer;width:100%">Send Message</button>\
      </div>';

    document.getElementById("nrp-off-submit").addEventListener("click", submitOfflineMessage);
  }

  function submitOfflineMessage() {
    var name = (document.getElementById("nrp-off-name") || {}).value || "";
    var email = (document.getElementById("nrp-off-email") || {}).value || "";
    var msg = (document.getElementById("nrp-off-msg") || {}).value || "";

    if (!name || !email || !msg) {
      alert("Please fill in all required fields.");
      return;
    }

    var xhr = new XMLHttpRequest();
    xhr.open("POST", SERVER_URL + "/api/offline/", true);
    xhr.setRequestHeader("Content-Type", "application/json");
    xhr.onload = function () {
      _msgContainer().innerHTML = '<p style="padding:20px;text-align:center;color:#006400;font-weight:600">Message received! \u2705<br><span style="font-size:13px;color:#666;font-weight:400">We\'ll get back to you at ' + _esc(email) + '</span></p>';
    };
    xhr.send(JSON.stringify({ site_key: SITE_KEY, visitor_name: name, visitor_email: email, message: msg }));
  }

  // ── Events ─────────────────────────────────────────────────────────────────
  function attachEvents() {
    // Toggle button
    document.getElementById("nrp-chat-btn").addEventListener("click", function () {
      state.isOpen ? closeChat() : openChat();
    });

    // Close button
    document.getElementById("nrp-chat-close-btn").addEventListener("click", function (e) {
      e.stopPropagation();
      closeChat();
      // Offer rating after close if messages were exchanged
      if (state.messages.length > 1) showRatingPanel();
    });

    // Send button
    document.getElementById("nrp-chat-send").addEventListener("click", function () {
      var input = document.getElementById("nrp-chat-input");
      sendMessage(input.value);
      input.value = "";
      input.style.height = "38px";
    });

    // Enter to send (Shift+Enter for newline)
    document.getElementById("nrp-chat-input").addEventListener("keydown", function (e) {
      if (e.key === "Enter" && !e.shiftKey) {
        e.preventDefault();
        document.getElementById("nrp-chat-send").click();
      }
      // Auto-resize textarea
      this.style.height = "38px";
      this.style.height = Math.min(this.scrollHeight, 90) + "px";

      // Typing indicator via WS
      if (state.ws && state.ws.readyState === WebSocket.OPEN) {
        clearTimeout(state.typingTimer);
        state.ws.send(JSON.stringify({ type: "typing", is_typing: true }));
        state.typingTimer = setTimeout(function () {
          if (state.ws && state.ws.readyState === WebSocket.OPEN) {
            state.ws.send(JSON.stringify({ type: "typing", is_typing: false }));
          }
        }, 2000);
      }
    });

    // Pre-chat form submit
    var preSubmit = document.getElementById("nrp-pre-submit");
    if (preSubmit) {
      preSubmit.addEventListener("click", function () {
        var name = document.getElementById("nrp-pre-name").value.trim();
        if (!name) { document.getElementById("nrp-pre-name").focus(); return; }
        var email = document.getElementById("nrp-pre-email").value.trim();
        var phone = document.getElementById("nrp-pre-phone").value.trim();
        state.visitorName = name;
        state.visitorEmail = email;
        initSession(name, email, phone);
      });
    }

    initStarRating();
  }

  // ── Init ───────────────────────────────────────────────────────────────────
  function init() {
    if (document.getElementById("nrp-chat-root")) return; // already loaded
    injectStyles();
    buildWidget();
    attachEvents();

    // Expose public API
    window.NRPChat = window.NRPChat || {};
    window.NRPChat.open = openChat;
    window.NRPChat.close = closeChat;
    window.NRPChat._openOfflineForm = openOfflineForm;
    window.NRPChat.sendMessage = sendMessage;
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})(window, document);
