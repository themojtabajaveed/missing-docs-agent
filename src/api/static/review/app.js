/* Missing-Docs review screen (M9): split-triage queue, evidence review, chase draft with its proof chain. Plain script, no framework, no third
   party. Every string from the API is inserted with textContent (document names and text are untrusted). The bearer token arrives in the URL
   fragment (#token=...), moves to sessionStorage (shared with the /staff fallback in this tab) and leaves the address bar at once.
   Nothing here sends a message: an approved chase opens pre-filled in the accountant's own Gmail or mail app, and they press Send themselves. */
"use strict";
(function () {
  // the public DocsDue demo (M10) serves this screen with <meta name="mda-demo">: a fixed synthetic dataset, read-only, no sign-in
  const DEMO = !!document.querySelector('meta[name="mda-demo"]');
  const DEMO_NOTE = "Demo only: nothing is saved or sent.";
  const S = { token: null, tenant: null, me: null, role: null, q: null, sel: 0, view: "all", lane: null, owner: "everyone", search: "", picked: new Set(), docs: {} };
  const main = () => document.getElementById("main");
  const LANE_TEXT = { not_delivered: "Not delivered", needs_decision: "Needs decision", ready_to_send: "Ready to send", waiting_on_client: "Waiting on client" };
  const LANE_TONE = { not_delivered: "red", needs_decision: "amber", ready_to_send: "neutral", waiting_on_client: "neutral" };
  const ITEM_STATE = { missing: "Outstanding", unclear: "Needs a person", complete: "Complete", not_applicable: "Not applicable", waived: "Waived" };
  const ITEM_TONE = { missing: "neutral", unclear: "amber", complete: "green", not_applicable: "neutral", waived: "neutral" };
  const DRAFT_TEXT = { awaiting_approval: "Draft", approved: "Approved", approval_stale: "Approval no longer valid", rejected: "Rejected", superseded: "Replaced" };
  const DRAFT_TONE = { awaiting_approval: "neutral", approved: "green", approval_stale: "amber", rejected: "neutral", superseded: "neutral" };
  // what a person SAID happened to the chase; the system itself never sends, so nothing here is a delivery receipt
  const SENT = { handed_off: ["Opened, not confirmed", "neutral"], sent_unchanged: ["Reported sent", "neutral"], sent_changed: ["Reported sent (changed)", "neutral"],
                 not_sent: ["Reported not sent", "neutral"], not_delivered: ["Not delivered", "red"] };
  const sentChip = (outcome) => chip(...(SENT[outcome] || ["Not sent", "neutral"]));
  const PROOF_NOTE = "Opening Gmail is not proof of sending. Reported sent is an explicit user report, not a delivery receipt.";
  const MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"];

  // ---------------------------------------------------------------- helpers
  function h(tag, attrs, ...kids) {
    const e = document.createElement(tag);
    for (const [k, v] of Object.entries(attrs || {})) {
      if (v === null || v === undefined || v === false) continue;
      if (k === "class") e.className = v; else if (k === "text") e.textContent = v;
      else if (k.startsWith("on")) e.addEventListener(k.slice(2), v); else e.setAttribute(k, v === true ? "" : v);
    }
    for (const c of kids.flat()) if (c !== null && c !== undefined && c !== false) e.append(c instanceof Node ? c : document.createTextNode(String(c)));
    return e;
  }
  const chip = (text, tone) => h("span", { class: "chip " + (tone || "neutral"), text });
  function say(text, error) { document.getElementById("status").replaceChildren(text ? h("p", { class: error ? "error" : "", text }) : ""); }
  async function slow(promise) {
    // a sleeping free host takes about a minute to wake: say so instead of looking broken
    const t = setTimeout(() => say("Waking up the demo server, this can take about a minute…"), 3000);
    try { return await promise; } finally { clearTimeout(t); }
  }
  // what went wrong, in words a person can act on: what happened, whether anything was lost, what to do (UX_10_OF_10 S1, S4, S5). A read changes
  // nothing; a write that got no clear answer may or may not have been saved, so it says to check first. states.js offers the next step.
  function failure(kind, method, path, status, data) {
    const read = method === "GET", unsure = " It may not have been saved: reload this screen to check before you try again.";
    const text = kind === "offline" ? (read ? "You're offline, so this could not load. Nothing is lost; it loads again when you're back." : "You're offline." + unsure)
      : kind === "network" ? (read ? "The server did not answer. Nothing was changed. Try again in a moment." : "The server did not answer." + unsure)
      : kind === "signed_out" ? "Your sign-in has ended. Nothing you decided is lost. Open a new sign-in link to carry on."
      : kind === "not_found" ? (DEMO ? "This is not in the demo dataset." : data.message || "This could not be found. It may have been removed.")
      : kind === "server" ? "The server had a problem (HTTP " + status + ")." + (read ? " Nothing was changed. Try again in a moment." : unsure)
      : data.message || (data.error ? data.error.replace(/_/g, " ") : "HTTP " + status);
    const err = new Error(text); err.status = status; err.data = data; err.kind = kind;
    document.dispatchEvent(new CustomEvent("docsdue:api-error", { detail: { kind, method, path, status, text } }));
    return err;
  }
  async function api(method, path, body, raw) {
    let r;
    try {
      r = await slow(fetch("/v1/tenants/" + S.tenant + path, {
        method, headers: Object.assign(S.token ? { Authorization: "Bearer " + S.token } : {}, body ? { "Content-Type": "application/json" } : {}),
        body: body ? JSON.stringify(body) : undefined, cache: "no-store", credentials: "omit", referrerPolicy: "no-referrer" }));
    } catch (_) { throw failure(navigator.onLine === false ? "offline" : "network", method, path, 0, {}); }
    if (raw) return r;
    let data = {}; try { data = await r.json(); } catch (_) { /* not JSON */ }
    if (!r.ok) throw failure(r.status === 401 ? "signed_out" : r.status === 404 ? "not_found" : r.status >= 500 ? "server" : "refused", method, path, r.status, data);
    return data;
  }
  async function act(fn, ok) { if (DEMO) { say(DEMO_NOTE); return; } try { say("Working…"); await fn(); if (ok) say(ok); } catch (e) { say(e.message, true); } }
  function day(iso) { if (!iso) return "—"; const [y, m, d] = iso.slice(0, 10).split("-").map(Number); return d + " " + MONTHS[m - 1] + " " + y; }
  function dayShort(iso) { if (!iso) return "—"; const [y, m, d] = iso.slice(0, 10).split("-").map(Number); return d + " " + MONTHS[m - 1].slice(0, 3) + " " + y; }
  function when(iso) { if (!iso) return "—"; return dayShort(iso) + ", " + iso.slice(11, 16); }
  const short = (sha) => (sha || "").slice(0, 12);
  // age = days in the current state, counted from the event that started it (the API says which)
  const ageShort = (r) => r.age_days === null || r.age_days === undefined ? "age unknown" : r.age_days === 0 ? "today" : r.age_days === 1 ? "1 day" : r.age_days + " days";
  const ageLong = (r) => r.age_since ? (r.age_days === 0 ? "Today" : (r.age_days === 1 ? "1 day" : r.age_days + " days")) + " in this state, " + r.age_basis + " (" + dayShort(r.age_since) + ")" : "";
  const jobName = (r) => r.title.replace(" - " + r.client, "");
  function reasonForm(label, button, onSubmit, opts) {
    const id = "f" + Math.random().toString(36).slice(2);
    const input = h("input", { type: "text", id, required: true, minlength: "3", maxlength: "500", autocomplete: "off" });
    const extra = (opts && opts.extra) || null;
    return h("form", { class: "form", onsubmit: async (ev) => { ev.preventDefault();
        const v = input.value.trim(); if (v.length < 3) { say("Give a reason of at least 3 characters.", true); input.focus(); return; }
        await onSubmit(v); } },
      extra, h("label", { for: id, text: label }), input,
      h("div", { class: "row-actions" }, h("button", { type: "submit", class: opts && opts.primary ? "primary" : "", text: button }),
        h("button", { type: "button", onclick: (ev) => ev.target.closest("form").remove() }, "Cancel")));
  }
  // a read-only member sees everything and decides nothing: the API refuses their writes anyway; the screen does not offer them
  const READ_ONLY_NOTE = "You have read-only access: you can see this, but deciding, approving and opening a chase are for reviewers and admins.";
  function readOnly(...els) {
    if (DEMO) {                       // the demo shows what a reviewer would see, with every action switched off and labelled
      for (const el of els.filter(Boolean)) {
        el.querySelectorAll("button:not([data-nav-only])").forEach(b => { b.disabled = true; b.setAttribute("aria-disabled", "true"); b.title = DEMO_NOTE; });
        el.querySelectorAll("form").forEach(f => f.remove());
        if (!el.querySelector(".demo-note")) el.append(h("p", { class: "small demo-note", text: DEMO_NOTE + " In the real product a reviewer or admin can act here." }));
      }
      return;
    }
    if (S.role !== "read_only") return;
    for (const el of els.filter(Boolean)) {
      el.querySelectorAll("button:not([data-nav-only]), form").forEach(b => b.remove());
      if (!el.querySelector(".ro-note")) el.append(h("p", { class: "small ro-note", text: READ_ONLY_NOTE }));
    }
  }
  function toggleForm(holder, makeForm) {
    const open = holder.querySelector("form"); if (open) { open.remove(); return; }
    const f = makeForm(); holder.append(f); const first = f.querySelector("input, textarea, select"); if (first) first.focus();
  }

  // ---------------------------------------------------------------- data
  async function loadQueue(force) { if (!S.q || force) S.q = await api("GET", "/queue"); return S.q; }
  function visible() {
    const q = S.q; if (!q) return [];
    const s = S.search.trim().toLowerCase();
    return q.items.filter(r => (S.view === "all" || (S.view === "review" && r.group !== "complete") || (S.view === "complete" && r.group === "complete"))
      && (!S.lane || r.lane === S.lane) && (S.owner === "everyone" || r.owner.id === S.owner)
      && (!s || (r.client + " " + r.title).toLowerCase().includes(s)));
  }
  async function extraction(uid) {
    if (!uid) return null;
    if (!(uid in S.docs)) { try { S.docs[uid] = await api("GET", "/documents/" + uid + "/extraction"); } catch (_) { S.docs[uid] = null; } }
    return S.docs[uid];
  }
  const fieldFor = (x, name) => x && (x.fields || []).find(f => f.name === name);
  function observed(r, x) {
    // what the document says for the finding, from its extracted fields (verbatim quote and page): never used in a draft
    const code = r.exception.code;
    if (code === "wrong_client") { const f = fieldFor(x, "addressed_to"); return f && { label: "Addressed to", value: f.value_text || f.original_text, f, field: "addressed_to", kind: "text" }; }
    const f = fieldFor(x, "document_date");
    if (f) return { label: "Document date", value: f.value_date ? day(f.value_date) : (f.original_text || "not read"), f, field: "document_date", kind: "date" };
    const a = fieldFor(x, "period_start"), b = fieldFor(x, "period_end");
    if (a || b) return { label: "Statement period", value: (a && a.value_date ? dayShort(a.value_date) : "?") + " to " + (b && b.value_date ? dayShort(b.value_date) : "?"), f: a || b, field: "period_start", kind: "date" };
    return null;
  }

  // ---------------------------------------------------------------- queue (the default home)
  async function queue(keepSel) {
    setNav("queue");
    const m = main();
    if (!S.q) m.replaceChildren(h("h1", { text: "Review queue" }), h("p", { class: "muted", text: "Loading the queue…" }));
    try { await loadQueue(!keepSel); } catch (e) { m.replaceChildren(h("h1", { text: "Review queue" }), h("p", { class: "flag", text: "Could not load the queue: " + e.message })); return; }
    const q = S.q, rows = visible();
    if (S.sel >= rows.length) S.sel = Math.max(0, rows.length - 1);
    const all = q.items.length, done = q.counts.complete, owners = [...new Map(q.items.map(r => [r.owner.id, r.owner])).values()];
    const fbtn = (key, text) => h("button", { type: "button", "aria-pressed": String(S.view === key && !S.lane), onclick: () => { S.view = key; S.lane = null; S.sel = 0; queue(true); } }, text);
    const ownerSel = h("select", { "aria-label": "Owner", onchange: (ev) => { S.owner = ev.target.value; S.sel = 0; queue(true); } },
      h("option", { value: "everyone", text: "Owner · Everyone" }), owners.map(o => h("option", { value: o.id, text: "Owner · " + (o.name ? o.name.replace(" (SYNTHETIC)", "") : "Unassigned"), selected: S.owner === o.id })));
    const search = h("input", Object.assign({ type: "search", id: "q-search", placeholder: "Search clients or jobs", "aria-label": "Search clients or jobs", value: S.search,
      oninput: (ev) => { S.search = ev.target.value; S.sel = 0; renderList(); },
      onsearch: (ev) => { S.search = ev.target.value; S.sel = 0; renderList(); } }, keyAttrs("search")));      // Escape clears a search box without an input event
    const filters = h("div", { class: "filters", role: "group", "aria-label": "Filters" }, fbtn("all", "All · " + all), fbtn("review", "Needs review · " + (all - done)), fbtn("complete", "Complete · " + done), ownerSel, search);
    const lanes = h("div", { class: "lanes", role: "group", "aria-label": "Lanes" }, q.lanes.map((l, i) => h("button", Object.assign({ type: "button", "aria-pressed": String(S.lane === l), "data-lane": l,
      onclick: () => { S.lane = S.lane === l ? null : l; S.view = "all"; S.sel = 0; queue(true); } }, keyAttrs("lane" + (i + 1))),
      h("span", {}, h("span", { class: "dot " + LANE_TONE[l], "aria-hidden": "true" }), LANE_TEXT[l]), h("span", { class: "n", text: String(q.counts[l] || 0) }))),
      h("p", { class: "keys" }, "Being read · " + (q.counts.being_read || 0)), h("p", { class: "keys" }, "Complete · " + done));
    const listHead = h("div", { class: "list-head" }, h("span", { text: "Client / job" }), h("span", { class: "bulk" }));
    const ol = h("ol", { class: "rows", id: "rows", "aria-label": "Jobs" });
    const preview = h("section", { class: "preview", id: "preview", "aria-label": "Selected job" });
    m.replaceChildren(h("div", { class: "qhead" }, h("div", {}, h("h1", { text: "Review queue" }), h("p", { class: "muted", text: "Split triage is the default. Select a row without losing the queue." })),
      chip(all + " jobs", "neutral")), filters,
      h("div", { class: "queue" }, lanes, h("div", { class: "list" }, listHead, ol), preview),
      Keys ? Keys.hint(QUEUE_HINT) : null);
    renderList();
    say(rows.length + " of " + all + " jobs shown. Computed now from the checklist; nothing in this view is stored." +
      (q.truncated ? " Only the " + q.max_jobs + " most recent jobs are listed; use the staff screen for older ones." : ""));
  }
  function renderList() {
    const ol = document.getElementById("rows"); if (!ol) return;
    const rows = visible();
    if (S.sel >= rows.length) S.sel = Math.max(0, rows.length - 1);
    const keepFocus = Keys ? Keys.listFocus(ol) : null;                   // the list is one Tab stop; focus stays on the selected row (keys.js)
    ol.replaceChildren(...(rows.length ? rows.map((r, i) => {
      const box = h("input", { type: "checkbox", "aria-label": "Select " + r.client, checked: S.picked.has(r.id), onchange: (ev) => { ev.target.checked ? S.picked.add(r.id) : S.picked.delete(r.id); renderBulk(); } });
      const meta = [jobName(r), r.due_date ? "due " + dayShort(r.due_date) : "no due date", ageShort(r), r.owner.initials].join(" · ");
      return h("li", { "data-selected": String(i === S.sel), "data-job": r.id }, box,
        h("button", { type: "button", class: "rowbtn", "aria-current": i === S.sel ? "true" : null, onclick: () => { S.sel = i; renderList(); }, ondblclick: () => go("#/job/" + r.id + "/review") },
          h("span", { class: "l1" }, h("span", { class: "name", text: r.client }), chip(r.exception.chip, r.tone)), h("span", { class: "l2", text: meta })));
    }) : [h("li", { class: "empty" }, "No job matches these filters.")]));
    if (keepFocus) keepFocus();
    if (!rows.length && States) States.emptyActions(ol.querySelector("li.empty"), [
      S.search && { label: "Clear the search", run: () => cleared("Search cleared.", () => { S.search = ""; S.sel = 0; queue(true); }) },
      S.lane && { label: "Show all lanes", run: () => cleared("Showing all lanes.", () => showLane(null)) },
      S.owner !== "everyone" && { label: "Show everyone's jobs", run: () => cleared("Showing everyone's jobs.", () => { S.owner = "everyone"; S.sel = 0; queue(true); }) },
      S.view !== "all" && { label: "Show all jobs", run: () => cleared("Showing all jobs.", () => { S.view = "all"; S.sel = 0; queue(true); }) }]);
    renderBulk();
    renderPreview(rows[S.sel]);
    const cur = ol.querySelector('li[data-selected="true"]'); if (cur) cur.scrollIntoView({ block: "nearest" });
  }
  function renderBulk() {
    const b = document.querySelector(".list-head .bulk"); if (!b) return;
    b.replaceChildren(S.picked.size ? h("button", { type: "button", "data-bulk": "export", onclick: exportPicked }, "Export selected (" + S.picked.size + ") as CSV") : h("span", { text: "State" }));
  }
  function exportPicked() {
    // the only bulk action: a CSV of what is on screen. No bulk decision and no bulk send exist.
    const cell = (v) => { let s = String(v === null || v === undefined ? "" : v); if (/^[=+\-@\t\r]/.test(s)) s = "'" + s; return '"' + s.replace(/"/g, '""') + '"'; };
    const rows = S.q.items.filter(r => S.picked.has(r.id));
    const lines = [["client", "job", "period", "lane", "exception", "due_date", "age_days", "in_state_since", "owner"].join(",")]
      .concat(rows.map(r => [r.client, r.title, r.period_text, r.lane ? LANE_TEXT[r.lane] : r.group, r.exception.chip, r.due_date, r.age_days, r.age_since ? r.age_since.slice(0, 10) : "", r.owner.initials].map(cell).join(",")));
    const a = h("a", { href: URL.createObjectURL(new Blob([lines.join("\r\n") + "\r\n"], { type: "text/csv" })), download: "review-queue.csv" });
    document.body.append(a); a.click(); a.remove(); say("Exported " + rows.length + " row(s). Nothing was changed or sent.");
  }
  async function renderPreview(r) {
    const p = document.getElementById("preview"); if (!p) return;
    if (!r) { p.replaceChildren(h("p", { class: "empty", text: "Select a job." })); return; }
    const rows = visible(), idx = rows.indexOf(r);
    const heading = r.group === "complete" ? "Nothing outstanding" : r.lane === "not_delivered" ? "The last chase was not delivered"
      : r.lane === "ready_to_send" ? "Approved and ready to send" : r.lane === "waiting_on_client" ? "Waiting on the client"
      : r.group === "being_read" ? "Documents are still being read" : r.exception.document ? "Evidence needs a decision" : "A decision is needed";
    const parts = [h("h2", { class: "serif", style: null }, h("span", { class: "serif", text: r.client })),
      h("p", { class: "muted", text: [jobName(r), r.owner.name ? r.owner.name.replace(" (SYNTHETIC)", "") : "Unassigned", r.due_date ? "VAT due " + day(r.due_date) + " (derived)" : "no due date"].join(" / ") }),
      r.age_since ? h("p", { class: "small muted", "data-age": String(r.age_days), text: ageLong(r) }) : null,
      h("div", { class: "qhead" }, chip(r.exception.chip, r.tone), h("span", { class: "sel", text: "Selected " + String(idx + 1).padStart(2, "0") + " / " + String(rows.length).padStart(2, "0") })),
      h("hr"), h("h3", { text: heading })];
    if (r.exception.explanation) parts.push(h("p", { class: "muted", text: r.exception.explanation }));
    if (r.delivery && r.delivery.not_delivered) parts.push(h("p", { class: "flag", text: "⚠ " + r.delivery.text }));
    const box = h("div", { class: "box", id: "pv-box" });
    if (r.exception.document) { parts.push(box); box.append(h("p", { class: "muted small", text: "Reading the document's extracted values…" })); }
    parts.push(h("div", { class: "buttons" },
      h("button", { type: "button", class: "primary", onclick: () => go("#/job/" + r.id + "/review") }, "Review evidence"),
      h("a", { class: "btn", href: "#/clients/" + r.client_id }, "Open client file")));
    parts.push(h("hr"), h("h3", { text: "Chase readiness" }),
      h("p", { class: "muted", text: "Checklist " + (r.checklist_version ? short(r.checklist_version) : "—") + ": " + (r.missing.length ? r.missing.map(x => x.label.toLowerCase()).join("; ") + " outstanding." : "nothing outstanding.") }));
    const d = r.latest_draft;
    parts.push(h("div", { class: "buttons" }, chip(d ? DRAFT_TEXT[d.status] || d.status : "No draft yet", d ? DRAFT_TONE[d.status] : "neutral"), sentChip(d && d.handoff.outcome)));
    const approved = d && d.status === "approved";
    parts.push(h("p", { class: "small muted", text: approved ? "This exact message is approved. Gmail opens it pre-filled; you press Send yourself." : "Exact message approval is required before Gmail opens." }));
    parts.push(h("div", { class: "buttons" }, h("button", { type: "button", class: approved ? "primary" : "", disabled: !approved || DEMO, "aria-disabled": String(!approved || DEMO), "data-gmail": "preview",
      onclick: () => go("#/job/" + r.id + "/draft") }, "Open in Gmail"), h("button", { type: "button", onclick: () => go("#/job/" + r.id + "/draft") }, d ? "Chase draft" : "Make a chase draft")));
    p.replaceChildren(...parts.filter(Boolean));
    if (r.exception.document) {
      const x = await extraction(r.exception.document); const o = observed(r, x);
      if (document.getElementById("pv-box") !== box) return;
      box.replaceChildren(h("div", { class: "compare" },
        h("span", { class: "label", text: r.exception.code === "wrong_client" ? "Requested client" : "Requested" }), h("span", { class: "v r", text: r.exception.code === "wrong_client" ? r.client : (r.period_text || "") }),
        h("span", { class: "label", text: o ? o.label : "Document" }), h("span", { class: "v r", text: o ? o.value : "—" })),
        h("p", { class: "small muted", text: "Source: " + docName(r) + (o && o.f && o.f.page ? " · page " + o.f.page : "") }));
    }
  }
  const docName = (r) => { const it = r.exception.explanation || ""; const m = it.match(/([^\s:]+\.(?:pdf|png|jpe?g|csv))/i); return m ? m[1] : "the uploaded document"; };

  // ---------------------------------------------------------------- evidence review
  async function review(jid) {
    setNav("queue");
    const m = main(); m.replaceChildren(h("p", { class: "muted", text: "Loading the evidence…" }));
    let q, c, j;
    try { q = await loadQueue(); j = await api("GET", "/jobs/" + jid); c = await api("GET", "/jobs/" + jid + "/requirements"); }
    catch (e) { m.replaceChildren(h("h1", { text: "Not available" }), h("p", { text: e.message })); return; }
    const r = q.items.find(x => x.id === jid) || null;
    const exc = r ? r.exception : { code: "needs_review", item: null, document: null };
    const item = c.items.find(i => i.key === exc.item) || c.items.find(i => (i.candidates || []).length) || c.items.find(i => i.state === "missing" || i.state === "unclear") || c.items[0];
    const cand = item && (item.candidates || []).find(x => x.document === exc.document) || (item && (item.candidates || [])[0]) || null;
    const uid = cand ? cand.document : (exc.code === "unreadable_document" ? exc.document : null);
    const x = uid ? await extraction(uid) : null;
    const client = r ? r.client : "";
    const head = [h("a", { class: "crumb", href: "#/queue" }, "← Queue / Evidence review"), h("h1", { class: "serif", text: client || j.title }),
      h("p", { class: "muted", text: [r ? jobName(r) : j.title, r && r.owner.name ? r.owner.name.replace(" (SYNTHETIC)", "") : null, r && r.due_date ? "VAT due " + day(r.due_date) + " (derived)" : null].filter(Boolean).join(" / ") })];
    const left = h("section", { class: "docpane", "aria-label": "Document" });
    const right = h("div", {});
    m.replaceChildren(...head, h("div", { class: "review" }, left, right));
    // the document, with the evidence pinned as the document's own words (inserted as text)
    if (uid) {
      let up = null; try { up = await api("GET", "/uploads/" + uid); } catch (_) { /* shown below */ }
      const fname = up ? up.filename : (cand ? cand.filename : "document");
      const o = r ? observed(r, x) : null;
      left.append(h("div", { class: "dochead" }, h("strong", { text: fname }), h("span", { class: "muted", text: "Page 1 / " + ((up && up.pages) || 1) })));
      if (o && o.f && o.f.quote) left.append(h("div", { class: "pin" }, h("p", { class: "label", text: "Pinned evidence · page " + (o.f.page || 1) }), h("p", { class: "quote", text: o.f.quote }),
        h("p", { class: "small muted", text: "The pin quotes the document's own text. Its position on the page is not recorded, so it is not drawn on the image." })));
      const img = h("div", { class: "page-img" }, h("p", { class: "muted small", text: "Loading page 1…" }));
      left.append(img, h("p", { class: "small muted", text: "Document text stays in this evidence view. It is never copied into a chase message." }));
      try {
        const pr = await api("GET", "/uploads/" + uid + "/previews/1", null, true);
        const blob = pr.ok ? await pr.blob() : null;
        img.replaceChildren(blob && blob.type === "image/png" ? h("img", { src: URL.createObjectURL(blob), alt: "Page 1 of " + fname }) : h("p", { class: "muted small", text: "No picture preview for this file." }));
      } catch (_) { img.replaceChildren(h("p", { class: "muted small", text: "No picture preview for this file." })); }
    } else {
      left.append(h("div", { class: "dochead" }, h("strong", { text: item ? item.label : "Checklist" })),
        h("p", { text: item && item.explanation ? item.explanation : "No document has been received for this item." }));
      if (item && item.gaps && item.gaps.length) left.append(h("p", { class: "muted", text: "Days not covered: " + item.gaps.map(g => g.start === g.end ? dayShort(g.start) : dayShort(g.start) + " to " + dayShort(g.end)).join("; ") }));
    }
    const fc = findingCard(jid, c, r, item, cand, x);
    right.append(...[fc, factsCard(c, item), draftLink(jid, r)].filter(Boolean));
    readOnly(fc);
  }
  function findingCard(jid, c, r, item, cand, x) {
    const card = h("section", { class: "card", "aria-label": "Finding" });
    const code = r ? r.exception.code : "needs_review";
    const v = c.checklist_version, period = c.period.text;
    const forms = h("div", {});
    const done = (msg) => async () => { S.q = null; S.docs = {}; S.flash = msg; go("#/queue"); };
    if (cand) {
      const o = r ? observed(r, x) : null;
      const quarter = c.template.key && c.template.key.startsWith("vat") ? "quarter" : "period";
      const title = cand.problems.includes("outside_period") ? "Outside the requested " + quarter : cand.problems.includes("possible_wrong_client") ? "Addressed to a different name"
        : "A person needs to check this document";
      card.append(h("div", { class: "card-head" }, h("div", {}, h("p", { class: "label", text: "Finding" }), h("h2", { text: title })), chip(r ? r.exception.chip : "Needs review", "amber")),
        h("div", { class: "compare" }, h("span", { class: "label", text: "Expected" }), h("span", { class: "label r", text: "Observed" }),
          h("span", { class: "v", text: code === "wrong_client" ? (r ? r.client : "this client") : period }), h("span", { class: "v r", text: o ? o.value : "—" })),
        h("p", { class: "small muted", text: o && o.f ? "Evidence: " + (o.f.quote ? "the highlighted " + o.label.toLowerCase() : o.label.toLowerCase()) + ", page " + (o.f.page || 1) + "." : "No extracted value for this finding." }),
        h("p", { class: "small muted", text: item.explanation }));
      const accept = !cand.problems.includes("outside_period");
      const flaggedProblems = cand.problems.filter(pr => pr !== "awaiting_review");
      const linkAct = (action, why, msg) => act(async () => { await api("POST", "/jobs/" + jid + "/requirements/links", { item_key: item.key, upload_id: cand.document, action, reason: why, checklist_version: v }); await done(msg)(); });
      // nothing flagged: the document only waits for a person, so the verbs are about the document itself
      const btns = !flaggedProblems.length ? h("div", { class: "buttons" },
        h("button", { type: "button", class: "primary", "data-verb": "accept-document", onclick: () => toggleForm(forms, () => reasonForm("Why does " + cand.filename + " count for “" + item.label + "”?", "Accept document",
          (why) => linkAct("accept", why, "Document accepted with your reason."), { primary: true })) }, "Accept document"),
        o && x ? h("button", { type: "button", "data-verb": "edit", onclick: () => toggleForm(forms, () => editForm(jid, cand.document, o, x, done)) }, "Edit") : null,
        h("button", { type: "button", "data-verb": "reject-document", onclick: () => toggleForm(forms, () => reasonForm("Why does " + cand.filename + " not count for “" + item.label + "”?", "Reject document",
          (why) => linkAct("reject", why, "Document rejected with your reason."))) }, "Reject document"))
      : h("div", { class: "buttons" },
        h("button", { type: "button", class: "primary", "data-verb": "confirm", onclick: () => toggleForm(forms, () => reasonForm("Why does " + cand.filename + " not count for “" + item.label + "”?", "Confirm finding",
          (why) => act(async () => { await api("POST", "/jobs/" + jid + "/requirements/links", { item_key: item.key, upload_id: cand.document, action: "reject", reason: why, checklist_version: v }); await done("Finding confirmed: the document does not count for this item.")(); }), { primary: true })) }, "Confirm finding"),
        o && x ? h("button", { type: "button", "data-verb": "edit", onclick: () => toggleForm(forms, () => editForm(jid, cand.document, o, x, done)) }, "Edit") : null,
        h("button", { type: "button", "data-verb": "reject", onclick: () => toggleForm(forms, () => accept
          ? reasonForm("Why should " + cand.filename + " count for “" + item.label + "” after all?", "Reject finding · accept anyway",
              (why) => act(async () => { await api("POST", "/jobs/" + jid + "/requirements/links", { item_key: item.key, upload_id: cand.document, action: "accept", reason: why, checklist_version: v }); await done("Finding rejected: the document was accepted with your reason.")(); }))
          : (o && x ? editForm(jid, cand.document, o, x, done, "A document dated outside the period is not accepted as it stands. If the date was misread, correct it here; the checklist then checks it again.")
                    : h("p", { class: "small", text: "A document dated outside the period cannot be accepted as it stands." }))) }, "Reject"));
      card.append(btns, h("p", { class: "small muted", text: "This decision does not approve an email." }), forms);
    } else if (item) {
      card.append(h("div", { class: "card-head" }, h("div", {}, h("p", { class: "label", text: "Finding" }), h("h2", { text: (ITEM_STATE[item.state] || item.state) + ": " + item.label })), chip(r ? r.exception.chip : ITEM_STATE[item.state], r ? r.tone : ITEM_TONE[item.state])),
        h("p", { text: item.explanation }));
      const q = item.question && (c.questions || []).find(x => x.fact === item.question.fact);
      if (q) card.append(answerForm(jid, c.checklist_version, q, done));
      if (r && r.exception.code === "unreadable_document" && r.exception.document) card.append(h("div", { class: "buttons" },
        h("button", { type: "button", onclick: () => act(async () => { await api("POST", "/documents/" + r.exception.document + "/extraction/retry"); await done("Asked for the document to be read again.")(); }) }, "Retry reading"),
        DEMO ? null : h("a", { class: "btn", href: "/staff#/job/" + jid }, "Open in the staff screen")));
      card.append(h("p", { class: "small muted", text: "This decision does not approve an email." }), forms);
    }
    if (item && !item.decision && item.state !== "complete") card.append(h("div", { class: "buttons" },
      h("button", { type: "button", class: "link", "data-verb": "waive", onclick: () => toggleForm(forms, () => reasonForm("Why waive “" + item.label + "”?", "Waive item",
        (why) => act(async () => { await api("POST", "/jobs/" + jid + "/requirements/decisions", { item_key: item.key, action: "waive", reason: why, checklist_version: c.checklist_version }); await done("Item waived with your reason.")(); }))) }, "Waive item"),
      h("button", { type: "button", class: "link", onclick: () => toggleForm(forms, () => reasonForm("Why does “" + item.label + "” not apply?", "Not applicable",
        (why) => act(async () => { await api("POST", "/jobs/" + jid + "/requirements/decisions", { item_key: item.key, action: "not_applicable", reason: why, checklist_version: c.checklist_version }); await done("Item marked not applicable.")(); }))) }, "Not applicable")));
    return card;
  }
  function answerForm(jid, v, q, done) {
    // the same answer types as the staff screen: an answer is a checklist fact, recorded with the checklist version it was given against
    const id = "a-" + q.fact;
    let input;
    if (q.type === "boolean") input = h("select", { id }, h("option", { value: "", text: "Choose…" }), h("option", { value: "true", text: "Yes" }), h("option", { value: "false", text: "No" }));
    else if (q.type === "choice") input = h("select", { id }, h("option", { value: "", text: "Choose…" }), q.options.map(o => h("option", { value: o, text: o.replace(/_/g, " ") })));
    else input = h("input", { type: "text", id, placeholder: "Separate names with commas", autocomplete: "off" });
    return h("form", { class: "form", "data-question": q.fact, onsubmit: (ev) => { ev.preventDefault();
        const raw = input.value; if (!raw) { say("Choose an answer first.", true); input.focus(); return; }
        const value = q.type === "boolean" ? raw === "true" : q.type === "list" ? raw.split(",").map(t => t.trim()).filter(Boolean) : raw;
        act(async () => { await api("POST", "/jobs/" + jid + "/requirements/facts", { key: q.fact, value, checklist_version: v }); await done("Answer recorded; the checklist was worked out again.")(); }); } },
      h("label", { for: id, text: q.question }), input, h("div", { class: "row-actions" }, h("button", { type: "submit", class: "primary" }, "Record answer")));
  }
  function editForm(jid, uid, o, x, done, note) {
    const id = "e" + Math.random().toString(36).slice(2);
    const input = o.kind === "date" ? h("input", { type: "date", id, required: true, value: o.f && o.f.value_date ? o.f.value_date : "" })
                                    : h("input", { type: "text", id, required: true, maxlength: "200", value: o.f ? (o.f.value_text || o.f.original_text || "") : "" });
    return reasonForm("Why are you correcting it?", "Save correction", (why) => act(async () => {
      if (!input.value) throw new Error("Enter the corrected value.");
      const change = { field: o.field, action: "correct" }; if (o.kind === "date") change.date = input.value; else change.text = input.value;
      await api("POST", "/documents/" + uid + "/reviews", { version: x.version, changes: [change], reason: why });
      await done("Correction saved with your reason; the checklist checks the document again.")();
    }), { extra: h("div", {}, note ? h("p", { class: "small", text: note }) : null, h("label", { for: id, text: "Corrected " + o.label.toLowerCase() }), input) });
  }
  function factsCard(c, item) {
    if (!item) return null;
    return h("section", { class: "card", "aria-label": "Structured chase facts" }, h("div", { class: "card-head" }, h("h2", { text: "Structured chase facts" })),
      h("dl", { class: "kv" }, h("dt", { class: "label", text: "Checklist item" }), h("dd", { text: item.label }),
        h("dt", { class: "label", text: "Period" }), h("dd", { text: c.period.text }),
        h("dt", { class: "label", text: "Status" }), h("dd", {}, chip(ITEM_STATE[item.state] || item.state, ITEM_TONE[item.state])),
        h("dt", { class: "label", text: "Version" }), h("dd", { class: "mono", text: "checklist " + short(c.checklist_version) + " · item " + item.key })),
      h("hr", { class: "rule" }), h("p", {}, h("strong", { text: "Drafts use checklist facts only." })),
      h("p", { class: "small muted", text: "Document text stays in the evidence view. It is not copied into the chase message." }));
  }
  function draftLink(jid, r) {
    const approved = r && r.latest_draft && r.latest_draft.status === "approved";
    return h("div", {}, h("div", { class: "buttons" }, h("button", { type: "button", class: "primary", "data-nav-only": true, onclick: () => go("#/job/" + jid + "/draft") }, "Review chase draft"),
      h("button", { type: "button", disabled: !approved || DEMO, "aria-disabled": String(!approved || DEMO), "data-gmail": "review", onclick: () => go("#/job/" + jid + "/draft") }, "Open in Gmail")),
      h("p", { class: "small muted", text: "Gmail stays locked until this exact message is approved." }));
  }

  // ---------------------------------------------------------------- chase draft and its proof chain
  async function draft(jid) {
    setNav("drafts");
    const m = main(); m.replaceChildren(h("p", { class: "muted", text: "Loading the draft…" }));
    let q, drafts, c, j;
    try { q = await loadQueue(); j = await api("GET", "/jobs/" + jid); drafts = (await api("GET", "/jobs/" + jid + "/drafts")).items; c = await api("GET", "/jobs/" + jid + "/requirements"); }
    catch (e) { m.replaceChildren(h("h1", { text: "Not available" }), h("p", { text: e.message })); return; }
    const r = q.items.find(x => x.id === jid);
    const d = drafts[0];
    const top = h("div", { class: "qhead" }, h("h1", { text: "Chase draft" }), j.delivery && j.delivery.not_delivered ? chip("Not delivered", "red") : sentChip(d && d.handoff && d.handoff.outcome));
    const head = [h("a", { class: "crumb", href: "#/queue" }, "← Queue / Chase draft"), top, h("h2", { class: "serif", style: null }, h("span", { class: "serif", text: r ? r.client : j.title })),
      h("p", { class: "muted", text: [r ? jobName(r) : j.title, r && r.owner.name ? r.owner.name.replace(" (SYNTHETIC)", "") : null, r && r.due_date ? "VAT due " + day(r.due_date) + " (derived)" : null].filter(Boolean).join(" / ") })];
    if (j.delivery && j.delivery.not_delivered) head.push(h("p", { class: "flag", text: "⚠ " + j.delivery.text }));
    const missing = c.items.filter(i => i.state === "missing");
    const make = () => act(async () => { await api("POST", "/jobs/" + jid + "/drafts", { checklist_version: c.checklist_version }); S.q = null; await draft(jid); }, "Draft made from the checklist. Nothing has been sent.");
    if (!d || ["rejected", "superseded"].includes(d.status) || (d.status === "approval_stale" && !d.is_latest)) {
      m.replaceChildren(...head, h("section", { class: "card" }, h("h2", { text: "No current draft" }),
        h("p", { text: missing.length ? missing.length + " item(s) are outstanding. A draft asks only for those, in words built from the checklist." : "Nothing is outstanding, so there is nothing to ask the client for." }),
        missing.length ? h("div", { class: "buttons" }, h("button", { type: "button", class: "primary", onclick: make }, "Make a draft from the checklist")) : null));
      readOnly(m.querySelector("section.card"));
      return;
    }
    let chain; try { chain = await api("GET", "/drafts/" + d.id + "/proof-chain"); } catch (e) { say(e.message, true); return; }
    const approved = d.status === "approved";
    const stale = d.status === "approval_stale";
    const card = h("section", { class: "card msg", "aria-label": approved ? "Approved message" : "Message to approve" },
      h("div", { class: "card-head" }, h("h2", { text: approved ? "Approved message" : stale ? "Approval no longer valid" : "Message to approve" }), chip(DRAFT_TEXT[d.status] || d.status, DRAFT_TONE[d.status])),
      h("dl", {}, h("dt", { text: "To" }), h("dd", { text: d.recipient }), h("dt", { text: "Subject" }), h("dd", { text: d.subject })),
      h("div", { class: "body", text: d.body }),
      h("p", { class: "small muted", text: "Built only from checklist " + short(d.checklist_version) + " · " + (d.items || []).map(i => i.key).join(", ") + ". No document text is ever quoted." }));
    if (d.stale_text && d.stale_text.length) card.append(h("ul", {}, d.stale_text.map(t => h("li", { text: t }))));
    if (d.four_eyes && d.status === "awaiting_approval") card.append(h("p", { class: "small", text: "This practice requires a second person to approve: the person who wrote this version cannot approve it." }));
    const forms = h("div", {});
    const edit = (label) => h("button", { type: "button", "data-verb": "edit-draft", onclick: () => toggleForm(forms, () => draftEditForm(jid, d)) }, label);
    const ready = h("div", { class: "ready", "aria-live": "polite" });
    if (d.status === "awaiting_approval" && d.is_latest) {
      card.append(h("div", { class: "buttons" },
        h("button", { type: "button", class: "primary", "data-verb": "approve", disabled: !d.checklist_is_current, onclick: () => act(async () => {
          await api("POST", "/drafts/" + d.id + "/approvals", { message_sha256: d.message_sha256, checklist_version: d.checklist_version }); S.q = null; await draft(jid);
        }, "Approved this exact message. Nothing has been sent.") }, "Approve this exact message"),
        edit("Edit draft"),
        h("button", { type: "button", disabled: true, "aria-disabled": "true", "data-gmail": "draft" }, "Open in Gmail")),
        h("p", { class: "small muted", text: d.checklist_is_current ? "Review recipient, subject and body together. Approval does not send." : "The checklist changed after this draft was made. Make a new draft before approving." }));
      if (!d.checklist_is_current) card.append(h("div", { class: "buttons" }, h("button", { type: "button", onclick: make }, "Make a new draft")));
    } else if (approved) {
      const ho = d.handoff || {};
      const opts = ho.options || {};
      const open = (kind) => act(async () => {
        const res = await api("POST", "/drafts/" + d.id + "/handoffs", { kind });
        if (kind === "text") {
          let copied = false; try { await navigator.clipboard.writeText(res.text); copied = true; } catch (_) { /* clipboard unavailable: show it */ }
          ready.replaceChildren(h("p", { text: copied ? "Copied. Paste it into a new message to " + d.recipient + "." : "Select the text below and copy it." }), h("pre", { class: "body", text: res.text }));
        } else {
          const a = h("a", { href: res.url, target: "_blank", rel: "noopener noreferrer", class: "go", "data-ready": kind, text: kind === "gmail" ? "Gmail is ready: open the message" : "Your mail app is ready: open the message" });
          ready.replaceChildren(...[a, res.warning ? h("p", { class: "flag", text: res.warning }) : null].filter(Boolean)); a.focus();
        }
        S.q = null; refreshChain(d.id);
      }, kind === "text" ? "Text ready. Nothing has been sent." : "Link ready. You send it from your own mailbox; the system sends nothing.");
      const gmailOk = !opts.gmail || opts.gmail.available;
      card.append(h("div", { class: "buttons" },
        h("button", { type: "button", class: "primary", "data-gmail": "draft", disabled: !gmailOk, onclick: () => open("gmail") }, "Open in Gmail"),
        edit("Edit (requires reapproval)")),
        h("p", { class: "small muted", text: gmailOk ? "Opens a pre-filled draft. Nothing is sent automatically." : (opts.gmail && opts.gmail.text) || "Use Copy text." }),
        h("p", { class: "small" }, "Or: ", h("button", { type: "button", class: "link", disabled: opts.mailto && !opts.mailto.available, onclick: () => open("mailto") }, "Open in mail app"), " · ",
          h("button", { type: "button", class: "link", onclick: () => open("text") }, "Copy text")), ready);
      card.append(h("div", { id: "report" }));
    } else if (stale) {
      card.append(h("div", { class: "buttons" }, h("button", { type: "button", disabled: true, "aria-disabled": "true", "data-gmail": "draft" }, "Open in Gmail"),
        missing.length ? h("button", { type: "button", class: "primary", onclick: make }, "Make a new draft") : null),
        h("p", { class: "small muted", text: "Gmail is locked again because the approval no longer matches the message or the checklist." }));
    }
    card.append(forms);
    const chainCard = h("section", { class: "card", id: "chain", "aria-label": "Proof chain" });
    const source = h("section", { class: "card", "aria-label": "Checklist source" }, h("div", { class: "card-head" }, h("h2", { text: "Checklist source" })),
      h("dl", { class: "kv" }, ...(d.items || []).flatMap(it => { const ci = c.items.find(x => x.key === it.key); return [h("dt", { class: "label", text: "Checklist item" }), h("dd", { text: ci ? ci.label : it.key }),
        h("dt", { class: "label", text: "Status" }), h("dd", {}, ci ? chip(ITEM_STATE[ci.state] || ci.state, ITEM_TONE[ci.state]) : chip("Not on the checklist now", "amber"))]; }),
        h("dt", { class: "label", text: "Period" }), h("dd", { text: c.period.text }),
        h("dt", { class: "label", text: "Version" }), h("dd", { class: "mono", text: "checklist " + short(d.checklist_version) + " · draft v" + d.version })),
      h("hr", { class: "rule" }), h("p", { class: "small muted", text: "Any message edit invalidates the approval and locks Gmail again." }));
    m.replaceChildren(...head, h("div", { class: "draft" }, h("div", {}, card), h("div", {}, chainCard, source)));
    renderChain(chain);
    if (approved) renderReport(jid, d);
    readOnly(card);
  }
  async function refreshChain(did) { try { renderChain(await api("GET", "/drafts/" + did + "/proof-chain")); const d = await api("GET", "/drafts/" + did); renderReport(d.job_id, d); } catch (e) { say(e.message, true); } }
  function renderChain(chain) {
    const el = document.getElementById("chain"); if (!el) return;
    const [dr, ap, op, rs] = chain.steps;
    const step = (n, s, title, lines, cls) => h("li", { class: cls || (s.done ? "done" : "") }, h("span", { class: "n", "aria-hidden": "true", text: s.done && cls !== "stale" ? "✓" : String(n) }),
      h("div", {}, h("p", { class: "t", text: title + (s.done && cls !== "stale" ? " (done)" : "") }), lines));
    const reports = (rs.reports || []).map(x => h("p", { class: "small muted", text: x.by + " " + x.text + (x.note ? ": " + x.note : "") + " · " + when(x.at) }));
    el.replaceChildren(h("div", { class: "card-head" }, h("div", {}, h("h2", { text: "Proof chain" }), h("p", { class: "small muted", text: "State of this exact message" }))),
      h("ol", { class: "steps" },
        step(1, dr, "Draft", h("p", { class: "small muted", text: "Checklist " + short(dr.checklist_version) + " / " + (dr.items || []).join(", ") + " · v" + dr.version + " by " + dr.by })),
        step(2, ap, "Approved", ap.done ? [h("p", { class: "small muted", text: ap.by + " · " + when(ap.at) }), h("p", { class: "mono", text: "sha256: " + ap.message_sha256 }),
            ap.valid ? null : h("p", { class: "small", text: "No longer valid: " + (ap.stale_text || []).join(" ") })]
          : h("p", { class: "small muted", text: ap.rejected ? "Rejected" : "Awaiting exact-message approval" }), ap.done && !ap.valid ? "stale" : null),
        step(3, op, "Opened in Gmail", h("p", { class: "small muted", text: op.done ? "Opened by " + op.first.by + " · " + when(op.first.at) + (op.count > 1 ? " · opened " + op.count + " times" : "") : "Not opened" })),
        step(4, rs, "Reported sent", reports.length ? reports : h("p", { class: "small muted", text: "Not reported" }))),
      h("hr", { class: "rule" }), h("p", { class: "notice" }, h("strong", { text: "Opening Gmail is not proof of sending." }), " Reported sent is an explicit user report, not a delivery receipt."));
  }
  function renderReport(jid, d) {
    const holder = document.getElementById("report"); if (!holder) return;
    const ho = d.handoff || {}; if (!ho.opened_count) { holder.replaceChildren(); return; }
    const outcomes = (ho.reports || []).filter(r => r.kind !== "not_delivered"), bounced = (ho.reports || []).some(r => r.kind === "not_delivered");
    const send = (kind, note) => act(async () => { await api("POST", "/drafts/" + d.id + "/send-report", note ? { kind, note } : { kind }); S.q = null; await draft(jid); }, "Recorded. The system still has not sent anything.");
    const forms = h("div", {});
    const parts = [h("hr", { class: "rule" }), h("h3", { text: "Did you send it?" })];
    if (outcomes.length === 0) parts.push(h("div", { class: "buttons" }, h("button", { type: "button", onclick: () => send("sent_unchanged") }, "Yes, I sent it unchanged"),
      h("button", { type: "button", onclick: () => send("not_sent") }, "Not sent"),
      h("button", { type: "button", onclick: () => toggleForm(forms, () => reasonForm("What did you change before sending?", "Record: sent with changes", (n) => send("sent_changed", n))) }, "I changed it before sending")));
    else if (outcomes.length === 1) parts.push(h("div", { class: "buttons" }, h("button", { type: "button", class: "link", onclick: () => toggleForm(forms, () => reasonForm("Correct the report to “sent unchanged”. Why?", "Correct (once)", (n) => send(outcomes[0].kind === "sent_unchanged" ? "not_sent" : "sent_unchanged", n))) }, "Correct this report (once)")));
    if (!bounced) parts.push(h("div", { class: "buttons" }, h("button", { type: "button", class: "link", onclick: () => toggleForm(forms, () => reasonForm("It bounced or was not delivered. What did the bounce say?", "Record: not delivered", (n) => send("not_delivered", n))) }, "It bounced / was not delivered")));
    parts.push(forms, h("p", { class: "small muted", text: "Not yet? Leave this; it stays as opened, not confirmed. The system cannot see what happens in your mailbox." }));
    holder.replaceChildren(...parts);
  }
  function draftEditForm(jid, d) {
    const sid = "s" + Math.random().toString(36).slice(2), bid = "b" + Math.random().toString(36).slice(2);
    const subj = h("input", { type: "text", id: sid, value: d.subject, maxlength: "200" }), body = h("textarea", { id: bid }); body.value = d.body;
    return h("form", { class: "form", onsubmit: (ev) => { ev.preventDefault(); act(async () => {
        await api("POST", "/drafts/" + d.id + "/versions", { version: d.version, subject: subj.value, body: body.value }); S.q = null; await draft(jid);
      }, "Saved as a new version. It needs approval before Gmail unlocks."); } },
      h("p", { class: "small", text: "Saving makes a new version. Any earlier approval stops counting and Gmail locks until the new version is approved." }),
      h("label", { for: sid, text: "Subject" }), subj, h("label", { for: bid, text: "Message" }), body,
      h("div", { class: "row-actions" }, h("button", { type: "submit", class: "primary" }, "Save as a new version"), h("button", { type: "button", onclick: (ev) => ev.target.closest("form").remove() }, "Cancel")));
  }

  // ---------------------------------------------------------------- drafts and history (lists over the same data)
  // ---------------------------------------------------------------- clients (in this shell; the M6 staff screen stays the fallback for aliases and links)
  async function clientsView(cid) {
    setNav("clients");
    const m = main(); m.replaceChildren(h("h1", { text: "Clients" }), h("p", { class: "muted", text: "Loading clients…" }));
    try { await loadQueue(true); S.clients = (await api("GET", "/clients?limit=200")).items; }
    catch (e) { m.replaceChildren(h("h1", { text: "Clients" }), h("p", { class: "flag", text: "Could not load clients: " + e.message })); return; }
    renderClients(cid);
  }
  function renderClients(cid) {
    const m = main(), list = S.clients;
    const jobsOf = (id) => S.q.items.filter(r => r.client_id === id);          // already sorted by severity, then due date
    const worst = (js) => js[0] || null;
    const s = S.clientSearch || "";
    const shown = list.filter(c => !s || (c.name + " " + (c.reference || "")).toLowerCase().includes(s.toLowerCase()))
      .sort((a, b) => { const wa = worst(jobsOf(a.id)), wb = worst(jobsOf(b.id));
        return (wa ? wa.exception.severity : 99) - (wb ? wb.exception.severity : 99) || a.name.toLowerCase().localeCompare(b.name.toLowerCase()); });
    const sel = shown.find(c => c.id === cid) || shown[0] || null;
    const search = h("input", { type: "search", id: "c-search", placeholder: "Search clients", "aria-label": "Search clients", value: s,
      oninput: (ev) => { S.clientSearch = ev.target.value; renderClients(cid); const x = document.getElementById("c-search"); if (x) { x.focus(); x.setSelectionRange(x.value.length, x.value.length); } } });
    const needs = list.filter(c => jobsOf(c.id).some(r => r.lane === "needs_decision" || r.lane === "not_delivered")).length;
    const ol = h("ol", { class: "rows", id: "client-rows", "aria-label": "Clients" }, shown.length ? shown.map(c => {
      const js = jobsOf(c.id), w = worst(js);
      return h("li", { class: "norow", "data-client": c.id, "data-selected": String(sel && c.id === sel.id) },
        h("a", { class: "rowbtn", href: "#/clients/" + c.id, "aria-current": sel && c.id === sel.id ? "true" : null },
          h("span", { class: "l1" }, h("span", { class: "name serif", text: c.name }), w ? chip(w.exception.chip, w.tone) : chip("No jobs", "neutral")),
          h("span", { class: "l2", text: [c.reference || "no reference", js.length + (js.length === 1 ? " job" : " jobs"), w && w.due_date ? "next due " + dayShort(w.due_date) : null].filter(Boolean).join(" · ") })));
    }) : [h("li", { class: "empty" }, "No client matches this search.")]);
    const detail = h("section", { class: "preview", id: "client-detail", "aria-label": "Selected client" });
    if (sel) {
      const js = jobsOf(sel.id);
      detail.append(h("h2", { class: "serif", text: sel.name }),
        h("p", { class: "muted", text: [sel.reference ? "Reference " + sel.reference : null, sel.contact_email ? "Chases go to " + sel.contact_email : "No contact address yet: a chase cannot be drafted"].filter(Boolean).join(" · ") }),
        h("hr"), h("h3", { text: js.length ? "Jobs (" + js.length + ")" : "No jobs yet" }),
        js.length ? h("ol", { class: "jobs" }, js.map(r => h("li", { "data-job": r.id },
          h("div", { class: "l1" }, h("strong", { text: jobName(r) }), chip(r.exception.chip, r.tone)),
          h("p", { class: "small muted", text: [r.period_text || (dayShort(r.period_start) + " to " + dayShort(r.period_end)), r.due_date ? "VAT due " + dayShort(r.due_date) + " (derived)" : "no due date", ageShort(r),
            r.latest_draft ? "draft " + (DRAFT_TEXT[r.latest_draft.status] || r.latest_draft.status).toLowerCase() : "no draft"].join(" · ") }),
          h("div", { class: "buttons" }, h("a", { class: "btn", href: "#/job/" + r.id + "/review" }, "Review evidence"), h("a", { class: "btn", href: "#/job/" + r.id + "/draft" }, "Chase draft"))))) : null,
        h("hr"), DEMO ? h("p", { class: "small muted", text: "In the real product, names the client trades under, upload links and templates are managed on the staff screen." })
          : h("p", { class: "small muted" }, "Names the client trades under, upload links and templates are kept on the ", h("a", { href: "/staff#/board" }, "staff screen"), "."));
    } else detail.append(h("p", { class: "empty", text: "No clients yet." }));
    m.replaceChildren(h("div", { class: "qhead" }, h("div", {}, h("h1", { text: "Clients" }), h("p", { class: "muted", text: "Every client of this practice, the one needing attention first." })),
        chip(list.length + (list.length === 1 ? " client" : " clients"), "neutral")),
      h("div", { class: "filters" }, search, h("span", { class: "small muted", text: needs + " with a job needing a decision" })),
      h("div", { class: "clients" }, h("div", { class: "list" }, h("div", { class: "list-head" }, h("span", { text: "Client" }), h("span", { text: "Most urgent" })), ol), detail));
    say(shown.length + " of " + list.length + " clients shown. Job states are computed now from the checklist; nothing in this view is stored.");
  }

  async function draftsList() {
    setNav("drafts");
    const m = main(); m.replaceChildren(h("p", { class: "muted", text: "Loading drafts…" }));
    try { await loadQueue(true); } catch (e) { m.replaceChildren(h("p", { class: "flag", text: e.message })); return; }
    const rows = S.q.items.filter(r => r.latest_draft);
    m.replaceChildren(h("h1", { text: "Chase drafts" }), h("p", { class: "muted", text: "The latest draft of each job. None of these has been sent by the system." }),
      rows.length ? h("table", { class: "simple" }, h("thead", {}, h("tr", {}, ["Client", "Job", "Draft", "Hand-off", ""].map(t => h("th", { scope: "col", text: t })))),
        h("tbody", {}, rows.map(r => h("tr", {}, h("td", { class: "serif", text: r.client }), h("td", { text: jobName(r) }),
          h("td", {}, chip((DRAFT_TEXT[r.latest_draft.status] || r.latest_draft.status) + " · v" + r.latest_draft.version, DRAFT_TONE[r.latest_draft.status])),
          h("td", { text: r.latest_draft.handoff.outcome ? r.latest_draft.handoff.outcome.replace(/_/g, " ") : "not opened" }),
          h("td", {}, h("a", { href: "#/job/" + r.id + "/draft", text: "Open" }))))))
        : h("p", { text: "No drafts yet." }));
    say(rows.length + " draft(s).");
  }
  async function historyView() {
    setNav("history");
    const m = main();
    try { await loadQueue(); } catch (e) { m.replaceChildren(h("p", { class: "flag", text: e.message })); return; }
    const r = visible()[S.sel] || S.q.items[0];
    if (!r) { m.replaceChildren(h("h1", { text: "History" }), h("p", { text: "No jobs yet." })); return; }
    let tl;
    try { tl = await api("GET", "/jobs/" + r.id + "/timeline"); }
    catch (e) { m.replaceChildren(h("h1", { text: "History" }), h("p", { class: "flag", text: "Could not load this job's history: " + e.message })); return; }
    m.replaceChildren(h("h1", { text: "History" }), h("h2", { class: "serif", style: null }, h("span", { class: "serif", text: r.client })), h("p", { class: "muted", text: jobName(r) + " · the selected job in the queue" }),
      tl.items.length ? h("table", { class: "simple" }, h("thead", {}, h("tr", {}, ["When", "Who", "What"].map(t => h("th", { scope: "col", text: t })))),
        h("tbody", {}, tl.items.slice().reverse().map(e => h("tr", {}, h("td", { text: when(e.at) }), h("td", { text: String(e.by).replace(" (SYNTHETIC)", "") }), h("td", { text: e.text })))))
        : h("p", { text: "Nothing has happened on this job yet." }));
  }

  // ---------------------------------------------------------------- routing and keys
  function go(hash) { if (location.hash === hash) route(); else location.hash = hash; }
  function setNav(k) { document.querySelectorAll(".rail a[data-nav]").forEach(a => a.toggleAttribute("aria-current", false)); const a = document.querySelector('.rail a[data-nav="' + k + '"]'); if (a) a.setAttribute("aria-current", "page"); }
  // one navigation at a time, and only the latest one waiting: a slow screen (a history timeline still loading) can never draw over the screen
  // asked for after it, however fast the keys (G then H, G then Q)
  let routing = Promise.resolve(), routes = 0;
  function route() { const n = ++routes, next = () => n === routes ? routeNow() : null; routing = routing.then(next, next); return routing; }
  async function routeNow() {
    if (location.hash && !location.hash.startsWith("#/")) return;          // an in-page anchor (the skip link)
    document.dispatchEvent(new CustomEvent("docsdue:route-start"));
    const p = (location.hash || "#/queue").slice(2).split("/");
    say("");
    if (p[0] === "job" && p[1] && p[2] === "review") await review(p[1]);
    else if (p[0] === "job" && p[1] && p[2] === "draft") await draft(p[1]);
    else if (p[0] === "clients") await clientsView(p[1] || null);
    else if (p[0] === "drafts") await draftsList();
    else if (p[0] === "history") await historyView();
    else await queue(Boolean(S.q));
    if (S.flash) { say(S.flash); S.flash = null; }                         // what the last decision did, shown on the screen it returned to
    main().focus({ preventScroll: true });
  }
  // the keys are matched, listed and changed by keys.js (WCAG 2.1.4: every single-key shortcut can be switched off or remapped there). Without it
  // the screen still works by Tab, Enter and its buttons; it just has no shortcuts. No key decides, approves or sends anything.
  const Keys = window.DocsDueKeys || null, States = window.DocsDueStates || null;
  const keyAttrs = (id) => Keys ? Keys.attrs(id) : {};
  const QUEUE_HINT = [[["next", "prev"], "move"], [["review"], "review evidence"], [["draft"], "chase draft"], [["search"], "search"],
                      [["lane1", "lane2", "lane3", "lane4"], "lanes"], [["lanes"], "all"], [["palette"], "palette"]];
  const onQueue = () => !location.hash || location.hash.startsWith("#/queue");
  const onReview = () => ((location.hash || "").match(/^#\/job\/([^/]+)\/review$/) || [])[1] || null;
  const selectedJob = () => onQueue() && S.q ? visible()[S.sel] || null : null;
  const showLane = (l) => { S.lane = l; S.view = "all"; S.sel = 0; queue(true); };
  // clearing a filter can be put back for 10 seconds (states.js): local, never a decision (UX_PLAN.md C-4)
  function cleared(text, change) {
    const before = { search: S.search, lane: S.lane, owner: S.owner, view: S.view };
    change();
    if (States) States.undoable(text, () => { Object.assign(S, before); S.sel = 0; queue(true); });
  }
  const inRows = (ev) => ev.target instanceof Element && !!ev.target.closest("#rows");
  const moveTo = (i) => { const n = visible().length; if (n) { S.sel = Math.max(0, Math.min(n - 1, i)); renderList(); } };
  const onDraft = () => /^#\/job\/[^/]+\/draft$/.test(location.hash || "");
  const usable = (sel) => { const b = document.querySelector(sel); return !!b && !b.disabled; };
  function defineKeys() {
    if (!Keys) return;
    const Q = "On the queue", J = "On a job", G = "Go to";
    const lane = (n) => ({ id: "lane" + n, group: Q, keys: [String(n)], label: () => "Show lane " + n + (S.q && S.q.lanes[n - 1] ? ": " + LANE_TEXT[S.q.lanes[n - 1]] : ""),
      when: () => onQueue() && S.q && S.q.lanes[n - 1],
      run: () => { const l = S.q.lanes[n - 1]; if (S.lane === l) cleared("Showing all lanes.", () => showLane(null)); else showLane(l); } });
    Keys.define([
      { id: "next", label: "Next job", group: Q, keys: ["j"], repeat: true, palette: false, when: () => onQueue() && S.q, run: () => moveTo(S.sel + 1) },
      { id: "prev", label: "Previous job", group: Q, keys: ["k"], repeat: true, palette: false, when: () => onQueue() && S.q, run: () => moveTo(S.sel - 1) },
      // inside the job list (one Tab stop): the arrows and Home / End move the selection, and focus follows it
      { id: "list-move", label: "Move up or down the job list (when it has focus)", group: Q, fixed: ["ArrowUp", "ArrowDown"], repeat: true, palette: false,
        when: (ev) => onQueue() && inRows(ev), run: (ev) => moveTo(S.sel + (ev.key === "ArrowDown" ? 1 : -1)) },
      { id: "list-ends", label: "First or last job in the list (when it has focus)", group: Q, fixed: ["Home", "End"], palette: false,
        when: (ev) => onQueue() && inRows(ev), run: (ev) => moveTo(ev.key === "Home" ? 0 : Infinity) },
      // Enter on a row opens it; on any other button or link Enter stays that control's own. R works wherever focus is
      { id: "review", label: "Review the selected job's evidence", group: Q, keys: ["r"], fixed: ["Enter"],
        when: (ev) => selectedJob() && !(ev.key === "Enter" && ev.target instanceof Element && ev.target.closest("button, a, summary") && !inRows(ev)),
        run: () => go("#/job/" + selectedJob().id + "/review") },
      { id: "draft", label: "Open the chase draft (also from the evidence page)", group: Q, keys: ["d"], when: () => onReview() || selectedJob(),
        run: () => go("#/job/" + (onReview() || selectedJob().id) + "/draft") },
      { id: "search", label: "Search", group: Q, keys: ["/"], when: () => document.querySelector("#q-search, #c-search"), run: () => document.querySelector("#q-search, #c-search").focus() },
      lane(1), lane(2), lane(3), lane(4),
      { id: "lanes", label: "Show all lanes", group: Q, keys: ["0"], when: () => onQueue() && S.q, run: () => S.lane ? cleared("Showing all lanes.", () => showLane(null)) : showLane(null) },
      { id: "pick", label: "Select the job for export, or clear it", group: Q, keys: ["x"], when: () => !!selectedJob(),
        run: () => { const r = selectedJob(); if (S.picked.has(r.id)) S.picked.delete(r.id); else S.picked.add(r.id); renderList(); } },
      { id: "edit", label: "Edit the draft", group: J, keys: ["e"], when: () => onDraft() && usable("[data-verb='edit-draft']"),
        run: () => document.querySelector("[data-verb='edit-draft']").click() },
      // A only moves focus to Approve: approving takes Enter as well, a second deliberate key (UX_PLAN.md C-6)
      { id: "to-approve", label: "Move to Approve (then Enter approves)", group: J, keys: ["a"], when: () => onDraft() && usable("[data-verb='approve']"),
        run: () => document.querySelector("[data-verb='approve']").focus() },
      { id: "go-queue", label: "Queue", group: G, keys: ["g q"], run: () => go("#/queue") },
      { id: "go-clients", label: "Clients", group: G, keys: ["g c"], run: () => go("#/clients") },
      { id: "go-drafts", label: "Chase drafts", group: G, keys: ["g d"], run: () => go("#/drafts") },
      { id: "go-history", label: "History", group: G, keys: ["g h"], run: () => go("#/history") },
      { id: "clear-search", fixed: ["Escape"], inField: true, sheet: false, when: (ev) => ev.target.id === "q-search",
        run: (ev) => { const t = ev.target; if (!S.search) { t.blur(); return; } cleared("Search cleared.", () => { t.value = ""; S.search = ""; S.sel = 0; renderList(); t.blur(); }); } },
      { id: "back", label: "Back to the queue", group: J, fixed: ["Escape"], when: () => !onQueue(), run: () => go("#/queue") },
    ]);
  }
  // the command palette's lists (palette.js): every job (opens its evidence) and every client (opens the client file)
  function paletteItems() {
    if (!S.q) return [];
    const clients = new Map((S.clients || []).map(c => [c.id, c.name]));
    for (const r of S.q.items) if (!clients.has(r.client_id)) clients.set(r.client_id, r.client);
    return S.q.items.map(r => ({ group: "Jobs", label: r.client, detail: jobName(r) + " · " + r.exception.chip, words: r.title, run: () => go("#/job/" + r.id + "/review") }))
      .concat([...clients].map(([id, name]) => ({ group: "Clients", label: name, run: () => go("#/clients/" + id) })));
  }
  function takeToken() {
    const frag = new URLSearchParams((location.hash || "").slice(1));
    if (!frag.get("token")) return false;
    S.token = frag.get("token");
    try { sessionStorage.setItem("mda_token", S.token); } catch (_) { /* kept in memory only */ }
    window.history.replaceState(null, "", location.pathname + "#/queue");
    return true;
  }
  async function start() {
    if (!DEMO) takeToken();
    S.token = DEMO ? null : S.token || (function () { try { return sessionStorage.getItem("mda_token"); } catch (_) { return null; } })();
    if (!S.token && !DEMO) { main().replaceChildren(h("h1", { text: "Sign in" }), h("p", { text: "Open this screen from a sign-in link. Each link signs in one person." })); return; }
    const r = await slow(fetch("/v1/me", { headers: S.token ? { Authorization: "Bearer " + S.token } : {}, cache: "no-store", credentials: "omit" }));
    if (!r.ok) { main().replaceChildren(h("h1", { text: "Signed out" }), h("p", { text: "This sign-in has expired or was not accepted. Open a new sign-in link." })); return; }
    S.me = await r.json();
    const mb = S.me.memberships.find(x => !x.mfa_required) || S.me.memberships[0];
    if (!mb) { main().replaceChildren(h("h1", { text: "No practice" }), h("p", { text: "You are not a member of any practice." })); return; }
    S.tenant = mb.tenant_id; S.role = mb.role;
    const nm = (S.me.user.display_name || S.me.user.email || "").replace(" (SYNTHETIC)", "");
    const me = document.getElementById("me"); me.textContent = nm.split(/\s+/).map(w => w[0]).join("").slice(0, 2).toUpperCase(); me.title = nm + " · " + mb.tenant_name + " · " + mb.role.replace("_", "-");
    if (!S.wired) {
      S.wired = true;
      window.addEventListener("hashchange", () => { if (!DEMO && takeToken()) { start().catch(e => say(e.message, true)); return; } route(); });
      defineKeys();
      if (window.DocsDuePalette) window.DocsDuePalette.source(paletteItems);
      document.querySelector(".skip").addEventListener("click", (ev) => { ev.preventDefault(); main().focus(); });
    }
    await route();
  }
  document.addEventListener("DOMContentLoaded", () => { start().catch(e => say("Something went wrong: " + e.message, true)); });
})();
