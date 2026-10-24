/* SCMD Explorer — app shell: header search, theme, shortcuts, boot. */
"use strict";
(function (SX) {
  const { h, w, $ } = SX;

  /* ---------- theme ---------- */
  const THEMES = ["auto", "light", "dark"];
  function applyTheme(t) {
    if (t === "auto") delete document.documentElement.dataset.theme; else document.documentElement.dataset.theme = t;
    const b = $("#theme-btn"); if (b) { b.textContent = t === "dark" ? "☾" : t === "light" ? "☀" : "◐"; b.title = "Theme: " + t + " (click to change)"; }
  }
  applyTheme(SX.store.get("theme", "auto"));

  /* ---------- header search ---------- */
  function initHeaderSearch() {
    const inp = $("#gsearch-input"), pop = $("#gsearch-pop");
    let items = [], sel = -1, seq = 0;
    const close = () => { pop.hidden = true; sel = -1; };
    const open = () => { pop.hidden = false; };
    const mark = () => SX.$$(".gs-item", pop).forEach((e, i) => e.classList.toggle("sel", i === sel));
    const render = (q, results, err) => {
      SX.clear(pop); items = [];
      const sc = SX.shortcutTarget(q);
      if (sc) items.push({ href: sc.href, el: h("a.gs-item", { href: sc.href }, h("span.nm", "→ " + sc.label)) });
      if (err) pop.appendChild(h("div.gs-sep", "error: " + err.message));
      if (results && results.length) {
        if (items.length) pop.appendChild(items[0].el);
        pop.appendChild(h("div.gs-sep", "Constants"));
        results.forEach(r => {
          const href = r.row !== null && r.row !== undefined ? "#/row/" + r.row : "#/const/" + r.c;
          const el = h("a.gs-item", { href, "data-c": r.c, "data-name": r.name, "data-kind": r.kind },
            r.kind ? w.badge(r.kind) : null, h("span.nm", SX.searchHighlight(r.name, q)), h("span.md", r.module || ""));
          items.push({ href, el }); pop.appendChild(el);
        });
      } else if (items.length) pop.appendChild(items[0].el);
      items.push({ href: "#/search" + SX.qs({ q }), el: null });
      const all = h("a.gs-item", { href: "#/search" + SX.qs({ q }) }, h("span.nm.muted", `All results for “${q}” →`));
      items[items.length - 1].el = all; pop.appendChild(all);
      sel = 0; mark(); open();
    };
    const query = SX.debounce(async () => {
      const q = inp.value.trim();
      if (!q) { close(); return; }
      const my = ++seq;
      if (SX.shortcutTarget(q)) { render(q, [], null); return; }
      try { const d = await SX.api.get("/search", { q, limit: 8 }, { cache: 30000, fast: true }); if (my === seq && inp.value.trim() === q) render(q, d.results || [], null); }
      catch (e) { if (my === seq) render(q, [], e); }
    }, 140);
    inp.addEventListener("input", query);
    inp.addEventListener("focus", () => { if (inp.value.trim() && pop.childNodes.length) open(); });
    inp.addEventListener("keydown", ev => {
      if (ev.key === "ArrowDown") { sel = Math.min(items.length - 1, sel + 1); mark(); ev.preventDefault(); }
      else if (ev.key === "ArrowUp") { sel = Math.max(0, sel - 1); mark(); ev.preventDefault(); }
      else if (ev.key === "Enter") {
        const q = inp.value.trim(); if (!q) return;
        const it = items[sel];
        SX.go(it ? it.href : "#/search" + SX.qs({ q })); close(); inp.blur();
      } else if (ev.key === "Escape") { close(); inp.blur(); }
    });
    pop.addEventListener("mousedown", ev => ev.preventDefault());
    pop.addEventListener("click", ev => { if (ev.target.closest("a")) { close(); inp.blur(); } });
    inp.addEventListener("blur", () => setTimeout(close, 120));
  }

  /* ---------- shortcuts ---------- */
  function initShortcuts() {
    let gPending = 0;
    const GO = { h: "#/", s: "#/search", r: "#/row/0", v: "#/view/0", a: "#/assemble", d: "#/draws", e: "#/verify" };
    document.addEventListener("keydown", ev => {
      const t = ev.target;
      const typing = t && (t.tagName === "INPUT" || t.tagName === "TEXTAREA" || t.tagName === "SELECT" || t.isContentEditable);
      if (typing || ev.ctrlKey || ev.metaKey || ev.altKey) return;
      if (ev.key === "/") { ev.preventDefault(); const i = $("#gsearch-input"); i.focus(); i.select(); return; }
      if (ev.key === "?") { ev.preventDefault(); const d = $("#help-dlg"); if (d.showModal) d.showModal(); return; }
      if (ev.key === "Escape") { SX.tipHide(); return; }
      if (ev.key === "g") { gPending = Date.now(); return; }
      if (gPending && Date.now() - gPending < 1200 && GO[ev.key]) { gPending = 0; SX.go(GO[ev.key]); return; }
      gPending = 0;
      if (ev.key === "[" && SX.pageNav && SX.pageNav.prev) { SX.pageNav.prev(); return; }
      if (ev.key === "]" && SX.pageNav && SX.pageNav.next) { SX.pageNav.next(); return; }
    });
  }

  /* ---------- boot ---------- */
  function boot() {
    SX.initTooltip();
    initHeaderSearch();
    initShortcuts();
    $("#theme-btn").addEventListener("click", () => {
      const cur = SX.store.get("theme", "auto"); const nx = THEMES[(THEMES.indexOf(cur) + 1) % THEMES.length];
      SX.store.set("theme", nx); applyTheme(nx); SX.toast("Theme: " + nx); SX.dispatch();
    });
    $("#help-btn").addEventListener("click", () => { const d = $("#help-dlg"); if (d.showModal) d.showModal(); });
    if (SX.api.mock) {
      $("#mock-badge").hidden = false;
      $("#foot-api").textContent = "mock mode — fixtures in static/mock/";
      // keep ?mock=1 across hash navigation (it lives in location.search, which hash routing preserves)
    } else $("#foot-api").textContent = "API: " + location.origin + "/api";
    const origDispatch = SX.dispatch;
    window.addEventListener("hashchange", () => { SX.pageNav = null; origDispatch(); });
    if (window.matchMedia) window.matchMedia("(prefers-color-scheme: dark)").addEventListener("change", () => { if (SX.store.get("theme", "auto") === "auto") SX.dispatch(); });
    SX.pageNav = null;
    origDispatch();
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", boot); else boot();
})(window.SX);
