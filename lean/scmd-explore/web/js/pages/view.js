/* View page: one gen-1 encode-view example, decoded. */
"use strict";
(function (SX) {
  const { h, w, fmt } = SX;
  const FAMILY = { 0: "print", 1: "term" };
  const SPECIAL_NAMES = { 0: "⟨pad⟩", 1: "⟨mask⟩", 2: "⟨target⟩", 3: "⟨base⟩", 4: "⟨premise⟩", 5: "⟨proof⟩", 6: "⟨eos⟩", 7: "⟨unk⟩", 8: "⟨self⟩" };

  function visible(str, showLayout) {
    if (!showLayout) return str;
    return str.replace(/\n/g, "↵\n").replace(/ /g, "·");
  }

  /** tokens: [{id,str,kind,hole?:{c,name}}] */
  function tokenStream(stream, opts) {
    const toks = (stream && stream.tokens) || [];
    const el = h("div.toks" + (opts.bounds ? ".bounds" : ""));
    toks.forEach((t, k) => {
      const kind = t.hole ? "hole" : (t.kind || "token");
      let str = t.str === undefined || t.str === null ? (SPECIAL_NAMES[t.id] || "") : String(t.str);
      if (opts.masked && opts.masked[k]) str = str.replace(/[^\n]/g, "▒") || "▒";
      const attrs = { "data-k": k, class: "tok k-" + String(kind).replace(/[^a-zA-Z0-9_-]/g, "") + (t.hole ? " hole" : "") + (kind === "special" ? " special" : "") + (kind === "layout" || kind === "space" ? " lay" : "") + (opts.masked && opts.masked[k] ? " masked" : "") };
      const isMasked = !!(opts.masked && opts.masked[k]);
      if (t.hole) {
        const [bg, fg] = SX.holeColors(t.hole.c);
        if (!isMasked) attrs.style = `background:${bg};color:${fg}`;
        attrs["data-c"] = t.hole.c; attrs["data-name"] = t.hole.name || null;
        attrs["data-tip"] = `#${k} · id ${t.id} · hole`;
        SX.consts.prime({ c: t.hole.c, name: t.hole.name, partial: true });
      } else if (!isMasked) {
        attrs.style = `color:${SX.kindColor(kind)}`;
      }
      if (!t.hole) attrs["data-tip"] = `#${k} · id ${t.id} · ${kind}${isMasked ? " · MASKED" : ""}\n${JSON.stringify(t.str)}`;
      const e = h(t.hole ? "a" : "span", attrs, visible(str, opts.layout && !t.hole));
      if (t.hole) e.href = "#/const/" + t.hole.c;
      el.appendChild(e);
    });
    if (!toks.length) el.appendChild(h("span.muted", stream && stream.text ? "(no token list — showing text)\n" + stream.text : "(empty)"));
    return el;
  }
  SX.tokenStream = tokenStream;

  function idGrid(stream) {
    const ids = (stream && stream.ids) || [], toks = (stream && stream.tokens) || [];
    const aligned = toks.length === ids.length;
    return h("div", aligned ? null : w.note(`ids (${ids.length}) and tokens (${toks.length}) differ in length; hole colours are omitted.`, "warn"),
      h("div.ids", ids.map((id, k) => {
        const t = aligned ? toks[k] : null;
        const attrs = { "data-tip": t ? `${t.kind || ""} ${JSON.stringify(t.str)}` : null, "data-k": k };
        if (t && t.hole) { const [bg, fg] = SX.holeColors(t.hole.c); attrs.style = `background:${bg};color:${fg}`; attrs.class = "hole"; attrs["data-c"] = t.hole.c; attrs["data-name"] = t.hole.name; }
        else if (id >= 0 && id < 9) attrs.style = "color:var(--accent)";
        return h("span", attrs, h("span.ix", k), String(id));
      })));
  }

  function kindLegend(stream) {
    const counts = new Map(); const holes = new Map();
    ((stream && stream.tokens) || []).forEach(t => {
      const k = t.hole ? "hole" : (t.kind || "token"); counts.set(k, (counts.get(k) || 0) + 1);
      if (t.hole) holes.set(t.hole.c, t.hole);
    });
    return h("div", h("div.legend", Array.from(counts, ([k, n]) => h("span", h("span.sw", { style: `background:${k === "hole" ? "var(--violet)" : SX.kindColor(k)}` }), `${k} ${n}`))),
      holes.size ? h("div.chips.mt", Array.from(holes.values()).map(x => {
        const [bg, fg] = SX.holeColors(x.c);
        return h("a.chip", { href: "#/const/" + x.c, "data-c": x.c, "data-name": x.name, style: `background:${bg};color:${fg};border-color:transparent` }, x.name || "#" + x.c);
      })) : null);
  }

  /** a flat int array shown in groups of `g`; hovering a group highlights tokens [a,b) in `stream` */
  function linkTable(arr, g, labels, streamEl) {
    if (!Array.isArray(arr) || !arr.length) return w.empty("None");
    let rows;
    if (Array.isArray(arr[0]) || typeof arr[0] === "object") rows = arr.map((x, i) => Object.assign({ i }, Array.isArray(x) ? Object.fromEntries(x.map((v, j) => [labels[j] || "f" + j, v])) : x));
    else { rows = []; for (let k = 0; k + g - 1 < arr.length; k += g) { const r = { i: k / g }; for (let j = 0; j < g; j++) r[labels[j] || "f" + j] = arr[k + j]; rows.push(r); } }
    const cols = [{ key: "i", label: "#", num: true }].concat(Object.keys(rows[0]).filter(k => k !== "i").map(k => ({ key: k, label: k, num: true })));
    const tbl = w.table(cols, rows, { maxHeight: "300px" });
    if (streamEl) {
      const a = labels[0], b = labels[1];
      tbl.addEventListener("mouseover", ev => {
        const tr = ev.target.closest("tbody tr"); if (!tr) return;
        const idx = Array.from(tr.parentNode.children).indexOf(tr); const r = rows[idx]; if (!r) return;
        SX.$$(".tok.hl", streamEl).forEach(e => e.classList.remove("hl"));
        for (let k = r[a]; k < r[b]; k++) { const t = streamEl.querySelector(`.tok[data-k="${k}"]`); if (t) t.classList.add("hl"); }
      });
      tbl.addEventListener("mouseleave", () => SX.$$(".tok.hl", streamEl).forEach(e => e.classList.remove("hl")));
    }
    return tbl;
  }

  function render(ctx, d) {
    const i = d.i;
    SX.pageNav = { prev: () => i > 0 && SX.go("#/view/" + (i - 1)), next: () => SX.go("#/view/" + (i + 1)) };
    if (ctx.path !== "/view/" + i) history.replaceState(null, "", "#/view/" + i);
    ctx.title("View " + i);
    ctx.crumbs([{ label: "View", href: "#/view/0" }, { label: d.module || "module", href: "#/search?module=" + encodeURIComponent(d.module || "") }, { label: "Example " + i }]);
    const st = SX.store.get("view.opts", { mode: "tokens", bounds: false, layout: false });
    const fam = FAMILY[d.family] !== undefined ? FAMILY[d.family] : d.family;
    const split = d.split || {};
    const head = h("div.page-head",
      h("div.title-block", h("h1", "View example ", h("span.mono", "#" + fmt.num(i)), d.n_examples ? h("span.muted.small", "  of " + fmt.num(d.n_examples)) : null),
        h("div.sub",
          d.row !== null && d.row !== undefined ? h("a", { href: "#/row/" + d.row }, "release row " + fmt.num(d.row)) : null,
          w.constChip({ c: d.c }), w.badge("family " + fam, fam === "term" ? "violet" : "info"), d.module ? h("code.small", d.module) : null),
        h("div.row-flex.mt", Object.entries(typeof split === "object" ? split : { split }).map(([k, v]) => w.badge(`${k}: ${typeof v === "object" ? JSON.stringify(v) : v}`, v === "train" ? null : v === "test" ? "bad" : v === "valid" || v === "val" ? "warn" : "info")))),
      h("div.actions",
        h("button.btn", { disabled: i <= 0, onclick: SX.pageNav.prev, "data-tip": "Previous example ( [ )" }, "‹"),
        w.jump("example", i, n => SX.go("#/view/" + n), { width: "110px" }),
        h("button.btn", { onclick: SX.pageNav.next, "data-tip": "Next example ( ] )" }, "›"),
        w.jump("release row", null, n => SX.go("#/view?row=" + n), { width: "120px" }),
        d.row !== null && d.row !== undefined ? h("a.btn", { href: "#/assemble?row=" + d.row }, "Assemble") : null,
        d.row !== null && d.row !== undefined ? h("a.btn.primary", { href: "#/verify?row=" + d.row }, "Verify") : null));

    const tgtBox = h("div"), prfBox = h("div");
    const drawStreams = () => {
      [[tgtBox, d.target], [prfBox, d.proof]].forEach(([box, s]) => {
        let el;
        if (st.mode === "ids") el = idGrid(s);
        else if (st.mode === "text") el = h("pre.code.pad.wrap", (s && s.text) || "");
        else el = tokenStream(s, st);
        box.streamEl = el;
        SX.replace(box, el);
      });
    };
    const modeCtl = w.segCtl([["tokens", "Tokens"], ["text", "Text"], ["ids", "Raw ids"]], st.mode, v => { st.mode = v; SX.store.set("view.opts", st); drawStreams(); });
    const bChk = h("input", { type: "checkbox", checked: st.bounds, onchange: e => { st.bounds = e.target.checked; SX.store.set("view.opts", st); drawStreams(); } });
    const lChk = h("input", { type: "checkbox", checked: st.layout, onchange: e => { st.layout = e.target.checked; SX.store.set("view.opts", st); drawStreams(); } });
    const tools = [modeCtl, h("label.check", bChk, "boundaries"), h("label.check", lChk, "layout ·↵")];
    drawStreams();
    const streamCard = (title, s, box) => w.card(title, h("div", h("div.card.sunk", { style: "box-shadow:none" }, box), h("div.mt", kindLegend(s)),
      h("div.row-flex.mt", h("span.muted.small", `${((s && s.ids) || []).length} ids · ${((s && s.tokens) || []).length} tokens`), h("span.grow"), s && s.text ? w.copyBtn(s.text, "Copy text") : null, s && s.ids ? w.copyBtn(JSON.stringify(s.ids), "Copy ids") : null)),
      { tools: title === "Target" ? tools : null });

    const left = h("div.stack", streamCard("Target", d.target, tgtBox), streamCard("Proof", d.proof, prfBox));
    const constList = (arr) => Array.isArray(arr) && arr.length ? h("div.chips", arr.map(c => typeof c === "object" ? w.constChip(c) : w.constChip({ c }))) : w.empty("None");
    const right = h("div.stack",
      w.card("w — proof constants", constList(d.w), { count: (d.w || []).length }),
      w.card("d1 — statement heads", constList(d.d1), { count: (d.d1 || []).length }),
      w.card("Proof links", h("div", w.note("Groups of 4 from proof_links; hover a row to outline proof tokens [s, e).", "info"), h("div.mt", linkTable(d.proof_links, 4, ["s", "e", "k", "x"], { querySelector: s => prfBox.streamEl && prfBox.streamEl.querySelector(s), querySelectorAll: s => prfBox.streamEl ? prfBox.streamEl.querySelectorAll(s) : [] }))), { count: Array.isArray(d.proof_links) ? (Array.isArray(d.proof_links[0]) ? d.proof_links.length : d.proof_links.length / 4) : 0 }),
      w.card("Statement links", h("div", linkTable(d.stmt_links, 4, ["s", "e", "k", "x"], { querySelector: s => tgtBox.streamEl && tgtBox.streamEl.querySelector(s), querySelectorAll: s => tgtBox.streamEl ? tgtBox.streamEl.querySelectorAll(s) : [] })), { count: Array.isArray(d.stmt_links) ? (Array.isArray(d.stmt_links[0]) ? d.stmt_links.length : d.stmt_links.length / 4) : 0 }),
      w.card("Spans", Array.isArray(d.spans) && d.spans.length ? h("div.chips", (Array.isArray(d.spans[0]) ? d.spans : d.spans.reduce((a, x, k) => (k % 2 ? a[a.length - 1].push(x) : a.push([x]), a), [])).map((p, k) => h("span.chip.plain", h("span.n", k), h("span", `${p[0]}–${p[1]}`)))) : w.empty("None"), { count: Array.isArray(d.spans) ? (Array.isArray(d.spans[0]) ? d.spans.length : d.spans.length / 2) : 0 }),
      w.card("Split assignment", w.kv(typeof split === "object" ? split : { split })),
      (() => { const r = w.extras(d, ["i", "row", "c", "family", "module", "split", "target", "proof", "w", "d1", "spans", "stmt_links", "proof_links", "n_examples"]); return r ? w.card("Other fields", r) : null; })());
    return h("div", head, h("div.grid.g-main", left, right));
  }

  const handler = async (ctx) => {
    const byRow = ctx.params[0] === undefined;
    const i = byRow ? null : +ctx.params[0];
    if (byRow && ctx.query.row === undefined) {
      ctx.title("View"); ctx.crumbs([{ label: "View" }]);
      ctx.mount.appendChild(h("div", h("div.page-head", h("div.title-block", h("h1", "View examples"), h("div.sub", "The gen-1 encode view (scmd-view/2): decoded target and proof token streams."))),
        w.card("Open", h("div.form-row", w.jump("example index", 0, n => SX.go("#/view/" + n)), w.jump("release row", null, n => SX.go("#/view?row=" + n))))));
      return;
    }
    ctx.title(byRow ? "View for row " + ctx.query.row : "View " + i);
    ctx.crumbs([{ label: "View", href: "#/view/0" }, { label: byRow ? "row " + ctx.query.row : "Example " + i }]);
    const box = h("div", w.skeleton(8));
    ctx.mount.appendChild(box);
    w.load(box, () => byRow ? SX.api.get("/view", { row: ctx.query.row }, { cache: 60000 }) : SX.api.get("/view/" + i, null, { cache: 60000 }), d => render(ctx, d));
  };
  SX.route(/^\/view\/(\d+)$/, handler, "view");
  SX.route(/^\/view$/, handler, "view");
})(window.SX);
