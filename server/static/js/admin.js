/* Chashm admin panel: overview, receipt review, users, plans, settings, audit. */
(function () {
  "use strict";
  const C = Chashm;
  const { t, icon, api, escapeHtml: esc, toast, openModal, closeModal, confirmDialog,
    formatNumber, fmtDateTime, fmtDate, fmtRelative, statusBadge, errText, planName } = C;
  const state = C.state;

  const PAGE_META = {
    overview: ["admin.top.overview", "admin.top.overviewSub"],
    payments: ["admin.top.payments", "admin.top.paymentsSub"],
    users: ["admin.top.users", "admin.top.usersSub"],
    plans: ["admin.top.plans", "admin.top.plansSub"],
    settings: ["admin.top.settings", "admin.top.settingsSub"],
    audit: ["admin.top.audit", "admin.top.auditSub"],
  };

  const admin = {
    page: "overview",
    overview: null,
    overviewLoaded: false,
    payments: [],
    paymentsLoaded: false,
    paymentFilter: "all",
    paymentQuery: "",
    users: [],
    usersLoaded: false,
    userQuery: "",
    plans: [],
    plansLoaded: false,
    settings: null,
    audit: [],
    auditLoaded: false,
  };

  /* ====================================================================== chrome */
  function showDenied() {
    const shell = document.getElementById("adminShell");
    const denied = document.getElementById("adminDenied");
    const bottom = document.getElementById("adminBottomNav");
    if (shell) shell.hidden = true;
    if (bottom) bottom.hidden = true;
    if (denied) { denied.hidden = false; denied.style.display = "grid"; }
    C.hydrateIcons(denied || document);
    C.applyI18n(denied || document);
  }

  function setTopbar(page) {
    const meta = PAGE_META[page] || PAGE_META.overview;
    const title = document.getElementById("topTitle");
    const sub = document.getElementById("topSub");
    if (title) title.textContent = t(meta[0]);
    if (sub) sub.textContent = t(meta[1]);
  }

  function updatePendingCount(n) {
    const el = document.getElementById("navPendingCount");
    if (!el) return;
    const count = Number(n) || 0;
    el.textContent = String(count);
    el.hidden = count === 0;
  }

  function showPage(name, opts) {
    if (!PAGE_META[name]) name = "overview";
    admin.page = name;
    document.querySelectorAll(".page").forEach((el) => el.classList.toggle("active", el.id === "page-" + name));
    document.querySelectorAll("[data-page]").forEach((el) => el.classList.toggle("active", el.getAttribute("data-page") === name));
    setTopbar(name);
    if (!opts || opts.hash !== false) {
      try { history.replaceState(null, "", "#" + name); } catch (e) { /* ignore */ }
    }
    window.scrollTo({ top: 0, behavior: "auto" });
    if (name === "overview") loadOverview();
    else if (name === "payments") loadPayments();
    else if (name === "users") loadUsers();
    else if (name === "plans") loadPlans();
    else if (name === "settings") loadSettings();
    else if (name === "audit") loadAudit();
  }

  function errorBlock(msg, retryAttr) {
    return `<div class="empty">${icon("alert")}<div>${esc(msg)}</div>${retryAttr ? `<button type="button" class="btn btn-sm mt-1" data-${retryAttr}>${esc(t("common.retry"))}</button>` : ""}</div>`;
  }

  function handleAdminError(err) {
    if (err && err.status === 403) { showDenied(); return; }
    if (err && err.status === 401) return;
    toast(errText(err), "err");
  }

  /* ====================================================================== overview */
  async function loadOverview() {
    const statsBox = document.getElementById("overviewStats");
    if (!admin.overviewLoaded && statsBox && !statsBox.querySelector(".stat")) {
      statsBox.innerHTML = `<div class="loading-block" style="grid-column:1/-1"><span class="spinner lg"></span><span>${esc(t("common.loading"))}</span></div>`;
    }
    try {
      const data = await api("/api/admin/overview", { redirectOn401: false });
      admin.overview = data;
      admin.overviewLoaded = true;
      renderOverview();
    } catch (err) {
      if (statsBox) statsBox.innerHTML = errorBlock(errText(err), "retry-overview");
      handleAdminError(err);
    }
  }

  function renderOverview() {
    const data = admin.overview;
    if (!data) return;
    const totals = data.totals || {};
    updatePendingCount(totals.pendingPayments);
    const statsBox = document.getElementById("overviewStats");
    if (statsBox) {
      const cards = [
        { icon: "users", cls: "", label: t("admin.st.users"), value: formatNumber(totals.users) },
        { icon: "crown", cls: "blue", label: t("admin.st.paid"), value: formatNumber(totals.paidUsers) },
        { icon: "clock", cls: "warn", label: t("admin.st.pending"), value: formatNumber(totals.pendingPayments) },
        { icon: "wallet", cls: "", label: t("admin.st.revenue"), value: formatNumber(totals.revenue) + " <span class=\"small muted\" style=\"font-weight:600\">" + esc(t("admin.st.toman")) + "</span>" },
        { icon: "eye", cls: "blue", label: t("admin.st.searchesToday"), value: formatNumber(totals.searchesToday) },
        { icon: "chart", cls: "", label: t("admin.st.searchesWeek"), value: formatNumber(totals.searchesWeek) },
        { icon: "user", cls: "blue", label: t("admin.st.newWeek"), value: formatNumber(totals.newUsersWeek) },
      ];
      statsBox.innerHTML = cards.map((c) => `<div class="stat">
        <div class="stat-icon ${c.cls}">${icon(c.icon)}</div>
        <div class="grow"><div class="val">${c.value}</div><div class="lbl">${esc(c.label)}</div></div>
      </div>`).join("");
    }
    const warnBox = document.getElementById("overviewWarnings");
    if (warnBox) {
      const warnings = [];
      if (!data.paymentConfigured) warnings.push(t("admin.warnPayment"));
      if (!data.upstreamConfigured) warnings.push(t("admin.warnUpstream"));
      warnBox.innerHTML = warnings.length
        ? `<div class="alert alert-warn" style="margin-bottom:1rem">${icon("alert")}<div class="grow">${warnings.map((w) => `<div>${esc(w)}</div>`).join("")}</div>
            <button type="button" class="btn btn-sm" data-goto="settings">${esc(t("admin.goSettings"))}</button></div>`
        : "";
    }
    const pendingBox = document.getElementById("overviewPending");
    if (pendingBox) {
      const list = data.pending || [];
      if (!list.length) {
        pendingBox.innerHTML = `<div class="empty">${icon("check")}<div>${esc(t("admin.noPending"))}</div></div>`;
      } else {
        pendingBox.innerHTML = `<div class="list-plain">${list.map((p) => `<div class="list-row">
          <span class="l-icon">${icon("receipt")}</span>
          <div class="grow">
            <div class="l-title">${esc(p.username)} · ${esc(planName(p.plan_id))} <span class="muted small">${esc(formatNumber(p.amount))} ${esc(t("common.toman"))}</span></div>
            <div class="l-sub"><span class="latin">${esc(p.ref_code)}</span> · ${esc(fmtRelative(p.updated_at))}</div>
          </div>
          <button type="button" class="btn btn-primary btn-sm" data-review="${p.id}">${icon("search")}<span>${esc(t("admin.review"))}</span></button>
        </div>`).join("")}</div>`;
      }
    }
    const auditBox = document.getElementById("overviewAudit");
    if (auditBox) auditBox.innerHTML = auditListHtml(data.recentAudit || []);
  }

  function auditActionLabel(action) {
    const key = "admin.event." + action;
    const table = C.I18N[state.lang] || C.I18N.fa;
    if (table[key] !== undefined) return t(key);
    if (C.I18N.fa[key] !== undefined) return t(key);
    return action || "—";
  }

  function auditListHtml(entries) {
    if (!entries.length) return `<div class="empty">${icon("doc")}<div>${esc(t("admin.auditEmpty"))}</div></div>`;
    return `<div class="list-plain">${entries.slice(0, 8).map((e) => `<div class="list-row">
      <span class="l-icon">${icon("clock")}</span>
      <div class="grow">
        <div class="l-title">${esc(auditActionLabel(e.action))}</div>
        <div class="l-sub"><span class="strong">${esc(e.actor_username || "—")}</span> · ${esc(fmtDateTime(e.created_at))}${e.target ? " · <span class=\"latin\">" + esc(e.target) + "</span>" : ""}</div>
      </div>
    </div>`).join("")}</div>`;
  }

  /* ====================================================================== payments */
  function paymentFilterLabel(status) {
    return status === "all" ? t("admin.filter.all") : t("status." + status);
  }

  async function loadPayments() {
    const box = document.getElementById("paymentsTable");
    if (box && !admin.paymentsLoaded) box.innerHTML = `<div class="loading-block"><span class="spinner"></span><span>${esc(t("common.loading"))}</span></div>`;
    const params = new URLSearchParams();
    params.set("status", admin.paymentFilter || "all");
    if (admin.paymentQuery) params.set("q", admin.paymentQuery);
    try {
      const data = await api("/api/admin/payments?" + params.toString(), { redirectOn401: false });
      admin.payments = data.payments || [];
      admin.paymentsLoaded = true;
      renderPaymentsTable();
    } catch (err) {
      if (box) box.innerHTML = errorBlock(errText(err), "retry-pay-admin");
      handleAdminError(err);
    }
  }

  function renderPaymentsTable() {
    const box = document.getElementById("paymentsTable");
    if (!box) return;
    const list = admin.payments;
    if (!list.length) {
      box.innerHTML = `<div class="empty">${icon("receipt")}<div>${esc(t("admin.noPayments"))}</div></div>`;
      return;
    }
    const rows = list.map((p) => {
      const actionable = p.status === "pending_review" || p.status === "pending_receipt";
      return `<tr class="clickable" data-review="${p.id}">
        <td class="latin">#${p.id}</td>
        <td><span class="strong">${esc(p.username || "—")}</span><div class="muted small ltr">${esc(p.email || "—")}</div></td>
        <td><span class="badge badge-brand">${esc(planName(p.plan_id))}</span></td>
        <td class="nowrap">${esc(formatNumber(p.amount))} <span class="muted small">${esc(t("common.toman"))}</span></td>
        <td class="latin small">${esc(p.ref_code)}</td>
        <td>${statusBadge(p.status)}</td>
        <td class="latin small">${esc(p.transfer_date || "—")}</td>
        <td class="small nowrap">${esc(fmtDateTime(p.created_at))}</td>
        <td><button type="button" class="btn btn-sm ${actionable ? "btn-primary" : "btn-soft"}" data-review="${p.id}">${icon("search")}<span>${esc(actionable ? t("admin.review") : t("common.view"))}</span></button></td>
      </tr>`;
    }).join("");
    box.innerHTML = `<div class="table-scroll"><table class="pay-table">
      <thead><tr>
        <th>${esc(t("admin.th.id"))}</th><th>${esc(t("admin.th.user"))}</th><th>${esc(t("admin.th.plan"))}</th>
        <th>${esc(t("admin.th.amount"))}</th><th>${esc(t("admin.th.ref"))}</th><th>${esc(t("admin.th.status"))}</th>
        <th>${esc(t("admin.th.transfer"))}</th><th>${esc(t("admin.th.created"))}</th><th></th>
      </tr></thead><tbody>${rows}</tbody></table></div>`;
  }

  function formatCard(value) {
    const digits = String(value || "").replace(/\D/g, "");
    return digits ? digits.replace(/(.{4})/g, "$1 ").trim() : "—";
  }

  function timelineHtml(p, withAdminNotes) {
    const events = p.events || [];
    if (!events.length) return `<div class="muted small">${esc(t("common.none"))}</div>`;
    return events.map((e) => {
      const rejected = e.status === "rejected";
      const note = (withAdminNotes && e.note && e.status !== "pending_receipt" && e.status !== "pending_review" && e.status !== "cancelled") ? e.note : "";
      return `<div class="status-step${rejected ? " rejected" : ""}">
        <div class="st-title">${esc(t("pay.event." + e.status))}</div>
        <div class="st-meta">${esc(e.actor_role === "admin" ? t("pay.byAdmin") : t("pay.byUser"))} · ${esc(fmtDateTime(e.created_at))}</div>
        ${note ? `<div class="st-note">${esc(note)}</div>` : ""}
      </div>`;
    }).join("");
  }

  async function openReview(pid) {
    let modal = openModal({
      title: t("admin.reviewTitle", { id: pid }),
      html: `<div class="loading-block"><span class="spinner lg"></span><span>${esc(t("common.loading"))}</span></div>`,
      wide: true,
      onMount: ({ root }) => { root.setAttribute("data-review-root", "1"); },
    });
    async function refresh() {
      try {
        const p = await api("/api/admin/payments/" + pid, { redirectOn401: false });
        renderReview(modal, p, refresh);
      } catch (err) {
        modal.body.innerHTML = errorBlock(errText(err), "");
        handleAdminError(err);
      }
    }
    await refresh();
  }

  function renderReview(m, p, refresh) {
    const title = m.backdrop.querySelector(".modal-head h3");
    if (title) title.textContent = t("admin.reviewTitle", { id: p.id });
    const card = p.card || {};
    const lang = state.lang;
    const cardNote = card["payment_note_" + lang] || card.payment_note_fa || "";
    const pending = p.status === "pending_review";

    let receiptHtml;
    if (p.has_receipt) {
      receiptHtml = `<div class="receipt-frame" id="receiptFrame">
          <div class="loading-block" id="receiptLoading">${icon("image")}<span>${esc(t("admin.receiptLoading"))}</span></div>
          <img id="adminReceiptImg" alt="${esc(t("pay.receiptLabel"))}" hidden>
          <div class="empty" id="receiptFailed" hidden>${icon("alert")}<div>${esc(t("admin.receiptError"))}</div></div>
        </div>
        <div class="hint center" style="margin-top:.4rem">${esc(t("admin.receiptZoom"))}</div>`;
    } else {
      receiptHtml = `<div class="receipt-frame"><div class="empty">${icon("image")}<div>${esc(t("admin.receiptMissing"))}</div></div></div>`;
    }

    const actionsHtml = pending ? `
      <div class="card card-pad-sm" style="border-color:var(--border-strong)">
        <div class="card-title">${icon("check")}<span>${esc(t("admin.approve"))}</span></div>
        <div class="field">
          <label for="approveNote">${esc(t("admin.approveNote"))}</label>
          <input class="input" id="approveNote" maxlength="500" placeholder="${esc(t("admin.approveNotePh"))}">
        </div>
        <button type="button" class="btn btn-primary btn-block" id="approveBtn">${icon("check")}<span>${esc(t("admin.approve"))}</span></button>
        <hr class="divider">
        <div class="field">
          <label for="rejectNote">${esc(t("admin.rejectNote"))}</label>
          <textarea class="textarea" id="rejectNote" rows="2" maxlength="500" placeholder="${esc(t("admin.rejectNotePh"))}" style="min-height:74px"></textarea>
        </div>
        <button type="button" class="btn btn-danger btn-block" id="rejectBtn">${icon("x")}<span>${esc(t("admin.reject"))}</span></button>
      </div>` : "";

    m.body.innerHTML = `<div class="pay-detail-grid">
      <div class="stack">
        ${receiptHtml}
        <div class="card card-pad-sm">
          <div class="card-title">${icon("user")}<span>${esc(t("admin.userInfo"))}</span></div>
          <div class="kv">
            <div class="kv-row"><span class="k">${esc(t("common.username"))}</span><span class="v">${esc(p.username || "—")}</span></div>
            <div class="kv-row"><span class="k">${esc(t("common.email"))}</span><span class="v ltr">${esc(p.email || "—")}</span></div>
            <div class="kv-row"><span class="k">${esc(t("admin.userPlanNow"))}</span><span class="v">${esc(planName((p.user && p.user.plan) || p.plan_id))}</span></div>
          </div>
        </div>
      </div>
      <div class="stack">
        <div class="order-card">
          <span class="plan-ico">${icon("crown")}</span>
          <div class="grow">
            <div class="row between"><span class="strong">${esc(planName(p.plan_id))}</span>${statusBadge(p.status)}</div>
            <div class="small muted" style="margin-top:.15rem">#${p.id} · <span class="latin">${esc(p.ref_code)}</span></div>
          </div>
        </div>
        <div class="card card-pad-sm">
          <div class="card-title">${icon("receipt")}<span>${esc(t("admin.orderInfo"))}</span></div>
          <div class="kv">
            <div class="kv-row"><span class="k">${esc(t("common.amount"))}</span><span class="v strong">${esc(formatNumber(p.amount))} ${esc(t("common.toman"))}</span></div>
            <div class="kv-row"><span class="k">${esc(t("pay.transferDateLabel"))}</span><span class="v latin">${esc(p.transfer_date || "—")}</span></div>
            <div class="kv-row"><span class="k">${esc(t("pay.trackingLabel"))}</span><span class="v latin">${esc(p.tracking_code || "—")}</span></div>
            ${p.user_note ? `<div class="kv-row top"><span class="k">${esc(t("pay.userNote"))}</span><span class="v" style="font-weight:500">${esc(p.user_note)}</span></div>` : ""}
            ${p.admin_note ? `<div class="kv-row top"><span class="k">${esc(t("pay.adminNote"))}</span><span class="v" style="font-weight:500">${esc(p.admin_note)}</span></div>` : ""}
            <div class="kv-row"><span class="k">${esc(t("pay.createdAt"))}</span><span class="v">${esc(fmtDateTime(p.created_at))}</span></div>
            <div class="kv-row"><span class="k">${esc(t("pay.updated"))}</span><span class="v">${esc(fmtDateTime(p.updated_at))}</span></div>
            ${p.reviewed_at ? `<div class="kv-row"><span class="k">${esc(t("admin.review"))}</span><span class="v">${esc(fmtDateTime(p.reviewed_at))}</span></div>` : ""}
          </div>
        </div>
        <div class="card card-pad-sm" style="background:var(--surface-2)">
          <div class="card-title">${icon("card")}<span>${esc(t("admin.cardSnapshot"))}</span></div>
          <div class="card-transfer" style="margin:0">
            <div class="ct-bank">${icon("bank")}<span>${esc(card.bank_name || "—")}</span></div>
            <div class="ct-number"><span class="latin">${esc(formatCard(card.card_number))}</span></div>
            <div class="ct-holder">${esc(t("pay.holder"))}: <strong>${esc(card.card_holder || "—")}</strong></div>
            ${cardNote ? `<div class="small muted" style="margin-top:.6rem;line-height:1.8">${esc(cardNote)}</div>` : ""}
          </div>
        </div>
        <div class="card card-pad-sm">
          <div class="card-title">${icon("clock")}<span>${esc(t("pay.timeline"))}</span></div>
          ${timelineHtml(p, true)}
        </div>
        ${actionsHtml}
      </div>
    </div>
    <div class="modal-foot"><button type="button" class="btn btn-ghost" data-close-review>${esc(t("common.close"))}</button></div>`;

    m.body.querySelectorAll("[data-close-review]").forEach((b) => b.addEventListener("click", () => closeModal(m.backdrop)));
    const root = m.body;

    if (p.has_receipt) {
      const img = root.querySelector("#adminReceiptImg");
      const loading = root.querySelector("#receiptLoading");
      const failed = root.querySelector("#receiptFailed");
      img.addEventListener("load", () => { loading.hidden = true; img.hidden = false; });
      img.addEventListener("error", () => { loading.hidden = true; failed.hidden = false; });
      img.addEventListener("click", () => {
        openModal({ title: t("pay.receiptLabel"), wide: true, html: `<img src="${img.src}" alt="" style="width:100%;border-radius:12px">` });
      });
      img.src = "/api/admin/payments/" + encodeURIComponent(p.id) + "/receipt?t=" + Date.now();
    }

    if (pending) {
      const approveBtn = root.querySelector("#approveBtn");
      const rejectBtn = root.querySelector("#rejectBtn");
      approveBtn.addEventListener("click", async () => {
        const note = (root.querySelector("#approveNote").value || "").trim();
        if (!(await confirmDialog({ title: t("admin.approve"), body: t("plans.confirmBody", { plan: planName(p.plan_id), amount: formatNumber(p.amount) }), confirmText: t("admin.approve") }))) return;
        approveBtn.disabled = true;
        const orig = approveBtn.innerHTML;
        approveBtn.innerHTML = `<span class="spinner"></span><span>${esc(t("common.loading"))}</span>`;
        try {
          const res = await api("/api/admin/payments/" + p.id + "/approve", { method: "POST", body: { note }, redirectOn401: false });
          toast(res.already ? t("admin.alreadyApproved") : t("admin.approved"), "ok");
          await refresh();
          afterReviewChange();
        } catch (err) {
          toast(errText(err), "err");
          approveBtn.disabled = false;
          approveBtn.innerHTML = orig;
        }
      });
      rejectBtn.addEventListener("click", async () => {
        const note = (root.querySelector("#rejectNote").value || "").trim();
        if (note.length < 3) { toast(t("admin.rejectNeedNote"), "err"); root.querySelector("#rejectNote").focus(); return; }
        if (!(await confirmDialog({ title: t("admin.reject"), body: note, confirmText: t("admin.reject"), danger: true }))) return;
        rejectBtn.disabled = true;
        const orig = rejectBtn.innerHTML;
        rejectBtn.innerHTML = `<span class="spinner"></span><span>${esc(t("common.loading"))}</span>`;
        try {
          await api("/api/admin/payments/" + p.id + "/reject", { method: "POST", body: { note }, redirectOn401: false });
          toast(t("admin.rejected"), "ok");
          await refresh();
          afterReviewChange();
        } catch (err) {
          toast(errText(err), "err");
          rejectBtn.disabled = false;
          rejectBtn.innerHTML = orig;
        }
      });
    }
  }

  function afterReviewChange() {
    loadPayments();
    if (admin.overviewLoaded) loadOverview();
    if (admin.auditLoaded) loadAudit();
  }

  /* ====================================================================== users */
  async function loadUsers() {
    const box = document.getElementById("usersTable");
    if (box && !admin.usersLoaded) box.innerHTML = `<div class="loading-block"><span class="spinner"></span><span>${esc(t("common.loading"))}</span></div>`;
    const params = new URLSearchParams();
    if (admin.userQuery) params.set("q", admin.userQuery);
    try {
      const data = await api("/api/admin/users" + (params.toString() ? "?" + params.toString() : ""), { redirectOn401: false });
      admin.users = data.users || [];
      admin.usersLoaded = true;
      renderUsersTable();
    } catch (err) {
      if (box) box.innerHTML = errorBlock(errText(err), "retry-users-admin");
      handleAdminError(err);
    }
  }

  function renderUsersTable() {
    const box = document.getElementById("usersTable");
    if (!box) return;
    const list = admin.users;
    if (!list.length) {
      box.innerHTML = `<div class="empty">${icon("users")}<div>${esc(t("admin.noUsers"))}</div></div>`;
      return;
    }
    const rows = list.map((u) => {
      const q = u.quota || {};
      const disabled = !!u.disabled;
      return `<tr class="clickable" data-edit-user="${u.id}">
        <td class="latin">#${u.id}</td>
        <td><span class="strong">${esc(u.username)}</span>${u.id === state.user.id ? ` <span class="badge badge-brand">${esc(t("sec.sessionCurrent"))}</span>` : ""}<div class="muted small ltr">${esc(u.email || "—")}</div></td>
        <td><span class="badge ${u.role === "admin" ? "badge-brand" : ""}">${esc(u.role === "admin" ? t("sec.roleAdmin") : t("sec.roleUser"))}</span></td>
        <td>${esc(planName(q.plan_id || u.plan))}</td>
        <td class="nowrap">${esc(formatNumber(q.quota_used))} / ${esc(formatNumber(q.quota_limit))}</td>
        <td class="small nowrap">${esc(q.paid && u.plan_expires_at ? fmtDate(u.plan_expires_at) : "—")}</td>
        <td>${disabled ? `<span class="badge badge-danger">${icon("ban")}${esc(t("admin.disabledLabel"))}</span>` : `<span class="badge badge-ok">${icon("check")}${esc(t("common.yes"))}</span>`}</td>
        <td class="small nowrap">${esc(fmtRelative(u.created_at))}</td>
        <td><button type="button" class="btn btn-sm btn-soft" data-edit-user="${u.id}">${icon("edit")}<span>${esc(t("common.edit"))}</span></button></td>
      </tr>`;
    }).join("");
    box.innerHTML = `<div class="table-scroll"><table class="pay-table">
      <thead><tr>
        <th>${esc(t("admin.th.id"))}</th><th>${esc(t("admin.th.user"))}</th><th>${esc(t("admin.th.role"))}</th>
        <th>${esc(t("admin.th.plan"))}</th><th>${esc(t("admin.th.quota"))}</th><th>${esc(t("admin.th.expires"))}</th>
        <th>${esc(t("admin.th.disabled"))}</th><th>${esc(t("admin.th.created"))}</th><th></th>
      </tr></thead><tbody>${rows}</tbody></table></div>`;
  }

  function openUserModal(uid) {
    const u = admin.users.find((x) => x.id === uid);
    if (!u) return;
    const self = uid === state.user.id;
    const q = u.quota || {};
    const currentPlan = q.plan_id || u.plan;
    const m = openModal({
      title: t("admin.editUser", { name: u.username }),
      html: `
        ${self ? `<div class="alert alert-info">${icon("info")}<span>${esc(t("admin.selfEditWarn"))}</span></div>` : ""}
        <div class="form-error" id="userEditError" hidden></div>
        <div class="kv" style="margin-bottom:.9rem">
          <div class="kv-row"><span class="k">${esc(t("common.username"))}</span><span class="v ltr">${esc(u.username)}</span></div>
          <div class="kv-row"><span class="k">${esc(t("common.email"))}</span><span class="v ltr">${esc(u.email || "—")}</span></div>
          <div class="kv-row"><span class="k">${esc(t("sec.role"))}</span><span class="v">${esc(u.role === "admin" ? t("sec.roleAdmin") : t("sec.roleUser"))}</span></div>
          <div class="kv-row"><span class="k">${esc(t("admin.th.quota"))}</span><span class="v">${esc(formatNumber(q.quota_used))} / ${esc(formatNumber(q.quota_limit))}</span></div>
          <div class="kv-row"><span class="k">${esc(t("admin.th.expires"))}</span><span class="v">${esc(u.plan_expires_at ? fmtDateTime(u.plan_expires_at) : "—")}</span></div>
          <div class="kv-row"><span class="k">${esc(t("sec.2fa"))}</span><span class="v">${u.totp_enabled ? '<span class="badge badge-ok">'+esc(t("sec.2faStatusOn"))+'</span>' : '<span class="badge">'+esc(t("sec.2faStatusOff"))+'</span>'}</span></div>
          <div class="kv-row"><span class="k">${esc(t("sec.joined"))}</span><span class="v">${esc(fmtDateTime(u.created_at))}</span></div>
        </div>
        <form id="userEditForm" class="stack" novalidate>
          <div class="field">
            <label for="uPlan">${esc(t("admin.planSelect"))}</label>
            <select class="select" id="uPlan" ${self ? "disabled" : ""}>
              <option value="free" ${currentPlan === "free" ? "selected" : ""}>${esc(t("admin.planFree"))}</option>
              <option value="plus" ${currentPlan === "plus" ? "selected" : ""}>${esc(t("admin.planPlus"))}</option>
              <option value="pro" ${currentPlan === "pro" ? "selected" : ""}>${esc(t("admin.planPro"))}</option>
            </select>
          </div>
          <div class="field">
            <label for="uExtend">${esc(t("admin.extendDays"))}</label>
            <input class="input ltr" id="uExtend" type="number" min="1" max="3650" step="1" value="" placeholder="0" inputmode="numeric">
            <span class="hint">${esc(t("admin.extendHint"))}</span>
          </div>
          <label class="switch"><input type="checkbox" id="uDisabled" ${u.disabled ? "checked" : ""} ${self ? "disabled" : ""}><span>${esc(t("admin.disabledLabel"))}</span></label>
          <div class="field">
            <label for="uNote">${esc(t("admin.noteLabel"))}</label>
            <input class="input" id="uNote" maxlength="300" autocomplete="off">
          </div>
        </form>`,
      onMount: ({ footer }) => {
        const cancel = document.createElement("button");
        cancel.type = "button"; cancel.className = "btn btn-ghost"; cancel.textContent = t("common.cancel");
        cancel.addEventListener("click", () => closeModal(m.backdrop));
        const resetPw = document.createElement("button");
        resetPw.type = "button"; resetPw.className = "btn btn-danger btn-sm"; resetPw.innerHTML = icon("key") + "<span>" + esc(t("admin.resetPassword")) + "</span>";
        const save = document.createElement("button");
        save.type = "button"; save.className = "btn btn-primary"; save.innerHTML = icon("save") + "<span>" + esc(t("admin.saveUser")) + "</span>";
        footer.append(resetPw, cancel, save);
        resetPw.addEventListener("click", async () => {
          const ok = await confirmDialog({ title: t("admin.resetPassword"), body: t("admin.resetPasswordConfirm"), confirmText: t("admin.resetPassword"), danger: true });
          if (!ok) return;
          resetPw.disabled = true;
          const orig = resetPw.innerHTML;
          resetPw.innerHTML = `<span class="spinner"></span>`;
          try {
            const res = await api("/api/admin/users/" + uid + "/reset-password", { method: "POST", body: {}, redirectOn401: false });
            const temp = res.temporaryPassword || "";
            const msg = temp
              ? `<div class="stack"><div>${esc(t("admin.resetPasswordDone"))}</div><div class="field"><label>${esc(t("admin.tempPassword"))}</label><div class="row" style="gap:.5rem"><input class="input ltr" id="tmpPwOut" readonly value="${esc(temp)}"><button type="button" class="btn btn-sm" id="copyTmpPw">${icon("copy")}<span>${esc(t("admin.copyTempPassword"))}</span></button></div></div></div>`
              : `<div>${esc(t("admin.resetPasswordDone"))}</div>`;
            openModal({ title: t("admin.resetPassword"), html: msg, onMount: ({ root }) => {
              const btn = root.querySelector("#copyTmpPw");
              if (btn) btn.addEventListener("click", () => C.copyText(temp, t("common.copied")));
            }});
            toast(t("admin.resetPasswordDone"), "ok");
            if (admin.auditLoaded) loadAudit();
          } catch (err) {
            showErr(errText(err));
          } finally {
            resetPw.disabled = false;
            resetPw.innerHTML = orig;
          }
        });
        const errBox = m.body.querySelector("#userEditError");
        function showErr(msg) { errBox.textContent = msg; errBox.hidden = false; }
        save.addEventListener("click", async () => {
          errBox.hidden = true;
          const payload = {};
          const planEl = m.body.querySelector("#uPlan");
          const extendEl = m.body.querySelector("#uExtend");
          const disabledEl = m.body.querySelector("#uDisabled");
          if (!self) {
            if (planEl.value !== currentPlan) payload.plan = planEl.value;
            if (disabledEl.checked !== !!u.disabled) payload.disabled = disabledEl.checked;
          }
          const extendRaw = (extendEl.value || "").trim();
          if (extendRaw && extendRaw !== "0") {
            const days = Number(extendRaw);
            if (!Number.isInteger(days) || days < 1 || days > 3650) { showErr(t("admin.extendInvalid")); return; }
            const planAfter = payload.plan || currentPlan;
            if (planAfter === "free") { showErr(t("admin.extendNeedPaid")); return; }
            payload.extend_days = days;
          }
          if (!Object.keys(payload).length) { toast(t("admin.nothingToUpdate"), "err"); return; }
          const note = (m.body.querySelector("#uNote").value || "").trim();
          if (note) payload.note = note;
          save.disabled = true;
          const orig = save.innerHTML;
          save.innerHTML = `<span class="spinner"></span><span>${esc(t("common.loading"))}</span>`;
          try {
            const res = await api("/api/admin/users/" + uid, { method: "PATCH", body: payload, redirectOn401: false });
            const idx = admin.users.findIndex((x) => x.id === uid);
            if (idx >= 0 && res.user) admin.users[idx] = res.user;
            closeModal(m.backdrop);
            toast(t("admin.userSaved"), "ok");
            renderUsersTable();
            if (admin.overviewLoaded) loadOverview();
            if (admin.auditLoaded) loadAudit();
          } catch (err) {
            showErr(errText(err));
            save.disabled = false;
            save.innerHTML = orig;
          }
        });
      },
    });
  }

  /* ====================================================================== plans */
  async function loadPlans() {
    const box = document.getElementById("plansEditor");
    if (box && !admin.plansLoaded) box.innerHTML = `<div class="loading-block"><span class="spinner lg"></span><span>${esc(t("common.loading"))}</span></div>`;
    try {
      const data = await api("/api/admin/plans", { redirectOn401: false });
      admin.plans = data.plans || [];
      admin.plansLoaded = true;
      renderPlans();
    } catch (err) {
      if (box) box.innerHTML = errorBlock(errText(err), "retry-plans-admin");
      handleAdminError(err);
    }
  }

  function renderPlans() {
    const box = document.getElementById("plansEditor");
    if (!box || !admin.plansLoaded) return;
    if (!admin.plans.length) {
      box.innerHTML = `<div class="card"><div class="empty">${icon("crown")}<div>${esc(t("common.none"))}</div></div></div>`;
      return;
    }
    box.innerHTML = admin.plans.map((p) => {
      const isFree = p.id === "free";
      return `<form class="card stack plan-form" data-plan-form="${esc(p.id)}" novalidate>
        <div class="row between">
          <div class="card-title" style="margin:0">${icon("crown")}<span>${esc(p.id === "free" ? t("admin.planFree") : p.id === "plus" ? t("admin.planPlus") : t("admin.planPro"))}</span><span class="badge badge-brand latin">${esc(p.id)}</span></div>
          ${p.active ? `<span class="badge badge-ok">${icon("check")}${esc(t("admin.planActive"))}</span>` : `<span class="badge badge-danger">${icon("ban")}${esc(t("plans.unavailable"))}</span>`}
        </div>
        <div class="form-error" data-plan-error hidden></div>
        ${isFree ? `<div class="alert alert-info">${icon("info")}<span>${esc(t("admin.planFreeNote"))}</span></div>` : ""}
        <div class="plan-editor">
          <div class="field">
            <label for="pf-${esc(p.id)}-name_fa">${esc(t("admin.planNameFa"))}</label>
            <input class="input" id="pf-${esc(p.id)}-name_fa" name="name_fa" value="${esc(p.name_fa)}" maxlength="80" required>
          </div>
          <div class="field">
            <label for="pf-${esc(p.id)}-name_en">${esc(t("admin.planNameEn"))}</label>
            <input class="input ltr" id="pf-${esc(p.id)}-name_en" name="name_en" value="${esc(p.name_en)}" maxlength="80" dir="ltr" required>
          </div>
          <div class="field">
            <label for="pf-${esc(p.id)}-price">${esc(t("admin.planPrice"))}</label>
            <input class="input ltr" id="pf-${esc(p.id)}-price" name="price" type="number" min="0" step="1000" value="${esc(p.price)}" ${isFree ? "disabled" : ""}>
          </div>
          <div class="field">
            <label for="pf-${esc(p.id)}-quota">${esc(t("admin.planQuota"))}</label>
            <input class="input ltr" id="pf-${esc(p.id)}-quota" name="quota" type="number" min="1" step="1" value="${esc(p.quota)}" required>
          </div>
          <div class="field">
            <label for="pf-${esc(p.id)}-period">${esc(t("admin.planPeriod"))}</label>
            <select class="select" id="pf-${esc(p.id)}-period" name="period">
              <option value="week" ${p.period === "week" ? "selected" : ""}>${esc(t("admin.periodWeek"))}</option>
              <option value="month" ${p.period === "month" ? "selected" : ""}>${esc(t("admin.periodMonth"))}</option>
            </select>
          </div>
          <div class="field">
            <label for="pf-${esc(p.id)}-duration">${esc(t("admin.planDuration"))}</label>
            <input class="input ltr" id="pf-${esc(p.id)}-duration" name="duration_days" type="number" min="0" step="1" value="${esc(p.duration_days)}" ${isFree ? "disabled" : ""}>
          </div>
          <div class="field">
            <label for="pf-${esc(p.id)}-sort">${esc(t("admin.planSort"))}</label>
            <input class="input ltr" id="pf-${esc(p.id)}-sort" name="sort" type="number" step="1" value="${esc(p.sort)}">
          </div>
          <div class="field" style="justify-content:flex-end">
            <label class="switch"><input type="checkbox" name="active" ${p.active ? "checked" : ""}><span>${esc(t("admin.planActive"))}</span></label>
          </div>
          <div class="field" style="grid-column:1/-1">
            <label for="pf-${esc(p.id)}-features_fa">${esc(t("admin.planFeaturesFa"))}</label>
            <textarea class="textarea" id="pf-${esc(p.id)}-features_fa" name="features_fa" rows="5" maxlength="3000">${esc(p.features_fa)}</textarea>
          </div>
          <div class="field" style="grid-column:1/-1">
            <label for="pf-${esc(p.id)}-features_en">${esc(t("admin.planFeaturesEn"))}</label>
            <textarea class="textarea ltr" id="pf-${esc(p.id)}-features_en" name="features_en" rows="5" maxlength="3000" dir="ltr">${esc(p.features_en)}</textarea>
          </div>
        </div>
        <div class="row"><button type="submit" class="btn btn-primary" data-plan-save="${esc(p.id)}">${icon("save")}<span>${esc(t("admin.savePlan"))}</span></button></div>
      </form>`;
    }).join("");

    box.querySelectorAll("[data-plan-form]").forEach((form) => {
      form.addEventListener("submit", async (e) => {
        e.preventDefault();
        const planId = form.getAttribute("data-plan-form");
        const errBox = form.querySelector("[data-plan-error]");
        errBox.hidden = true;
        const btn = form.querySelector("[data-plan-save]");
        const orig = btn.innerHTML;
        const data = {
          name_fa: form.elements.name_fa.value.trim(),
          name_en: form.elements.name_en.value.trim(),
          price: Number(form.elements.price.value || 0),
          quota: Number(form.elements.quota.value || 0),
          period: form.elements.period.value,
          duration_days: Number(form.elements.duration_days.value || 0),
          sort: Number(form.elements.sort.value || 0),
          active: form.elements.active.checked,
          features_fa: form.elements.features_fa.value.trim(),
          features_en: form.elements.features_en.value.trim(),
        };
        btn.disabled = true;
        btn.innerHTML = `<span class="spinner"></span><span>${esc(t("common.loading"))}</span>`;
        try {
          const res = await api("/api/admin/plans/" + planId, { method: "PUT", body: data, redirectOn401: false });
          const idx = admin.plans.findIndex((x) => x.id === planId);
          if (idx >= 0 && res.plan) admin.plans[idx] = res.plan;
          toast(t("admin.planUpdated", { name: state.lang === "fa" ? data.name_fa : data.name_en }), "ok");
          renderPlans();
          if (admin.auditLoaded) loadAudit();
        } catch (err) {
          errBox.textContent = errText(err);
          errBox.hidden = false;
          btn.disabled = false;
          btn.innerHTML = orig;
        }
      });
    });
  }

  /* ====================================================================== settings */
  async function loadSettings() {
    try {
      const data = await api("/api/admin/settings", { redirectOn401: false });
      admin.settings = data;
      fillSettings(data);
    } catch (err) {
      toast(errText(err), "err");
      handleAdminError(err);
    }
  }

  function fillSettings(s) {
    const set = (id, value) => { const el = document.getElementById(id); if (el) el.value = value === null || value === undefined ? "" : String(value); };
    set("setCardNumber", s.card_number || "");
    set("setCardHolder", s.card_holder || "");
    set("setBankName", s.bank_name || "");
    set("setSupport", s.support_contact || "");
    set("setNoteFa", s.payment_note_fa || "");
    set("setNoteEn", s.payment_note_en || "");
    set("setSiteName", s.site_name || "");
    set("setUpstreamBase", s.upstream_base_url || "");
    set("setUpstreamModel", s.upstream_model || "");
    set("setUpstreamModelFree", s.upstream_model_free || "");
    set("setUpstreamModelPlus", s.upstream_model_plus || "");
    set("setUpstreamModelPro", s.upstream_model_pro || "");
    set("setMaxTokensFree", s.max_tokens_free || "400");
    set("setMaxTokensPlus", s.max_tokens_plus || "800");
    set("setMaxTokensPro", s.max_tokens_pro || "1600");
    set("setHistoryFree", s.history_free || "6");
    set("setHistoryPlus", s.history_plus || "12");
    set("setHistoryPro", s.history_pro || "24");
    set("setLatestVersion", s.latest_version || "");
    set("setLatestVersionUrl", s.latest_version_url || "");
    set("setLatestVersionMsgFa", s.latest_version_message_fa || "");
    set("setLatestVersionMsgEn", s.latest_version_message_en || "");
    const force = document.getElementById("setLatestVersionForce"); if (force) force.checked = !!s.latest_version_force;
    const keyEl = document.getElementById("setUpstreamKey");
    if (keyEl) keyEl.value = "";
    const clearEl = document.getElementById("clearUpstreamKey");
    if (clearEl) clearEl.checked = false;
    applySettingsState();
  }

  function applySettingsState() {
    const s = admin.settings;
    if (!s) return;
    const env = s.upstream_env_overrides || {};
    const setHint = (id, overridden, msgKey) => {
      const el = document.getElementById(id);
      if (!el) return;
      el.textContent = overridden ? t(msgKey || "admin.envOverride") : "";
      el.hidden = !overridden;
    };
    setHint("upstreamBaseHint", !!env.base_url);
    setHint("upstreamModelHint", !!env.model);
    setHint("upstreamModelFreeHint", !!env.model_free, "admin.env.model_free");
    setHint("upstreamModelPlusHint", !!env.model_plus, "admin.env.model_plus");
    setHint("upstreamModelProHint", !!env.model_pro);

    const keyEl = document.getElementById("setUpstreamKey");
    const stateEl = document.getElementById("upstreamKeyState");
    const clearWrap = document.getElementById("clearKeyWrap");
    const clearEl = document.getElementById("clearUpstreamKey");
    const source = s.upstream_api_key_source || (s.upstream_api_key_set ? "db" : "none");
    if (stateEl) {
      if (source === "env") stateEl.textContent = t("admin.upstreamKeyEnv");
      else if (source === "db") stateEl.textContent = t("admin.upstreamKeyDb");
      else stateEl.textContent = t("admin.upstreamKeyNotSet");
    }
    if (keyEl) {
      keyEl.disabled = source === "env";
      if (source === "env") keyEl.value = "";
    }
    if (clearWrap) {
      const canClear = source === "db";
      clearWrap.hidden = !canClear;
      if (!canClear && clearEl) clearEl.checked = false;
    }
  }

  function showFormError(id, message) {
    const el = document.getElementById(id);
    if (!el) return;
    el.textContent = message || "";
    el.hidden = !message;
  }

  function bindSettingsForms() {
    const payForm = document.getElementById("paymentSettingsForm");
    payForm.addEventListener("submit", async (e) => {
      e.preventDefault();
      showFormError("paymentSettingsError", "");
      const btn = document.getElementById("paymentSettingsSave");
      const orig = btn.innerHTML;
      const body = {
        card_number: document.getElementById("setCardNumber").value.trim(),
        card_holder: document.getElementById("setCardHolder").value.trim(),
        bank_name: document.getElementById("setBankName").value.trim(),
        support_contact: document.getElementById("setSupport").value.trim(),
        payment_note_fa: document.getElementById("setNoteFa").value.trim(),
        payment_note_en: document.getElementById("setNoteEn").value.trim(),
        site_name: document.getElementById("setSiteName").value.trim(),
        latest_version: (document.getElementById("setLatestVersion")||{}).value ? document.getElementById("setLatestVersion").value.trim() : "",
        latest_version_url: (document.getElementById("setLatestVersionUrl")||{}).value ? document.getElementById("setLatestVersionUrl").value.trim() : "",
        latest_version_message_fa: (document.getElementById("setLatestVersionMsgFa")||{}).value ? document.getElementById("setLatestVersionMsgFa").value.trim() : "",
        latest_version_message_en: (document.getElementById("setLatestVersionMsgEn")||{}).value ? document.getElementById("setLatestVersionMsgEn").value.trim() : "",
        latest_version_force: !!(document.getElementById("setLatestVersionForce")||{}).checked,
      };
      btn.disabled = true;
      btn.innerHTML = `<span class="spinner"></span><span>${esc(t("common.loading"))}</span>`;
      try {
        const res = await api("/api/admin/settings", { method: "PUT", body, redirectOn401: false });
        admin.settings = res;
        fillSettings(res);
        toast(t("admin.cardSaved"), "ok");
        if (admin.overviewLoaded) loadOverview();
        if (admin.auditLoaded) loadAudit();
      } catch (err) {
        showFormError("paymentSettingsError", errText(err));
      } finally {
        btn.disabled = false;
        btn.innerHTML = orig;
      }
    });

    const upForm = document.getElementById("upstreamSettingsForm");
    upForm.addEventListener("submit", async (e) => {
      e.preventDefault();
      showFormError("upstreamSettingsError", "");
      const btn = document.getElementById("upstreamSettingsSave");
      const orig = btn.innerHTML;
      const keyInput = document.getElementById("setUpstreamKey");
      const clearEl = document.getElementById("clearUpstreamKey");
      const body = {
        upstream_base_url: document.getElementById("setUpstreamBase").value.trim(),
        upstream_model: document.getElementById("setUpstreamModel").value.trim(),
        upstream_model_free: document.getElementById("setUpstreamModelFree").value.trim(),
        upstream_model_plus: document.getElementById("setUpstreamModelPlus").value.trim(),
        upstream_model_pro: document.getElementById("setUpstreamModelPro").value.trim(),
        max_tokens_free: document.getElementById("setMaxTokensFree").value.trim(),
        max_tokens_plus: document.getElementById("setMaxTokensPlus").value.trim(),
        max_tokens_pro: document.getElementById("setMaxTokensPro").value.trim(),
        history_free: document.getElementById("setHistoryFree").value.trim(),
        history_plus: document.getElementById("setHistoryPlus").value.trim(),
        history_pro: document.getElementById("setHistoryPro").value.trim(),
      };
      const newKey = (keyInput.value || "").trim();
      if (newKey) body.upstream_api_key = newKey;
      else if (clearEl && clearEl.checked) body.clear_upstream_api_key = true;
      btn.disabled = true;
      btn.innerHTML = `<span class="spinner"></span><span>${esc(t("common.loading"))}</span>`;
      try {
        const res = await api("/api/admin/settings", { method: "PUT", body, redirectOn401: false });
        admin.settings = res;
        fillSettings(res);
        toast(t("admin.upstreamSaved"), "ok");
        if (admin.overviewLoaded) loadOverview();
        if (admin.auditLoaded) loadAudit();
      } catch (err) {
        showFormError("upstreamSettingsError", errText(err));
      } finally {
        btn.disabled = false;
        btn.innerHTML = orig;
      }
    });

    const fetchBtn = document.getElementById("upstreamFetchModels");
    if (fetchBtn) fetchBtn.addEventListener("click", async () => {
      showFormError("upstreamSettingsError", "");
      const result = document.getElementById("upstreamTestResult");
      if (result) { result.hidden = true; result.textContent = ""; }
      const orig = fetchBtn.innerHTML;
      fetchBtn.disabled = true;
      fetchBtn.innerHTML = `<span class="spinner"></span><span>${esc(t("common.loading"))}</span>`;
      try {
        const res = await api("/api/admin/upstream/models", { redirectOn401: false });
        const list = document.getElementById("upstreamModelList");
        const models = Array.isArray(res.models) ? res.models : [];
        if (list) list.innerHTML = models.map((m) => `<option value="${esc(m)}"></option>`).join("");
        toast(models.length ? t("admin.modelsFetched", { n: models.length }) : t("admin.modelsEmpty"), models.length ? "ok" : "warn");
      } catch (err) {
        showFormError("upstreamSettingsError", errText(err));
      } finally {
        fetchBtn.disabled = false;
        fetchBtn.innerHTML = orig;
      }
    });

    const testBtn = document.getElementById("upstreamTest");
    if (testBtn) testBtn.addEventListener("click", async () => {
      showFormError("upstreamSettingsError", "");
      const result = document.getElementById("upstreamTestResult");
      const orig = testBtn.innerHTML;
      testBtn.disabled = true;
      testBtn.innerHTML = `<span class="spinner"></span><span>${esc(t("common.loading"))}</span>`;
      try {
        const body = {
          base_url: document.getElementById("setUpstreamBase").value.trim(),
          model: document.getElementById("setUpstreamModelFree").value.trim() || document.getElementById("setUpstreamModel").value.trim(),
          model_free: document.getElementById("setUpstreamModelFree").value.trim(),
          model_plus: document.getElementById("setUpstreamModelPlus").value.trim(),
          model_pro: document.getElementById("setUpstreamModelPro").value.trim(),
        };
        const key = (document.getElementById("setUpstreamKey").value || "").trim();
        if (key) body.api_key = key;
        const res = await api("/api/admin/upstream/test", { method: "POST", body, redirectOn401: false });
        if (result) {
          result.hidden = false;
          result.className = "alert " + (res.ok ? "alert-ok" : "alert-danger") + " small";
          result.textContent = res.ok ? t("admin.testOk", { ms: res.latency_ms || 0 }) : (t("admin.testFail") + " " + (res.error || ""));
        }
      } catch (err) {
        if (result) { result.hidden = false; result.className = "alert alert-danger small"; result.textContent = errText(err); }
      } finally {
        testBtn.disabled = false;
        testBtn.innerHTML = orig;
      }
    });
  }

  /* ====================================================================== audit */
  async function loadAudit() {
    const box = document.getElementById("auditTable");
    if (box && !admin.auditLoaded) box.innerHTML = `<div class="loading-block"><span class="spinner"></span><span>${esc(t("common.loading"))}</span></div>`;
    try {
      const data = await api("/api/admin/audit?limit=200", { redirectOn401: false });
      admin.audit = data.entries || [];
      admin.auditLoaded = true;
      renderAudit();
    } catch (err) {
      if (box) box.innerHTML = errorBlock(errText(err), "retry-audit-admin");
      handleAdminError(err);
    }
  }

  function renderAudit() {
    const box = document.getElementById("auditTable");
    const count = document.getElementById("auditCount");
    if (count) count.textContent = formatNumber(admin.audit.length);
    if (!box) return;
    if (!admin.audit.length) {
      box.innerHTML = `<div class="empty">${icon("doc")}<div>${esc(t("admin.auditEmpty"))}</div></div>`;
      return;
    }
    const rows = admin.audit.map((e) => `<tr>
      <td class="small nowrap">${esc(fmtDateTime(e.created_at))}</td>
      <td class="strong">${esc(e.actor_username || "—")}</td>
      <td><span class="badge badge-brand">${esc(auditActionLabel(e.action))}</span></td>
      <td class="latin small">${esc(e.target || "—")}</td>
      <td class="small" style="word-break:break-word;max-width:340px">${esc(e.detail || "—")}</td>
      <td class="latin small">${esc(e.ip || "—")}</td>
    </tr>`).join("");
    box.innerHTML = `<div class="table-scroll"><table class="pay-table">
      <thead><tr>
        <th>${esc(t("admin.auditTime"))}</th><th>${esc(t("admin.auditActor"))}</th><th>${esc(t("admin.auditAction"))}</th>
        <th>${esc(t("admin.auditTarget"))}</th><th>${esc(t("admin.auditDetail"))}</th><th>${esc(t("admin.auditIp"))}</th>
      </tr></thead><tbody>${rows}</tbody></table></div>`;
  }

  /* ====================================================================== logout */
  async function logout() {
    try { await api("/api/auth/logout", { method: "POST", redirectOn401: false }); } catch (e) { /* ignore */ }
    state.user = null; state.csrf = ""; state.isAdmin = false;
    location.href = "/app";
  }

  /* ====================================================================== events */
  document.addEventListener("click", (e) => {
    const pageBtn = e.target.closest("[data-page]");
    if (pageBtn) { e.preventDefault(); showPage(pageBtn.getAttribute("data-page")); return; }
    const goto = e.target.closest("[data-goto]");
    if (goto) { e.preventDefault(); showPage(goto.getAttribute("data-goto")); return; }
    const review = e.target.closest("[data-review]");
    if (review) { e.preventDefault(); openReview(Number(review.getAttribute("data-review"))); return; }
    const editUser = e.target.closest("[data-edit-user]");
    if (editUser) { e.preventDefault(); openUserModal(Number(editUser.getAttribute("data-edit-user"))); return; }
    const filter = e.target.closest("[data-filter]");
    if (filter) {
      admin.paymentFilter = filter.getAttribute("data-filter") || "all";
      document.querySelectorAll("[data-filter]").forEach((b) => b.classList.toggle("active", b === filter));
      admin.paymentsLoaded = false;
      loadPayments();
      return;
    }
    if (e.target.closest("[data-retry-overview]")) { admin.overviewLoaded = false; loadOverview(); return; }
    if (e.target.closest("[data-retry-pay-admin]")) { admin.paymentsLoaded = false; loadPayments(); return; }
    if (e.target.closest("[data-retry-users-admin]")) { admin.usersLoaded = false; loadUsers(); return; }
    if (e.target.closest("[data-retry-plans-admin]")) { admin.plansLoaded = false; loadPlans(); return; }
    if (e.target.closest("[data-retry-audit-admin]")) { admin.auditLoaded = false; loadAudit(); return; }
  });

  document.addEventListener("chashm:lang", () => {
    setTopbar(admin.page);
    if (admin.overviewLoaded) renderOverview();
    if (admin.paymentsLoaded) renderPaymentsTable();
    if (admin.usersLoaded) renderUsersTable();
    if (admin.plansLoaded) renderPlans();
    if (admin.settings) applySettingsState();
    if (admin.auditLoaded) renderAudit();
  });

  document.addEventListener("DOMContentLoaded", async () => {
    bindSettingsForms();
    const sideLogout = document.getElementById("sideLogout");
    const topLogout = document.getElementById("topLogout");
    if (sideLogout) sideLogout.addEventListener("click", logout);
    if (topLogout) topLogout.addEventListener("click", logout);
    const payRefresh = document.getElementById("paymentRefreshBtn");
    if (payRefresh) payRefresh.addEventListener("click", () => { admin.paymentsLoaded = false; loadPayments(); });
    const userRefresh = document.getElementById("userRefreshBtn");
    if (userRefresh) userRefresh.addEventListener("click", () => { admin.usersLoaded = false; loadUsers(); });
    const auditRefresh = document.getElementById("auditRefreshBtn");
    if (auditRefresh) auditRefresh.addEventListener("click", () => { admin.auditLoaded = false; loadAudit(); });
    const paymentSearch = document.getElementById("paymentSearch");
    if (paymentSearch) paymentSearch.addEventListener("input", C.debounce((e) => {
      admin.paymentQuery = (e.target.value || "").trim();
      admin.paymentsLoaded = false;
      loadPayments();
    }, 350));
    const userSearch = document.getElementById("userSearch");
    if (userSearch) userSearch.addEventListener("input", C.debounce((e) => {
      admin.userQuery = (e.target.value || "").trim();
      admin.usersLoaded = false;
      loadUsers();
    }, 350));

    let me;
    try {
      me = await api("/api/me", { redirectOn401: false });
    } catch (e) {
      if (e && e.status === 401) { location.href = "/app"; return; }
      showDenied(); return;
    }
    if (!me || !me.isAdmin) { showDenied(); return; }
    state.user = me.user; state.isAdmin = true; state.csrf = me.csrfToken || "";
    const shell = document.getElementById("adminShell");
    const bottom = document.getElementById("adminBottomNav");
    if (shell) shell.hidden = false;
    if (bottom) bottom.hidden = false;
    const nameEl = document.getElementById("sideName");
    if (nameEl) nameEl.textContent = me.user.username;
    const av = document.getElementById("sideAvatar");
    if (av) av.textContent = (me.user.username || "?").slice(0, 1).toUpperCase();

    const hash = (location.hash || "").replace("#", "");
    const initial = PAGE_META[hash] ? hash : "overview";
    showPage(initial, { hash: false });
    window.addEventListener("hashchange", () => {
      const h = (location.hash || "").replace("#", "");
      if (PAGE_META[h] && h !== admin.page) showPage(h, { hash: false });
    });
  });
})();
