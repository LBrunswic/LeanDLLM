/* Draws page: recorded sampler draws and their verdicts. */
"use strict";
(function (SX) {
  const { h, w, fmt } = SX;
  const PAGE = 100;

  function reasonClass(r) { r = String(r || ""); const i = r.indexOf(":"); return (i > 0 ? r.slice(0, i) : r.split("\n")[0]).trim() || "—"; }
  const vClass = v => String(v || "").startsWith("refused") ? "v-refused" : v === "accepted" ? "v-accepted" : v ? "v-rejected" : "";

  /** proof text with every occurrence of each name in `outs` (full or last component) marked */
  function markedProof(text, outs, ins) {
    const marks = [];
    const add = (names, cls) => (names || []).forEach(n => {
      const cands = Array.from(new Set([n, String(n).split(".").pop()])).filter(x => x && x.length > 1).sort((a, b) => b.length - a.length);
      cands.forEach(c => {
        let i = -1;
        while ((i = text.indexOf(c, i + 1)) >= 0) {
          const before = text[i - 1], after = text[i + c.length];
          const idc = ch => ch && /[A-Za-z0-9_'.₀-₉]/.test(ch);
          if (idc(before) && before !== "." || idc(after) && after !== ".") continue;
          const s = SX.cps(text.slice(0, i)).length;
          if (!marks.some(m => s < m.e && s + SX.cps(c).length > m.s)) marks.push({ s, e: s + SX.cps(c).length, cls: cls === "out" ? "mark-out" : "mark-in", tip: (cls === "out" ? "cites outside BASE: " : "cites ") + n });
        }
      });
    });
    add(outs, "out"); add(ins, "in");
    const el = w.codeLines(text, marks, { maxHeight: "380px" });
    return el;
  }

  function drawItem(dr, ctx2) {
    const outs = dr.cites_outside || [];
    const reason = dr.reason || "";
    const bodyHolder = h("div");
    let mode = "proof";
    const showProof = () => { mode = "proof"; SX.replace(bodyHolder, markedProof(dr.text || "", outs, null)); };
    const showDiff = async () => {
      mode = "diff";
      SX.replace(bodyHolder, w.loading("Resolving the gold proof…"));
      try {
        const gold = await ctx2.gold();
        if (gold === null) { SX.replace(bodyHolder, w.note("No gold proof could be resolved for this target (no row in the current release matches its name).", "warn")); return; }
        const df = w.diff(gold.replace(/^:=\s*/, "").trim(), (dr.text || "").replace(/^:=\s*/, "").trim(), { maxHeight: "380px" });
        SX.replace(bodyHolder, h("div", h("div.row-flex.mb", h("span.muted.small", "gold → draw"), w.badge(`+${df.stats.adds}`, "ok"), w.badge(`−${df.stats.dels}`, "bad")), df));
      } catch (e) { SX.replace(bodyHolder, w.errorBox(e, showDiff)); }
    };
    showProof();
    const toggle = h("button.btn.small", { onclick: () => { if (mode === "proof") { toggle.textContent = "Proof"; showDiff(); } else { toggle.textContent = "Diff vs gold"; showProof(); } } }, "Diff vs gold");
    return h("div.draw." + (vClass(dr.verdict) || "plain"),
      h("div.dh", h("span.idx", "#" + (dr.draw === undefined ? "?" : dr.draw)), w.verdict(dr.verdict), dr.verdict !== "accepted" ? w.badge(reasonClass(reason)) : null,
        dr._dup > 1 ? w.badge(`×${dr._dup} identical`, "info", { tip: "draws with the same proof_sha: " + dr._draws.join(", ") }) : null,
        outs.length ? w.badge(`${outs.length} outside BASE`, "bad") : null,
        h("span.grow"),
        dr.proof_sha ? h("code.small.muted", { "data-tip": "proof_sha = sha256(text)[:32]" }, dr.proof_sha.slice(0, 12)) : null,
        toggle,
        h("button.btn.small", { onclick: () => SX.copy(dr.text || "") }, "Copy"),
        h("button.btn.small.primary", { onclick: () => ctx2.verify(dr) }, "Verify")),
      h("div.db",
        outs.length ? h("div.chips", h("span.muted.small", "cites outside BASE:"), outs.map(n => h("span.chip.plain.out", n))) : null,
        dr.decode_error ? w.note("decode error: " + dr.decode_error, "warn") : null,
        bodyHolder,
        reason && dr.verdict !== "accepted" ? (reason.length > 240 || reason.includes("\n") ? h("details.more", h("summary", "Reason: " + fmt.trunc(reason.split("\n")[0], 110)), h("div.reason.mt", reason)) : h("div.reason", reason)) : (reason ? h("div.small.muted", reason) : null),
        dr.base ? h("div.small.muted", "base ", h("code", typeof dr.base === "string" ? dr.base : JSON.stringify(dr.base))) : null,
        w.extras(dr, ["draw", "text", "proof_sha", "verdict", "reason", "cites_outside", "base", "status", "_dup", "_draws", "cites", "target", "const", "module", "row", "c"])));
  }

  function passAt(pa) {
    if (!pa || typeof pa !== "object") return [];
    return Object.entries(pa).sort((a, b) => (+a[0]) - (+b[0])).map(([k, v]) => w.stat("pass@" + k, v === null || v === undefined ? "—" : (typeof v === "number" ? v.toFixed(4) : String(v)), null, "info"));
  }

  SX.route(/^\/draws$/, async (ctx) => {
    const q = ctx.query;
    ctx.title("Draws"); ctx.crumbs([{ label: "Draws", href: "#/draws" }].concat(q.dataset ? [{ label: q.dataset, href: "#/draws?dataset=" + encodeURIComponent(q.dataset) }] : []).concat(q.target ? [{ label: q.target }] : []));
    const state = { dataset: q.dataset || SX.store.get("draws.ds", ""), target: q.target || "", q: q.q || "", offset: +(q.offset || 0), filter: q.filter || "all", distinct: q.distinct === "1" };
    const sync = () => SX.setQuery({ dataset: state.dataset, target: state.target || null, q: state.q || null, offset: state.offset || null, filter: state.filter !== "all" ? state.filter : null, distinct: state.distinct ? "1" : null });
    const dsSel = h("select", { style: "min-width:260px;max-width:100%" });
    const dsInfo = h("div.small.muted.mt");
    const qIn = h("input.mono", { type: "search", value: state.q, placeholder: "filter targets…", style: "width:100%" });
    const listBox = h("div"), detail = h("div");
    ctx.mount.append(h("div.page-head", h("div.title-block", h("h1", "Recorded draws"), h("div.sub", "Sampler draws joined to their verdicts on (target, proof_sha[, base]); pass@k is the exact estimator."))),
      h("div.split2", h("div.stack",
        w.card("Dataset", h("div", dsSel, dsInfo)),
        w.card("Targets", h("div", h("div.card-b", { style: "padding:10px 12px" }, qIn), listBox), { flush: true })),
        detail));
    let datasets = [];
    try { datasets = (await SX.api.get("/draws/datasets", null, { cache: 60000 })).datasets || []; }
    catch (e) { SX.replace(listBox, w.errorBox(e, () => SX.dispatch())); return; }
    if (!datasets.length) { SX.replace(listBox, w.empty("The server lists no draw datasets")); return; }
    const groups = new Map(); datasets.forEach(d => { const g = d.arm || d.group || "datasets"; if (!groups.has(g)) groups.set(g, []); groups.get(g).push(d); });
    groups.forEach((ds, g) => dsSel.appendChild(h("optgroup", { label: g }, ds.map(d => h("option", { value: d.id }, `${d.label || (d.id + (d.seed !== undefined ? " · seed " + d.seed : "") + (d.epoch !== undefined ? " · e" + d.epoch : ""))}${d.n_targets !== undefined ? "  (" + fmt.num(d.n_targets) + " targets)" : ""}`)))));
    if (!datasets.some(d => d.id === state.dataset)) state.dataset = datasets[0].id;
    dsSel.value = state.dataset;
    const showDsInfo = () => {
      const d = datasets.find(x => x.id === state.dataset) || {};
      SX.replace(dsInfo, w.kv([["path", d.path ? h("code.small", d.path) : null], ["lines", fmt.num(d.n_lines)], ["targets", fmt.num(d.n_targets)], ["arm", d.arm], ["seed", d.seed], ["epoch", d.epoch]].filter(([, v]) => v !== undefined && v !== null)));
    };
    showDsInfo();

    let listSeq = 0;
    const loadList = async () => {
      const my = ++listSeq;
      SX.replace(listBox, w.loading());
      try {
        const d = await SX.api.get("/draws/targets", { dataset: state.dataset, q: state.q || null, offset: state.offset, limit: PAGE }, { cache: 30000 });
        if (my !== listSeq) return;
        const ts = d.targets || [];
        const total = d.total !== undefined ? d.total : ts.length;
        const tbl = w.table([
          { key: "target", label: "Target", render: t => h("span.mono.small", { style: "word-break:break-all" }, SX.searchHighlight ? SX.searchHighlight(t.target, state.q) : t.target) },
          { key: "n", label: "n", num: true },
          { key: "accepted", label: "acc", num: true, render: t => h("span", { style: t.accepted ? "color:var(--ok);font-weight:600" : "color:var(--fg-mute)" }, fmt.num(t.accepted)) },
          { key: "p", label: "pass@1", num: true, sort: t => t.pass_at ? t.pass_at[1] || t.pass_at["1"] : (t.n ? t.accepted / t.n : null), render: t => { const v = t.pass_at ? (t.pass_at[1] !== undefined ? t.pass_at[1] : t.pass_at["1"]) : (t.n ? t.accepted / t.n : null); return v === null || v === undefined ? null : v.toFixed(3); } },
        ], ts, { onRow: t => { state.target = t.target; sync(); loadDetail(); markSel(); }, rowClass: t => t.target === state.target ? "sel" : null, maxHeight: "calc(100vh - 380px)", empty: "No targets" });
        const markSel = () => SX.$$("tbody tr", tbl).forEach((tr, i) => tr.classList.toggle("sel", ts[i] && ts[i].target === state.target));
        SX.replace(listBox, tbl, w.pager(state.offset, PAGE, total, off => { state.offset = off; sync(); loadList(); }));
        if (!state.target && ts.length) { state.target = ts[0].target; sync(); loadDetail(); markSel(); }
      } catch (e) { if (my === listSeq) SX.replace(listBox, w.errorBox(e, loadList)); }
    };

    let goldCache = new Map();
    const resolveGold = async (target, resp) => {
      if (resp && (resp.gold || resp.gold_proof)) { const g = resp.gold || resp.gold_proof; return typeof g === "string" ? g : g.text || null; }
      if (goldCache.has(target)) return goldCache.get(target);
      const r = await SX.api.get("/search", { q: target, limit: 20 }, { cache: 300000 });
      const hit = (r.results || []).find(x => x.name === target && x.row !== null && x.row !== undefined)
        || (r.results || []).find(x => x.name.endsWith("." + target) && x.row !== null && x.row !== undefined);
      let text = null;
      if (hit) { const row = await SX.api.get("/row/" + hit.row, null, { cache: 60000 }); text = row.proof && row.proof.text || null; goldCache.set(target, text); }
      else goldCache.set(target, null);
      return text;
    };

    let detSeq = 0;
    const loadDetail = async () => {
      const my = ++detSeq;
      if (!state.target) { SX.replace(detail, w.card("Draws", w.empty("Pick a target"))); return; }
      SX.replace(detail, w.card(state.target, w.loading()));
      ctx.crumbs([{ label: "Draws", href: "#/draws" }, { label: state.dataset, href: "#/draws?dataset=" + encodeURIComponent(state.dataset) }, { label: state.target }]);
      try {
        const d = await SX.api.get("/draws", { dataset: state.dataset, target: state.target, limit: 1000 }, { cache: 30000 });
        if (my !== detSeq) return;
        renderDetail(d);
      } catch (e) { if (my === detSeq) SX.replace(detail, w.errorBox(e, loadDetail)); }
    };
    const renderDetail = (d) => {
      const draws = d.draws || [];
      const n = d.n !== undefined ? d.n : draws.length, acc = d.accepted !== undefined ? d.accepted : draws.filter(x => x.verdict === "accepted").length;
      const reasons = new Map(); draws.forEach(x => { const k = x.verdict === "accepted" ? "accepted" : reasonClass(x.reason || x.verdict); reasons.set(k, (reasons.get(k) || 0) + 1); });
      const listEl = h("div");
      const ctx2 = {
        gold: () => resolveGold(d.target || state.target, d),
        verify: (dr) => {
          SX.store.sset("verify.handoff", { text: dr.text || "", from: `${state.dataset} · ${d.target} · draw #${dr.draw}`, target: d.target });
          resolveRowFor(d).then(row => SX.go("#/verify" + SX.qs({ row, handoff: 1 }))).catch(() => SX.go("#/verify?handoff=1"));
        },
      };
      let reasonF = null;
      const drawList = () => {
        let rs = draws.filter(x => state.filter === "all" || (state.filter === "accepted" ? x.verdict === "accepted" : state.filter === "refused" ? String(x.verdict).startsWith("refused") : x.verdict !== "accepted" && !String(x.verdict).startsWith("refused")));
        if (reasonF) rs = rs.filter(x => (x.verdict === "accepted" ? "accepted" : reasonClass(x.reason || x.verdict)) === reasonF);
        if (state.distinct) {
          const by = new Map();
          rs.forEach(x => { const k = x.proof_sha || x.text; if (!by.has(k)) by.set(k, Object.assign({}, x, { _dup: 0, _draws: [] })); const o = by.get(k); o._dup++; o._draws.push(x.draw); });
          rs = Array.from(by.values()).sort((a, b) => b._dup - a._dup);
        }
        const shown = rs.slice(0, 200);
        SX.replace(listEl, shown.length ? shown.map(x => drawItem(x, ctx2)) : w.empty("No draws match the filter"), rs.length > 200 ? w.note(`Showing 200 of ${rs.length}. Narrow the filter to see more.`, "info") : null);
      };
      const filt = w.segCtl([["all", `all ${draws.length}`], ["accepted", `accepted ${draws.filter(x => x.verdict === "accepted").length}`], ["rejected", `rejected ${draws.filter(x => x.verdict !== "accepted" && !String(x.verdict).startsWith("refused")).length}`], ["refused", `refused ${draws.filter(x => String(x.verdict).startsWith("refused")).length}`]], state.filter, v => { state.filter = v; sync(); drawList(); });
      const dChk = h("label.check", h("input", { type: "checkbox", checked: state.distinct, onchange: e => { state.distinct = e.target.checked; sync(); drawList(); } }), "distinct proofs");
      const reasonChips = h("div.chips", Array.from(reasons).sort((a, b) => b[1] - a[1]).map(([k, c]) => {
        const chip = h("button.chip", { type: "button", "data-tip": "filter by this reason class", style: k === "accepted" ? "border-color:var(--ok)" : null, onclick: () => { reasonF = reasonF === k ? null : k; SX.$$(".chip", reasonChips).forEach(x => x.classList.toggle("in", x === chip && reasonF === k)); drawList(); } }, h("span", k), h("span.n", c));
        return chip;
      }));
      drawList();
      const head = w.card(null, h("div",
        h("div.row-flex", h("div.title-name", { style: "font-size:16px" }, d.target || state.target), h("span.grow"),
          d.c !== undefined && d.c !== null ? h("span.muted.small", "c " + d.c) : null,
          d.row !== undefined && d.row !== null ? h("span.muted.small", { "data-tip": "row as recorded by the dataset (for S43f: the v5e VIEW index, not a v6b release row)" }, "row " + d.row) : null,
          h("a.btn.small", { href: "#/search" + SX.qs({ q: d.target || state.target }) }, "Find in release"),
          h("button.btn.small", { onclick: () => ctx2.gold().then(g => { if (g === null) SX.toast("No gold proof resolved", "bad"); else { SX.store.sset("verify.handoff", { text: g, from: "gold proof", target: d.target }); resolveRowFor(d).then(row => SX.go("#/verify" + SX.qs({ row, handoff: 1 }))); } }) }, "Gold in Verify")),
        h("div.stats.mt", w.stat("Draws", fmt.num(n)), w.stat("Accepted", fmt.num(acc), n ? fmt.pct(acc / n, 1) : null, acc ? "ok" : "bad"), passAt(d.pass_at)),
        h("div.mt", h("div.sec-title", h("h3", "Reasons")), reasonChips),
        w.extras(d, ["target", "row", "c", "draws", "n", "accepted", "pass_at", "gold", "gold_proof"])));
      SX.replace(detail, h("div.stack", head, w.card("Draws", listEl, { tools: [filt, dChk] })));
    };
    const resolveRowFor = async (d) => {
      const r = await SX.api.get("/search", { q: d.target, limit: 20 }, { cache: 300000 });
      const hit = (r.results || []).find(x => x.name === d.target && x.row !== null && x.row !== undefined) || (r.results || []).find(x => x.name.endsWith("." + d.target) && x.row !== null);
      return hit ? hit.row : "";
    };

    dsSel.addEventListener("change", () => { state.dataset = dsSel.value; SX.store.set("draws.ds", state.dataset); state.target = ""; state.offset = 0; sync(); showDsInfo(); goldCache = new Map(); loadList(); SX.replace(detail, ""); });
    const deb = SX.debounce(() => { state.q = qIn.value.trim(); state.offset = 0; sync(); loadList(); }, 200);
    qIn.addEventListener("input", deb);
    ctx.onCleanup(() => deb.cancel());
    sync();
    loadList();
    if (state.target) loadDetail();
  }, "draws");
})(window.SX);
