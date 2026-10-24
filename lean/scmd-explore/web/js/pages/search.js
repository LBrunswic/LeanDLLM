/* Search page: instant search over constant names. */
"use strict";
(function (SX) {
  const { h, w, fmt } = SX;
  const KINDS = ["thm", "def", "inductive", "ctor", "rec", "quot", "axiom", "opaque", "theorem", "definition", "instance", "class", "projection", "constructor"];

  function highlight(name, q) {
    if (!q) return [name];
    const i = name.toLowerCase().indexOf(q.toLowerCase());
    if (i < 0) return [name];
    return [name.slice(0, i), h("mark.in", name.slice(i, i + q.length)), name.slice(i + q.length)];
  }
  SX.searchHighlight = highlight;

  /** shortcut queries: "#12" / "row 12" → row, "c:12" → const, "v:12" → view */
  SX.shortcutTarget = function (q) {
    q = (q || "").trim(); let m;
    if ((m = q.match(/^(?:#|row\s*:?\s*)(\d+)$/i))) return { href: "#/row/" + m[1], label: "Row " + m[1] };
    if ((m = q.match(/^(?:c|const)\s*:\s*(\d+)$/i))) return { href: "#/const/" + m[1], label: "Constant " + m[1] };
    if ((m = q.match(/^(?:v|view)\s*:\s*(\d+)$/i))) return { href: "#/view/" + m[1], label: "View example " + m[1] };
    return null;
  };

  SX.route(/^\/search$/, (ctx) => {
    ctx.title("Search"); ctx.crumbs([{ label: "Search" }]);
    const q0 = ctx.query;
    const qIn = h("input.mono", { type: "search", value: q0.q || "", placeholder: "constant name — prefix or substring (e.g. sumInv, Nat.add_comm)", autocomplete: "off", spellcheck: "false", style: "width:100%;height:38px;font-size:15px" });
    const kindIn = h("input", { type: "text", list: "sx-kinds", value: q0.kind || "", placeholder: "any", style: "width:130px" });
    const viewSel = h("select", h("option", { value: "" }, "any"), h("option", { value: "1" }, "in view"), h("option", { value: "0" }, "not in view"));
    viewSel.value = q0.in_view || "";
    const modIn = h("input.mono", { type: "text", value: q0.module || "", placeholder: "e.g. Mathlib.NumberTheory", style: "width:260px" });
    const limSel = h("select", [25, 50, 100, 200].map(n => h("option", { value: n }, n)));
    limSel.value = q0.limit || "50";
    const info = h("span.muted.small");
    const out = h("div");
    let sel = -1, results = [], seq = 0;

    ctx.mount.append(
      h("div.page-head", h("div.title-block", h("h1", "Search constants"), h("div.sub", "Prefix and substring search over constant names (server target ≤ 150 ms). ", h("kbd", "↑"), h("kbd", "↓"), " move, ", h("kbd", "Enter"), " opens."))),
      h("datalist#sx-kinds", KINDS.map(k => h("option", { value: k }))),
      w.card(null, h("div.stack", { style: "gap:10px" }, qIn,
        h("div.form-row", h("label.field", "Kind", kindIn), h("label.field", "View", viewSel), h("label.field", "Module prefix", modIn), h("label.field", "Limit", limSel), h("span.grow"), info))),
      h("div.mt", out));

    const run = async () => {
      const q = qIn.value.trim();
      const params = { q, limit: limSel.value, kind: kindIn.value.trim() || null, in_view: viewSel.value || null, module: modIn.value.trim() || null };
      SX.setQuery({ q: q || null, kind: params.kind, in_view: params.in_view, module: params.module, limit: params.limit !== "50" ? params.limit : null });
      const sc = SX.shortcutTarget(q);
      if (!q && !params.module && !params.kind) { SX.replace(out, w.empty("Type to search. Shortcuts: #123 → row, c:123 → constant, v:12 → view example.")); info.textContent = ""; return; }
      const my = ++seq; const t0 = performance.now();
      info.textContent = "searching…";
      try {
        const d = await SX.api.get("/search", params);
        if (my !== seq) return;
        const ms = performance.now() - t0;
        results = d.results || [];
        const mp = params.module;
        if (mp) results = results.filter(r => (r.module || "").startsWith(mp));   // client-side module filter (also sent)
        results.forEach(r => SX.consts.prime(Object.assign({ partial: true }, r)));
        info.textContent = `${results.length}${d.total !== undefined ? " of " + fmt.num(d.total) : ""} result${results.length === 1 ? "" : "s"} · ${fmt.ms(d.took_ms !== undefined ? d.took_ms : ms)}${d.took_ms !== undefined ? " server, " + fmt.ms(ms) + " round trip" : ""}`;
        sel = results.length ? 0 : -1;
        draw(q, sc);
      } catch (e) { if (my === seq) { SX.replace(out, w.errorBox(e, run)); info.textContent = ""; } }
    };
    const draw = (q, sc) => {
      const tbl = w.table([
        { key: "name", label: "Name", render: r => h("a.mono", { href: "#/const/" + r.c, "data-c": r.c, "data-name": r.name, "data-kind": r.kind }, highlight(r.name, q)) },
        { key: "kind", label: "Kind", render: r => r.kind ? w.badge(r.kind) : null },
        { key: "role", label: "Role", render: r => r.role ? h("span.role-pill", { style: `--rc:${w.roleColor(r.role)}` }, r.role) : null },
        { key: "module", label: "Module", render: r => h("span.small.soft.mono", r.module || "") },
        { key: "c", label: "c", num: true },
        { key: "row", label: "Row", num: true, render: r => r.row === null || r.row === undefined ? null : h("a", { href: "#/row/" + r.row }, fmt.num(r.row)) },
        { key: "view", label: "View", num: true, render: r => r.view === null || r.view === undefined ? null : h("a", { href: "#/view/" + r.view }, fmt.num(r.view)) },
        { key: "go", label: "", sortable: false, render: r => h("span.row-flex", { style: "gap:4px;flex-wrap:nowrap" },
          r.row !== null && r.row !== undefined ? h("a.btn.small.ghost", { href: "#/verify?row=" + r.row, "data-tip": "Verify a proof for this row" }, "Verify") : null,
          r.row !== null && r.row !== undefined ? h("a.btn.small.ghost", { href: "#/assemble?row=" + r.row, "data-tip": "Assemble BASE for this row" }, "Assemble") : null) },
      ], results, { empty: "No constants match", onRow: r => SX.go(r.row !== null && r.row !== undefined ? "#/row/" + r.row : "#/const/" + r.c), sortable: true });
      SX.replace(out, sc ? h("div.note.info.mb", "Shortcut: ", h("a", { href: sc.href }, sc.label)) : null, w.card(null, tbl, { flush: true }));
      markSel();
    };
    const markSel = () => { SX.$$("tbody tr", out).forEach((tr, i) => tr.classList.toggle("sel", i === sel)); const s = SX.$$("tbody tr", out)[sel]; if (s) s.scrollIntoView({ block: "nearest" }); };
    const deb = SX.debounce(run, 160);
    qIn.addEventListener("input", deb);
    modIn.addEventListener("input", deb);
    kindIn.addEventListener("input", deb);
    viewSel.addEventListener("change", run); limSel.addEventListener("change", run);
    qIn.addEventListener("keydown", ev => {
      if (ev.key === "ArrowDown") { sel = Math.min(results.length - 1, sel + 1); markSel(); ev.preventDefault(); }
      else if (ev.key === "ArrowUp") { sel = Math.max(0, sel - 1); markSel(); ev.preventDefault(); }
      else if (ev.key === "Enter") {
        const sc = SX.shortcutTarget(qIn.value);
        if (sc) { SX.go(sc.href); return; }
        const r = results[sel]; if (r) SX.go(r.row !== null && r.row !== undefined ? "#/row/" + r.row : "#/const/" + r.c);
      }
    });
    ctx.onCleanup(() => deb.cancel());
    setTimeout(() => qIn.focus(), 0);
    run();
  }, "search");
})(window.SX);
