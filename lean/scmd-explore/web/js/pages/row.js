/* Row page: one release row — statement, served proof, source context, premises/references. */
"use strict";
(function (SX) {
  const { h, w, fmt } = SX;
  const STD_AXIOMS = new Set(["propext", "Classical.choice", "Quot.sound"]);
  const REGION_ORDER = ["docComment", "declId", "declSig", "value"];
  const REGION_LABEL = { docComment: "doc comment", declId: "declId", declSig: "signature", value: "value" };

  /** release regions may be [s,e] arrays or {s,e} objects; offsets in code points */
  function regionList(regions) {
    const out = [];
    Object.entries(regions || {}).forEach(([k, v]) => {
      if (!v) return;
      const [s, e] = Array.isArray(v) ? v : [v.s, v.e];
      if (typeof s === "number" && typeof e === "number") out.push({ s, e, cls: "r-" + k, tip: REGION_LABEL[k] || k, key: k });
    });
    return out;
  }
  SX.regionList = regionList;

  function sourceCard(src) {
    if (!src || !src.text) return w.card("Source", w.empty("No source text for this row"));
    const decl = src.decl;
    if (!decl) return w.card("Source", h("div", w.note("No declaration record for this constant in the module file — showing the whole file.", "warn"), h("div.mt", w.codeLines(src.text, [], { maxHeight: "520px" }))));
    const regs = regionList(decl.regions);
    const sLc = SX.cpToLineCol(src.text, decl.s), eLc = SX.cpToLineCol(src.text, Math.max(decl.s, decl.e - 1));
    const ctxLines = 6;
    const total = src.text.split("\n").length;
    let full = false;
    const holder = h("div");
    const doc = regs.find(r => r.key === "docComment");
    const draw = () => {
      const code = w.codeLines(src.text, regs, {
        maxHeight: "560px",
        window: full ? null : { from: Math.max(1, sLc.line - ctxLines), to: Math.min(total, eLc.line + ctxLines) },
        lineClass: n => n >= sLc.line && n <= eLc.line ? ".in-decl" : "",
      });
      SX.replace(holder, code);
      if (full) setTimeout(() => code.scrollToLine(sLc.line), 0);
    };
    draw();
    const toggle = h("button.btn.small", { onclick: () => { full = !full; toggle.textContent = full ? "Context only" : "Whole file"; draw(); } }, "Whole file");
    return w.card("Source", h("div",
      h("div.row-flex.mb", h("code.small", src.module + ".lean"), h("span.muted.small", `lines ${sLc.line}–${eLc.line} of ${total} · chars ${decl.s}–${decl.e} (code points)`)),
      doc ? h("div.note.mb", { style: "white-space:pre-wrap;font-family:var(--font-mono);font-size:12.5px" }, SX.cpSlice(src.text, doc.s, doc.e)) : null,
      holder,
      h("div.legend", REGION_ORDER.filter(k => regs.some(r => r.key === k)).map(k => h("span", h("span.sw", { class: "r-" + k, style: "border:1px solid var(--border)" }), REGION_LABEL[k])),
        h("span", h("span.sw", { style: "background:var(--hl-decl);border:1px solid var(--accent)" }), "declaration lines"))),
      { tools: toggle });
  }

  function statementCard(d) {
    const defs = [{ id: "stmt", label: d.statement && d.statement.form === "sig" ? "Statement (sig form)" : "Statement", render: () => stmtBody(d.statement) }];
    if (d.sig && d.sig.text) defs.push({ id: "sig", label: "Signature", render: () => stmtBody(d.sig) });
    return w.card(null, h("div", w.tabs(defs, "stmt")), {
      cls: "stmt-card",
    });
    function stmtBody(st) {
      if (!st || !st.text) return h("div.card-b", w.empty("No rendered statement"));
      const consts = new Map(); (st.spans || []).forEach(s => { if (s.c !== null && s.c !== undefined && !consts.has(s.c)) consts.set(s.c, s); });
      return h("div.card-b",
        w.spanned(st.text, st.spans),
        h("div.row-flex.mt", h("span.muted.small", `${(st.spans || []).length} spans · ${consts.size} constants`), h("span.grow"), w.copyBtn(st.text)),
        consts.size ? h("div.chips.mt", Array.from(consts.values()).map(s => w.constChip({ c: s.c, name: s.name }, { extra: s.kind }))) : null);
    }
  }

  function proofCard(d) {
    const txt = (d.proof && d.proof.text) || "";
    const renamed = d.renamed || (d.proof && d.proof.renamed);
    return w.card("Served proof", txt ? h("div",
      w.codeLines(txt, [], { maxHeight: "460px" }),
      renamed && renamed.length ? h("details.more.mt", h("summary", `Renamed locals (${renamed.length})`),
        h("div.chips.mt", renamed.map(([a, b]) => h("span.chip.plain", h("span", a), h("span.n", "→"), h("span", b))))) : null,
      w.extras(d.proof, ["text", "renamed"])) : w.empty(d.status === "not_written" ? "This row's proof text was not written (status not_written)" : "No served proof"),
      { tools: [txt ? w.copyBtn(txt) : null, h("a.btn.small.primary", { href: "#/verify?row=" + d.row }, "Edit in Verify")] });
  }

  function badgesFor(d) {
    const b = [];
    if (d.status) b.push(w.badge("status " + d.status, d.status === "ok" ? "ok" : d.status === "refused" ? "bad" : "warn", { dot: true }));
    if (d.check) b.push(w.badge("check " + d.check, "info"));
    const s = d.sufficiency;
    if (s) b.push(w.badge(s.ok ? "sufficient" : "insufficient", s.ok ? "ok" : "bad", { tip: `sufficiency: ${s.n_premises} premises, ${s.n_axiomatised} axiomatised${s.error ? "\n" + s.error : ""}` }));
    else if (s === null) b.push(w.badge("no sufficiency record", null));
    if (d.exclusion) b.push(w.badge("excluded: " + (d.exclusion.reason || "yes"), "bad", { tip: JSON.stringify(d.exclusion, null, 1) }));
    Object.entries(d.flags || {}).forEach(([k, v]) => { if (v) b.push(w.badge(k, "violet")); });
    return b;
  }

  function factsCard(d) {
    const ax = d.axioms || [];
    return w.card("Facts", h("div",
      w.kv([
        ["row", fmt.num(d.row)], ["const", h("a", { href: "#/const/" + d.c }, "c " + d.c)], ["module", h("code", d.module)],
        ["view example", d.view === null || d.view === undefined ? h("span.muted", "not in the view") : h("a", { href: "#/view/" + d.view }, "#" + d.view)],
        ["ambient", d.ambient_count === undefined ? "—" : fmt.num(d.ambient_count) + " constants"],
        ["axioms", ax.length ? h("div.chips", ax.map(a => h("span.chip.plain" + (STD_AXIOMS.has(a) ? "" : ".out"), { "data-tip": STD_AXIOMS.has(a) ? "standard axiom" : "non-standard axiom" }, a))) : h("span.muted", "none")],
      ]),
      d.sizes ? h("div.mt", h("div.sec-title", h("h3", "Sizes")), w.kv(d.sizes)) : null,
      d.sufficiency ? h("div.mt", h("div.sec-title", h("h3", "Sufficiency")), w.kv(d.sufficiency)) : null,
      d.exclusion ? h("div.mt", h("div.sec-title", h("h3", "Exclusion")), w.kv(d.exclusion)) : null));
  }

  function refsCard(d) {
    const refs = d.references || [];
    const sides = Array.from(new Set(refs.map(r => r.side))).filter(x => x !== undefined).sort();
    const holder = h("div");
    let side = "all";
    const draw = () => SX.replace(holder, w.chipGroups(refs.filter(r => side === "all" || String(r.side) === String(side)), "role", {
      order: ["premise", "definition", "instance", "class", "inductive", "constructor", "projection", "axiom"],
      chip: r => w.constChip(r, { extra: r.side !== undefined ? "s" + r.side : null, tip: r.side !== undefined ? `side ${r.side}` : null }), empty: "No references",
    }));
    draw();
    const ctl = sides.length > 1 ? w.segCtl([["all", "all"]].concat(sides.map(s => [String(s), "side " + s])), "all", v => { side = v; draw(); }) : null;
    return w.card("References", holder, { count: refs.length, tools: ctl });
  }

  function premisesCard(d) {
    const ps = d.premises || [];
    return w.card("Premises", ps.length ? w.chipGroups(ps, p => p.kind || p.role || "premise", { order: ["thm", "premise"] }) : w.empty("No premises (zero-dependency proof)"), { count: ps.length,
      tools: h("a.btn.small", { href: "#/assemble?row=" + d.row, "data-tip": "Show how BASE is assembled from these" }, "Assemble") });
  }
  function vocabCard(d) {
    const v = d.vocabulary || [];
    return w.card("Vocabulary", v.length ? w.chipGroups(v.map(x => typeof x === "number" ? { c: x } : x), x => x.kind || x.role || "constant") : w.empty("Empty vocabulary"), { count: v.length });
  }
  function equationsCard(d) {
    const eq = d.equations || [];
    if (!eq.length) return null;
    return w.card("Equations", h("div.chips", eq.map(e => Array.isArray(e) ? w.constChip({ c: e[0] }, { extra: e.slice(1).join(",") }) : typeof e === "number" ? w.constChip({ c: e }) : w.constChip(e))), { count: eq.length });
  }

  SX.route(/^\/row\/(\d+)$/, async (ctx) => {
    const row = +ctx.params[0];
    const ds = ctx.query.ds || SX.store.get("ds", "v6b");
    ctx.title("Row " + row);
    ctx.crumbs([{ label: "Rows", href: "#/search" }, { label: "Row " + row }]);
    SX.pageNav = { prev: () => row > 0 && SX.go("#/row/" + (row - 1) + SX.qs({ ds: ctx.query.ds })), next: () => SX.go("#/row/" + (row + 1) + SX.qs({ ds: ctx.query.ds })) };
    const box = h("div", w.skeleton(8));
    ctx.mount.appendChild(box);
    w.load(box, () => SX.api.get("/row/" + row, { ds }, { cache: 60000 }), d => {
      SX.consts.prime({ c: d.c, name: d.name, module: d.module, role: "target" });
      ctx.title(d.name || "Row " + row);
      ctx.crumbs([{ label: "Rows", href: "#/search" }, { label: d.module || "module", href: "#/search?module=" + encodeURIComponent(d.module || "") }, { label: "Row " + row }]);
      const head = h("div.page-head",
        h("div.title-block",
          h("div.title-name", d.name || "(unnamed)"),
          h("div.sub", h("span", "row ", h("b", fmt.num(d.row))), h("a", { href: "#/const/" + d.c }, "c " + d.c), h("code.small", d.module), h("span.muted", "dataset " + ds)),
          h("div.row-flex.mt", badgesFor(d))),
        h("div.actions",
          h("button.btn", { disabled: row <= 0, onclick: SX.pageNav.prev, "data-tip": "Previous row ( [ )" }, "‹"),
          w.jump("row", row, n => SX.go("#/row/" + n + SX.qs({ ds: ctx.query.ds })), { width: "100px" }),
          h("button.btn", { onclick: SX.pageNav.next, "data-tip": "Next row ( ] )" }, "›"),
          d.view !== null && d.view !== undefined ? h("a.btn", { href: "#/view/" + d.view }, "View #" + d.view) : h("a.btn", { href: "#/view?row=" + d.row, "data-tip": "Look the row up in the view" }, "View"),
          h("a.btn", { href: "#/assemble?row=" + d.row }, "Assemble"),
          h("a.btn", { href: "#/draws" + SX.qs({ q: (d.name || "").split(".").pop() }) }, "Draws"),
          h("a.btn.primary", { href: "#/verify?row=" + d.row }, "Verify")));
      const left = h("div.stack", statementCard(d), proofCard(d), sourceCard(d.source));
      const right = h("div.stack", factsCard(d), premisesCard(d), refsCard(d), vocabCard(d), equationsCard(d),
        w.extras(d, ["row", "c", "name", "module", "status", "check", "statement", "sig", "proof", "source", "premises", "references", "vocabulary", "ambient_count", "equations", "axioms", "sufficiency", "exclusion", "view", "flags", "sizes", "renamed", "ds"]));
      return h("div", head, h("div.grid.g-main", left, right));
    });
  }, "row");
})(window.SX);
