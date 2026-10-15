/* DocsDue screen states a person should never have to guess (UX_10_OF_10 section 4, S1, S3, S4, S5, S6). One line at the top of the page says:
   - offline: you're offline, nothing you decided is lost, and anything that did not load loads again when you're back (a screen that did load is
     left alone, so nothing typed is thrown away);
   - the sign-in ended (staff screen only): nothing you decided is lost, and what to do;
   - a screen that did not load completely: what happened (the screen's own words, from app.js's api()), and Try again; for a job that is not
     there, the way back to the queue.
   An empty list gets a button for each filter that is hiding everything, and a cleared filter can be put back for 10 seconds (Undo, or Z): a
   local action only, never a decision, which keeps its reason step (UX_PLAN.md C-4). The words come from app.js's api(), which says what happened, whether
   anything was lost and what to do; this module only places them and offers the next step. Plain script, no third party, no network of its own
   (Try again asks the screen to load again); every string is inserted as text. */
"use strict";
(function () {
  const DEMO = !!document.querySelector('meta[name="mda-demo"]');
  const LOADS = new Set(["offline", "network", "server", "not_found"]);
  let line = null, failed = null, signedOut = false;

  function h(tag, attrs, ...kids) {
    const e = document.createElement(tag);
    for (const [k, v] of Object.entries(attrs || {})) {
      if (v === null || v === undefined || v === false) continue;
      if (k === "class") e.className = v; else if (k === "text") e.textContent = v;
      else if (k.startsWith("on")) e.addEventListener(k.slice(2), v); else e.setAttribute(k, v === true ? "" : v);
    }
    for (const c of kids.flat(Infinity)) if (c !== null && c !== undefined && c !== false) e.append(c instanceof Node ? c : document.createTextNode(String(c)));
    return e;
  }
  function holder() {
    if (line && line.isConnected) return line;
    const page = document.querySelector(".page"); if (!page) return null;
    line = h("div", { class: "states", id: "states", "aria-live": "polite" });
    page.insertBefore(line, page.firstChild);
    return line;
  }
  // whether the screen already says it in its own words (then the line only offers the next step, and nothing is said twice)
  const shown = (text) => { const m = document.getElementById("main"); return !!m && (m.textContent || "").includes(text); };
  // ask the screen to load what it shows again: the same as arriving at this address (app.js listens for hashchange)
  function reload() { failed = null; draw(); window.dispatchEvent(new HashChangeEvent("hashchange")); }
  function draw() {
    const box = holder(); if (!box) return;
    const out = [];
    const say = (cls, state, lead, rest, action) => h("p", { class: cls, "data-state": state }, h("span", { class: "states-text" }, h("strong", { text: lead }), rest ? " " + rest : null), action || null);
    if (navigator.onLine === false) out.push(say("offline", "offline", "You're offline.", DEMO ? "Anything that did not load will load again when you're back."
      : "Nothing you decided is lost: decisions are saved when you make them. Anything that did not load will load again when you're back."));
    if (signedOut) out.push(say("signed-out", "signed-out", "Your sign-in has ended.", "Nothing you decided is lost. Open a new sign-in link to carry on."));
    if (failed && navigator.onLine !== false && !signedOut) out.push(failed.kind === "not_found"
      ? say("failed", "not-found", DEMO ? "This job is not in the demo dataset." : "This job could not be found.", null, h("a", { href: "#/queue", class: "btn" }, "Back to the queue"))
      : say("failed", "failed", "This screen did not load completely.", shown(failed.text) ? null : failed.text, h("button", { type: "button", onclick: reload }, "Try again")));
    box.replaceChildren(...out);
  }

  // app.js's api() says what went wrong; a screen that could not load what it shows is offered the next step here
  document.addEventListener("docsdue:api-error", (ev) => {
    const d = ev.detail || {};
    if (d.kind === "signed_out" && !DEMO) { signedOut = true; draw(); return; }
    if (d.method !== "GET" || !LOADS.has(d.kind) || failed) return;                  // a decision that failed is reported by the screen itself
    if (d.kind === "not_found" && !/^\/jobs\/[^/]+$/.test(d.path || "")) return;     // only the job itself missing means "not here"
    failed = { kind: d.kind, text: d.text };
    setTimeout(draw, 0);                                                              // after the screen has drawn its own words, if any
  });
  document.addEventListener("docsdue:route-start", () => { if (failed) { failed = null; draw(); } });
  window.addEventListener("offline", draw);
  window.addEventListener("online", () => { if (failed && failed.kind !== "not_found") reload(); else draw(); });
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", draw); else draw();

  // an empty list's way out: a button for each filter that is hiding everything ([{ label, run }]); focus goes to the list it brings back
  function emptyActions(li, actions) {
    const list = (actions || []).filter(Boolean);
    if (!li || !list.length) return;
    li.append(" ", h("span", { class: "empty-actions" }, list.map(a => h("button", { type: "button", class: "link", onclick: () => {
      a.run();
      setTimeout(() => { const t = document.querySelector('#rows li[data-selected="true"] .rowbtn'); if (t) t.focus(); }, 0);
    } }, a.label))));
  }
  // a cleared filter can be put back for 10 seconds: a notice at the bottom with Undo (and Z), waiting while the pointer or focus is on it, gone
  // when the screen changes. Local actions only: a decision is never undone here (it is audited, with its reason)
  const WAIT = 10000;
  let toast = null, undo = null, timer = null, left = 0, since = 0, paused = false;
  function undoable(text, fn) {
    undo = fn;
    if (!toast) {
      toast = h("div", { class: "toast", id: "toast", role: "status", "aria-live": "polite", hidden: true });
      toast.addEventListener("mouseenter", hold); toast.addEventListener("mouseleave", go);
      toast.addEventListener("focusin", hold); toast.addEventListener("focusout", (ev) => { if (!toast.contains(ev.relatedTarget)) go(); });
      document.body.append(toast);
    }
    const key = window.DocsDueKeys ? window.DocsDueKeys.attrs("undo") : {};
    toast.replaceChildren(h("p", {}, h("span", { class: "toast-text", text }), h("button", Object.assign({ type: "button", class: "toast-undo", onclick: put }, key), "Undo",
      key.title ? h("kbd", { text: key.title.replace(/^Shortcut: /, "").split(" or ")[0] }) : null)));
    toast.hidden = false; left = WAIT; paused = false; go();
  }
  function go() { if (!undo) return; paused = false; clearTimeout(timer); since = Date.now(); timer = setTimeout(drop, left); }
  function hold() { if (!undo || paused) return; paused = true; clearTimeout(timer); left = Math.max(1000, left - (Date.now() - since)); }
  function drop() { clearTimeout(timer); undo = null; if (toast) { toast.hidden = true; toast.replaceChildren(); } }
  function put() { const fn = undo; drop(); if (fn) fn(); }
  document.addEventListener("docsdue:route-start", drop);
  if (window.DocsDueKeys) window.DocsDueKeys.add({ id: "undo", label: "Put back the filter just cleared (while its notice shows)", group: "On the queue", keys: ["z"],
    when: () => !!undo, run: put });

  window.DocsDueStates = Object.freeze({ emptyActions, reload, undoable });
})();
