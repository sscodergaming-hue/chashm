/* Chashm user dashboard: quota, lens workspace (streaming + images), plans,
   card-to-card payment flow with receipt upload, security & sessions. */
(function () {
  "use strict";
  const C = Chashm;
  const { t, icon, api, escapeHtml: esc, toast, openModal, closeModal, confirmDialog, copyText,
    formatNumber, fmtDateTime, fmtDate, fmtRelative, statusBadge, errText, markdown, todayIso, planName } = C;
  const state = C.state;

  const LANGS = [
    ["fa", "Persian", "فارسی"], ["en", "English", "English"], ["ar", "Arabic", "العربية"], ["tr", "Turkish", "Türkçe"],
    ["ru", "Russian", "Русский"], ["zh", "Chinese (Simplified)", "简体中文"], ["ja", "Japanese", "日本語"], ["ko", "Korean", "한국어"],
    ["es", "Spanish", "Español"], ["fr", "French", "Français"], ["de", "German", "Deutsch"], ["it", "Italian", "Italiano"],
    ["pt", "Portuguese", "Português"], ["hi", "Hindi", "हिन्दी"], ["id", "Indonesian", "Bahasa Indonesia"], ["nl", "Dutch", "Nederlands"],
    ["uk", "Ukrainian", "Українська"], ["he", "Hebrew", "עברית"], ["ur", "Urdu", "اردو"], ["vi", "Vietnamese", "Tiếng Việt"],
    ["pl", "Polish", "Polski"], ["sv", "Swedish", "Svenska"], ["da", "Danish", "Dansk"], ["no", "Norwegian", "Norsk"],
    ["fi", "Finnish", "Suomi"], ["cs", "Czech", "Čeština"], ["sk", "Slovak", "Slovenčina"], ["ro", "Romanian", "Română"],
    ["hu", "Hungarian", "Magyar"], ["el", "Greek", "Ελληνικά"], ["bg", "Bulgarian", "Български"], ["hr", "Croatian", "Hrvatski"],
    ["sr", "Serbian", "Српски"], ["ca", "Catalan", "Català"], ["bn", "Bengali", "বাংলা"], ["th", "Thai", "ไทย"],
    ["ms", "Malay", "Bahasa Melayu"], ["fil", "Filipino", "Filipino"], ["sw", "Swahili", "Kiswahili"], ["az", "Azerbaijani", "Azərbaycanca"],
    ["ckb", "Kurdish (Sorani)", "کوردی"], ["ps", "Pashto", "پښتو"],
  ];
  const PAGE_META = {
    dashboard: ["app.top.dashboard", "app.top.dashboardSub"],
    lens: ["app.top.lens", "app.top.lensSub"],
    plans: ["app.top.plans", "app.top.plansSub"],
    payments: ["app.top.payments", "app.top.paymentsSub"],
    security: ["app.top.security", "app.top.securitySub"],
  };

  const app = {
    page: "dashboard",
    plans: [],
    plansLoaded: false,
    paymentInfo: null,
    payments: [],
    paymentsLoaded: false,
    sessions: [],
  };

  /* ====================================================================== chrome */
  function quota() {
    return (state.user && state.quota) || app.quota || null;
  }
  function refreshMe() {
    return api("/api/me", { redirectOn401: false }).then((me) => {
      state.user = me.user; state.isAdmin = !!me.isAdmin; state.csrf = me.csrfToken || "";
      app.quota = me.quota;
      renderChrome();
      renderQuotaWidgets();
      renderPlansHeader();
      renderDashboard();
      return me;
    }).catch(() => null);
  }

  function renderChrome() {
    const u = state.user;
    if (!u) return;
    const av = document.getElementById("sideAvatar");
    if (av) av.textContent = (u.username || "?").slice(0, 1).toUpperCase();
    const nm = document.getElementById("sideName");
    if (nm) nm.textContent = u.username;
    const q = quota();
    const sp = document.getElementById("sidePlan");
    if (sp) sp.textContent = t("lens.plan", { plan: planName(q ? q.plan_id : u.plan) });
    const admin = !!state.isAdmin;
    ["sidebarAdmin", "topAdmin"].forEach((id) => { const el = document.getElementById(id); if (el) el.hidden = !admin; });
  }

  function updateNavCount() {
    const n = app.payments.filter((p) => p.status === "pending_receipt" || p.status === "pending_review").length;
    const el = document.getElementById("navPayCount");
    if (el) { el.textContent = String(n); el.hidden = n === 0; }
  }

  function setTopbar(page) {
    const meta = PAGE_META[page] || PAGE_META.dashboard;
    const title = document.getElementById("topTitle");
    const sub = document.getElementById("topSub");
    if (title) title.textContent = t(meta[0]);
    if (sub) sub.textContent = t(meta[1]);
  }

  function showPage(name, opts) {
    if (!PAGE_META[name]) name = "dashboard";
    app.page = name;
    document.querySelectorAll(".page").forEach((el) => el.classList.toggle("active", el.id === "page-" + name));
    document.querySelectorAll("[data-page]").forEach((el) => el.classList.toggle("active", el.getAttribute("data-page") === name));
    setTopbar(name);
    if (!opts || opts.hash !== false) {
      try { history.replaceState(null, "", "#" + name); } catch (e) { /* ignore */ }
    }
    window.scrollTo({ top: 0, behavior: "auto" });
    if (name === "dashboard") { loadPayments(); renderDashboard(); }
    else if (name === "lens") { renderLens(); renderQuotaWidgets(); }
    else if (name === "plans") { ensurePlans(); loadPayments(); renderPlans(); }
    else if (name === "payments") { loadPayments(); }
    else if (name === "security") { renderProfile(); render2FA(); loadSessions(); loadUsage(); loadTickets(); }
  }

  /* ====================================================================== quota widgets */
  function quotaRingHtml(q, size) {
    const limit = Number(q.quota_limit) || 0;
    const used = Number(q.quota_used) || 0;
    const remaining = Number(q.quota_remaining) || 0;
    const pct = limit > 0 ? Math.min(100, Math.round((used / limit) * 100)) : 100;
    return `<div class="quota-ring" style="--p:${pct};${size ? "--size:" + size + "px" : ""}" role="img" aria-label="${esc(t("dash.remaining"))}: ${esc(formatNumber(remaining))}">
      <div><div class="big">${esc(formatNumber(remaining))}</div><div class="tiny">${esc(t("dash.ringOf", { n: formatNumber(limit) }))}</div></div>
    </div>`;
  }

  function renderQuotaWidgets() {
    const q = quota();
    if (!q) return;
    const remaining = Number(q.quota_remaining) || 0;
    const badge = document.getElementById("lensQuotaBadge");
    if (badge) badge.textContent = t("lens.quotaLeft", { n: formatNumber(remaining) });
    const hint = document.getElementById("lensQuotaHint");
    if (hint) hint.textContent = `${t("dash.remaining")}: ${formatNumber(remaining)} / ${formatNumber(q.quota_limit)}`;
    const sub = document.getElementById("lensHeadSub");
    if (sub) sub.textContent = t("lens.plan", { plan: planName(q.plan_id) });
    const card = document.getElementById("lensQuotaCard");
    if (card) {
      const low = q.quota_limit > 0 && remaining / q.quota_limit <= 0.15;
      const pct = q.quota_limit > 0 ? Math.min(100, Math.round((q.quota_used / q.quota_limit) * 100)) : 100;
      card.innerHTML = `<div class="card-title">${icon("zap")}<span>${esc(t("dash.quotaTitle"))}</span></div>
        <div class="row between" style="margin-bottom:.5rem"><span class="badge badge-brand">${esc(planName(q.plan_id))}</span><span class="small muted">${esc(formatNumber(q.quota_used))} / ${esc(formatNumber(q.quota_limit))} ${esc(t("dash.usedOf"))}</span></div>
        <div class="limit-bar${low ? " low" : ""}"><i style="width:${Math.max(2, pct)}%"></i></div>
        <div class="kv mt-2">
          <div class="kv-row"><span class="k">${esc(t("dash.remaining"))}</span><span class="v">${esc(formatNumber(remaining))} ${esc(t("dash.searchLeft"))}</span></div>
          <div class="kv-row"><span class="k">${esc(q.paid ? t("dash.expires") : t("dash.periodEnd"))}</span><span class="v">${esc(fmtDate(q.paid ? q.plan_expires_at : q.period_end))}</span></div>
        </div>
        ${low ? `<div class="alert alert-warn mt-2" style="padding:.6rem .75rem;font-size:.8rem">${icon("alert")}<span>${esc(remaining === 0 ? t("dash.zeroQuota") : t("dash.lowQuota"))}</span></div>` : ""}
        <button type="button" class="btn btn-soft btn-sm btn-block mt-2" data-goto="plans">${icon("crown")}<span>${esc(t("dash.upgrade"))}</span></button>`;
    }
    if (app.page === "dashboard") renderDashboard();
  }

  function renderDashboard() {
    const u = state.user;
    const q = quota();
    if (!u || !q) return;
    const hello = document.getElementById("dashHello");
    if (hello) hello.textContent = t("dash.hello", { name: u.username });
    const hero = document.getElementById("dashHero");
    if (!hero) return;
    const limit = Number(q.quota_limit) || 0, used = Number(q.quota_used) || 0, remaining = Number(q.quota_remaining) || 0;
    const low = limit > 0 && remaining / limit <= 0.15;
    const pct = limit > 0 ? Math.min(100, Math.round((used / limit) * 100)) : 100;
    const periodEnd = q.paid ? q.plan_expires_at : q.period_end;
    hero.innerHTML = `<div class="hero-card">
      <div class="quota-ring-wrap">
        ${quotaRingHtml(q, 138)}
        <div class="grow" style="min-width:220px">
          <span class="badge badge-brand">${icon("crown")}<span>${esc(t("dash.plan"))}: ${esc(planName(q.plan_id))}</span></span>
          <h3 style="margin-top:.6rem">${esc(t("dash.quotaTitle"))}</h3>
          <div class="row between small" style="margin-bottom:.35rem"><span class="muted">${esc(formatNumber(used))} ${esc(t("dash.usedOf"))} ${esc(t("dash.ringOf", { n: formatNumber(limit) }))}</span><span class="strong">${esc(formatNumber(remaining))} ${esc(t("dash.searchLeft"))}</span></div>
          <div class="limit-bar${low ? " low" : ""}"><i style="width:${Math.max(2, pct)}%"></i></div>
          <div class="row small muted" style="margin-top:.55rem;gap:1rem">
            <span>${icon("clock")} ${esc(q.paid ? t("dash.expires") : t("dash.periodEnd"))}: <span class="strong">${esc(fmtDate(periodEnd))}</span></span>
            <span>${icon("calendar")} ${esc(t("dash.periodLabel"))}: ${esc(t("pricing.per" + (q.period === "week" ? "Week" : "Month")))}</span>
          </div>
          ${low ? `<div class="alert alert-warn mt-2" style="padding:.65rem .85rem">${icon("alert")}<span>${esc(remaining === 0 ? t("dash.zeroQuota") : t("dash.lowQuota"))}</span></div>` : ""}
          <div class="row mt-2">
            <button type="button" class="btn btn-primary btn-sm" data-goto="lens">${icon("sparkles")}<span>${esc(t("dash.newSearch"))}</span></button>
            ${q.paid ? `<button type="button" class="btn btn-sm" data-goto="plans">${icon("refresh")}<span>${esc(t("dash.renew"))}</span></button>` : `<button type="button" class="btn btn-sm" data-goto="plans">${icon("crown")}<span>${esc(t("dash.upgrade"))}</span></button>`}
            <button type="button" class="btn btn-sm btn-ghost" data-goto="payments">${icon("receipt")}<span>${esc(t("dash.manage"))}</span></button>
          </div>
        </div>
      </div>
    </div>`;
    renderDashboardPayments();
  }

  function renderDashboardPayments() {
    const box = document.getElementById("dashPayments");
    if (!box) return;
    if (!app.paymentsLoaded) return;
    if (!app.payments.length) {
      box.innerHTML = `<div class="empty">${icon("receipt")}<div>${esc(t("dash.noPayments"))}</div>
        <button type="button" class="btn btn-soft btn-sm mt-1" data-goto="plans">${icon("crown")}<span>${esc(t("dash.upgrade"))}</span></button></div>`;
      return;
    }
    box.innerHTML = `<div class="list-plain">${app.payments.slice(0, 4).map((p) => `
      <div class="list-row" style="cursor:pointer" data-payment-open="${p.id}">
        <span class="l-icon">${icon("receipt")}</span>
        <div class="grow">
          <div class="l-title">${esc(planName(p.plan_id))} <span class="muted small">· ${esc(formatNumber(p.amount))} ${esc(t("common.toman"))}</span></div>
          <div class="l-sub"><span class="latin">${esc(p.ref_code)}</span> · ${esc(fmtRelative(p.created_at))}</div>
        </div>
        ${statusBadge(p.status)}
      </div>`).join("")}</div>`;
  }

  /* ====================================================================== payments data */
  async function loadPayments(silent) {
    try {
      const data = await api("/api/payments", { redirectOn401: false });
      app.payments = data.payments || [];
      app.paymentInfo = data.payment_info || null;
      app.paymentsLoaded = true;
      updateNavCount();
      renderDashboardPayments();
      renderPlans();
      renderPaymentsList();
    } catch (err) {
      if (!silent && err.status !== 401) {
        const box = document.getElementById("paymentsList");
        if (box && app.page === "payments") box.innerHTML = errorBlock(errText(err), "retry-payments");
      }
    }
  }

  function errorBlock(msg, action) {
    return `<div class="empty">${icon("alert")}<div>${esc(msg)}</div>${action ? `<button type="button" class="btn btn-sm mt-1" data-${action}>${esc(t("common.retry"))}</button>` : ""}</div>`;
  }

  function ordersTable(list, limit) {
    if (!list.length) return `<div class="empty">${icon("receipt")}<div>${esc(t("pay.noPayments"))}</div></div>`;
    const rows = list.slice(0, limit || 100).map((p) => `<tr class="clickable" data-payment-open="${p.id}">
        <td><span class="strong">${esc(planName(p.plan_id))}</span><div class="muted small">${esc(fmtDateTime(p.created_at))}</div></td>
        <td class="nowrap">${esc(formatNumber(p.amount))} <span class="muted small">${esc(t("common.toman"))}</span></td>
        <td class="latin small">${esc(p.ref_code)}</td>
        <td>${statusBadge(p.status)}</td>
        <td class="latin small">${esc(p.transfer_date || "—")}</td>
        <td><button type="button" class="btn btn-sm btn-soft" data-payment-open="${p.id}">${icon("external")}<span>${esc(t("common.view"))}</span></button></td>
      </tr>`).join("");
    return `<div class="table-scroll"><table class="pay-table">
      <thead><tr><th>${esc(t("common.plan"))}</th><th>${esc(t("common.amount"))}</th><th>${esc(t("pay.refCode"))}</th><th>${esc(t("common.status"))}</th><th>${esc(t("pay.transferDateLabel"))}</th><th></th></tr></thead>
      <tbody>${rows}</tbody></table></div>`;
  }

  function renderOrders() {
    const box = document.getElementById("plansOrders");
    if (box) box.innerHTML = app.paymentsLoaded ? ordersTable(app.payments, 6) : `<div class="loading-block"><span class="spinner"></span></div>`;
  }

  function renderPaymentsList() {
    const box = document.getElementById("paymentsList");
    if (!box || !app.paymentsLoaded) return;
    box.innerHTML = ordersTable(app.payments, 100);
  }

  /* ====================================================================== plans */
  async function ensurePlans() {
    if (app.plansLoaded) return;
    try {
      const data = await api("/api/plans", { redirectOn401: false });
      app.plans = data.plans || [];
      app.plansLoaded = true;
    } catch (err) {
      const grid = document.getElementById("appPlansGrid");
      if (grid) grid.innerHTML = errorBlock(errText(err), "retry-plans");
      return;
    }
    renderPlans();
  }

  function renderPlansHeader() {
    const el = document.getElementById("plansCurrent");
    const q = quota();
    if (el && q) el.innerHTML = `${icon("crown")}<span>${esc(t("plans.current"))}: ${esc(planName(q.plan_id))}</span>`;
  }

  function renderPlans() {
    const grid = document.getElementById("appPlansGrid");
    if (!grid || !app.plansLoaded) return;
    renderPlansHeader();
    const alertBox = document.getElementById("plansAlert");
    if (alertBox) {
      alertBox.innerHTML = (app.paymentInfo && !app.paymentInfo.configured)
        ? `<div class="alert alert-warn mb-0" style="margin-bottom:1rem">${icon("alert")}<span>${esc(t("plans.notConfigured"))}</span></div>` : "";
    }
    const q = quota() || { plan_id: "free", paid: false };
    grid.innerHTML = app.plans.map((plan) => {
      const lang = state.lang, other = lang === "fa" ? "en" : "fa";
      const features = String(plan["features_" + lang] || plan["features_" + other] || "").split("\n").map((s) => s.trim()).filter(Boolean);
      const featured = plan.id === "plus";
      const price = Number(plan.price) || 0;
      const isCurrent = q.plan_id === plan.id;
      const canBuy = price > 0 && Number(plan.duration_days) > 0 && plan.active;
      let btn;
      if (price <= 0) {
        btn = `<button type="button" class="btn btn-soft" disabled>${icon("check")}<span>${esc(isCurrent ? t("plans.freeNow") : t("plans.start"))}</span></button>`;
      } else if (isCurrent && q.paid) {
        btn = `<button type="button" class="btn" data-buy-plan="${esc(plan.id)}">${icon("refresh")}<span>${esc(t("plans.renew"))}</span></button>`;
      } else if (canBuy) {
        btn = `<button type="button" class="btn ${featured ? "btn-primary" : ""}" data-buy-plan="${esc(plan.id)}">${icon("crown")}<span>${esc(t("plans.choose"))}</span></button>`;
      } else {
        btn = `<button type="button" class="btn" disabled>${esc(t("plans.unavailable"))}</button>`;
      }
      return `<article class="plan-card${featured ? " featured" : ""}">
        ${featured ? `<span class="plan-ribbon">${esc(t("pricing.popular"))}</span>` : ""}
        ${isCurrent ? `<span class="badge badge-brand" style="position:absolute;top:1rem;inset-inline-end:1rem">${icon("check")}${esc(t("plans.freeNow"))}</span>` : ""}
        <div class="plan-name">${esc(lang === "fa" ? plan.name_fa : plan.name_en)}</div>
        <div class="plan-sub">${price > 0 ? esc(formatNumber(plan.quota) + " " + t("pricing.quotaUnit") + " · " + (plan.period === "week" ? t("pricing.perWeek") : t("pricing.perMonth"))) : esc(t("pricing.freeSub"))}</div>
        <div class="plan-price"><span class="num">${esc(formatNumber(price))}</span><span class="unit">${esc(t("common.toman"))}${price > 0 ? " · " + esc(t("pricing.per" + (plan.period === "week" ? "Week" : "Month"))) : ""}</span></div>
        <ul class="plan-features">${features.map((f) => `<li>${icon("check")}<span>${esc(f)}</span></li>`).join("")}</ul>
        ${btn}
      </article>`;
    }).join("");
    renderOrders();
  }

  async function startPurchase(planId, planLabel) {
    const plan = app.plans.find((p) => p.id === planId);
    const label = plan ? (state.lang === "fa" ? plan.name_fa : plan.name_en) : planId;
    const amount = plan ? formatNumber(plan.price) : "";
    const ok = await confirmDialog({
      title: t("plans.confirmTitle"),
      body: t("plans.confirmBody", { plan: label, amount }),
      confirmText: t("plans.confirmBtn"),
    });
    if (!ok) return;
    try {
      const created = await api("/api/payments", { method: "POST", body: { plan_id: planId } });
      toast(t("plans.created"), "ok");
      await loadPayments(true);
      openPaymentModal(created.id);
    } catch (err) {
      if (err.code === "payment_not_configured") { toast(t("plans.notConfigured"), "err"); loadPayments(true); }
      else toast(errText(err), "err");
    }
  }

  /* ====================================================================== payment modal */
  function formatCard(value) {
    const digits = String(value || "").replace(/\D/g, "");
    return digits.replace(/(.{4})/g, "$1 ").trim() || "—";
  }

  function openPaymentModal(pid) {
    let current = null;
    let pollTimer = null;
    let modalRef = null;

    function afterPaymentChange(fresh, silent) {
      const idx = app.payments.findIndex((p) => p.id === fresh.id);
      if (idx >= 0) app.payments[idx] = fresh; else app.payments.unshift(fresh);
      updateNavCount();
      renderOrders();
      renderPaymentsList();
      renderDashboardPayments();
      refreshMe().then((me) => { if (me) { renderDashboard(); if (app.page === "lens") renderLens(); } });
      if (fresh.status === "approved" && !silent) toast(t("pay.approvedTitle"), "ok");
    }

    function ensurePoll() {
      if (pollTimer) return;
      pollTimer = setInterval(async () => {
        if (!modalRef || !modalRef.backdrop.isConnected) { clearInterval(pollTimer); pollTimer = null; return; }
        if (!current || current.status !== "pending_review") return;
        try {
          const fresh = await api("/api/payments/" + pid, { redirectOn401: false });
          if (!modalRef.backdrop.isConnected) return;
          if (fresh.status !== current.status || fresh.updated_at !== current.updated_at) {
            repaint(fresh);
            afterPaymentChange(fresh, true);
          }
        } catch (e) { /* keep the modal as is */ }
      }, 9000);
    }

    function repaint(fresh) {
      current = fresh;
      if (!modalRef || !modalRef.backdrop.isConnected) return;
      renderPaymentModal(modalRef, fresh, {
        onUpdated: (f) => { repaint(f); afterPaymentChange(f); },
        onCancel: async () => {
          const ok = await confirmDialog({ title: t("pay.cancel"), body: t("pay.cancelConfirm"), confirmText: t("pay.cancel"), danger: true });
          if (!ok) return;
          try {
            const fresh2 = await api("/api/payments/" + pid + "/cancel", { method: "POST" });
            toast(t("pay.cancelledToast"), "ok");
            repaint(fresh2);
            afterPaymentChange(fresh2);
          } catch (err) { toast(errText(err), "err"); }
        },
        onRefresh: () => fetchFresh(false),
      });
      ensurePoll();
    }

    async function fetchFresh(silent) {
      try {
        const fresh = await api("/api/payments/" + pid, { redirectOn401: false });
        if (!modalRef || !modalRef.backdrop.isConnected) return;
        repaint(fresh);
      } catch (err) {
        if (modalRef && modalRef.backdrop.isConnected) {
          modalRef.body.innerHTML = errorBlock(errText(err), "");
          modalRef.body.insertAdjacentHTML("beforeend", `<div class="center"><button type="button" class="btn btn-sm" data-pay-retry>${esc(t("common.retry"))}</button></div>`);
          const b = modalRef.body.querySelector("[data-pay-retry]");
          if (b) b.addEventListener("click", () => { modalRef.body.innerHTML = `<div class="loading-block"><span class="spinner lg"></span></div>`; fetchFresh(false); });
        }
      }
    }

    modalRef = openModal({
      title: t("pay.details"),
      html: `<div class="loading-block"><span class="spinner lg"></span><span>${esc(t("common.loading"))}</span></div>`,
      footer: false,
      wide: true,
    });
    modalRef.backdrop.addEventListener("click", (e) => { if (e.target.closest("[data-close-modal]")) closeModal(modalRef.backdrop); });
    fetchFresh(false);
  }

  function timelineHtml(p) {
    const events = (p.events || []).map((e) => {
      const rejected = e.status === "rejected";
      const note = (e.actor_role === "admin" && e.note && !["pending_receipt", "pending_review", "cancelled"].includes(e.status)) ? e.note : "";
      return `<div class="status-step${rejected ? " rejected" : ""}">
        <div class="st-title">${esc(t("pay.event." + e.status))}</div>
        <div class="st-meta">${esc(e.actor_role === "admin" ? t("pay.byAdmin") : t("pay.byUser"))} · ${esc(fmtDateTime(e.created_at))}</div>
        ${note ? `<div class="st-note">${esc(note)}</div>` : ""}
      </div>`;
    }).join("");
    return `<div class="card card-pad-sm" style="background:var(--surface-2)">
      <div class="card-title" style="margin-bottom:.9rem">${icon("clock")}<span>${esc(t("pay.timeline"))}</span></div>
      ${events || `<div class="muted small">${esc(t("common.none"))}</div>`}
    </div>`;
  }

  function receiptFormHtml(p) {
    return `<div class="form-error" id="receiptError" hidden></div>
      <div class="field">
        <label>${esc(t("pay.receiptLabel"))}</label>
        <div class="upload-zone" id="receiptZone" tabindex="0" role="button">
          ${icon("upload")}
          <span class="strong">${esc(t("pay.uploadHint"))}</span>
          <span class="hint">${esc(t("pay.uploadTypes"))}</span>
        </div>
        <input type="file" id="receiptFile" accept="image/jpeg,image/png,image/webp" hidden>
        <div class="upload-preview" id="receiptPreview" hidden>
          <img id="receiptImg" alt="">
          <button type="button" class="btn btn-sm btn-danger remove" id="receiptRemove">${icon("trash")}<span>${esc(t("common.delete"))}</span></button>
        </div>
      </div>
      <div class="form-grid">
        <div class="field">
          <label for="transferDate">${esc(t("pay.transferDate"))}</label>
          <input type="date" id="transferDate" class="input ltr" value="${esc(todayIso())}" required>
        </div>
        <div class="field">
          <label for="trackingCode">${esc(t("pay.tracking"))}</label>
          <input type="text" id="trackingCode" class="input ltr" maxlength="80" placeholder="${esc(t("pay.trackingPh"))}" autocomplete="off">
        </div>
      </div>
      <div class="field">
        <label for="userNote">${esc(t("pay.note"))}</label>
        <textarea id="userNote" class="textarea" rows="2" maxlength="500" style="min-height:72px" placeholder="${esc(t("pay.notePh"))}"></textarea>
      </div>
      <button type="submit" class="btn btn-primary btn-lg btn-block" id="receiptSubmit">${icon("upload")}<span>${esc(t("pay.submit"))}</span></button>`;
  }

  function renderPaymentModal(m, p, handlers) {
    const title = m.backdrop.querySelector(".modal-head h3");
    if (title) title.textContent = t("pay.orderNo", { id: p.id });
    const lang = state.lang;
    const card = p.card || {};
    const note = card["payment_note_" + lang] || card["payment_note_fa"] || card["payment_note_en"] || "";
    const transferDay = p.transfer_date || "";
    const canEdit = p.status === "pending_receipt" || p.status === "rejected";
    const planLabel = (app.plans.find((pl) => pl.id === p.plan_id) || {})["name_" + lang] || planName(p.plan_id);
    const submittedHtml = `
      <div class="kv">
        <div class="kv-row"><span class="k">${esc(t("pay.transferDateLabel"))}</span><span class="v latin">${esc(transferDay || "—")}</span></div>
        <div class="kv-row"><span class="k">${esc(t("pay.trackingLabel"))}</span><span class="v latin">${esc(p.tracking_code || "—")}</span></div>
        ${p.user_note ? `<div class="kv-row top"><span class="k">${esc(t("pay.userNote"))}</span><span class="v" style="font-weight:500">${esc(p.user_note)}</span></div>` : ""}
      </div>
      ${p.has_receipt ? `<a class="btn btn-sm btn-soft btn-block mt-2" href="/api/payments/${p.id}/receipt" target="_blank" rel="noopener">${icon("image")}<span>${esc(t("pay.viewReceipt"))}</span></a>` : ""}`;

    let left = "";
    if (p.status === "pending_receipt" || p.status === "rejected") {
      left = `
        ${p.status === "rejected" ? `<div class="alert alert-danger">${icon("x")}<div><strong>${esc(t("pay.rejectedTitle"))}</strong><div>${esc(p.admin_note || t("pay.rejectedBody"))}</div></div></div>` : ""}
        <div class="card-transfer">
          <div class="ct-bank">${icon("bank")}<span>${esc(card.bank_name || "—")}</span></div>
          <div class="ct-number"><span>${esc(formatCard(card.card_number))}</span>
            <button type="button" class="copy-btn" data-copy="${esc(String(card.card_number || "").replace(/\s/g, ""))}" data-copy-msg="pay.cardCopied">${icon("copy")}<span>${esc(t("common.copy"))}</span></button>
          </div>
          <div class="ct-holder">${esc(t("pay.holder"))}: <strong>${esc(card.card_holder || "—")}</strong></div>
          <hr class="divider" style="margin:.8rem 0">
          <div class="row between">
            <div><div class="small muted">${esc(t("pay.payable"))}</div><div class="strong" style="font-size:1.15rem">${esc(formatNumber(p.amount))} <span class="small muted" style="font-weight:500">${esc(t("common.toman"))}</span></div></div>
            <button type="button" class="copy-btn" data-copy="${esc(String(p.amount))}" data-copy-msg="pay.amountCopied">${icon("copy")}<span>${esc(t("common.copy"))}</span></button>
          </div>
        </div>
        ${note ? `<div class="alert alert-info">${icon("info")}<div>${esc(note)}</div></div>` : ""}
        <div class="card card-pad-sm">
          <div class="card-title" style="margin-bottom:.8rem">${icon("upload")}<span>${esc(p.status === "rejected" ? t("pay.resubmit") : t("pay.uploadTitle"))}</span></div>
          <form id="receiptForm" class="stack" novalidate>${receiptFormHtml(p)}</form>
        </div>`;
    } else if (p.status === "pending_review") {
      left = `<div class="alert alert-info">${icon("clock")}<div><strong>${esc(t("pay.waitingTitle"))}</strong><div>${esc(t("pay.waitingBody", { plan: planLabel }))}</div></div></div>
        <div class="card card-pad-sm"><div class="card-title" style="margin-bottom:.6rem">${icon("receipt")}<span>${esc(t("pay.receiptLabel"))}</span></div>${submittedHtml}
          <button type="button" class="btn btn-soft btn-block mt-2" id="payRefreshBtn">${icon("refresh")}<span>${esc(t("pay.refresh"))}</span></button>
        </div>`;
    } else if (p.status === "approved") {
      left = `<div class="alert alert-info" style="background:var(--ok-bg);border-color:var(--border-strong)">${icon("check")}<div><strong>${esc(t("pay.approvedTitle"))}</strong><div>${esc(t("pay.approvedBody", { plan: planLabel }))}</div></div></div>
        <div class="card card-pad-sm"><div class="card-title" style="margin-bottom:.6rem">${icon("receipt")}<span>${esc(t("pay.receiptLabel"))}</span></div>${submittedHtml}</div>`;
    } else if (p.status === "cancelled") {
      left = `<div class="alert">${icon("ban")}<div><strong>${esc(t("pay.cancelledTitle"))}</strong><div>${esc(t("pay.cancelledBody"))}</div></div></div>`;
    }

    const right = `
      <div class="order-card">
        <span class="plan-ico">${icon("crown")}</span>
        <div class="grow">
          <div class="row between"><span class="strong">${esc(planLabel)}</span>${statusBadge(p.status)}</div>
          <div class="small muted" style="margin-top:.15rem">${esc(formatNumber(p.amount))} ${esc(t("common.toman"))} · <span class="latin">${esc(p.ref_code)}</span></div>
        </div>
      </div>
      ${timelineHtml(p)}
      <div class="kv small" style="padding:0 .2rem">
        <div class="kv-row"><span class="k">${esc(t("pay.createdAt"))}</span><span class="v">${esc(fmtDateTime(p.created_at))}</span></div>
        <div class="kv-row"><span class="k">${esc(t("pay.updated"))}</span><span class="v">${esc(fmtDateTime(p.updated_at))}</span></div>
      </div>
      ${p.status === "approved" ? `<button type="button" class="btn btn-primary btn-block" data-goto-lens>${icon("sparkles")}<span>${esc(t("dash.newSearch"))}</span></button>` : ""}`;

    const footer = `<div class="modal-foot">
        <button type="button" class="btn btn-ghost" data-close-modal>${esc(t("common.close"))}</button>
        ${(p.status === "pending_receipt" || p.status === "rejected") ? `<button type="button" class="btn btn-danger" id="payCancelBtn">${icon("trash")}<span>${esc(t("pay.cancel"))}</span></button>` : ""}
      </div>`;

    m.body.innerHTML = `<div class="pay-detail-grid">
        <div class="stack">${left}</div>
        <div class="stack">${right}</div>
      </div>${footer}`;

    m.body.querySelectorAll("[data-close-modal]").forEach((b) => b.addEventListener("click", () => closeModal(m.backdrop)));
    const gotoLens = m.body.querySelector("[data-goto-lens]");
    if (gotoLens) gotoLens.addEventListener("click", () => { closeModal(m.backdrop); showPage("lens"); });
    const refreshBtn = m.body.querySelector("#payRefreshBtn");
    if (refreshBtn) refreshBtn.addEventListener("click", () => handlers.onRefresh());
    const cancelBtn = m.body.querySelector("#payCancelBtn");
    if (cancelBtn) cancelBtn.addEventListener("click", () => handlers.onCancel());

    const form = m.body.querySelector("#receiptForm");
    if (form) bindReceiptForm(m, form, p, handlers.onUpdated);
  }

  function bindReceiptForm(m, form, p, onUpdated) {
    const zone = form.querySelector("#receiptZone");
    const fileInput = form.querySelector("#receiptFile");
    const preview = form.querySelector("#receiptPreview");
    const img = form.querySelector("#receiptImg");
    const removeBtn = form.querySelector("#receiptRemove");
    const errBox = form.querySelector("#receiptError");
    const submit = form.querySelector("#receiptSubmit");
    let selectedFile = null;
    let objectUrl = null;

    function showErr(msg) { errBox.textContent = msg; errBox.hidden = false; errBox.scrollIntoView({ block: "nearest", behavior: "smooth" }); }
    function clearErr() { errBox.hidden = true; }
    function setFile(file) {
      clearErr();
      if (!file) return;
      if (!/^image\/(jpeg|png|webp)$/i.test(file.type || "") && !/\.(jpe?g|png|webp)$/i.test(file.name || "")) { showErr(t("lens.badType")); return; }
      if (file.size > 8 * 1024 * 1024) { showErr(t("pay.err.receipt_too_large")); return; }
      selectedFile = file;
      if (objectUrl) URL.revokeObjectURL(objectUrl);
      objectUrl = URL.createObjectURL(file);
      img.src = objectUrl;
      preview.hidden = false;
      zone.hidden = true;
    }
    function resetFile() {
      selectedFile = null;
      if (objectUrl) { URL.revokeObjectURL(objectUrl); objectUrl = null; }
      preview.hidden = true; zone.hidden = false; fileInput.value = "";
    }
    zone.addEventListener("click", () => fileInput.click());
    zone.addEventListener("keydown", (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); fileInput.click(); } });
    fileInput.addEventListener("change", () => { if (fileInput.files && fileInput.files[0]) setFile(fileInput.files[0]); });
    removeBtn.addEventListener("click", resetFile);
    ["dragenter", "dragover"].forEach((ev) => zone.addEventListener(ev, (e) => { e.preventDefault(); e.stopPropagation(); zone.classList.add("drag"); }));
    ["dragleave", "drop"].forEach((ev) => zone.addEventListener(ev, (e) => { e.preventDefault(); e.stopPropagation(); zone.classList.remove("drag"); }));
    zone.addEventListener("drop", (e) => { const f = e.dataTransfer && e.dataTransfer.files && e.dataTransfer.files[0]; if (f) setFile(f); });
    img.addEventListener("click", () => { if (objectUrl) openModal({ title: t("pay.receiptLabel"), html: `<img src="${objectUrl}" alt="" style="width:100%;border-radius:14px">` }); });

    form.addEventListener("submit", async (e) => {
      e.preventDefault();
      clearErr();
      const dateEl = form.querySelector("#transferDate");
      const transferDate = (dateEl.value || "").trim();
      if (!selectedFile) { showErr(t("pay.needReceipt")); return; }
      if (!transferDate) { showErr(t("pay.needDate")); return; }
      const fd = new FormData();
      fd.append("receipt", selectedFile, selectedFile.name || "receipt.jpg");
      fd.append("transfer_date", transferDate);
      fd.append("tracking_code", (form.querySelector("#trackingCode").value || "").trim());
      fd.append("user_note", (form.querySelector("#userNote").value || "").trim());
      submit.disabled = true;
      const original = submit.innerHTML;
      submit.innerHTML = `<span class="spinner"></span><span>${esc(t("pay.submitting"))}</span>`;
      try {
        const fresh = await api("/api/payments/" + p.id + "/receipt", { method: "POST", form: fd, redirectOn401: false });
        toast(t("pay.submitted"), "ok");
        onUpdated(fresh);
      } catch (err) {
        showErr(errText(err));
        submit.disabled = false;
        submit.innerHTML = original;
      }
    });

    form.addEventListener("remove", () => { if (objectUrl) URL.revokeObjectURL(objectUrl); });
  }

  /* ====================================================================== lens workspace */
  const lens = {
    messages: [],
    attachments: [],
    busy: false,
    controller: null,
    streamText: "",
    langReady: false,
  };

  function initLensLang() {
    if (lens.langReady) return;
    const sel = document.getElementById("lensLang");
    if (!sel) return;
    let saved = "auto";
    try { saved = localStorage.getItem("chashm_answer_lang") || "auto"; } catch (e) { /* ignore */ }
    sel.innerHTML = `<option value="auto">${esc(t("lens.autoLang"))}</option>` + LANGS.map(([code, en, native]) =>
      `<option value="${esc(code)}">${esc(native === en ? en : native + " · " + en)}</option>`).join("");
    if (![...sel.options].some((o) => o.value === saved)) saved = "auto";
    sel.value = saved;
    sel.addEventListener("change", () => { try { localStorage.setItem("chashm_answer_lang", sel.value); } catch (e) { /* ignore */ } });
    lens.langReady = true;
  }

  function scrollLens() {
    const box = document.getElementById("lensMessages");
    if (box) box.scrollTop = box.scrollHeight;
  }

  function lensEmptyHtml() {
    return `<div class="empty" id="lensEmpty">
      <span style="display:inline-grid;place-items:center;width:62px;height:62px;border-radius:19px;background:var(--ok-bg);border:1px solid var(--border-strong);color:var(--brand-2);margin-bottom:.6rem">${icon("eye")}</span>
      <div class="strong" style="font-size:1.05rem;color:var(--text)">${esc(t("lens.emptyTitle"))}</div>
      <div style="max-width:420px;margin:.35rem auto 0">${esc(t("lens.emptySub"))}</div>
    </div>`;
  }

  function msgHtml(m, idx) {
    if (m.role === "user") {
      const imgs = (m.images || []).map((src) => `<img class="msg-img" src="${src}" alt="" data-zoom="${idx}">`).join("");
      const text = esc(m.text || "").replace(/\n/g, "<br>");
      return `<div class="msg user"><div class="who">${icon("user")}</div><div class="bubble">${imgs}${text ? `<div>${text}</div>` : ""}</div></div>`;
    }
    if (m.error) {
      return `<div class="msg ai"><div class="who">${icon("eye")}</div><div class="bubble"><div class="form-error">${icon("alert")}<span>${esc(m.text)}</span></div>${m.retry ? `<div class="msg-actions"><button type="button" data-lens-retry>${icon("refresh")}<span>${esc(t("common.retry"))}</span></button></div>` : ""}</div></div>`;
    }
    return `<div class="msg ai"><div class="who">${icon("eye")}</div><div class="bubble"><div class="md">${markdown(m.text || "")}</div>
      <div class="msg-actions"><button type="button" data-lens-copy="${idx}">${icon("copy")}<span>${esc(t("lens.copy"))}</span></button><button type="button" data-lens-save="${idx}">${icon("save")}<span>${esc(t("lens.save"))}</span></button></div></div></div>`;
  }

  function renderLens() {
    initLensLang();
    const box = document.getElementById("lensMessages");
    if (!box) return;
    const parts = [];
    if (!lens.messages.length && !lens.busy) {
      parts.push(lensEmptyHtml());
    } else {
      lens.messages.forEach((m, i) => parts.push(msgHtml(m, i)));
      if (lens.busy) {
        parts.push(`<div class="msg ai"><div class="who">${icon("eye")}</div><div class="bubble"><div class="md" id="lensStream">${lens.streamText ? markdown(lens.streamText) : `<div class="typing"><i></i><i></i><i></i></div>`}</div><div class="small muted" id="lensThinking">${esc(t("lens.thinking"))}</div></div></div>`);
      }
    }
    box.innerHTML = parts.join("");
    renderAttachments();
    updateLensSend();
    scrollLens();
  }

  function updateLensSend() {
    const btn = document.getElementById("lensSend");
    if (!btn) return;
    if (lens.busy) {
      btn.innerHTML = icon("x");
      btn.setAttribute("aria-label", t("lens.stop"));
      btn.title = t("lens.stop");
      btn.disabled = false;
    } else {
      btn.innerHTML = icon("send");
      btn.setAttribute("aria-label", t("lens.send"));
      btn.title = t("lens.send");
      btn.disabled = false;
    }
  }

  function renderAttachments() {
    const box = document.getElementById("lensAttach");
    if (!box) return;
    if (!lens.attachments.length) { box.hidden = true; box.innerHTML = ""; return; }
    box.hidden = false;
    box.style.flexWrap = "wrap";
    box.innerHTML = lens.attachments.map((a, i) => `<div class="row gap-sm" style="background:var(--surface-2);border:1px solid var(--border);border-radius:11px;padding:.3rem .4rem">
        <img src="${a.dataUrl}" alt="" style="width:44px;height:44px;object-fit:cover;border-radius:8px;border:1px solid var(--border)">
        <span class="small grow" style="max-width:150px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap">${esc(a.name)}</span>
        <button type="button" class="btn btn-sm btn-ghost btn-icon" data-remove-att="${i}" aria-label="${esc(t("lens.removeImage"))}">${icon("x")}</button>
      </div>`).join("");
  }

  function readFileAsDataUrl(file) {
    return new Promise((resolve, reject) => {
      const reader = new FileReader();
      reader.onload = () => resolve(String(reader.result || ""));
      reader.onerror = () => reject(new Error("read_failed"));
      reader.readAsDataURL(file);
    });
  }

  async function addLensFiles(fileList) {
    const files = Array.from(fileList || []);
    for (const file of files) {
      if (!/^image\/(jpeg|png|webp)$/i.test(file.type || "")) { toast(t("lens.badType"), "err"); continue; }
      if (file.size > 5 * 1024 * 1024) { toast(t("lens.tooBig"), "err"); continue; }
      if (lens.attachments.length >= 2) { toast(t("lens.imageLimit"), "err"); break; }
      try {
        const dataUrl = await readFileAsDataUrl(file);
        lens.attachments.push({ dataUrl, name: file.name || "image.jpg", mime: file.type || "image/jpeg" });
      } catch (e) { toast(t("common.error"), "err"); }
    }
    renderAttachments();
    renderLens();
  }

  async function addLensDataUrl(dataUrl, name) {
    if (!dataUrl) return;
    if (lens.attachments.length >= 2) lens.attachments.shift();
    lens.attachments.push({ dataUrl, name: name || "capture.png", mime: "image/png" });
    renderAttachments();
    showPage('lens');
    renderLens();
    toast(document.documentElement.lang==='fa' ? 'اسکرین‌شات آماده شد' : 'Screenshot ready', 'ok');
  }
  window.chashmHandleCapture = addLensDataUrl;

  function buildApiMessages() {
    const langSel = document.getElementById("lensLang");
    const langCode = langSel ? langSel.value : "auto";
    const langInfo = LANGS.find(([code]) => code === langCode);
    const sys = [
      "You are Chashm (چشم), a precise, friendly vision assistant that analyses images, screenshots, receipts, charts, code and documents.",
      "Read any text in images carefully (OCR), preserve numbers, dates and names exactly, and explain what you see clearly.",
      "Use concise, well-structured Markdown with short paragraphs, bullet lists and tables when helpful. Never invent details you cannot see; say what is unclear.",
      langInfo ? `Always reply in ${langInfo[1]} (${langInfo[2]}).` : "Reply in the same language as the user's message.",
    ].join(" ");
    const out = [{ role: "system", content: sys }];
    const history = lens.messages.slice(-12);
    for (const m of history) {
      if (m.role === "user") {
        const text = String(m.text || "").slice(0, 11000);
        if (m.images && m.images.length) {
          const parts = [{ type: "text", text: text || t("lens.imageOnly") }];
          m.images.slice(0, 2).forEach((url) => parts.push({ type: "image_url", image_url: { url } }));
          out.push({ role: "user", content: parts });
        } else if (text) {
          out.push({ role: "user", content: text });
        }
      } else if (m.role === "assistant" && !m.error && m.text) {
        out.push({ role: "assistant", content: String(m.text).slice(0, 11000) });
      }
    }
    return out;
  }

  function applyQuotaHeaders(res) {
    const remaining = res.headers.get("X-Chashm-Quota-Remaining");
    const limit = res.headers.get("X-Chashm-Quota-Limit");
    if (remaining !== null || limit !== null) {
      const q = quota();
      if (q) {
        if (remaining !== null) q.quota_remaining = Number(remaining);
        if (limit !== null) q.quota_limit = Number(limit);
        q.quota_used = Math.max(0, (Number(q.quota_limit) || 0) - (Number(q.quota_remaining) || 0));
        renderQuotaWidgets();
      }
    }
  }

  function streamUpdate() {
    const el = document.getElementById("lensStream");
    if (el) {
      el.innerHTML = markdown(lens.streamText);
      const think = document.getElementById("lensThinking");
      if (think) think.remove();
      const box = document.getElementById("lensMessages");
      if (box) box.scrollTop = box.scrollHeight;
    }
  }

  async function sendLens(textOverride) {
    if (lens.busy) { stopLens(); return; }
    const input = document.getElementById("lensInput");
    let text = (textOverride !== undefined ? textOverride : (input ? input.value : "")).trim();
    const imgs = lens.attachments.map((a) => a.dataUrl);
    if (!text && !imgs.length) { toast(t("lens.needInput"), "err"); return; }
    if (!text && imgs.length) text = t("lens.imageOnly");
    if (input) { input.value = ""; autoGrowInput(); }
    lens.attachments = [];
    lens.messages.push({ role: "user", text, images: imgs });
    lens.busy = true;
    lens.streamText = "";
    lens.controller = new AbortController();
    renderLens();
    scrollLens();

    const controller = lens.controller;
    let finished = false;
    try {
      const res = await fetch("/api/chat", {
        method: "POST",
        credentials: "same-origin",
        headers: { "Content-Type": "application/json", "X-CSRF-Token": state.csrf, "Accept": "text/event-stream, application/json" },
        body: JSON.stringify({ messages: buildApiMessages(), stream: true }),
        signal: controller.signal,
      });
      if (!res.ok) {
        let data = null;
        try { data = await res.json(); } catch (e) { data = null; }
        const err = new Error((data && data.error) || ("HTTP " + res.status));
        err.status = res.status; err.code = (data && data.code) || "http_" + res.status; err.data = data || {};
        throw err;
      }
      applyQuotaHeaders(res);
      let acc = "";
      let rafPending = false;
      const ctype = res.headers.get("Content-Type") || "";
      if (ctype.includes("application/json")) {
        const data = await res.json();
        acc = (((data.choices || [])[0] || {}).message || {}).content || "";
        lens.streamText = acc;
        streamUpdate();
      } else if (res.body && res.body.getReader) {
        const reader = res.body.getReader();
        const decoder = new TextDecoder("utf-8");
        let buffer = "";
        const handleLine = (line) => {
          const trimmed = line.trim();
          if (!trimmed || !trimmed.startsWith("data:")) return;
          const payload = trimmed.slice(5).trim();
          if (!payload || payload === "[DONE]") return;
          try {
            const obj = JSON.parse(payload);
            if (obj && obj.error) throw new Error(typeof obj.error === "string" ? obj.error : (obj.error.message || "upstream error"));
            const choice = obj && obj.choices && obj.choices[0];
            const piece = choice && ((choice.delta && choice.delta.content) || (choice.message && choice.message.content));
            if (typeof piece === "string" && piece) {
              acc += piece;
              lens.streamText = acc;
              if (!rafPending) {
                rafPending = true;
                requestAnimationFrame(() => { rafPending = false; streamUpdate(); });
              }
            }
          } catch (e) {
            if (e && e.message && !/JSON/i.test(e.message) && !(e instanceof SyntaxError)) {
              if (String(e.message).includes("upstream")) throw e;
            }
          }
        };
        while (true) {
          const chunk = await reader.read();
          if (chunk.done) break;
          buffer += decoder.decode(chunk.value, { stream: true });
          let nl;
          while ((nl = buffer.indexOf("\n")) >= 0) {
            handleLine(buffer.slice(0, nl));
            buffer = buffer.slice(nl + 1);
          }
        }
        buffer += decoder.decode();
        if (buffer.trim()) handleLine(buffer);
      } else {
        const raw = await res.text();
        raw.split("\n").forEach((line) => {
          const trimmed = line.trim();
          const payload = trimmed.startsWith("data:") ? trimmed.slice(5).trim() : trimmed;
          if (!payload || payload === "[DONE]") return;
          try {
            const obj = JSON.parse(payload);
            const choice = obj && obj.choices && obj.choices[0];
            const piece = choice && ((choice.delta && choice.delta.content) || (choice.message && choice.message.content));
            if (typeof piece === "string") acc += piece;
          } catch (e) { /* ignore */ }
        });
        lens.streamText = acc;
      }
      finished = true;
      lens.busy = false;
      if (acc.trim()) {
        lens.messages.push({ role: "assistant", text: acc });
      } else {
        lens.messages.push({ role: "assistant", text: t("lens.emptyAnswer"), error: true, retry: true });
      }
      lens.streamText = "";
      renderLens();
      // Sync quota / plan silently in the background.
      refreshMe();
    } catch (err) {
      if (err && err.name === "AbortError") {
        lens.busy = false;
        if (lens.streamText.trim()) lens.messages.push({ role: "assistant", text: lens.streamText.trim() + "\n\n— " + t("lens.stopped") });
        lens.streamText = "";
        renderLens();
        return;
      }
      lens.busy = false;
      lens.streamText = "";
      if (err && err.code === "quota_exceeded") {
        const q = err.data && err.data.quota;
        if (q) { app.quota = q; state.quota = q; renderQuotaWidgets(); }
        renderLens();
        showQuotaModal();
        return;
      }
      if (err && err.status === 401) {
        state.user = null; state.csrf = "";
        location.href = "/app#lens";
        return;
      }
      lens.messages.push({ role: "assistant", text: t("lens.error", { msg: errText(err) }), error: true, retry: true });
      renderLens();
    }
  }

  function stopLens() {
    if (lens.controller) { try { lens.controller.abort(); } catch (e) { /* ignore */ } }
  }

  function showQuotaModal() {
    const m = openModal({
      title: t("lens.quotaTitle"),
      html: `<div class="alert alert-warn">${icon("alert")}<div>${esc(t("lens.quotaBody"))}</div></div>`,
      onMount: ({ footer, close }) => {
        const later = document.createElement("button");
        later.type = "button"; later.className = "btn btn-ghost"; later.textContent = t("common.close");
        later.addEventListener("click", close);
        const go = document.createElement("button");
        go.type = "button"; go.className = "btn btn-primary"; go.innerHTML = icon("crown") + "<span>" + esc(t("lens.seePlans")) + "</span>";
        go.addEventListener("click", () => { closeModal(m.backdrop); showPage("plans"); });
        footer.append(later, go);
      },
    });
  }

  function autoGrowInput() {
    const ta = document.getElementById("lensInput");
    if (!ta) return;
    ta.style.height = "auto";
    ta.style.height = Math.min(170, Math.max(52, ta.scrollHeight)) + "px";
  }

  function bindLens() {
    const input = document.getElementById("lensInput");
    const sendBtn = document.getElementById("lensSend");
    const fileInput = document.getElementById("lensFile");
    const attachBtn = document.getElementById("lensAttachBtn");
    const newChat = document.getElementById("lensNewChat");
    if (!input || !sendBtn) return;
    initLensLang();
    input.addEventListener("input", autoGrowInput);
    input.addEventListener("keydown", (e) => {
      if (e.key === "Enter" && !e.shiftKey && !e.isComposing && window.innerWidth > 900) {
        e.preventDefault();
        if (!lens.busy) sendLens();
      }
    });
    sendBtn.addEventListener("click", () => { if (lens.busy) stopLens(); else sendLens(); });
    attachBtn.addEventListener("click", () => fileInput.click());
    fileInput.addEventListener("change", () => { if (fileInput.files && fileInput.files.length) addLensFiles(fileInput.files); fileInput.value = ""; });
    newChat.addEventListener("click", () => {
      if (lens.busy) stopLens();
      lens.messages = []; lens.attachments = []; lens.streamText = ""; lens.busy = false;
      renderLens();
    });

    const box = document.getElementById("lensMessages");
    if (box) {
      box.addEventListener("click", (e) => {
        const rm = e.target.closest("[data-remove-att]");
        if (rm) { lens.attachments.splice(Number(rm.getAttribute("data-remove-att")), 1); renderAttachments(); renderLens(); return; }
        const zoom = e.target.closest("[data-zoom]");
        if (zoom) { openModal({ title: t("lens.you"), html: `<img src="${zoom.src}" alt="" style="width:100%;border-radius:14px">` }); return; }
        const copyBtn = e.target.closest("[data-lens-copy]");
        if (copyBtn) { const m = lens.messages[Number(copyBtn.getAttribute("data-lens-copy"))]; if (m) copyText(m.text || "", t("lens.copyOk")); return; }
        const saveBtn = e.target.closest("[data-lens-save]");
        if (saveBtn) {
          const m = lens.messages[Number(saveBtn.getAttribute("data-lens-save"))];
          if (m) { C.downloadText("chashm-answer-" + new Date().toISOString().slice(0, 19).replace(/[:T]/g, "-") + ".md", m.text || "", "text/markdown;charset=utf-8"); toast(t("lens.saveOk"), "ok"); }
          return;
        }
        const retry = e.target.closest("[data-lens-retry]");
        if (retry && !lens.busy) {
          while (lens.messages.length && lens.messages[lens.messages.length - 1].role === "assistant" && lens.messages[lens.messages.length - 1].error) lens.messages.pop();
          // Remove the last user message from history and resend it (keeping its images).
          const lastUserIdx = lens.messages.map((m) => m.role).lastIndexOf("user");
          if (lastUserIdx >= 0) {
            const lastUser = lens.messages[lastUserIdx];
            lens.messages = lens.messages.slice(0, lastUserIdx);
            lens.attachments = (lastUser.images || []).map((dataUrl, i) => ({ dataUrl, name: "image-" + (i + 1), mime: "image/jpeg" }));
            sendLens(lastUser.text || "");
          }
        }
      });
    }
    const attachBox = document.getElementById("lensAttach");
    if (attachBox) {
      attachBox.addEventListener("click", (e) => {
        const rm = e.target.closest("[data-remove-att]");
        if (rm) { lens.attachments.splice(Number(rm.getAttribute("data-remove-att")), 1); renderAttachments(); renderLens(); }
      });
    }
    document.addEventListener("paste", (e) => {
      if (app.page !== "lens") return;
      const items = (e.clipboardData && e.clipboardData.items) || [];
      const files = [];
      for (const item of items) { if (item.kind === "file" && item.type && item.type.startsWith("image/")) { const f = item.getAsFile(); if (f) files.push(f); } }
      if (files.length) { e.preventDefault(); addLensFiles(files); }
    });
    const lensPage = document.getElementById("page-lens");
    if (lensPage) {
      ["dragenter", "dragover"].forEach((ev) => lensPage.addEventListener(ev, (e) => {
        if (e.dataTransfer && Array.from(e.dataTransfer.types || []).includes("Files")) { e.preventDefault(); const boxEl = document.getElementById("lensComposer"); if (boxEl) boxEl.style.outline = "2px dashed var(--brand)"; }
      }));
      ["dragleave", "drop"].forEach((ev) => lensPage.addEventListener(ev, (e) => { const boxEl = document.getElementById("lensComposer"); if (boxEl) boxEl.style.outline = ""; }));
      lensPage.addEventListener("drop", (e) => {
        if (e.dataTransfer && e.dataTransfer.files && e.dataTransfer.files.length) { e.preventDefault(); addLensFiles(e.dataTransfer.files); }
      });
    }
  }

  function lensPromptText(kind) {
    const mapKey = "lens.prompt." + kind;
    const ta = document.getElementById("lensInput");
    if (!ta) return;
    ta.value = t(mapKey);
    autoGrowInput();
    ta.focus();
    ta.setSelectionRange(ta.value.length, ta.value.length);
  }

  /* ====================================================================== security */
  function renderProfile() {
    const u = state.user, q = quota();
    const box = document.getElementById("secProfile");
    if (!box || !u) return;
    box.innerHTML = `<div class="row" style="gap:.9rem;margin-bottom:1rem">
        <div class="avatar" style="width:52px;height:52px;border-radius:15px;font-size:1.25rem">${esc((u.username || "?").slice(0, 1).toUpperCase())}</div>
        <div><div class="strong" style="font-size:1.05rem">${esc(u.username)}</div><div class="muted small">${esc(u.role === "admin" ? t("sec.roleAdmin") : t("sec.roleUser"))}</div></div>
      </div>
      <div class="kv">
        <div class="kv-row"><span class="k">${esc(t("common.username"))}</span><span class="v ltr">${esc(u.username)}</span></div>
        <div class="kv-row"><span class="k">${esc(t("common.phone"))}</span><span class="v ltr">${esc(u.phone || "—")}</span></div>
        <div class="kv-row"><span class="k">${esc(t("common.email"))}</span><span class="v ltr">${esc(u.email || "—")}</span></div>
        <div class="kv-row"><span class="k">${esc(t("common.plan"))}</span><span class="v">${esc(planName(q ? q.plan_id : u.plan))}</span></div>
        <div class="kv-row"><span class="k">${esc(t("sec.joined"))}</span><span class="v">${esc(fmtDateTime(u.created_at))}</span></div>
        <div class="kv-row"><span class="k">${esc(t("sec.lastLogin"))}</span><span class="v">${esc(u.last_login_at ? fmtDateTime(u.last_login_at) : "—")}</span></div>
      </div>`;
    const pu = document.getElementById('profileUsername'); if (pu && !pu.value) pu.value = u.username || '';
    const pp = document.getElementById('profilePhone'); if (pp && !pp.value) pp.value = u.phone || '';
    const pe = document.getElementById('profileEmail'); if (pe && !pe.value) pe.value = u.email || '';
  }

  async function loadSessions() {
    try {
      const data = await api("/api/auth/sessions", { redirectOn401: false });
      app.sessions = data.sessions || [];
      renderSessions();
    } catch (err) {
      const box = document.getElementById("secSessions");
      if (box) box.innerHTML = errorBlock(errText(err), "retry-sessions");
    }
  }

  function renderSessions() {
    const box = document.getElementById("secSessions");
    if (!box) return;
    const sessionsCard = box.closest('.card');
    if (sessionsCard) sessionsCard.style.display = state.isAdmin ? '' : 'none';
    if (!state.isAdmin) { box.innerHTML = ''; return; }
    const logoutAllBtn = document.getElementById("logoutAllBtn");
    if (logoutAllBtn) logoutAllBtn.style.display = state.isAdmin ? '' : 'none';
    if (!app.sessions.length) { box.innerHTML = `<div class="empty">${icon("monitor")}<div>${esc(t("sec.noSessions"))}</div></div>`; return; }
    box.innerHTML = `<div class="list-plain">${app.sessions.map((s) => {
      const ua = s.user_agent || "—";
      return `<div class="list-row">
        <span class="l-icon">${icon(s.kind === "native" ? "smartphone" : "monitor")}</span>
        <div class="grow">
          <div class="l-title">${esc(s.kind === "native" ? t("sec.sessionKindNative") : t("sec.sessionKindWeb"))} ${s.current ? `<span class="badge badge-brand">${esc(t("sec.sessionCurrent"))}</span>` : ""}</div>
          <div class="l-sub" style="word-break:break-word">${esc(ua.slice(0, 120))}${s.ip ? " · " + esc(s.ip) : ""}</div>
          <div class="l-sub">${esc(t("sec.sessionSeen"))}: ${esc(fmtRelative(s.last_seen_at))} · ${esc(t("sec.sessionExpires"))}: ${esc(fmtDateTime(s.expires_at))}</div>
        </div>
        <button type="button" class="btn btn-sm btn-danger" data-revoke-session="${s.id}" data-current="${s.current ? "1" : "0"}">${icon("logout")}<span>${esc(t("sec.sessionRevoke"))}</span></button>
      </div>`;
    }).join("")}</div>`;
  }

  async function revokeSession(id, isCurrent) {
    const ok = await confirmDialog({ title: t("sec.sessionRevoke"), body: isCurrent ? t("sec.revokeSelfWarn") : t("sec.sessionRevoke") + "؟", confirmText: t("sec.sessionRevoke"), danger: true });
    if (!ok) return;
    try {
      await api("/api/auth/sessions/" + id, { method: "DELETE", redirectOn401: false });
      toast(t("sec.sessionRevoked"), "ok");
      if (isCurrent) { location.href = "/app"; return; }
      loadSessions();
    } catch (err) { toast(errText(err), "err"); }
  }

  function render2FA() {
    const box = document.getElementById("twoFaBox");
    const badge = document.getElementById("twoFaStatusBadge");
    if (!box) return;
    const on = !!(state.user && state.user.totpEnabled);
    if (badge) { badge.className = "badge " + (on ? "badge-ok" : ""); badge.textContent = t(on ? "sec.2faStatusOn" : "sec.2faStatusOff"); }
    if (on) {
      box.innerHTML = `<form id="disable2faForm" class="stack" novalidate>
        <div class="form-error" id="twoFaError" hidden></div>
        <div class="form-grid">
          <div class="field"><label for="twoFaDisablePw">${esc(t("sec.2faPassword"))}</label><input class="input" id="twoFaDisablePw" type="password" autocomplete="current-password"></div>
          <div class="field"><label for="twoFaDisableCode">${esc(t("sec.2faCode"))}</label><input class="input ltr" id="twoFaDisableCode" inputmode="numeric" autocomplete="one-time-code" maxlength="10" placeholder="${esc(t("sec.2faCodePh"))}"></div>
        </div>
        <div><button type="submit" class="btn btn-danger btn-sm">${icon("x")}<span>${esc(t("sec.2faDisable"))}</span></button></div>
      </form>`;
      const form = box.querySelector("#disable2faForm");
      form.addEventListener("submit", async (e) => {
        e.preventDefault();
        const err = box.querySelector("#twoFaError"); err.hidden = true;
        const password = box.querySelector("#twoFaDisablePw").value;
        const code = box.querySelector("#twoFaDisableCode").value.trim();
        if (!password || !code) { err.textContent = t("common.required"); err.hidden = false; return; }
        const btn = form.querySelector("button[type=submit]"); btn.disabled = true;
        try {
          await api("/api/auth/2fa/disable", { method: "POST", body: { password, code }, redirectOn401: false });
          await refreshMe(); render2FA(); toast(t("sec.2faDisabled"), "ok");
        } catch (ex) { err.textContent = errText(ex); err.hidden = false; }
        finally { btn.disabled = false; }
      });
    } else {
      box.innerHTML = `<div id="twoFaSetupArea" class="stack">
        <div class="form-error" id="twoFaError" hidden></div>
        <div class="field" style="max-width:420px"><label for="twoFaSetupPw">${esc(t("sec.2faPassword"))}</label><input class="input" id="twoFaSetupPw" type="password" autocomplete="current-password"></div>
        <div><button type="button" class="btn btn-soft btn-sm" id="twoFaSetupBtn">${icon("shield")}<span>${esc(t("sec.2faSetup"))}</span></button></div>
        <div id="twoFaSetupResult" hidden></div>
      </div>`;
      box.querySelector("#twoFaSetupBtn").addEventListener("click", async () => {
        const err = box.querySelector("#twoFaError"); err.hidden = true;
        const password = box.querySelector("#twoFaSetupPw").value;
        if (!password) { err.textContent = t("sec.2faNeedPassword"); err.hidden = false; return; }
        const btn = box.querySelector("#twoFaSetupBtn"); btn.disabled = true;
        try {
          const res = await api("/api/auth/2fa/setup", { method: "POST", body: { password }, redirectOn401: false });
          const area = box.querySelector("#twoFaSetupResult");
          area.hidden = false;
          area.innerHTML = `<div class="alert alert-info small">${esc(t("sec.2faScan"))}</div>
            <div class="kv mt-1">
              <div class="kv-row"><span class="k">${esc(t("sec.2faSecret"))}</span><span class="v ltr"><code id="twoFaSecretText">${esc(res.secret || "")}</code> <button type="button" class="btn btn-sm" id="copyTwoFaSecret">${icon("copy")}</button></span></div>
              <div class="kv-row"><span class="k">${esc(t("sec.2faUri"))}</span><span class="v ltr" style="word-break:break-all;font-size:.78rem">${esc(res.otpauthUri || "")}</span></div>
            </div>
            <form id="enable2faForm" class="row mt-2" style="gap:.6rem;flex-wrap:wrap;align-items:end">
              <div class="field" style="min-width:180px"><label for="twoFaEnableCode">${esc(t("sec.2faCode"))}</label><input class="input ltr" id="twoFaEnableCode" inputmode="numeric" autocomplete="one-time-code" maxlength="10" placeholder="${esc(t("sec.2faCodePh"))}"></div>
              <button type="submit" class="btn btn-primary btn-sm">${icon("check")}<span>${esc(t("sec.2faEnable"))}</span></button>
            </form>`;
          area.querySelector("#copyTwoFaSecret").addEventListener("click", () => C.copyText(res.secret || "", t("common.copied")));
          area.querySelector("#enable2faForm").addEventListener("submit", async (ev) => {
            ev.preventDefault();
            err.hidden = true;
            const code = area.querySelector("#twoFaEnableCode").value.trim();
            if (!code) { err.textContent = t("common.required"); err.hidden = false; return; }
            const b = area.querySelector("button[type=submit]"); b.disabled = true;
            try {
              await api("/api/auth/2fa/enable", { method: "POST", body: { code }, redirectOn401: false });
              await refreshMe(); render2FA(); toast(t("sec.2faEnabled"), "ok");
            } catch (ex) { err.textContent = errText(ex); err.hidden = false; b.disabled = false; }
          });
        } catch (ex) { err.textContent = errText(ex); err.hidden = false; }
        finally { btn.disabled = false; }
      });
    }
  }

  async function loadUsage() {
    const box = document.getElementById("usageTable");
    if (!box) return;
    box.innerHTML = `<div class="loading-block"><span class="spinner"></span><span>${esc(t("common.loading"))}</span></div>`;
    try {
      const data = await api("/api/me/usage?limit=50", { redirectOn401: false });
      const events = data.events || [];
      const sum = data.summary || {};
      const summary = document.getElementById("usageSummary");
      if (summary) summary.textContent = t("sec.usageSummary", { ok: formatNumber(sum.ok || 0), refunded: formatNumber(sum.refunded || 0) });
      if (!events.length) { box.innerHTML = `<div class="empty">${icon("chart")}<div>${esc(t("sec.usageEmpty"))}</div></div>`; return; }
      box.innerHTML = `<div class="table-scroll"><table class="pay-table"><thead><tr>
        <th>${esc(t("common.time"))}</th><th>${esc(t("common.status"))}</th><th>${esc(t("sec.usageModel"))}</th><th>${esc(t("sec.usagePeriod"))}</th>
      </tr></thead><tbody>${events.map((ev) => `<tr>
        <td class="small nowrap">${esc(fmtDateTime(ev.created_at))}</td>
        <td>${ev.status === "ok" ? `<span class="badge badge-ok">${esc(t("sec.usageOk"))}</span>` : ev.status === "refunded" ? `<span class="badge badge-warn">${esc(t("sec.usageRefunded"))}</span>` : `<span class="badge">${esc(ev.status || "")}</span>`}</td>
        <td class="ltr small">${esc(ev.model || "—")}</td>
        <td class="ltr small">${esc(ev.period_key || "—")}</td>
      </tr>`).join("")}</tbody></table></div>`;
    } catch (err) {
      box.innerHTML = `<div class="empty">${icon("alert")}<div>${esc(errText(err))}</div></div>`;
    }
  }

  async function logoutAll() {
    const ok = await confirmDialog({ title: t("sec.logoutAll"), body: t("sec.logoutAllConfirm"), confirmText: t("sec.logoutAll"), danger: true });
    if (!ok) return;
    try {
      await api("/api/auth/logout-all", { method: "POST", redirectOn401: false });
      toast(t("sec.logoutAllDone"), "ok");
      state.user = null; state.csrf = ""; state.isAdmin = false;
      location.href = "/app";
    } catch (err) { toast(errText(err), "err"); }
  }

  async function changePassword(e) {
    e.preventDefault();
    const errBox = document.getElementById("pwError");
    const cur = document.getElementById("curPw").value;
    const nw = document.getElementById("newPw").value;
    const nw2 = document.getElementById("newPw2").value;
    function failPw(msg) { errBox.textContent = msg; errBox.hidden = false; }
    errBox.hidden = true;
    if (!cur || !nw) { failPw(t("common.required")); return; }
    if (nw !== nw2) { failPw(t("sec.pwMismatch")); return; }
    const btn = document.getElementById("pwSubmit");
    btn.disabled = true;
    try {
      await api("/api/auth/change-password", { method: "POST", body: { currentPassword: cur, newPassword: nw }, redirectOn401: false });
      toast(t("sec.pwChanged"), "ok");
      document.getElementById("pwForm").reset();
    } catch (err) {
      failPw(errText(err));
    } finally {
      btn.disabled = false;
    }
  }

  async function saveProfile(e) {
    e.preventDefault();
    const errBox = document.getElementById('profileError');
    errBox.hidden = true;
    const body = {
      username: document.getElementById('profileUsername').value.trim(),
      phone: document.getElementById('profilePhone').value.trim(),
      email: document.getElementById('profileEmail').value.trim(),
      currentPassword: document.getElementById('profileCurrentPw').value,
    };
    if (!body.currentPassword) { errBox.textContent = t('common.required'); errBox.hidden = false; return; }
    const btn = document.getElementById('profileSubmit'); btn.disabled = true;
    try {
      const res = await api('/api/me/profile', { method: 'POST', body, redirectOn401: false });
      state.user = res.user; state.isAdmin = !!res.isAdmin; state.csrf = res.csrfToken || '';
      toast(t('profile.saved'), 'ok');
      document.getElementById('profileCurrentPw').value = '';
      renderProfile();
      renderChrome();
    } catch (err) { errBox.textContent = errText(err); errBox.hidden = false; }
    finally { btn.disabled = false; }
  }

  async function loadTickets() {
    const box = document.getElementById('ticketsList'); if (!box) return;
    box.innerHTML = `<div class="loading-block"><span class="spinner"></span><span>${esc(t('common.loading'))}</span></div>`;
    try {
      const res = await api('/api/tickets', { redirectOn401: false });
      const items = res.tickets || [];
      if (!items.length) { box.innerHTML = `<div class="empty">${esc(t('tickets.empty'))}</div>`; return; }
      box.innerHTML = `<div class="list">` + items.map(tk => `
        <div class="list-row">
          <div>
            <div style="font-weight:700">${esc(tk.subject)}</div>
            <div class="muted small">${esc(tk.priority)} · ${esc(tk.status)} · ${esc(tk.updated_at || '')}</div>
          </div>
          <button type="button" class="btn btn-sm" data-open-ticket="${tk.id}">${esc(t('tickets.reply'))}</button>
        </div>`).join('') + `</div>`;
      box.querySelectorAll('[data-open-ticket]').forEach(btn => btn.addEventListener('click', () => openTicket(Number(btn.getAttribute('data-open-ticket')))));
    } catch (err) { box.innerHTML = `<div class="empty">${esc(errText(err))}</div>`; }
  }

  async function openTicket(tid) {
    try {
      const res = await api('/api/tickets/' + tid, { redirectOn401: false });
      const tk = res.ticket; const msgs = res.messages || [];
      const html = `<div class="stack">
        <div class="muted small">${esc(tk.subject)} · ${esc(tk.priority)} · ${esc(tk.status)}</div>
        <div style="max-height:280px;overflow:auto;display:grid;gap:.5rem">${msgs.map(m => `<div class="card" style="padding:.7rem"><div class="small muted">${esc(m.sender_role)} ${esc(m.sender_username||'')}</div><div>${esc(m.message)}</div></div>`).join('')}</div>
        ${tk.status !== 'closed' ? `<div class="field"><label>${esc(t('tickets.message'))}</label><textarea class="input" id="ticketReplyMsg" rows="3"></textarea></div>
        <div class="row" style="gap:.5rem"><button type="button" class="btn btn-primary" id="ticketReplySend">${esc(t('tickets.send'))}</button><button type="button" class="btn" id="ticketCloseBtn">${esc(t('tickets.close'))}</button></div>` : ''}
      </div>`;
      const m = openModal({ title: t('tickets.title'), html, onMount: ({ root, close }) => {
        const send = root.querySelector('#ticketReplySend');
        if (send) send.addEventListener('click', async () => {
          const msg = root.querySelector('#ticketReplyMsg').value.trim(); if (!msg) return;
          send.disabled = true; try { await api('/api/tickets/'+tid+'/messages',{method:'POST', body:{message:msg}, redirectOn401:false}); close(); loadTickets(); } catch(e){ toast(errText(e),'err'); send.disabled=false; }
        });
        const closeBtn = root.querySelector('#ticketCloseBtn');
        if (closeBtn) closeBtn.addEventListener('click', async () => { try { await api('/api/tickets/'+tid+'/close',{method:'POST', redirectOn401:false}); close(); loadTickets(); } catch(e){ toast(errText(e),'err'); } });
      }});
    } catch (err) { toast(errText(err), 'err'); }
  }

  function openNewTicketModal() {
    const html = `<form id="newTicketForm" class="stack" novalidate>
      <div class="form-error" id="newTicketErr" hidden></div>
      <div class="field"><label>${esc(t('tickets.subject'))}</label><input class="input" id="tkSubject" maxlength="120" required></div>
      <div class="field"><label>${esc(t('tickets.priority'))}</label>
        <select class="input" id="tkPriority">
          <option value="normal">${esc(t('tickets.priority.normal'))}</option>
          <option value="medium">${esc(t('tickets.priority.medium'))}</option>
          <option value="critical">${esc(t('tickets.priority.critical'))}</option>
          <option value="low">${esc(t('tickets.priority.low'))}</option>
        </select>
      </div>
      <div class="field"><label>${esc(t('tickets.message'))}</label><textarea class="input" id="tkMessage" rows="4" required></textarea></div>
      <button type="submit" class="btn btn-primary" id="tkSubmit">${esc(t('tickets.send'))}</button>
    </form>`;
    openModal({ title: t('tickets.new'), html, onMount: ({ root, close }) => {
      root.querySelector('#newTicketForm').addEventListener('submit', async (ev) => {
        ev.preventDefault();
        const errBox = root.querySelector('#newTicketErr'); errBox.hidden = true;
        const body = { subject: root.querySelector('#tkSubject').value.trim(), priority: root.querySelector('#tkPriority').value, message: root.querySelector('#tkMessage').value.trim() };
        if (!body.subject || !body.message) { errBox.textContent=t('common.required'); errBox.hidden=false; return; }
        const btn = root.querySelector('#tkSubmit'); btn.disabled=true;
        try { await api('/api/tickets', { method:'POST', body, redirectOn401:false }); toast(t('tickets.created'),'ok'); close(); loadTickets(); }
        catch(err){ errBox.textContent=errText(err); errBox.hidden=false; btn.disabled=false; }
      });
    }});
  }

  async function logout() {
    try { await api("/api/auth/logout", { method: "POST", redirectOn401: false }); } catch (e) { /* ignore */ }
    state.user = null; state.csrf = ""; state.isAdmin = false;
    location.href = "/app";
  }

  /* ====================================================================== auth (client-only panel) */
  function showAuthModal(mode) {
    let current = mode === "register" ? "register" : "login";
    function render(m) {
      const isLogin = m === "login";
      return `<form id="appAuthForm" novalidate>
        <div class="form-error" id="appAuthError" hidden></div>
        <div class="stack mt-1">
          ${isLogin ? `
            <div class="field"><label for="identifier">${esc(t("auth.identifier"))}</label><input class="input" id="identifier" type="text" autocomplete="username" required></div>
            <div class="field"><label for="password">${esc(t("common.password"))}</label><input class="input" id="password" type="password" autocomplete="current-password" required></div>
            <div class="field" id="totpField" hidden><label for="totpCode">${esc(t("sec.2faCode"))}</label><input class="input ltr" id="totpCode" type="text" inputmode="numeric" autocomplete="one-time-code" maxlength="10"></div>
            <label class="switch" style="font-weight:600"><input type="checkbox" id="remember"><span>${esc(t("auth.remember"))}</span></label>
          ` : `
            <div class="field"><label for="username">${esc(t("common.username"))}</label><input class="input ltr" id="username" type="text" autocomplete="username" maxlength="32" required></div>
            <div class="field"><label for="phone">${esc(t("common.phone"))}</label><input class="input ltr" id="phone" type="tel" autocomplete="tel" inputmode="tel" maxlength="14" placeholder="0912..." required><span class="hint">${esc(t("common.phoneHint"))}</span></div>
            <div class="field"><label for="email">${esc(t("common.email"))} <span class="muted">(${esc(t("common.optional"))})</span></label><input class="input ltr" id="email" type="email" autocomplete="email"></div>
            <div class="field"><label for="password">${esc(t("common.password"))}</label><input class="input" id="password" type="password" autocomplete="new-password" required><span class="hint">${esc(t("auth.pwHint"))}</span></div>
            <div class="field"><label for="password2">${esc(t("auth.passwordPh2"))}</label><input class="input" id="password2" type="password" autocomplete="new-password" required></div>
          `}
          <button type="submit" class="btn btn-primary btn-lg btn-block" id="appAuthSubmit">${icon(isLogin ? "login" : "sparkles")}<span>${esc(isLogin ? t("auth.loginBtn") : t("auth.registerBtn"))}</span></button>
          <button type="button" class="btn btn-ghost btn-sm btn-block" id="appAuthSwitch">${esc(isLogin ? t("auth.toRegister") : t("auth.toLogin"))}</button>
        </div>
      </form>`;
    }
    const m = openModal({
      title: current === "login" ? t("auth.loginTitle") : t("auth.registerTitle"),
      html: `<p class="muted small" style="margin-top:-.6rem">${esc(t("auth.loginLead"))}</p>${render(current)}`,
      onMount: ({ root, close }) => {
        const bind = () => {
          root.querySelector("#appAuthSwitch").addEventListener("click", () => { close(); showAuthModal(current === "login" ? "register" : "login"); });
          const form = root.querySelector("#appAuthForm");
          const errBox = root.querySelector("#appAuthError");
          const submit = root.querySelector("#appAuthSubmit");
          form.addEventListener("submit", async (ev) => {
            ev.preventDefault(); errBox.hidden = true;
            let body;
            if (current === "login") {
              const identifier = root.querySelector("#identifier").value.trim();
              const password = root.querySelector("#password").value;
              const totp = (root.querySelector("#totpCode") || {}).value ? root.querySelector("#totpCode").value.trim() : "";
              if (!identifier || !password) { errBox.textContent = t("auth.needFields"); errBox.hidden = false; return; }
              body = { identifier, password, remember: !!root.querySelector("#remember").checked };
              if (totp) body.totp = totp;
            } else {
              const username = root.querySelector("#username").value.trim();
              const phone = root.querySelector("#phone").value.trim();
              const email = root.querySelector("#email").value.trim();
              const password = root.querySelector("#password").value;
              const password2 = root.querySelector("#password2").value;
              if (!username || !phone || !password) { errBox.textContent = t("common.required"); errBox.hidden = false; return; }
              if (password !== password2) { errBox.textContent = t("auth.passwordMismatch"); errBox.hidden = false; return; }
              body = { username, phone, password }; if (email) body.email = email;
            }
            submit.disabled = true;
            try {
              const res = await api(current === "login" ? "/api/auth/login" : "/api/auth/register", { method: "POST", body, redirectOn401: false });
              state.user = res.user; state.isAdmin = !!res.isAdmin; state.csrf = res.csrfToken || "";
              toast(t(current === "login" ? "auth.loginOk" : "auth.registerOk"), "ok");
              close();
              await bootAfterAuth();
            } catch (err) {
              if (current === "login" && err && err.code === "totp_required") {
                const tf = root.querySelector("#totpField"); if (tf) tf.hidden = false;
                errBox.textContent = errText(err); errBox.hidden = false;
              } else {
                errBox.textContent = errText(err); errBox.hidden = false;
              }
              submit.disabled = false;
            }
          });
        };
        bind();
        const first = root.querySelector("input"); if (first) setTimeout(() => first.focus(), 60);
      },
    });
    return m;
  }

  async function checkAppUpdate() {
    try {
      const r = await fetch('/api/app-update', { credentials: 'same-origin' });
      if (!r.ok) return;
      const d = await r.json();
      const v = (d.latest_version || '').trim();
      if (!v) return;
      const dismissed = localStorage.getItem('chashm_dismissed_version') || '';
      if (dismissed === v && !d.force) return;
      const msg = (document.documentElement.lang === 'fa' ? (d.message_fa || d.message_en) : (d.message_en || d.message_fa)) || ('Update available: ' + v);
      const bar = document.createElement('div');
      bar.className = 'alert alert-info';
      bar.style.cssText = 'position:fixed;left:12px;right:12px;bottom:12px;z-index:9999;display:flex;gap:.75rem;align-items:center;justify-content:space-between;box-shadow:0 10px 30px rgba(0,0,0,.4)';
      bar.innerHTML = `<div><strong>Update ${esc(v)}</strong><div class="small">${esc(msg)}</div></div>`;
      const actions = document.createElement('div');
      actions.style.display='flex'; actions.style.gap='.5rem';
      const dl = (function(){ 
        const u=(d.url||'').trim();
        const ua=navigator.userAgent||'';
        const isAndroid=/Android/i.test(ua);
        const isWin=/Windows/i.test(ua);
        const isLinux=/Linux/i.test(ua) && !isAndroid;
        if(u && !/\/releases\/latest\/?$/.test(u)) return u;
        if(isAndroid) return 'https://github.com/sscodergaming-hue/chashm/releases/latest/download/Chashm-Android.apk';
        if(isWin) return 'https://github.com/sscodergaming-hue/chashm/releases/latest/download/Chashm-Windows-x64.zip';
        if(isLinux) return 'https://github.com/sscodergaming-hue/chashm#linux-wayland--hyprland--omarchy';
        return u || 'https://github.com/sscodergaming-hue/chashm/releases/latest';
      })();
      if (dl) { const a=document.createElement('a'); a.className='btn btn-sm btn-primary'; a.href=dl; a.target='_blank'; a.rel='noopener'; a.textContent=(/Android/i.test(navigator.userAgent)?'دانلود APK':'Download'); actions.appendChild(a); }
      const x=document.createElement('button'); x.className='btn btn-sm'; x.textContent='Later'; x.onclick=()=>{ localStorage.setItem('chashm_dismissed_version', v); bar.remove(); }; actions.appendChild(x);
      bar.appendChild(actions);
      document.body.appendChild(bar);
    } catch (e) { /* ignore */ }
  }

  async function bootAfterAuth() {
    let me;
    try { me = await api("/api/me", { redirectOn401: false }); } catch (e) { showAuthModal("login"); return; }
    state.user = me.user; state.isAdmin = !!me.isAdmin; state.csrf = me.csrfToken || "";
    app.quota = me.quota;
    renderChrome(); renderQuotaWidgets(); initLensLang();
    const hash = (location.hash || "").replace("#", "");
    const initial = PAGE_META[hash] && hash !== "plans" ? hash : "dashboard";
    showPage(initial, { hash: false });
    await Promise.all([ensurePlans(), loadPayments(true)]);
  }

  /* ====================================================================== global events */
  document.addEventListener("click", (e) => {
    const goto = e.target.closest("[data-goto]");
    if (goto) { e.preventDefault(); showPage(goto.getAttribute("data-goto")); return; }
    const pageBtn = e.target.closest("[data-page]");
    if (pageBtn) { e.preventDefault(); showPage(pageBtn.getAttribute("data-page")); return; }
    const openPay = e.target.closest("[data-payment-open]");
    if (openPay) { e.preventDefault(); openPaymentModal(Number(openPay.getAttribute("data-payment-open"))); return; }
    const buy = e.target.closest("[data-buy-plan]");
    if (buy) { e.preventDefault(); startPurchase(buy.getAttribute("data-buy-plan")); return; }
    const copyBtn = e.target.closest("[data-copy]");
    if (copyBtn) {
      e.preventDefault();
      const msgKey = copyBtn.getAttribute("data-copy-msg");
      copyText(copyBtn.getAttribute("data-copy") || "", msgKey ? t(msgKey) : undefined);
      return;
    }
    const revoke = e.target.closest("[data-revoke-session]");
    if (revoke) { e.preventDefault(); revokeSession(Number(revoke.getAttribute("data-revoke-session")), revoke.getAttribute("data-current") === "1"); return; }
    const prompt = e.target.closest("[data-prompt]");
    if (prompt) { e.preventDefault(); if (app.page !== "lens") showPage("lens"); lensPromptText(prompt.getAttribute("data-prompt")); return; }
    if (e.target.closest("[data-retry-plans]")) { app.plansLoaded = false; ensurePlans(); return; }
    if (e.target.closest("[data-retry-payments]")) { loadPayments(); return; }
    if (e.target.closest("[data-retry-sessions]")) { loadSessions(); return; }
  });

  document.addEventListener("chashm:lang", () => {
    setTopbar(app.page);
    renderChrome();
    renderQuotaWidgets();
    renderPlans();
    renderOrders();
    renderPaymentsList();
    renderDashboardPayments();
    renderDashboard();
    renderProfile();
    render2FA();
    renderSessions();
    initLensLang();
    renderLens();
    if (document.querySelector(".modal-backdrop")) { /* open modals keep their language until reopened */ }
  });

  document.addEventListener("DOMContentLoaded", async () => {
    document.getElementById("sideLogout").addEventListener("click", logout);
    document.getElementById("topLogout").addEventListener("click", logout);
    document.getElementById("pwForm").addEventListener("submit", changePassword);
    const profileForm = document.getElementById("profileForm");
    if (profileForm) profileForm.addEventListener("submit", saveProfile);
    const newTicketBtn = document.getElementById("newTicketBtn");
    if (newTicketBtn) newTicketBtn.addEventListener("click", openNewTicketModal);
    const capBtn = document.getElementById("enableAndroidCaptureBtn");
    if (capBtn) capBtn.addEventListener("click", () => {
      if (window.ChashmAndroid && window.ChashmAndroid.enableCaptureButton) { window.ChashmAndroid.enableCaptureButton(); }
      else { alert('این قابلیت داخل اپ اندروید چشم فعال است.'); }
    });
    const moreBtn = document.getElementById('topMoreBtn');
    const moreMenu = document.getElementById('topMoreMenu');
    if (moreBtn && moreMenu) {
      const closeMenu = ()=>{ moreMenu.hidden=true; moreMenu.style.display='none'; };
      const openMenu = ()=>{
        moreMenu.innerHTML = `
          <button type="button" class="nav-item" data-menu-page="dashboard">داشبورد / Dashboard</button>
          <button type="button" class="nav-item" data-menu-page="lens">چشم / Lens</button>
          <button type="button" class="nav-item" data-menu-page="plans">اشتراک / Plans</button>
          <button type="button" class="nav-item" data-menu-page="payments">پرداخت‌ها / Payments</button>
          <button type="button" class="nav-item" data-menu-page="security">امنیت / Security</button>
          <button type="button" class="nav-item" id="menuLogout">خروج / Logout</button>`;
        moreMenu.hidden=false; moreMenu.style.display='block';
        moreMenu.querySelectorAll('[data-menu-page]').forEach(b=>b.addEventListener('click', ()=>{ showPage(b.getAttribute('data-menu-page')); closeMenu(); }));
        const ml = moreMenu.querySelector('#menuLogout'); if (ml) ml.addEventListener('click', ()=>{ closeMenu(); logout(); });
      };
      moreBtn.addEventListener('click', (e)=>{ e.stopPropagation(); if (moreMenu.hidden) openMenu(); else closeMenu(); });
      document.addEventListener('click', (e)=>{ if (!moreMenu.hidden && !moreMenu.contains(e.target) && e.target!==moreBtn) closeMenu(); });
    }
    const logoutAllBtn = document.getElementById("logoutAllBtn");
    if (logoutAllBtn) logoutAllBtn.addEventListener("click", logoutAll);
    document.getElementById("paymentsRefresh").addEventListener("click", () => { loadPayments(); toast(t("common.loading"), "ok"); });
    bindLens();
    renderQuotaWidgets();
    try {
      const pending = localStorage.getItem('chashm_pending_capture') || window.__chashmPendingCapture;
      if (pending) {
        try { localStorage.removeItem('chashm_pending_capture'); } catch(e) {}
        window.__chashmPendingCapture = null;
        addLensDataUrl(pending, 'capture.png');
      }
    } catch(e) {}

    let me;
    try {
      me = await api("/api/me", { redirectOn401: false });
    } catch (e) {
      if (e && e.status === 401) { showAuthModal("login"); return; }
      return;
    }
    if (!me || !me.user) { showAuthModal("login"); return; }
    state.user = me.user; state.isAdmin = !!me.isAdmin; state.csrf = me.csrfToken || "";
    app.quota = me.quota;
    renderChrome();
    renderQuotaWidgets();
    initLensLang();
    checkAppUpdate();

    const hash = (location.hash || "").replace("#", "");
    const initial = PAGE_META[hash] && hash !== "plans" ? hash : "dashboard";
    showPage(initial, { hash: false });
    await Promise.all([ensurePlans(), loadPayments(true)]);

    // Pending plan chosen on the landing page before sign-in.
    let pending = "";
    try { pending = sessionStorage.getItem("chashm_pending_plan") || ""; sessionStorage.removeItem("chashm_pending_plan"); } catch (e) { pending = ""; }
    if (pending && app.plans.some((p) => p.id === pending)) {
      showPage("plans");
      if (hash === "plans" || pending) startPurchase(pending);
    } else if (hash === "plans") {
      showPage("plans", { hash: false });
    }

    window.addEventListener("hashchange", () => {
      const h = (location.hash || "").replace("#", "");
      if (PAGE_META[h] && h !== app.page) showPage(h, { hash: false });
    });
  });
})();
