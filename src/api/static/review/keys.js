/* DocsDue keyboard shortcuts: the one place the review screen's keys are matched, listed and changed.

   WCAG 2.2 2.1.4 Character Key Shortcuts (Level A): a shortcut made only of a letter, number, punctuation or symbol character (J, K, R, D, /, ?,
   0-4) can be switched off, and each of them can be remapped to a combination with Alt (Option on a Mac), from the "Shortcuts" button in every
   screen's rail or from the ? key. Keys that are not characters (Enter, Esc, Tab) are outside the criterion and always work, and every shortcut's
   action also has a button or link on screen, so switching single keys off loses nothing. Shortcuts start on (the standard keys). The choice is
   never sent. On the staff screen it is kept in this browser (localStorage, written only while it differs from the standard keys); the public
   demo stores nothing on a visitor's device (its cookies page says so), so there the choice lasts until the page is reloaded.

   No shortcut fires while a person types in a field, during IME composition, while a dialog is open, or with Ctrl or Cmd held; holding a key down
   repeats only J and K. A sequence (G then Q) waits 1.5 s for its second key and follows the switch like any character key. A single key never
   approves, decides or sends anything: the screen's own commands (window.DocsDueKeys.define) only move, open and search, and A only moves focus to
   Approve. The job list is one Tab stop with the arrow keys inside it (listFocus). Plain script, no third party, no network; every string is
   inserted as text. */
