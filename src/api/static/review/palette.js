/* DocsDue command palette: Ctrl K (Cmd K on a Mac) opens one search over the places to go, the commands that apply where you are, the jobs and
   the clients, each command with its key as it is now (standard, changed, or off). It is a modal dialog holding a combobox and a grouped listbox:
   the arrow keys move, Enter opens, Esc closes, and focus goes back to where it was. Ctrl K is a combination, so it is outside WCAG 2.1.4 and keeps
   working with single-key shortcuts off. Choosing a job opens its evidence; choosing a command does what its key does, nothing more: nothing here
   decides, approves or sends. Plain script, no third party, no network; every string (client names included) is inserted as text. */
"use strict";
(function () {
  const K = window.DocsDueKeys; if (!K) return;
  const MAC = /Mac|iPhone|iPad/.test((navigator.userAgentData && navigator.userAgentData.platform) || navigator.platform || "");
  const GROUPS = ["Go to", "Actions", "Jobs", "Clients"];
  const LIMIT = { "Go to": 10, Actions: 14, Jobs: 8, Clients: 6 };
  const sources = [];
  let dlg = null, input = null, list = null, empty = null, live = null, back = null, shown = [], at = -1, timer = null;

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

  function open() {
    if (dlg && dlg.open) return;
    back = document.activeElement || document.body;
    if (!dlg) build();
    input.value = "";
    draw();
    dlg.showModal();
    input.focus();
  }
  function build() {
    input = h("input", { type: "text", id: "pal-input", role: "combobox", "aria-expanded": "true", "aria-controls": "pal-list", "aria-autocomplete": "list",
      "aria-label": "Search jobs, clients and commands", "aria-describedby": "pal-help", autocomplete: "off", spellcheck: "false",
      placeholder: "Type a client, a job or a command", oninput: draw, onkeydown: onKey });
    list = h("div", { id: "pal-list", role: "listbox", "aria-label": "Results",
      onclick: (ev) => { const o = ev.target.closest('[role="option"]'); if (o) choose(shown[Number(o.dataset.index)]); },
      onmousemove: (ev) => { const o = ev.target.closest('[role="option"]'); if (o && Number(o.dataset.index) !== at) move(Number(o.dataset.index), false); } });
    empty = h("p", { class: "pal-empty", hidden: true });
    live = h("p", { class: "ks-sr", role: "status", "aria-live": "polite" });
    dlg = h("dialog", { class: "palette", id: "palette", "aria-label": "Command palette" },
      h("div", { class: "pal-body" }, input, list, empty,
        h("p", { id: "pal-help", class: "pal-help" }, h("kbd", { text: "↑" }), " ", h("kbd", { text: "↓" }), " move · ", h("kbd", { text: "Enter" }), " open · ",
          h("kbd", { text: "Esc" }), " close"), live));
    dlg.addEventListener("close", giveBack);                                                  // Esc closes it natively
    dlg.addEventListener("click", (ev) => { if (ev.target === dlg) shut(); });               // a click on the backdrop
    document.body.append(dlg);
  }

  // focus goes back to where it was, once: at once when the palette closes itself (so the next key or the chosen command finds it there), or on
  // the dialog's own close event, which comes a moment later, after Esc
  function giveBack() {
    clearTimeout(timer);
    if (back === null) return;
    const b = back; back = null;
    const to = b.isConnected && b !== document.body ? b : document.getElementById("main");
    if (to) to.focus({ preventScroll: true });
  }
  function shut() { if (dlg.open) dlg.close(); giveBack(); }
  // everything on offer now: the commands that apply where focus was (with their keys), and what the screen lists (jobs, clients)
  function items() {
    const out = K.actions(back).map(a => Object.assign({ detail: "", words: "" }, a));
    for (const fn of sources) {
      let got = [];
      try { got = fn() || []; } catch (_) { /* a source that fails offers nothing */ }
      for (const x of got) out.push({ group: x.group, label: String(x.label || ""), detail: String(x.detail || ""), words: String(x.words || ""), keys: null, run: x.run });
    }
    return out;
  }
  function draw() {
    const words = input.value.trim().toLowerCase().split(/\s+/).filter(Boolean);
    const all = items();
    const hit = (it) => { const t = (it.label + " " + it.detail + " " + it.words + " " + it.group).toLowerCase(); return words.every(w => t.includes(w)); };
    const first = (it) => words.length && it.label.toLowerCase().startsWith(words[0]) ? 0 : 1;
    const groups = GROUPS.map(g => {
      const its = all.filter(it => it.group === g && (words.length ? hit(it) : g !== "Clients"));     // clients only once you type
      if (words.length) its.sort((a, b) => first(a) - first(b));
      return [g, its.slice(0, words.length ? LIMIT[g] : g === "Jobs" ? 5 : LIMIT[g])];
    }).filter(([, its]) => its.length);
    shown = [];
    list.replaceChildren(...groups.map(([g, its], gi) => h("div", { role: "group", class: "pal-group", "aria-labelledby": "pal-g" + gi },
      h("div", { role: "presentation", class: "pal-group-label", id: "pal-g" + gi, text: g }),
      its.map(it => {
        const i = shown.push(it) - 1;
        return h("div", { role: "option", id: "pal-o" + i, class: "pal-opt", "aria-selected": "false", "data-index": String(i) },
          h("span", { class: "pal-label", text: it.label }), it.detail ? h("span", { class: "pal-detail", text: it.detail }) : null,
          it.keys ? h("span", { class: "pal-keys" }, it.keys) : null);
      }))));
    const none = !shown.length;
    list.hidden = none; empty.hidden = !none;
    input.setAttribute("aria-expanded", String(!none));
    if (none) empty.textContent = "Nothing matches “" + input.value.trim() + "”. Try part of a client's name, a job, or a word such as clients.";
    move(0, true);
    clearTimeout(timer);
    timer = setTimeout(() => { live.textContent = none ? "No results" : shown.length + (shown.length === 1 ? " result" : " results"); }, 350);
  }
  function move(to, scroll) {
    list.querySelectorAll('[aria-selected="true"]').forEach(o => o.setAttribute("aria-selected", "false"));
    if (!shown.length) { at = -1; input.removeAttribute("aria-activedescendant"); return; }
    at = (to + shown.length) % shown.length;                                                  // the ends wrap round
    const o = document.getElementById("pal-o" + at);
    o.setAttribute("aria-selected", "true"); input.setAttribute("aria-activedescendant", o.id);
    if (scroll !== false) o.scrollIntoView({ block: "nearest" });
  }
  function onKey(ev) {
    if (ev.isComposing || ev.keyCode === 229) return;
    if (ev.key === "ArrowDown" || ev.key === "ArrowUp") { ev.preventDefault(); move(at + (ev.key === "ArrowDown" ? 1 : -1)); }
    else if (ev.key === "Enter") { ev.preventDefault(); if (at >= 0) choose(shown[at]); }
    else if (ev.code === "KeyK" && (MAC ? ev.metaKey : ev.ctrlKey) && !ev.altKey && !ev.shiftKey && dlg.open) { ev.preventDefault(); shut(); }   // the same key closes it
  }
  function choose(it) { if (!it) return; shut(); it.run(); }                              // closed first: the command then moves focus as its key would

  K.add({ id: "palette", label: "Open the command palette", group: "Anywhere", fixed: [MAC ? "Meta+KeyK" : "Ctrl+KeyK"], inField: true, palette: false, run: () => open() });
  // the screen's lists for the palette: fn() returns [{ group: "Jobs" | "Clients", label, detail, words, run }]
  window.DocsDuePalette = Object.freeze({ source: (fn) => { sources.push(fn); }, open });
})();
