/* Landing page: auth modal, plan cards, session-aware navigation. */
(function () {
  "use strict";
  const { t, icon, api, escapeHtml, openModal, toast, errText, handleAuthError, formatNumber, formatPrice } = Chashm;
  const state = Chashm.state;
  let plans = [];
  let currentAuthMode = "login";

  const params = new URLSearchParams(location.search);
  function nextUrl() {
    const n = params.get("next");
    if (n && n.startsWith("/") && !n.startsWith("//")) return n;
    return "/app";
  }

  function year() {
    const y = document.getElementById("year");
    if (y) y.textContent = String(new Date().getFullYear());
  }

  /* ------------------------------------------------------------ navigation */
  function renderNav() {
    const box = document.getElementById("navAuth");
    if (!box) return;
    if (state.user) {
      const admin = state.isAdmin
        ? `<a class="btn btn-sm" href="/admin">${icon("shield")}<span>${escapeHtml(t("nav.admin"))}</span></a>`
        : "";
      box.innerHTML = `${admin}<a class="btn btn-primary btn-sm" href="/app">${icon("sparkles")}<span>${escapeHtml(t("nav.dashboard"))}</span></a>`;
    } else {
      box.innerHTML = `<button type="button" class="btn btn-sm btn-ghost" data-auth-open="login">${escapeHtml(t("nav.login"))}</button>
        <button type="button" class="btn btn-primary btn-sm" data-auth-open="register">${escapeHtml(t("nav.start"))}</button>`;
    }
    // Update hero / CTA buttons for signed-in users
    document.querySelectorAll('[data-auth-open="register"]').forEach((btn) => {
      if (state.user) {
        btn.setAttribute("data-go-app", "1");
      } else {
        btn.removeAttribute("data-go-app");
      }
    });
  }

  async function refreshSession() {
    try {
      const me = await api("/api/me", { redirectOn401: false });
      state.user = me.user;
      state.isAdmin = !!me.isAdmin;
      state.csrf = me.csrfToken || "";
    } catch (e) {
      state.user = null; state.isAdmin = false; state.csrf = "";
    }
    renderNav();
  }

  /* ----------------------------------------------------------------- plans */
  function planUnit(plan) {
    if (Number(plan.price) === 0) return t("pricing.unitFree");
    return Number(plan.duration_days) === 30 ? t("pricing.perMonth") : (Number(plan.duration_days) + " " + t("common.days"));
  }

  function renderPlans() {
    const grid = document.getElementById("plansGrid");
    if (!grid) return;
    if (!plans.length) {
      grid.innerHTML = `<div class="empty" style="grid-column:1/-1">${icon("crown")}${escapeHtml(t("pricing.none"))}</div>`;
      return;
    }
    grid.innerHTML = plans.map((plan) => {
      const lang = state.lang;
      const other = lang === "fa" ? "en" : "fa";
      const features = String(plan["features_" + lang] || plan["features_" + other] || "").split("\n").map((s) => s.trim()).filter(Boolean);
      const featured = plan.id === "plus";
      const price = Number(plan.price) || 0;
      const cta = price > 0 ? t("pricing.choose") : t("pricing.start");
      return `<article class="plan-card${featured ? " featured" : ""}">
        ${featured ? `<span class="plan-ribbon">${escapeHtml(t("pricing.popular"))}</span>` : ""}
        <div class="plan-name">${escapeHtml(lang === "fa" ? plan.name_fa : plan.name_en)}</div>
        <div class="plan-sub">${price > 0 ? escapeHtml((plan.quota ? formatNumber(plan.quota) : "") + " " + t("pricing.quotaUnit") + " · " + planUnit(plan)) : escapeHtml(t("pricing.freeSub"))}</div>
        <div class="plan-price"><span class="num">${escapeHtml(formatNumber(price))}</span><span class="unit">${escapeHtml(t("common.toman"))}${price > 0 ? " · " + escapeHtml(planUnit(plan)) : ""}</span></div>
        <ul class="plan-features">
          ${features.map((f) => `<li>${icon("check")}<span>${escapeHtml(f)}</span></li>`).join("")}
        </ul>
        <button type="button" class="btn ${featured ? "btn-primary" : (price === 0 ? "btn-soft" : "")}" data-plan-buy="${escapeHtml(plan.id)}">
          ${price > 0 ? icon("crown") : icon("sparkles")}<span>${escapeHtml(cta)}</span>
        </button>
      </article>`;
    }).join("");
  }

  async function loadPlans() {
    try {
      const data = await api("/api/plans", { redirectOn401: false });
      plans = data.plans || [];
      renderPlans();
    } catch (e) {
      const grid = document.getElementById("plansGrid");
      if (grid) {
        grid.innerHTML = `<div class="empty" style="grid-column:1/-1">${icon("alert")}<div>${escapeHtml(errText(e))}</div>
          <button type="button" class="btn btn-sm mt-1" data-retry-plans>${escapeHtml(t("common.retry"))}</button></div>`;
      }
    }
  }

  function choosePlan(planId) {
    // Panel is client-only; web landing is download-only.
    try { sessionStorage.setItem("chashm_pending_plan", planId); } catch (e) { /* ignore */ }
    const dl = document.getElementById("download");
    if (dl) dl.scrollIntoView({ behavior: "smooth", block: "start" });
  }

  /* ------------------------------------------------------------------ auth */
  function pwField(id, autocomplete) {
    return `<div class="pw-wrap">
      <input class="input" id="${id}" name="${id}" type="password" autocomplete="${autocomplete}" required>
      <button type="button" class="pw-toggle" data-pw-toggle="${id}" aria-label="${escapeHtml(t("auth.showPw"))}">${icon("eye")}</button>
    </div>`;
  }

  function authFormHtml(mode) {
    const isLogin = mode === "login";
    return `<form id="authForm" novalidate>
      <div class="form-error" id="authError" hidden></div>
      <div class="stack mt-1">
        ${isLogin ? `
          <div class="field">
            <label for="identifier">${escapeHtml(t("auth.identifier"))}</label>
            <input class="input" id="identifier" name="identifier" type="text" autocomplete="username" placeholder="${escapeHtml(t("auth.identifierPh"))}" required>
          </div>
          <div class="field">
            <label for="password">${escapeHtml(t("common.password"))}</label>
            ${pwField("password", "current-password")}
          </div>
          <div class="field" id="totpField" hidden>
            <label for="totpCode">${escapeHtml(t("sec.2faCode"))}</label>
            <input class="input ltr" id="totpCode" name="totpCode" type="text" inputmode="numeric" autocomplete="one-time-code" maxlength="10" placeholder="${escapeHtml(t("sec.2faCodePh"))}">
            <span class="hint">${escapeHtml(t("auth.totpHint"))}</span>
          </div>
          <label class="switch" style="font-weight:600"><input type="checkbox" id="remember" name="remember"><span>${escapeHtml(t("auth.remember"))}</span></label>
        ` : `
          <div class="field">
            <label for="username">${escapeHtml(t("common.username"))}</label>
            <input class="input ltr" id="username" name="username" type="text" autocomplete="username" placeholder="${escapeHtml(t("auth.usernamePh"))}" maxlength="32" required>
          </div>
          <div class="field">
            <label for="email">${escapeHtml(t("common.email"))} <span class="muted">(${escapeHtml(t("common.optional"))})</span></label>
            <input class="input ltr" id="email" name="email" type="email" autocomplete="email" placeholder="${escapeHtml(t("auth.emailPh"))}">
            <span class="hint">${escapeHtml(t("auth.emailOptional"))}</span>
          </div>
          <div class="field">
            <label for="password">${escapeHtml(t("common.password"))}</label>
            ${pwField("password", "new-password")}
            <span class="hint">${escapeHtml(t("auth.pwHint"))}</span>
          </div>
          <div class="field">
            <label for="password2">${escapeHtml(t("auth.passwordPh2"))}</label>
            ${pwField("password2", "new-password")}
          </div>
        `}
        <button type="submit" class="btn btn-primary btn-lg btn-block" id="authSubmit">
          ${icon(isLogin ? "login" : "sparkles")}<span>${escapeHtml(isLogin ? t("auth.loginBtn") : t("auth.registerBtn"))}</span>
        </button>
        <button type="button" class="btn btn-ghost btn-sm btn-block" id="authSwitch">
          ${escapeHtml(isLogin ? t("auth.toRegister") : t("auth.toLogin"))}
        </button>
        ${isLogin ? "" : `<p class="hint center mb-0">${escapeHtml(t("auth.agree"))}</p>`}
      </div>
    </form>`;
  }

  function openAuth(mode) {
    currentAuthMode = mode === "register" ? "register" : "login";
    const m = openModal({
      title: currentAuthMode === "login" ? t("auth.loginTitle") : t("auth.registerTitle"),
      html: `<p class="muted small" style="margin-top:-.6rem">${escapeHtml(currentAuthMode === "login" ? t("auth.loginLead") : t("auth.registerLead"))}</p>
        <div class="tabs" role="tablist">
          <button type="button" data-auth-tab="login" class="${currentAuthMode === "login" ? "active" : ""}">${escapeHtml(t("auth.tabLogin"))}</button>
          <button type="button" data-auth-tab="register" class="${currentAuthMode === "register" ? "active" : ""}">${escapeHtml(t("auth.tabRegister"))}</button>
        </div>
        ${authFormHtml(currentAuthMode)}`,
      onMount: ({ root, close }) => {
        root.querySelectorAll("[data-auth-tab]").forEach((btn) => btn.addEventListener("click", () => { close(); openAuth(btn.getAttribute("data-auth-tab")); }));
        root.querySelectorAll("[data-pw-toggle]").forEach((btn) => btn.addEventListener("click", () => {
          const input = root.querySelector("#" + btn.getAttribute("data-pw-toggle"));
          if (!input) return;
          input.type = input.type === "password" ? "text" : "password";
          btn.classList.toggle("active");
        }));
        const form = root.querySelector("#authForm");
        const errBox = root.querySelector("#authError");
        const submit = root.querySelector("#authSubmit");
        root.querySelector("#authSwitch").addEventListener("click", () => { close(); openAuth(currentAuthMode === "login" ? "register" : "login"); });
        form.addEventListener("submit", async (ev) => {
          ev.preventDefault();
          errBox.hidden = true;
          const modeNow = currentAuthMode;
          let body;
          if (modeNow === "login") {
            const identifier = root.querySelector("#identifier").value.trim();
            const password = root.querySelector("#password").value;
            const totp = (root.querySelector("#totpCode") || {}).value ? root.querySelector("#totpCode").value.trim() : "";
            if (!identifier || !password) { showAuthError(errBox, t("auth.needFields")); return; }
            body = { identifier, password, remember: root.querySelector("#remember").checked };
            if (totp) body.totp = totp;
          } else {
            const username = root.querySelector("#username").value.trim();
            const email = root.querySelector("#email").value.trim();
            const password = root.querySelector("#password").value;
            const password2 = root.querySelector("#password2").value;
            if (!username || !password) { showAuthError(errBox, t("common.required")); return; }
            if (password !== password2) { showAuthError(errBox, t("auth.passwordMismatch")); return; }
            body = { username, password };
            if (email) body.email = email;
          }
          submit.disabled = true;
          const original = submit.innerHTML;
          submit.innerHTML = `<span class="spinner"></span><span>${escapeHtml(t("common.loading"))}</span>`;
          try {
            const res = await api(modeNow === "login" ? "/api/auth/login" : "/api/auth/register", { method: "POST", body, redirectOn401: false });
            state.user = res.user; state.isAdmin = !!res.isAdmin; state.csrf = res.csrfToken || "";
            toast(t(modeNow === "login" ? "auth.loginOk" : "auth.registerOk"), "ok");
            close();
            let pending = "";
            try { pending = sessionStorage.getItem("chashm_pending_plan") || ""; } catch (e) { pending = ""; }
            if (pending) location.href = "/app#plans";
            else location.href = nextUrl();
          } catch (err) {
            if (modeNow === "login" && err && err.code === "totp_required") {
              const tf = root.querySelector("#totpField");
              if (tf) { tf.hidden = false; const inp = root.querySelector("#totpCode"); if (inp) inp.focus(); }
              showAuthError(errBox, errText(err));
            } else {
              showAuthError(errBox, errText(err));
            }
            submit.disabled = false;
            submit.innerHTML = original;
          }
        });
        const first = root.querySelector("input");
        if (first) setTimeout(() => first.focus(), 60);
      },
    });
    return m;
  }

  function showAuthError(box, message) {
    box.textContent = message;
    box.hidden = false;
  }

  /* ------------------------------------------------------------- listeners */
  document.addEventListener("click", (e) => {
    const authBtn = e.target.closest("[data-auth-open]");
    if (authBtn) {
      e.preventDefault();
      const dl = document.getElementById("download");
      if (dl) dl.scrollIntoView({ behavior: "smooth", block: "start" });
      return;
    }
    const buy = e.target.closest("[data-plan-buy]");
    if (buy) { e.preventDefault(); choosePlan(buy.getAttribute("data-plan-buy")); return; }
    if (e.target.closest("[data-retry-plans]")) { loadPlans(); }
  });

  document.addEventListener("chashm:lang", () => { renderNav(); renderPlans(); });

  document.addEventListener("DOMContentLoaded", async () => {
    year();
    const origin = document.getElementById("serverOrigin");
    if (origin) origin.textContent = window.location.origin;
    await refreshSession();
    await loadPlans();
    const hash = (location.hash || "").replace("#", "");
    if (hash === "login" || hash === "register") {
      const dl = document.getElementById("download");
      if (dl) dl.scrollIntoView({ behavior: "smooth", block: "start" });
    }
  });
})();