"use strict";
(function () {
  const STORE = "docsdue.keys";
  const DEMO = !!document.querySelector('meta[name="mda-demo"]');                    // the public demo: nothing is stored on the device
  const MAC = /Mac|iPhone|iPad/.test((navigator.userAgentData && navigator.userAgentData.platform) || navigator.platform || "");
  const ALT = MAC ? "Option" : "Alt";
  const TEXT_INPUT = /^(text|search|email|number|password|tel|url|date|datetime-local|month|time|week)$/;
  const MODIFIER = /^(Shift|Control|Alt|AltGraph|Meta|OS|CapsLock|NumLock|ScrollLock|Fn|FnLock|Hyper|Super|Symbol|SymbolLock|Process|Unidentified|Dead)$/;
  // the physical keys a changed shortcut may use with Alt; the rest (Tab, Esc, Enter, Space, the arrows, Home, End, F4...) keep their usual jobs
  const CODE = /^(Key[A-Z]|Digit[0-9]|Numpad[0-9]|Slash|Backslash|IntlBackslash|Period|Comma|Semicolon|Quote|BracketLeft|BracketRight|Minus|Equal|Backquote)$/;
  const SYMBOL = { Slash: "/", Backslash: "\\", IntlBackslash: "\\", Period: ".", Comma: ",", Semicolon: ";", Quote: "'", BracketLeft: "[", BracketRight: "]",
                   Minus: "-", Equal: "=", Backquote: "`" };
  const NAMED = { Escape: "Esc", Enter: "Enter", ArrowUp: "↑", ArrowDown: "↓", Home: "Home", End: "End" };
  const own = [];                                   // this module's own commands, matched after the screen's
  let screen = [];                                  // the screen's commands (define), in priority order
  let prefs = load();
  let sheet = null, back = null, capturing = null, escaping = false, pending = null;
  const hints = new WeakMap();

  // ---------------------------------------------------------------- helpers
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
  const commands = () => screen.concat(own);
  const byId = (id) => commands().find(c => c.id === id) || null;
  const label = (c) => typeof c.label === "function" ? c.label() : c.label;

  // ---------------------------------------------------------------- bindings
  // A binding is one printable character ("j", "?", "/", "1"), a sequence of two ("g q": G, then Q within 1.5 s), a named key that is not a
  // character ("Escape", "Enter", "ArrowDown"), or a combination ("Alt+Shift+KeyJ", "Ctrl+KeyK"), matched by physical key so that the characters
  // Option types on a Mac do not matter.
  function parse(s) {
    if ([...s].length === 1) return { s, char: s };
    if (/^\S \S$/u.test(s)) return { s, seq: [s[0], s[2]] };
    const parts = s.split("+");
    if (parts.length === 1) return { s, named: s };
    const code = parts.pop(), m = new Set(parts);
    return { s, code, ctrl: m.has("Ctrl"), alt: m.has("Alt"), shift: m.has("Shift"), meta: m.has("Meta") };
  }
  const altGraph = (ev) => !MAC && !!(ev.getModifierState && ev.getModifierState("AltGraph"));       // AltGr types a character: it is no modifier
  function matches(b, ev) {
    if (b.code) return !altGraph(ev) && ev.code === b.code && ev.altKey === b.alt && ev.shiftKey === b.shift && ev.ctrlKey === b.ctrl && ev.metaKey === b.meta;
    if (ev.metaKey || (!altGraph(ev) && (ev.ctrlKey || ev.altKey))) return false;
    if (b.named) return ev.key === b.named && !ev.shiftKey;
    return ev.key === b.char || (/^[a-z]$/.test(b.char) && ev.key === b.char.toUpperCase());
  }
  const single = (b) => !!(b.char || b.seq);         // what WCAG 2.1.4 is about: these follow the switch
  const plain = (ev) => [...ev.key].length === 1 && !ev.metaKey && (altGraph(ev) || !(ev.ctrlKey || ev.altKey));
  const charIs = (ev, ch) => ev.key === ch || (/^[a-z]$/.test(ch) && ev.key === ch.toUpperCase());
  const on = (b) => !single(b) || prefs.single;
  // every binding a command has, whatever the switch says (to refuse a clash), then the ones that work now
  const bindings = (c) => c.fixed.map(parse).concat((c.remap && prefs.map[c.id] ? [prefs.map[c.id].bind] : c.keys).map(parse));
  const active = (c) => bindings(c).filter(on);
  const same = (a, b) => a.s.toLowerCase() === b.s.toLowerCase();
  // how a binding is shown: for a changed key, the label of the key the person pressed; otherwise the character
  function parts(b, c) {
    if (b.named) return [NAMED[b.named] || b.named];
    if (b.seq) return b.seq.map(x => /^[a-z]$/.test(x) ? x.toUpperCase() : x);
    const m = c && prefs.map[c.id], shown = m && m.bind === b.s ? m.key : null;
    if (b.char) return [shown || (/^[a-z]$/.test(b.char) ? b.char.toUpperCase() : b.char)];
    const key = shown || (/^Key/.test(b.code) ? b.code.slice(3) : /^(Digit|Numpad)/.test(b.code) ? b.code.replace(/^(Digit|Numpad)/, "") : SYMBOL[b.code] || b.code);
    return [b.ctrl && "Ctrl", b.alt && ALT, b.shift && "Shift", b.meta && (MAC ? "Cmd" : "Meta"), key].filter(Boolean);
  }
  const words = (b, c) => parts(b, c).join(b.seq ? " then " : " ");
  const kbd = (b, c) => parts(b, c).flatMap((x, i) => i ? [b.seq ? " then " : "+", h("kbd", { text: x })] : [h("kbd", { text: x })]);
  // the ARIA form (aria-keyshortcuts): modifiers, then the key, joined with +
  function aria(b, c) {
    if (b.named) return b.named;
    if (b.seq) return null;                         // ARIA has no way to write a sequence
    const p = parts(b, c), key = p[p.length - 1];
    return b.char ? key : [b.alt && "Alt", b.ctrl && "Control", b.meta && "Meta", b.shift && "Shift", key].filter(Boolean).join("+");
  }

  // what the person pressed while choosing a new key: { bind, key } or { problem }
  function fromEvent(ev) {
    if (!altGraph(ev) && ev.altKey) {               // a combination, by physical key
      if (!CODE.test(ev.code || "")) return { problem: "That key keeps its usual job. Choose a letter or a number with " + ALT + "." };
      const b = parse([ev.ctrlKey && "Ctrl", "Alt", ev.shiftKey && "Shift", ev.metaKey && "Meta", ev.code].filter(Boolean).join("+"));
      const label = !MAC && /^[0-9A-Za-z]$/.test(ev.key) ? ev.key.toUpperCase() : null;     // Windows and Linux report the key's own label
      return { bind: b.s, key: label || parts(b)[parts(b).length - 1] };
    }
    if (!altGraph(ev) && (ev.ctrlKey || ev.metaKey)) return { problem: (MAC ? "Cmd" : "Ctrl") + " combinations belong to the browser. Choose a letter, or " + ALT + " with a letter." };
    if ([...ev.key].length !== 1 || ev.key === " ") return { problem: "Enter, Space, Tab, Esc and the arrow keys keep their usual jobs. Choose a letter, or " + ALT + " with a letter." };
    const ch = /^[A-Z]$/.test(ev.key) ? ev.key.toLowerCase() : ev.key;
    return { bind: ch, key: /^[a-z]$/.test(ch) ? ch.toUpperCase() : ch };
  }
  const allowed = (s) => { const b = parse(s); return b.char ? s !== " " : !!(b.code && b.alt && CODE.test(b.code)); };

  // ---------------------------------------------------------------- the setting (this browser only)
  function load() {
    const standard = { v: 1, single: true, map: {} };
    if (DEMO) return standard;
    try {
      const raw = JSON.parse(localStorage.getItem(STORE) || "null");
      if (!raw || raw.v !== 1 || typeof raw.map !== "object" || raw.map === null) return standard;
      const map = {};
      for (const [id, m] of Object.entries(raw.map))
        if (m && typeof m.bind === "string" && allowed(m.bind)) map[id] = { bind: m.bind, key: String(m.key || "").slice(0, 12) };
      return { v: 1, single: raw.single !== false, map };
    } catch (_) { return standard; }                                                      // storage blocked, or not ours: the standard keys
  }
  function save() {
    if (!DEMO) try {
      if (prefs.single && !Object.keys(prefs.map).length) localStorage.removeItem(STORE);    // the standard keys leave nothing behind
      else localStorage.setItem(STORE, JSON.stringify(prefs));
    } catch (_) { /* storage blocked (a private window): the choice lasts until this page is closed */ }
    refresh();
  }
  function refresh() {
    document.querySelectorAll("[data-keys-hint]").forEach(drawHint);
    document.querySelectorAll("[data-key]").forEach(el => {
      for (const [k, v] of Object.entries(keyAttrs(el.getAttribute("data-key")))) if (v === null) el.removeAttribute(k); else el.setAttribute(k, v);
    });
    if (sheet && sheet.open) drawTable();
  }

  // ---------------------------------------------------------------- matching a key press
  function typing(t) {
    if (!(t instanceof Element)) return false;
    if (t.isContentEditable) return true;
    const f = t.closest("input, textarea, select");
    return !!f && (f.tagName !== "INPUT" || TEXT_INPUT.test(f.type || "text"));
  }
  function onKeydown(ev) {
    if (ev.defaultPrevented || ev.isComposing || ev.keyCode === 229) return;            // an IME is composing: those keys are text
    if (document.querySelector("dialog[open]")) return;                                  // a dialog keeps its own keys (Esc closes it)
    const inField = typing(ev.target);
    if (pending && (inField || !plain(ev)) && !MODIFIER.test(ev.key)) pending = null;         // any other key ends a half-typed sequence
    if (!inField && plain(ev) && !ev.repeat) {
      const lead = pending; pending = null;
      if (lead && performance.now() - lead.at < 1500) {                                // the second key of a sequence
        for (const c of commands()) {
          if (!active(c).some(b => b.seq && b.seq[0] === lead.ch && charIs(ev, b.seq[1])) || (c.when && !c.when(ev))) continue;
          ev.preventDefault(); c.run(ev); return;
        }
      }
      const ch = ev.key.toLowerCase();                                                 // the first key of a sequence (G): wait for the next
      if (commands().some(c => active(c).some(b => b.seq && b.seq[0] === ch && (!c.when || c.when(ev))))) { pending = { ch, at: performance.now() }; ev.preventDefault(); return; }
    }
    for (const c of commands()) {
      if (inField && !c.inField) continue;
      if (!active(c).some(b => matches(b, ev))) continue;
      if (c.when && !c.when(ev)) continue;
      ev.preventDefault();
      if (ev.repeat && !c.repeat) return;                                                // a key held down repeats only J and K
      c.run(ev);
      return;
    }
  }
  document.addEventListener("keydown", onKeydown);

  // ---------------------------------------------------------------- what the screen uses
  function norm(c) {
    const keys = (c.keys || []).slice();
    return { id: c.id, label: c.label || c.id, group: c.group || "Anywhere", keys, fixed: (c.fixed || []).slice(), when: c.when || null, run: c.run,
             repeat: !!c.repeat, inField: !!c.inField, sheet: c.sheet !== false && !!c.label, remap: c.remap !== false && keys.length === 1 && !parse(keys[0]).seq,
             palette: c.palette === false || !c.label ? null : c.palette || (keys.some(k => parse(k).seq) ? "Go to" : "Actions") };
  }
  // the screen's commands: [{ id, label, group, keys: ["j"], fixed: ["Enter"], when(ev), run(ev), repeat, inField, sheet, remap, palette }], in
  // priority order; a command with no keys is offered in the command palette only
  function define(list) { screen = list.map(norm); refresh(); }
  function add(c) { own.unshift(norm(c)); refresh(); }                               // another module's command (the palette's Ctrl K)
  // what the command palette offers: every command that applies now (asked as if a key were pressed where focus was), with its keys as they are
  function actions(target) {
    const ev = { key: null, target: target instanceof Element ? target : document.body, repeat: false, preventDefault() {} };
    return commands().filter(c => c.palette && (!c.when || c.when(ev))).map(c => {
      const keys = active(c).filter(b => !b.named || c.fixed.length === active(c).length);
      return { id: c.id, label: label(c), group: c.palette, keys: keys.length ? kbd(keys[0], c) : null, run: () => c.run(ev) };
    });
  }
  // a list of rows as one Tab stop: only the selected row's controls are in the Tab order (the arrow keys move between rows: the screen's
  // commands), and when the list is redrawn focus comes back to the same control in the selected row. Call before redrawing; call what it
  // returns after.
  function listFocus(list) {
    const a = document.activeElement, row = a && list.contains(a) ? a.closest("li") : null;
    const index = row ? [...row.querySelectorAll("button, input, a")].indexOf(a) : -1;
    return () => {
      for (const li of list.children) { const cur = li.getAttribute("data-selected") === "true"; li.querySelectorAll("button, input, a").forEach(el => { el.tabIndex = cur ? 0 : -1; }); }
      const sel = list.querySelector('li[data-selected="true"]');
      if (index >= 0 && sel) { const t = sel.querySelectorAll("button, input, a")[index]; if (t) t.focus({ preventScroll: true }); }
    };
  }
  // attributes for a control a shortcut acts on (aria-keyshortcuts and a tooltip), kept current when the keys change
  function keyAttrs(id) {
    const c = byId(id), bs = c ? active(c) : [];
    return bs.length ? { "aria-keyshortcuts": bs.map(b => aria(b, c)).filter(Boolean).join(" ") || null, title: "Shortcut: " + bs.map(b => words(b, c)).join(" or ") }
                     : { "aria-keyshortcuts": null, title: null };
  }
  const attrs = (id) => Object.assign({ "data-key": id }, keyAttrs(id));
  // the one-line key hint: [[ids, "what they do"], ...], drawn as the keys are now (standard, changed or off) and redrawn when they change
  function hint(entries) { const p = h("p", { class: "keys", "data-keys-hint": "" }); hints.set(p, entries); drawHint(p); return p; }
  function drawHint(p) {
    const entries = hints.get(p); if (!entries) return;
    const items = [];
    for (const [ids, what] of entries) {
      const cs = ids.map(byId);
      if (cs.some(c => !c || !active(c).length)) continue;                                  // a key that is off is not offered
      const shown = cs.map(c => active(c).map(b => [b, c]));
      const digits = shown.map(x => x.length === 1 && /^[0-9]$/.test(x[0][0].char || "") ? Number(x[0][0].char) : NaN);
      const run = shown.length > 2 && digits.every((d, i) => !Number.isNaN(d) && (i === 0 || d === digits[i - 1] + 1));
      const keys = run ? [kbd(shown[0][0][0]), "–", kbd(shown[shown.length - 1][0][0])]
        : shown.map((x, i) => [i ? " / " : null, x.map(([b, c], j) => [j ? " or " : null, kbd(b, c)])]);
      items.push(h("span", { class: "keys-item" }, keys, " " + what));
    }
    const more = h("button", { type: "button", class: "link", "data-keys-open": "", onclick: (ev) => open(ev.currentTarget) }, prefs.single ? "All shortcuts" : "Shortcut settings");
    p.replaceChildren(...(prefs.single ? [] : ["Single-key shortcuts are off. "]), ...items.flatMap((x, i) => i ? [" · ", x] : [x]), items.length ? " · " : "", more);
  }

  // ---------------------------------------------------------------- the shortcut sheet: the switch, every key, and changing one
  function open(from) {
    if (sheet && sheet.open) return;
    back = from instanceof Element ? from : document.activeElement;
    if (!sheet) {
      sheet = h("dialog", { class: "keysheet", id: "keysheet", "aria-labelledby": "ks-title", "aria-describedby": "ks-intro" });
      // Esc while choosing a key cancels the choice, not the sheet (escaping lasts only while that key press is handled)
      sheet.addEventListener("cancel", (ev) => { if (capturing || escaping) ev.preventDefault(); });
      sheet.addEventListener("close", () => {
        stopCapture();
        const to = back && back.isConnected && back !== document.body ? back : document.getElementById("main");
        back = null; if (to) to.focus({ preventScroll: true });                              // focus goes back to where it was
      });
      sheet.addEventListener("click", (ev) => { if (ev.target === sheet) sheet.close(); });   // a click on the backdrop
      document.body.append(sheet);
    }
    const state = h("span", { class: "ks-state", "aria-hidden": "true", text: prefs.single ? "On" : "Off" });
    const sw = h("input", { type: "checkbox", role: "switch", id: "ks-single", "aria-describedby": "ks-single-help", checked: prefs.single,
      onchange: (ev) => {
        prefs.single = ev.target.checked; save(); state.textContent = prefs.single ? "On" : "Off";
        say(prefs.single ? "Single-key shortcuts are on." : "Single-key shortcuts are off. Enter, Esc, Tab and any shortcut you changed to use " + ALT + " still work.");
      } });
    sheet.replaceChildren(h("div", { class: "ks-body" },
      h("div", { class: "ks-head" }, h("h2", { id: "ks-title", text: "Keyboard shortcuts" }), h("button", { type: "button", class: "ks-close", onclick: () => sheet.close() }, "Close")),
      h("p", { id: "ks-intro", class: "small muted", text: "Every shortcut has a button or link on screen too, so you can work without them." }),
      h("div", { class: "ks-switch" }, sw, h("label", { for: "ks-single", text: "Single-key shortcuts" }), state),
      h("p", { id: "ks-single-help", class: "small muted", text: "Turn these off if you use speech input, or if a key pressed by accident moves you. Enter, Esc and " +
        "Tab keep working, and so does any shortcut you change to use " + ALT + "." }),
      h("div", { id: "ks-table" }),
      h("div", { class: "ks-foot" }, h("button", { type: "button", class: "link", id: "ks-reset", onclick: () => {
          stopCapture(); prefs.map = {}; save(); say("The standard keys are back."); } }, "Use the standard keys"),
        h("p", { class: "small muted", text: DEMO ? "In this demo your choices last until you reload the page. Nothing is stored on your device."
          : "Your choices are kept in this browser only. They are never sent." })),
      h("p", { class: "ks-sr", id: "ks-live", role: "status", "aria-live": "polite" })));
    drawTable();
    sheet.showModal();
    sw.focus();
  }
  function say(text) {
    const l = document.getElementById("ks-live"); if (!l) return;
    l.textContent = ""; setTimeout(() => { l.textContent = text; }, 30);                    // emptied first, so the same words are read again
  }
  function drawTable() {
    const holder = sheet && sheet.querySelector("#ks-table"); if (!holder) return;
    const groups = new Map();
    for (const c of commands().filter(c => c.sheet)) { if (!groups.has(c.group)) groups.set(c.group, []); groups.get(c.group).push(c); }
    const focused = document.activeElement && holder.contains(document.activeElement) ? document.activeElement.getAttribute("data-change") : null;
    holder.replaceChildren(h("table", { class: "ks-table" }, h("caption", { class: "ks-sr", text: "Shortcuts and their keys" }),
      h("thead", {}, h("tr", {}, h("th", { scope: "col", text: "Action" }), h("th", { scope: "col", text: "Keys" }), h("th", { scope: "col" }, h("span", { class: "ks-sr", text: "Change" })))),
      [...groups].map(([g, cs]) => h("tbody", {}, h("tr", { class: "ks-group" }, h("th", { scope: "rowgroup", colspan: "3", text: g })), cs.map(row)))));
    const again = focused && holder.querySelector('[data-change="' + focused + '"]'); if (again) again.focus();
  }
  function row(c) {
    const all = bindings(c);
    const keys = all.length ? all.map((b, i) => [i ? " or " : null, h("span", { class: on(b) ? "ks-key" : "ks-key ks-off" }, kbd(b, c),
      on(b) ? null : h("span", { class: "ks-note", text: " (off)" }))]) : h("span", { class: "muted", text: "none" });
    return h("tr", { "data-command": c.id }, h("th", { scope: "row", text: label(c) }), h("td", { class: "ks-keys" }, keys),
      h("td", { class: "ks-act" }, c.remap ? h("button", { type: "button", "data-change": c.id, onclick: (ev) => startCapture(c, ev.currentTarget) },
        "Change", h("span", { class: "ks-sr", text: " the key for " + label(c) })) : null));
  }
  function startCapture(c, button) {
    stopCapture();
    const cell = button.closest("tr").querySelector(".ks-keys");
    const field = h("input", { type: "text", class: "ks-capture", "aria-label": "New key for " + label(c), "aria-describedby": "ks-capture-help", autocomplete: "off",
      spellcheck: "false", "data-capture": c.id, placeholder: "Press a key" });
    capturing = { c, field };
    cell.replaceChildren(field, h("p", { id: "ks-capture-help", class: "small muted", text: "Press the new key: a letter, or " + ALT + " with a letter, which keeps " +
      "working with single-key shortcuts off. Esc cancels." }));
    field.addEventListener("keydown", onCapture);
    field.addEventListener("beforeinput", (ev) => ev.preventDefault());                       // the field shows the key, it never collects text
    field.addEventListener("blur", () => setTimeout(() => { if (capturing && capturing.field === field) { stopCapture(); drawTable(); } }, 0));
    field.focus();
  }
  function stopCapture() { if (!capturing) return; capturing.field.removeEventListener("keydown", onCapture); capturing = null; }
  function onCapture(ev) {
    if (ev.key === "Tab") return;                                                            // Tab moves on and leaves the key as it was: never a trap
    ev.preventDefault(); ev.stopPropagation();
    if (ev.isComposing || ev.keyCode === 229 || (MODIFIER.test(ev.key) && !(ev.key === "Dead" && ev.altKey))) return;     // wait for the key itself
    const c = capturing.c;
    if (ev.key === "Escape") { escaping = true; setTimeout(() => { escaping = false; }, 0); stopCapture(); drawTable(); refocus(c); say(label(c) + ": not changed."); return; }
    const got = fromEvent(ev);
    if (got.problem) { say(got.problem); return; }
    const b = parse(got.bind);
    const clash = commands().find(o => o !== c && bindings(o).some(x => same(x, b) || (x.seq && b.char && x.seq[0] === b.char.toLowerCase())));
    if (clash) { say(words(b, null) + " is already the key for " + label(clash) + ". Choose another key."); return; }
    if (c.keys.length === 1 && same(parse(c.keys[0]), b)) delete prefs.map[c.id]; else prefs.map[c.id] = got;
    stopCapture(); save(); refocus(c);
    say(label(c) + ": " + words(b, c) + "." + (single(b) && !prefs.single ? " Single-key shortcuts are off, so this key works once you turn them on." : ""));
  }
  function refocus(c) { const b = sheet && sheet.querySelector('[data-change="' + c.id + '"]'); if (b) b.focus(); }

  // ---------------------------------------------------------------- this module's own commands, and the Shortcuts button in the rail
  own.push(norm({ id: "help", label: "Show the keyboard shortcuts", group: "Anywhere", keys: ["?"], run: () => open() }));
  own.push(norm({ id: "switch", label: () => prefs.single ? "Turn single-key shortcuts off" : "Turn single-key shortcuts on", sheet: false,
    run: () => { prefs.single = !prefs.single; save(); } }));
  own.push(norm({ id: "leave-field", fixed: ["Escape"], inField: true, sheet: false, when: (ev) => typing(ev.target), run: (ev) => ev.target.blur() }));
  function railButton() {
    const rail = document.querySelector(".rail"); if (!rail || document.getElementById("keys-open")) return;
    const ns = "http://www.w3.org/2000/svg", svg = document.createElementNS(ns, "svg"), path = document.createElementNS(ns, "path");
    for (const [k, v] of Object.entries({ viewBox: "0 0 16 16", width: "20", height: "20", "aria-hidden": "true", focusable: "false", class: "ico" })) svg.setAttribute(k, v);
    // a keyboard on the 16 px grid: a frame, a row of keys, a space bar
    path.setAttribute("d", "M2.25 3.75h11.5a1 1 0 0 1 1 1v6.5a1 1 0 0 1-1 1H2.25a1 1 0 0 1-1-1v-6.5a1 1 0 0 1 1-1zM4 6.75h.5M6.5 6.75h.5M9 6.75h.5M11.5 6.75h.5M5 9.5h6");
    svg.append(path);
    const b = h("button", { type: "button", id: "keys-open", class: "keys-btn", "aria-haspopup": "dialog", "aria-label": "Keyboard shortcuts", "data-keys-open": "",
      onclick: (ev) => open(ev.currentTarget) }, svg, h("span", { text: "Shortcuts" }));
    const me = rail.querySelector("#me");
    if (me) rail.insertBefore(b, me); else rail.append(b);
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", railButton); else railButton();

  window.DocsDueKeys = Object.freeze({ define, add, actions, listFocus, attrs, hint, open, prefs: () => JSON.parse(JSON.stringify(prefs)),
    list: () => commands().map(c => ({ id: c.id, label: label(c), keys: bindings(c).map(b => b.s), active: active(c).map(b => b.s) })) });
})();
