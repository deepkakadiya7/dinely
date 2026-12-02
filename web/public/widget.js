/* RestroAI embeddable AI ordering widget (chat + voice).
 * Install on any website with ONE line:
 *   <script src="https://restro-ai-ten.vercel.app/widget.js" data-r="your-restaurant-slug"></script>
 * Optional: data-api="https://restro-ai-api.onrender.com", data-primary="#e8891c"
 * Fully isolated in a Shadow DOM, scoped to one restaurant's menu & customers.
 */
(function () {
  var script = document.currentScript || (function () { var s = document.getElementsByTagName("script"); return s[s.length - 1]; })();
  var R = script.getAttribute("data-r") || "spice-garden";
  var API = (script.getAttribute("data-api") || "https://restro-ai-api.onrender.com").replace(/\/$/, "");
  var PRIMARY = script.getAttribute("data-primary") || "#e8891c";
  if (window.__restroai_loaded) return; window.__restroai_loaded = true;

  var SRLANG = { en: "en-IN", hi: "hi-IN", gu: "gu-IN" };
  var GREET = {
    en: "Namaste! 🙏 What would you like to order today?",
    hi: "नमस्ते! 🙏 आज क्या ऑर्डर करेंगे?",
    gu: "નમસ્તે! 🙏 આજે શું ઓર્ડર કરશો?"
  };
  var PH = { en: "Type your order…", hi: "अपना ऑर्डर लिखें…", gu: "તમારો ઓર્ડર લખો…" };
  var CHIPS = {
    en: ["Show me the menu", "What are today's combos?", "I'm done"],
    hi: ["मेन्यू दिखाओ", "आज के कॉम्बो?", "बस, कन्फर्म करो"],
    gu: ["મેનુ બતાવો", "આજના કોમ્બો?", "બસ, કન્ફર્મ કરો"]
  };

  var state = { open: false, lang: "en", cart: [], ctx: { awaiting: null, pending_combo: null, pending_boost: null, pending_price: null, address: null }, name: "", listening: false, busy: false };

  // ---------- shadow DOM ----------
  var host = document.createElement("div");
  host.setAttribute("id", "restroai-widget");
  host.style.cssText = "position:fixed;z-index:2147483000;bottom:0;right:0;";
  document.body.appendChild(host);
  var root = host.attachShadow({ mode: "open" });

  root.innerHTML =
    '<style>' +
    ':host{all:initial}' +
    '*{box-sizing:border-box;margin:0;font-family:ui-sans-serif,system-ui,-apple-system,"Segoe UI",Roboto,"Noto Sans","Noto Sans Gujarati","Noto Sans Devanagari",sans-serif}' +
    '.launch{position:fixed;bottom:20px;right:20px;display:flex;align-items:center;gap:9px;height:54px;padding:0 20px 0 16px;border-radius:999px;background:' + PRIMARY + ';color:#fff;font-size:15px;font-weight:600;border:none;cursor:pointer;box-shadow:0 8px 28px rgba(0,0,0,.28);transition:transform .15s}' +
    '.launch:hover{transform:translateY(-2px)}' +
    '.launch svg{width:22px;height:22px}' +
    '.panel{position:fixed;bottom:20px;right:20px;width:384px;max-width:calc(100vw - 24px);height:600px;max-height:calc(100vh - 40px);background:#fffdf9;border-radius:20px;overflow:hidden;box-shadow:0 20px 60px rgba(0,0,0,.32);display:none;flex-direction:column;border:1px solid #eadfce}' +
    '.panel.open{display:flex;animation:pop .2s ease-out}' +
    '@keyframes pop{from{opacity:0;transform:translateY(12px)}to{opacity:1;transform:translateY(0)}}' +
    '.hd{display:flex;align-items:center;gap:10px;padding:13px 14px;background:#2a1f1a;color:#fff}' +
    '.av{width:38px;height:38px;border-radius:999px;background:' + PRIMARY + ';display:flex;align-items:center;justify-content:center;font-size:19px;flex:none;position:relative}' +
    '.av .on{position:absolute;bottom:-1px;right:-1px;width:10px;height:10px;border-radius:999px;background:#4ade80;border:2px solid #2a1f1a}' +
    '.hd .who b{font-size:14.5px;display:block}.hd .who small{font-size:11.5px;color:rgba(255,255,255,.55)}' +
    '.langs{margin-left:auto;display:flex;gap:2px;background:rgba(255,255,255,.1);border-radius:8px;padding:2px}' +
    '.langs button{border:none;background:none;color:rgba(255,255,255,.6);font-size:11.5px;font-weight:600;padding:5px 8px;border-radius:6px;cursor:pointer}' +
    '.langs button.on{background:#fff;color:#2a1f1a}' +
    '.x{background:none;border:none;color:#fff;cursor:pointer;font-size:20px;padding:4px;margin-left:4px;opacity:.8}' +
    '.stream{flex:1;overflow-y:auto;padding:14px;display:flex;flex-direction:column;gap:9px;background:#fbf6ee}' +
    '.msg{display:flex;gap:7px;align-items:flex-end;max-width:90%}' +
    '.msg.user{align-self:flex-end;flex-direction:row-reverse}' +
    '.mi{width:24px;height:24px;border-radius:999px;flex:none;display:flex;align-items:center;justify-content:center;font-size:12px;background:' + PRIMARY + ';color:#fff}' +
    '.msg.user .mi{background:#d8ccba;color:#2a1f1a}' +
    '.bub{padding:9px 12px;border-radius:14px;font-size:13.5px;line-height:1.5}' +
    '.msg.bot .bub{background:#fff;border:1px solid #eadfce;border-bottom-left-radius:4px;color:#2a1f1a}' +
    '.msg.user .bub{background:' + PRIMARY + ';color:#fff;border-bottom-right-radius:4px}' +
    '.typing{display:flex;gap:4px;padding:11px 13px}.typing span{width:6px;height:6px;border-radius:999px;background:#c9bba8;animation:bl 1s infinite}.typing span:nth-child(2){animation-delay:.15s}.typing span:nth-child(3){animation-delay:.3s}@keyframes bl{0%,60%,100%{opacity:.3}30%{opacity:1}}' +
    '.chips{display:flex;gap:6px;overflow-x:auto;padding:8px 12px 2px;background:#fbf6ee}.chips::-webkit-scrollbar{height:0}' +
    '.chip{flex:none;background:#fff;border:1px solid #eadfce;border-radius:999px;padding:6px 11px;font-size:12px;cursor:pointer;white-space:nowrap;color:#4a3d34}' +
    '.cartbar{display:none;align-items:center;gap:8px;padding:9px 14px;background:#2f7d4a;color:#fff;font-size:13px;font-weight:600}' +
    '.cartbar.show{display:flex}' +
    '.inbar{display:flex;align-items:center;gap:8px;padding:10px 12px;background:#fffdf9;border-top:1px solid #eadfce}' +
    '.inbar input{flex:1;height:40px;border:1px solid #eadfce;border-radius:999px;padding:0 14px;font-size:13.5px;outline:none;background:#fbf6ee}' +
    '.inbar input:focus{border-color:' + PRIMARY + '}' +
    '.ib{width:40px;height:40px;border-radius:999px;border:none;cursor:pointer;display:flex;align-items:center;justify-content:center;flex:none}' +
    '.mic{background:#f1e9db;color:#2a1f1a}.mic.live{background:#b8322a;color:#fff;animation:pulse 1.2s infinite}@keyframes pulse{0%{box-shadow:0 0 0 0 rgba(184,50,42,.5)}70%{box-shadow:0 0 0 10px rgba(184,50,42,0)}100%{box-shadow:0 0 0 0 rgba(184,50,42,0)}}' +
    '.send{background:' + PRIMARY + ';color:#fff}' +
    '.ib svg{width:18px;height:18px}' +
    '.brand{text-align:center;font-size:10.5px;color:#a89686;padding:5px}' +
    '</style>' +
    '<button class="launch" id="launch"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><rect x="9" y="2" width="6" height="11" rx="3"/><path d="M5 10a7 7 0 0014 0M12 17v4"/></svg>Order with AI</button>' +
    '<div class="panel" id="panel">' +
    '<div class="hd"><span class="av">🤖<span class="on"></span></span><div class="who"><b id="rname">Riya</b><small>AI order assistant</small></div>' +
    '<div class="langs" id="langs"></div><button class="x" id="close">×</button></div>' +
    '<div class="stream" id="stream"></div>' +
    '<div class="chips" id="chips"></div>' +
    '<div class="cartbar" id="cartbar"></div>' +
    '<div class="inbar"><input id="inp" autocomplete="off"/>' +
    '<button class="ib mic" id="mic" title="Press to talk"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><rect x="9" y="2" width="6" height="11" rx="3"/><path d="M5 10a7 7 0 0014 0M12 17v4"/></svg></button>' +
    '<button class="ib send" id="send"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M22 2 11 13M22 2l-7 20-4-9-9-4z"/></svg></button></div>' +
    '<div class="brand">⚡ Powered by RestroAI</div>' +
    '</div>';

  var $ = function (id) { return root.getElementById(id); };
  var stream = $("stream");
  function inr(n) { return "₹" + Math.round(n).toLocaleString("en-IN"); }

  function addMsg(who, text) {
    var d = document.createElement("div"); d.className = "msg " + who;
    d.innerHTML = '<span class="mi">' + (who === "bot" ? "🤖" : "🙂") + '</span><div class="bub"></div>';
    d.querySelector(".bub").textContent = text;
    stream.appendChild(d); stream.scrollTop = stream.scrollHeight; return d;
  }
  function typing() {
    var d = document.createElement("div"); d.className = "msg bot";
    d.innerHTML = '<span class="mi">🤖</span><div class="typing"><span></span><span></span><span></span></div>';
    stream.appendChild(d); stream.scrollTop = stream.scrollHeight; return d;
  }
  function speak(text) {
    if (!window.speechSynthesis) return;
    try { var u = new SpeechSynthesisUtterance(text.replace(/[🙏🎉👍🙂🤖✨]/g, "")); u.lang = SRLANG[state.lang]; speechSynthesis.cancel(); speechSynthesis.speak(u); } catch (e) {}
  }
  function renderChips() {
    $("chips").innerHTML = CHIPS[state.lang].map(function (c) { return '<button class="chip">' + c + "</button>"; }).join("");
    Array.prototype.forEach.call($("chips").querySelectorAll(".chip"), function (b) { b.onclick = function () { handle(b.textContent); }; });
  }
  function renderLangs() {
    $("langs").innerHTML = [["en", "EN"], ["hi", "हिं"], ["gu", "ગુ"]].map(function (l) { return '<button data-l="' + l[0] + '" class="' + (state.lang === l[0] ? "on" : "") + '">' + l[1] + "</button>"; }).join("");
    Array.prototype.forEach.call($("langs").querySelectorAll("button"), function (b) { b.onclick = function () { state.lang = b.getAttribute("data-l"); renderLangs(); renderChips(); $("inp").placeholder = PH[state.lang]; addBot(GREET[state.lang]); }; });
  }
  function renderCartBar() {
    var n = state.cart.reduce(function (s, c) { return s + c.qty; }, 0);
    var bar = $("cartbar");
    if (!n) { bar.className = "cartbar"; return; }
    var tot = state._bill ? state._bill.total : 0;
    bar.className = "cartbar show";
    bar.textContent = "🛒 " + n + " item" + (n > 1 ? "s" : "") + " in order · " + inr(tot);
  }
  function addBot(text) { addMsg("bot", text); speak(text); }

  // ---------- conversation (backend-driven, scoped to restaurant R) ----------
  function handle(text) {
    if (!text.trim() || state.busy) return;
    addMsg("user", text); $("inp").value = ""; state.busy = true;
    var tp = typing();
    var slow = setTimeout(function () { tp.querySelector(".typing") && (tp.querySelector(".typing").insertAdjacentHTML("afterend", "")); }, 4000);
    fetch(API + "/api/agent/chat", {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ message: text, lang: state.lang, restaurant: R, cart: state.cart, awaiting: state.ctx.awaiting, pending_combo: state.ctx.pending_combo, pending_boost: state.ctx.pending_boost, pending_price: state.ctx.pending_price, address: state.ctx.address })
    }).then(function (r) { if (!r.ok) throw new Error("http " + r.status); return r.json(); })
      .then(function (d) {
        clearTimeout(slow); tp.remove();
        state.cart = d.cart || []; state._bill = d.bill;
        state.ctx = { awaiting: d.awaiting || null, pending_combo: d.pending_combo || null, pending_boost: d.pending_boost || null, pending_price: d.pending_price || null, address: d.address || state.ctx.address };
        addBot(d.reply);
        renderCartBar();
        state.busy = false;
      }).catch(function () {
        clearTimeout(slow); tp.remove();
        addMsg("bot", state.lang === "hi" ? "कनेक्ट नहीं हो पाया — कृपया दोबारा कोशिश करें।" : state.lang === "gu" ? "કનેક્ટ થઈ શક્યું નહીં — ફરી પ્રયાસ કરો." : "Couldn't reach the kitchen just now — please try again in a moment.");
        state.busy = false;
      });
  }

  // ---------- voice ----------
  // VOICE_ENGINE is set from /api/voice/config: "sarvam" = high-accuracy Indian ASR
  // (record mic -> backend -> Sarvam), else "browser" = built-in Web Speech API.
  var VOICE_ENGINE = "browser";
  var SR = window.SpeechRecognition || window.webkitSpeechRecognition, rec = null;
  var mediaRec = null, chunks = [];
  function nohear() { return state.lang === "hi" ? "माफ़ कीजिए, सुनाई नहीं दिया — फिर से बोलें।" : state.lang === "gu" ? "માફ કરશો, સંભળાયું નહીં — ફરી બોલો." : "Sorry, I didn't catch that — please try again."; }
  function micOff() { state.listening = false; $("mic").className = "ib mic"; }
  function toggleMic() {
    if (state.listening) { stopMic(); return; }
    if (VOICE_ENGINE === "sarvam" && navigator.mediaDevices && window.MediaRecorder) { startRecord(); return; }
    browserMic();
  }
  function stopMic() {
    if (mediaRec && mediaRec.state !== "inactive") { try { mediaRec.stop(); } catch (e) {} return; }
    if (rec) { try { rec.stop(); } catch (e) {} }
    micOff();
  }
  function startRecord() {
    navigator.mediaDevices.getUserMedia({ audio: true }).then(function (stream) {
      chunks = []; mediaRec = new MediaRecorder(stream);
      mediaRec.ondataavailable = function (e) { if (e.data && e.data.size) chunks.push(e.data); };
      mediaRec.onstop = function () {
        stream.getTracks().forEach(function (t) { t.stop(); });
        micOff();
        var blob = new Blob(chunks, { type: "audio/webm" });
        if (blob.size < 1200) { addMsg("bot", nohear()); return; }
        var fr = new FileReader();
        fr.onload = function () { sendVoice(fr.result); };
        fr.readAsDataURL(blob);
      };
      mediaRec.start(); state.listening = true; $("mic").className = "ib mic live";
    }).catch(function () { browserMic(); });  // mic blocked -> fall back to browser engine
  }
  function sendVoice(dataUrl) {
    var tp = typing();
    fetch(API + "/api/voice/transcribe", {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ audio_base64: dataUrl, language: state.lang, restaurant: R })
    }).then(function (r) { if (!r.ok) throw new Error("x"); return r.json(); })
      .then(function (d) { tp.remove(); if (d && d.transcript) { handle(d.transcript); } else { addMsg("bot", nohear()); } })
      .catch(function () { tp.remove(); addMsg("bot", nohear()); });
  }
  function browserMic() {
    if (!SR) { addMsg("bot", "Voice isn't supported in this browser — please type, or try Chrome."); return; }
    rec = new SR(); rec.lang = SRLANG[state.lang]; rec.interimResults = false; rec.maxAlternatives = 1;
    rec.onresult = function (e) { handle(e.results[0][0].transcript); };
    rec.onend = micOff; rec.onerror = micOff;
    try { rec.start(); state.listening = true; $("mic").className = "ib mic live"; } catch (e) {}
  }

  // ---------- open/close ----------
  function openPanel() {
    state.open = true; $("panel").className = "panel open"; $("launch").style.display = "none";
    if (!stream.childElementCount) { renderLangs(); renderChips(); $("inp").placeholder = PH[state.lang]; addBot(GREET[state.lang]); }
    $("inp").focus();
  }
  function closePanel() { state.open = false; $("panel").className = "panel"; $("launch").style.display = "flex"; }

  $("launch").onclick = openPanel;
  $("close").onclick = closePanel;
  $("send").onclick = function () { handle($("inp").value); };
  $("mic").onclick = toggleMic;
  $("inp").addEventListener("keydown", function (e) { if (e.key === "Enter") handle($("inp").value); });

  // pick the voice engine (Sarvam high-accuracy if the backend has a key)
  fetch(API + "/api/voice/config").then(function (r) { return r.json(); }).then(function (d) {
    if (d && d.engine) VOICE_ENGINE = d.engine;
  }).catch(function () {});

  // fetch restaurant name for branding
  fetch(API + "/api/menu?restaurant=" + encodeURIComponent(R)).then(function (r) { return r.json(); }).then(function (d) {
    if (d && d.restaurant && d.restaurant.name) { state.name = d.restaurant.name; $("rname").textContent = "Riya · " + d.restaurant.name; }
  }).catch(function () {});
})();