(async function checkAppUpdate(){
  try{const r=await fetch('/api/app-update',{credentials:'same-origin'}); if(!r.ok) return; const d=await r.json(); const v=(d.latest_version||'').trim(); if(!v) return;
  const dismissed=localStorage.getItem('chashm_dismissed_version')||''; if(dismissed===v && !d.force) return;
  const msg=(document.documentElement.lang==='fa'?(d.message_fa||d.message_en):(d.message_en||d.message_fa))||('Update available: '+v);
  const bar=document.createElement('div'); bar.style.cssText='position:fixed;left:12px;right:12px;bottom:12px;z-index:9999;display:flex;gap:.75rem;align-items:center;justify-content:space-between;padding:14px 16px;border:1px solid rgba(103,240,255,.35);background:rgba(8,16,28,.96);color:#e6f3ff;border-radius:14px;box-shadow:0 10px 30px rgba(0,0,0,.45)';
  bar.innerHTML='<div><strong>Update '+v+'</strong><div style="opacity:.85;font-size:.9rem">'+msg.replace(/</g,'&lt;')+'</div></div>';
  const actions=document.createElement('div'); actions.style.display='flex'; actions.style.gap='.5rem';
  const dl=(function(){const u=(d.url||'').trim(); const ua=navigator.userAgent||''; const isAndroid=/Android/i.test(ua); const isWin=/Windows/i.test(ua); const isLinux=/Linux/i.test(ua)&&!isAndroid; if(u && !/\/releases\/latest\/?$/.test(u)) return u; if(isAndroid) return 'https://github.com/sscodergaming-hue/chashm/releases/latest/download/Chashm-Android.apk'; if(isWin) return 'https://github.com/sscodergaming-hue/chashm/releases/latest/download/Chashm-Windows-x64.zip'; if(isLinux) return 'https://github.com/sscodergaming-hue/chashm#linux-wayland--hyprland--omarchy'; return u||'https://github.com/sscodergaming-hue/chashm/releases/latest'; })();
  if(dl){const a=document.createElement('a'); a.href=dl; a.target='_blank'; a.rel='noopener'; a.textContent=(/Android/i.test(navigator.userAgent)?'دانلود APK':'Download'); a.style.cssText='padding:.5rem .8rem;border-radius:10px;background:#2de38a;color:#001018;text-decoration:none;font-weight:700'; actions.appendChild(a);} 
  const x=document.createElement('button'); x.textContent='Later'; x.style.cssText='padding:.5rem .8rem;border-radius:10px;background:#132033;color:#e6f3ff;border:1px solid rgba(103,240,255,.25)'; x.onclick=()=>{localStorage.setItem('chashm_dismissed_version',v); bar.remove();}; actions.appendChild(x);
  bar.appendChild(actions); document.body.appendChild(bar);}catch(e){}
})();
