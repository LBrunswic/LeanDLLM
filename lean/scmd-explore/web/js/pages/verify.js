/* Verify page: edit a proof for a row and get live Lean feedback. */
"use strict";
(function (SX) {
  const { h, w, fmt } = SX;
  const STD_AXIOMS = new Set(["propext", "Classical.choice", "Quot.sound"]);
  const HIST_MAX = 30;

  /* Lean 4 unicode abbreviations (a working subset of the VS Code extension's table) */
  const ABBR = {
    to: "→", r: "→", "->": "→", l: "←", "<-": "←", lr: "↔", iff: "↔", "<->": "↔", and: "∧", or: "∨", not: "¬", neg: "¬",
    all: "∀", forall: "∀", ex: "∃", exists: "∃", la: "λ", fun: "λ", "<": "⟨", ">": "⟩", "<>": "⟨⟩", "(": "⟨", ")": "⟩", lan: "⟨", ran: "⟩",
    le: "≤", ge: "≥", "<=": "≤", ">=": "≥", ne: "≠", "=n": "≠", eq: "=", in: "∈", mem: "∈", notin: "∉", nin: "∉", sub: "⊆", subset: "⊆", ss: "⊂", sup: "⊇",
    inter: "∩", cap: "∩", union: "∪", cup: "∪", empty: "∅", emptyset: "∅", N: "ℕ", nat: "ℕ", Z: "ℤ", int: "ℤ", Q: "ℚ", rat: "ℚ", R: "ℝ", real: "ℝ", C: "ℂ", complex: "ℂ",
    ".": "·", cdot: "·", circ: "∘", comp: "∘", o: "∘", x: "×", times: "×", "^-1": "⁻¹", inv: "⁻¹", sum: "∑", prod: "∏", sqrt: "√", inf: "⊓", sqcap: "⊓", sqcup: "⊔",
    top: "⊤", bot: "⊥", "|-": "⊢", vdash: "⊢", "=>": "⇒", "==>": "⟹", "<=>": "⇔", "~": "∼", "~=": "≃", equiv: "≃", iso: "≅", "==": "≡", "%": "∣", dvd: "∣", mid: "∣",
    infty: "∞", "0": "₀", "1": "₁", "2": "₂", "3": "₃", "4": "₄", "5": "₅", "6": "₆", "7": "₇", "8": "₈", "9": "₉", "_0": "₀", "_1": "₁", "_2": "₂", "_3": "₃", "_i": "ᵢ",
    "^0": "⁰", "^1": "¹", "^2": "²", "^3": "³", "^n": "ⁿ", a: "α", alpha: "α", b: "β", beta: "β", g: "γ", gamma: "γ", d: "δ", delta: "δ", e: "ε", epsilon: "ε", z: "ζ", eta: "η",
    th: "θ", theta: "θ", io: "ι", k: "κ", kappa: "κ", lambda: "λ", m: "μ", mu: "μ", n: "ν", nu: "ν", xi: "ξ", p: "π", pi: "π", rho: "ρ", s: "σ", sigma: "σ", t: "τ", tau: "τ",
    phi: "φ", f: "φ", chi: "χ", ps: "ψ", psi: "ψ", om: "ω", omega: "ω", G: "Γ", Gamma: "Γ", D: "Δ", Delta: "Δ", S: "Σ", Sigma: "Σ", P: "Π", Pi: "Π", O: "Ω", Omega: "Ω",
    "<|": "◁", "|>": "▷", "|>.": "|>.", "~-": "≃", "-1": "⁻¹", "+": "⁺", "^+": "⁺", "<<": "≪", ">>": "≫", ssubset: "⊂", "=>>": "↠", into: "↪", "hook": "↪", "->>": "↠",
    "[": "⟦", "]": "⟧", llbracket: "⟦", rrbracket: "⟧", "|": "‖", norm: "‖", "fr": "𝔯", "b1": "𝟙", "bb1": "𝟙", "un": "∪", "i": "ι", "ldots": "…", "...": "…",
  };

  function goalText(g) { return Array.isArray(g) ? g.join("\n\n") : (g === null || g === undefined ? "" : String(g)); }

  SX.route(/^\/verify$/, async (ctx) => {
    const q = ctx.query;
    const rowQ = q.row !== undefined && q.row !== "" ? +q.row : null;
    ctx.title("Verify" + (rowQ !== null ? " · row " + rowQ : ""));
    ctx.crumbs([{ label: "Verify", href: "#/verify" }].concat(rowQ !== null ? [{ label: "row " + rowQ, href: "#/row/" + rowQ }, { label: "editor" }] : []));
    const opts = SX.store.get("verify.opts", { mode: "syntax", base: "eval" });
    let row = null, rowData = null, lastResult = null, polling = null, runSeq = 0, dirty = false, selMark = null;

    /* ---------- row picker ---------- */
    const rowIn = h("input.mono", { type: "number", min: 0, value: rowQ === null ? "" : rowQ, placeholder: "release row" });
    const rowInfo = h("div.mt");
    const pick = () => { if (rowIn.value !== "") SX.go("#/verify?row=" + rowIn.value); };
    rowIn.addEventListener("keydown", ev => { if (ev.key === "Enter") pick(); });
    const rowCard = w.card("Row", h("div",
      h("div.form-row", h("label.field", "Release row", h("div.row-flex", rowIn, h("button.btn", { onclick: pick }, "Load"))), h("span.grow"),
        rowQ !== null ? h("div.row-flex", h("a.btn.small", { href: "#/row/" + rowQ }, "Row page"), h("a.btn.small", { href: "#/assemble?row=" + rowQ }, "Assemble")) : null),
      rowInfo));

    /* ---------- editor ---------- */
    const ta = h("textarea.ed-input", { spellcheck: "false", autocapitalize: "off", autocomplete: "off", wrap: "off", "aria-label": "Proof editor" });
    const ov = h("pre.ed-overlay", { "aria-hidden": "true" });
    const gut = h("div.ed-gutter", { "aria-hidden": "true" });
    const editor = h("div.editor", gut, h("div.ed-wrap", ov, ta));
    const edStatus = h("div.ed-status");
    const banner = h("div");
    const modeCtl = w.segCtl([["syntax", "Syntax", "parse + text guard only (fast)"], ["kernel", "Kernel", "full elaboration in the row's environment + kernel check + #print axioms"]], opts.mode, v => { opts.mode = v; SX.store.set("verify.opts", opts); });
    const baseCtl = w.segCtl([["eval", "BASE: eval", "citations checked against the eval-load BASE (seed 20261004, epoch 0)"], ["none", "BASE: none", "no citation check"]], opts.base, v => { opts.base = v; SX.store.set("verify.opts", opts); });
    const runBtn = h("button.btn.primary", { onclick: () => run(), "data-tip": "Ctrl+Enter" }, "▶ Run");
    const cancelBtn = h("button.btn", { onclick: () => cancel(), hidden: true }, "Cancel");
    const timer = h("span.timer");
    const drawPanel = h("div");
    const editorCard = w.card("Proof", h("div", banner, editor, edStatus, drawPanel), {
      tools: [modeCtl, baseCtl, runBtn, cancelBtn, timer],
    });
    const edActions = h("div.row-flex.mt",
      h("button.btn.small", { onclick: () => loadGold() }, "Load gold proof"),
      h("button.btn.small", { onclick: () => toggleDrawPicker() }, "Load a draw…"),
      h("button.btn.small", { onclick: () => { setText(""); ta.focus(); } }, "Clear"),
      h("button.btn.small", { onclick: () => SX.copy(ta.value) }, "Copy"),
      h("span.grow"),
      h("span.muted.small", "Tab indents · ", h("kbd", "\\"), "abbr+space → unicode · ", h("kbd", "Ctrl"), "+", h("kbd", "Enter"), " runs"));
    editorCard.querySelector(".card-b").appendChild(edActions);

    /* ---------- result / history ---------- */
    const resBox = h("div", w.empty("Run the verifier to see its verdict, Lean's messages, goals, citations, axioms and timings."));
    const resultCard = w.card("Result", resBox);
    const histBox = h("div");
    const histCard = w.card("History", histBox, { tools: h("button.btn.small.ghost.danger", { onclick: () => { if (row !== null && confirm("Clear the run history for this row?")) { SX.store.del("verify.hist." + row); drawHistory(); } } }, "Clear") });

    ctx.mount.append(
      h("div.page-head", h("div.title-block", h("h1", "Verify"), h("div.sub", "Edit a proof and check it with the Lean oracle: verdict, messages with positions, goals, citations inside/outside BASE, tactics, axioms, timings."))),
      h("div.grid.g-verify", h("div.stack", rowCard, editorCard), h("div.stack", resultCard, histCard)));

    /* ---------- editor mechanics ---------- */
    const marks = { errors: [], refs: [] };
    const lineH = () => parseFloat(getComputedStyle(ta).lineHeight) || 20;
    function renderOverlay() {
      const text = ta.value;
      const ranges = [];
      marks.errors.forEach(m => ranges.push({ s: m.s, e: m.e, cls: m.sev === "warning" || m.sev === "warn" ? "warn" : m.sev === "info" ? "" : "err" }));
      marks.refs.forEach(m => ranges.push({ s: m.s, e: m.e, cls: m.inside ? "in" : "out" }));
      if (selMark) ranges.push({ s: selMark.s, e: selMark.e, cls: "sel" });
      SX.clear(ov);
      const lines = SX.segmentLines(text, ranges);
      lines.forEach((ln, i) => {
        if (i) ov.appendChild(document.createTextNode("\n"));
        ln.segs.forEach(seg => {
          if (!seg.covers.length) ov.appendChild(document.createTextNode(seg.text));
          else ov.appendChild(h("mark", { class: seg.covers.map(r => r.cls).filter(Boolean).join(" ") }, seg.text));
        });
      });
      ov.appendChild(document.createTextNode("\n "));
      // gutter
      const n = Math.max(1, text.split("\n").length);
      const errLines = new Set(marks.errors.map(m => m.line));
      const cur = SX.cpToLineCol(text, SX.u16ToCp(text, ta.selectionStart)).line;
      SX.clear(gut);
      const frag = document.createDocumentFragment();
      for (let k = 1; k <= n; k++) frag.appendChild(h("div", { class: (errLines.has(k) ? "err " : "") + (k === cur ? "cur" : "") }, k));
      frag.appendChild(h("div", " "));
      gut.appendChild(frag);
      syncScroll();
    }
    function syncScroll() { ov.scrollTop = ta.scrollTop; ov.scrollLeft = ta.scrollLeft; gut.scrollTop = ta.scrollTop; }
    function updateStatus() {
      const text = ta.value;
      const cp = SX.u16ToCp(text, ta.selectionStart);
      const lc = SX.cpToLineCol(text, cp);
      SX.replace(edStatus,
        h("span", `Ln ${lc.line}, Col ${lc.col}`), h("span", `${SX.cps(text).length} chars · ${text.split("\n").length} lines`),
        marks.errors.length ? h("span", { style: "color:var(--bad)" }, `${marks.errors.length} message${marks.errors.length > 1 ? "s" : ""} marked`) : null,
        marks.refs.length ? h("span", `${marks.refs.filter(r => r.inside).length} refs inside / `, h("b", { style: "color:var(--bad)" }, marks.refs.filter(r => !r.inside).length), " outside BASE") : null,
        dirty && lastResult ? h("span", { style: "color:var(--warn)" }, "edited since last run") : null,
        row !== null ? h("span", "draft autosaved") : null);
    }
    const saveDraft = SX.debounce(() => { if (row !== null) SX.store.set("verify.draft." + row, ta.value); }, 400);
    function setText(t, keepMarks) {
      ta.value = t || "";
      if (!keepMarks) { marks.errors = []; marks.refs = []; selMark = null; }
      renderOverlay(); updateStatus(); saveDraft();
    }
    function insertText(t) {
      ta.focus();
      let ok = false;
      try { ok = document.execCommand("insertText", false, t); } catch (e) { ok = false; }
      if (!ok) { ta.setRangeText(t, ta.selectionStart, ta.selectionEnd, "end"); onEdit(); }
    }
    function onEdit() {
      if (marks.errors.length || marks.refs.length || selMark) { marks.errors = []; marks.refs = []; selMark = null; }
      dirty = true;
      if (lastResult) SX.$$(".res-stale", resBox).forEach(e => e.hidden = false);
      renderOverlay(); updateStatus(); saveDraft();
    }
    ta.addEventListener("input", onEdit);
    ta.addEventListener("scroll", syncScroll);
    ta.addEventListener("keyup", () => { renderOverlayCursorOnly(); updateStatus(); });
    ta.addEventListener("click", () => { renderOverlayCursorOnly(); updateStatus(); });
    function renderOverlayCursorOnly() {
      const text = ta.value; const cur = SX.cpToLineCol(text, SX.u16ToCp(text, ta.selectionStart)).line;
      SX.$$("div", gut).forEach((d, i) => d.classList.toggle("cur", i + 1 === cur));
    }
    ta.addEventListener("keydown", ev => {
      if ((ev.ctrlKey || ev.metaKey) && ev.key === "Enter") { ev.preventDefault(); run(); return; }
      const v = ta.value, s = ta.selectionStart, e = ta.selectionEnd;
      if (ev.key === " " || ev.key === "Tab" || ev.key === "Enter") {
        // abbreviation: \word right before the caret
        const before = v.slice(0, s);
        const m = before.match(/\\([^\s\\]+)$/);
        if (m && s === e && ABBR[m[1]] !== undefined) {
          ev.preventDefault();
          ta.setSelectionRange(s - m[0].length, s);
          insertText(ABBR[m[1]] + (ev.key === " " ? "" : ev.key === "Enter" ? "\n" + (before.split("\n").pop().match(/^\s*/)[0]) : ""));
          return;
        }
      }
      if (ev.key === "Tab") {
        ev.preventDefault();
        const ls = v.lastIndexOf("\n", s - 1) + 1;
        if (ev.shiftKey) {
          const lineStarts = []; let p = ls; while (p <= e) { lineStarts.push(p); const n = v.indexOf("\n", p); if (n < 0 || n >= e) break; p = n + 1; }
          let out = v, shift = 0, first = 0;
          lineStarts.forEach((st, k) => { const at = st - shift; const sp = out.slice(at, at + 2).match(/^ {1,2}/); if (sp) { out = out.slice(0, at) + out.slice(at + sp[0].length); shift += sp[0].length; if (!k) first = sp[0].length; } });
          ta.value = out; ta.setSelectionRange(Math.max(ls, s - first), Math.max(ls, e - shift)); onEdit();
        } else if (s !== e && v.slice(s, e).includes("\n")) {
          const block = v.slice(ls, e).replace(/^/gm, "  ");
          ta.setSelectionRange(ls, e); insertText(block); ta.setSelectionRange(ls, ls + block.length);
        } else insertText("  ");
        return;
      }
      if (ev.key === "Enter" && !ev.shiftKey && s === e) {
        const line = v.slice(v.lastIndexOf("\n", s - 1) + 1, s);
        let ind = line.match(/^\s*/)[0];
        if (/(\bby|:=|\bfun\b.*=>|\bwhere|\bdo|·)\s*$/.test(line)) ind += "  ";
        ev.preventDefault(); insertText("\n" + ind);
        return;
      }
      if (ev.key === "Escape") ta.blur();
    });

    function jumpTo(s, e, line) {
      const text = ta.value;
      selMark = { s, e: Math.max(e, s + 1) };
      renderOverlay();
      ta.focus();
      ta.setSelectionRange(SX.cpToU16(text, s), SX.cpToU16(text, Math.max(e, s)));
      const ln = line || SX.cpToLineCol(text, s).line;
      ta.scrollTop = Math.max(0, (ln - 1) * lineH() - ta.clientHeight / 3);
      syncScroll(); updateStatus();
    }

    /** error → code-point range in the editor text: (line 1-based, col 0-based) to endLine/endCol,
     *  else to the end of the token at the start */
    function errRange(err, text) {
      const line = err.line !== undefined ? err.line : err.pos && err.pos.line;
      const col = err.col !== undefined ? err.col : err.column !== undefined ? err.column : err.pos && err.pos.column;
      if (typeof err.s === "number" && typeof err.e === "number") return { s: err.s, e: Math.max(err.e, err.s + 1), line: SX.cpToLineCol(text, err.s).line };
      if (line === undefined || line === null) return null;
      const s = SX.lineColToCp(text, line, col || 0);
      const el = err.endLine !== undefined ? err.endLine : err.end_line !== undefined ? err.end_line : err.endPos && err.endPos.line;
      const ec = err.endCol !== undefined ? err.endCol : err.end_col !== undefined ? err.end_col : err.endPos && err.endPos.column;
      let e;
      if (el !== undefined && el !== null) e = SX.lineColToCp(text, el, ec || 0);
      else {
        const a = SX.cps(text); e = s;
        while (e < a.length && /[^\s()[\]{},⟨⟩]/u.test(a[e])) e++;
        if (e === s) e = Math.min(a.length, s + 1);
      }
      return { s, e: Math.max(e, s + 1), line };
    }

    /* ---------- run ---------- */
    function cancel() { if (polling) { polling.cancelled = true; polling = null; } runSeq++; runBtn.disabled = false; cancelBtn.hidden = true; timer.textContent = "cancelled"; }
    async function run() {
      if (row === null) { SX.toast("Load a row first", "bad"); rowIn.focus(); return; }
      const my = ++runSeq;
      const body = { row, proof: ta.value, mode: opts.mode, base: opts.base };
      const t0 = performance.now();
      runBtn.disabled = true; cancelBtn.hidden = false;
      const tick = setInterval(() => { timer.textContent = fmt.ms(performance.now() - t0); }, 100);
      SX.replace(resBox, w.loading(`Running (${opts.mode}, BASE ${opts.base})…`));
      try {
        let d = await SX.api.post("/verify", body, { timeout: 600000 });
        // async job protocol: {job|id, state} until the result carries a verdict
        const jobId = d && d.verdict === undefined ? (d.job || d.id || d.job_id) : null;
        if (jobId) {
          const pol = { cancelled: false }; polling = pol;
          while (!pol.cancelled && (!d || d.verdict === undefined)) {
            SX.replace(resBox, w.loading(`Job ${jobId}: ${d && d.state || "queued"}${d && d.position ? " · queue position " + d.position : ""}…`));
            if (d && /error|failed/i.test(d.state || "")) throw new Error(d.error || "job failed");
            await new Promise(r => setTimeout(r, 600));
            if (pol.cancelled || my !== runSeq) return;
            d = await SX.api.get("/verify/jobs/" + encodeURIComponent(jobId));
          }
          polling = null;
          if (pol.cancelled) return;
        }
        if (my !== runSeq) return;
        const rt = performance.now() - t0;
        lastResult = d; dirty = false;
        showResult(d, rt, body);
        pushHistory(body, d, rt);
      } catch (e) {
        if (my === runSeq) SX.replace(resBox, w.errorBox(e, run));
      } finally {
        clearInterval(tick);
        if (my === runSeq) { runBtn.disabled = false; cancelBtn.hidden = true; timer.textContent = fmt.ms(performance.now() - t0); }
      }
    }

    function showResult(d, rt, body) {
      const text = ta.value;
      // marks
      const errs = (d.errors || []).map(e => Object.assign({}, e, { range: errRange(e, text) }));
      marks.errors = errs.filter(e => e.range).map(e => ({ s: e.range.s, e: e.range.e, line: e.range.line, sev: typeof e.s === "string" ? e.s : (e.severity || "error") }));
      marks.refs = (d.refs || []).filter(r => typeof r.s === "number").map(r => ({ s: r.s, e: Math.max(r.e, r.s + 1), inside: !!r.inside_base }));
      selMark = null;
      renderOverlay(); updateStatus();

      const tm = d.timings || {};
      const parts = [["queue", tm.queue_ms, "var(--fg-mute)"], ["load", tm.load_ms, "var(--info)"], ["request", tm.request_ms, "var(--accent)"]].filter(p => typeof p[1] === "number");
      const tot = tm.total_ms || parts.reduce((a, p) => a + p[1], 0) || 1;
      const par = d.parity || {};
      const model = d.model || {};
      const outs = d.cites_outside || [];
      const sections = [];
      sections.push(h("div.verdict-head", w.verdict(d.verdict, true), d.status ? w.badge(d.status) : null,
        par.agree !== undefined ? w.badge(par.agree ? "Python parity ✓" : "Python parity ✗", par.agree ? "ok" : "bad", { tip: `python verdict: ${par.python_verdict}` }) : null,
        h("span.badge.warn.res-stale", { hidden: true }, "stale — edited"),
        h("div.reason", d.reason || "")));
      sections.push(h("div.mt", h("div.bar-stack", parts.map(([k, v, c]) => h("i", { style: `width:${100 * v / tot}%;background:${c}`, "data-tip": `${k} ${fmt.ms(v)}` }))),
        h("div.legend", parts.map(([k, v, c]) => h("span", h("span.sw", { style: `background:${c}` }), `${k} ${fmt.ms(v)}`)), h("span", h("b", "total " + fmt.ms(tm.total_ms))), h("span.muted", "round trip " + fmt.ms(rt)), h("span.muted", `${body.mode} · BASE ${body.base}`))));
      const tabs = [];
      tabs.push({ id: "msgs", label: "Messages", count: errs.length, render: () => errs.length ? h("div.err-list", errs.map(e => {
        const sev = typeof e.s === "string" ? e.s : (e.severity || "error");
        const pos = e.range ? SX.cpToLineCol(text, e.range.s) : null;
        const item = h("div.err-item." + String(sev).replace(/[^a-z]/gi, ""), { onclick: () => e.range && jumpTo(e.range.s, e.range.e, e.range.line), "data-tip": e.range ? "jump to this position" : "position outside the proof text" },
          h("div", h("span.pos", e.line !== undefined ? `${e.line}:${e.col !== undefined ? e.col : 0}` : pos ? `${pos.line}:${pos.col}` : "—"), e.cls ? h("span.cls", w.badge(e.cls, sev === "error" ? "bad" : sev === "warning" ? "warn" : "info")) : null, h("span.cls.muted.small", sev)),
          h("pre", e.text || e.msg || e.message || ""));
        return item;
      })) : w.empty(d.verdict === "accepted" ? "No messages — the proof is clean" : "No positioned messages") });
      const goals = d.goals || [];
      tabs.push({ id: "goals", label: "Goals", count: goals.length, render: () => goals.length ? h("div", goals.map((g, k) => {
        if (typeof g === "string") return h("div.goal", h("div.gb", { style: "grid-template-columns:1fr" }, h("div", g)));
        const range = g.line !== undefined ? errRange(g, text) : (typeof g.s === "number" ? { s: g.s, e: g.e, line: SX.cpToLineCol(text, g.s).line } : null);
        return h("div.goal", h("div.gh", { onclick: () => range && jumpTo(range.s, range.e, range.line) }, h("span.muted", g.line !== undefined ? `${g.line}:${g.col || 0}` : "#" + k), h("span", fmt.trunc(g.tactic || g.tac || "", 120))),
          h("div.gb", h("div", h("span.lbl", "before"), goalText(g.before !== undefined ? g.before : g.goals_before)), h("div", h("span.lbl", "after"), goalText(g.after !== undefined ? g.after : g.goals_after) || h("span.muted", "no goals"))));
      })) : w.empty(body.mode === "syntax" ? "Goals are only reported in kernel mode" : "No goals reported") });
      const refs = d.refs || [];
      tabs.push({ id: "refs", label: "Citations", count: refs.length, render: () => h("div",
        outs.length ? h("div.mb", h("div.sec-title", h("h3", "Cited outside BASE"), h("span.count", outs.length)), h("div.chips", outs.map(n => h("a.chip.out", { href: "#/search" + SX.qs({ q: n }) }, typeof n === "object" ? n.name : n)))) : (body.base === "eval" ? h("div.mb", w.badge("all citations inside BASE", "ok")) : null),
        (d.cites || []).length ? h("div.mb", h("div.sec-title", h("h3", "Cites"), h("span.count", d.cites.length)), h("div.chips", d.cites.map(n => { const nm = typeof n === "object" ? n.name : n; return h("a.chip" + (outs.includes(nm) ? ".out" : ".in"), { href: "#/search" + SX.qs({ q: nm }) }, nm); }))) : null,
        refs.length ? w.table([
          { key: "name", label: "Reference", render: r => h("a.mono.small", { href: r.c !== undefined ? "#/const/" + r.c : "#/search" + SX.qs({ q: r.name }), "data-c": r.c !== undefined ? r.c : null, "data-name": r.name }, r.name) },
          { key: "kind", label: "Kind", render: r => r.kind ? w.badge(r.kind) : null },
          { key: "inside_base", label: "BASE", render: r => r.inside_base === undefined ? null : w.badge(r.inside_base ? "inside" : "outside", r.inside_base ? "ok" : "bad") },
          { key: "s", label: "Pos", num: true, render: r => typeof r.s === "number" ? h("a", { href: "javascript:void 0", onclick: () => jumpTo(r.s, r.e) }, (() => { const lc = SX.cpToLineCol(text, r.s); return `${lc.line}:${lc.col}`; })()) : null },
        ], refs, { maxHeight: "320px" }) : w.empty("No references reported")) });
      const tacs = d.tactics || [];
      const tacList = Array.isArray(tacs) ? (tacs.every(t => typeof t === "string") ? Object.entries(tacs.reduce((a, t) => (a[t] = (a[t] || 0) + 1, a), {})).map(([name, count]) => ({ name, count })) : tacs.map(t => typeof t === "object" ? t : { name: String(t), count: 1 })) : Object.entries(tacs).map(([name, count]) => ({ name, count }));
      const axioms = d.axioms || [];
      tabs.push({ id: "tac", label: "Tactics & axioms", count: tacList.length + axioms.length, render: () => h("div",
        h("div.sec-title", h("h3", "Tactics"), h("span.count", tacList.length)),
        tacList.length ? h("div.chips", tacList.sort((a, b) => (b.count || 0) - (a.count || 0)).map(t => h("span.chip.plain", h("span", t.name), t.count > 1 ? h("span.n", "×" + t.count) : null))) : w.empty("None"),
        h("div.sec-title.mt2", h("h3", "Axioms"), h("span.count", axioms.length)),
        axioms.length ? h("div.chips", axioms.map(a => h("span.chip.plain" + (STD_AXIOMS.has(a) ? "" : ".out"), { "data-tip": STD_AXIOMS.has(a) ? "standard axiom" : "non-standard axiom" }, a))) : w.empty(body.mode === "syntax" ? "Axioms are only reported in kernel mode" : "No axioms (or not closed)")) });
      tabs.push({ id: "model", label: "Model & parity", render: () => h("div",
        h("div.sec-title", h("h3", "Verifier model (Scmd/Verify)")), w.kv(Object.keys(model).length ? model : { predicted: null }),
        h("div.sec-title.mt2", h("h3", "Python parity")), w.kv(Object.keys(par).length ? par : { python_verdict: null }),
        model.predicted !== undefined && model.predicted !== d.verdict ? w.note(`The Lean model predicted “${model.predicted}” but the oracle returned “${d.verdict}”.`, "warn") : null) });
      tabs.push({ id: "raw", label: "Raw JSON", render: () => h("div", h("div.row-flex.mb", h("span.grow"), w.copyBtn(JSON.stringify(d, null, 2), "Copy JSON")), w.jsonTree(d, 0)) });
      const initial = errs.length ? "msgs" : outs.length ? "refs" : goals.length ? "goals" : "msgs";
      sections.push(h("div.mt", w.tabs(tabs, initial)));
      SX.replace(resBox, sections);
    }

    /* ---------- history ---------- */
    function pushHistory(body, d, rt) {
      const key = "verify.hist." + row;
      const hist = SX.store.get(key, []);
      let res = d; const js = JSON.stringify(d); if (js.length > 40000) res = { verdict: d.verdict, reason: d.reason, status: d.status, timings: d.timings, truncated: true };
      hist.unshift({ t: Date.now(), mode: body.mode, base: body.base, verdict: d.verdict, status: d.status, reason: d.reason, proof: body.proof, rt, result: res });
      SX.store.set(key, hist.slice(0, HIST_MAX));
      drawHistory();
    }
    function drawHistory() {
      if (row === null) { SX.replace(histBox, w.empty("Load a row")); return; }
      const hist = SX.store.get("verify.hist." + row, []);
      if (!hist.length) { SX.replace(histBox, w.empty("No runs for this row yet (stored in this browser)")); return; }
      SX.replace(histBox, h("div", hist.map((it, k) => h("div.hist-item", { onclick: () => { setText(it.proof); if (it.result) { lastResult = it.result; showResult(it.result, it.rt || 0, it); } SX.toast("Restored run from " + fmt.ago(it.t)); }, "data-tip": (it.reason || "") + "\n\n" + fmt.trunc(it.proof, 400) },
        w.verdict(it.verdict), h("span.badge", it.mode), h("span.pv", it.proof.replace(/\s+/g, " ").slice(0, 120)), h("span.when", fmt.ago(it.t))))));
    }

    /* ---------- gold / draws ---------- */
    function loadGold() {
      if (!rowData) { SX.toast("Load a row first", "bad"); return; }
      const g = (rowData.proof && rowData.proof.text) || "";
      if (!g) { SX.toast("This row has no served proof", "bad"); return; }
      if (ta.value && ta.value !== g && dirty && !confirm("Replace the editor contents with the gold proof?")) return;
      setText(g); SX.replace(banner, h("div.note.info.mb", "Loaded the served (gold) proof of row " + row + "."));
    }
    let pickerOpen = false;
    async function toggleDrawPicker() {
      pickerOpen = !pickerOpen;
      if (!pickerOpen) { SX.clear(drawPanel); return; }
      if (!rowData) { SX.toast("Load a row first", "bad"); pickerOpen = false; return; }
      const sel = h("select", { style: "min-width:240px" });
      const list = h("div.mt");
      SX.replace(drawPanel, h("div.card.sunk.mt", h("div.card-b", h("div.form-row", h("label.field", "Dataset", sel), h("span.grow"), h("button.btn.small.ghost", { onclick: () => { pickerOpen = false; SX.clear(drawPanel); } }, "Close")), list)));
      try {
        const ds = (await SX.api.get("/draws/datasets", null, { cache: 60000 })).datasets || [];
        ds.forEach(d => sel.appendChild(h("option", { value: d.id }, d.label || d.id)));
        const pref = SX.store.get("draws.ds", null); if (pref && ds.some(d => d.id === pref)) sel.value = pref;
        const loadList = async () => {
          SX.replace(list, w.loading());
          const names = [rowData.name, rowData.name.split(".").pop()];
          let d = null, lastErr = null;
          for (const nm of names) { try { d = await SX.api.get("/draws", { dataset: sel.value, target: nm, limit: 500 }, { cache: 30000 }); break; } catch (e) { lastErr = e; } }
          if (!d) { SX.replace(list, w.note(`No draws for ${rowData.name} in ${sel.value}${lastErr ? " (" + lastErr.message + ")" : ""}.`, "warn")); return; }
          const draws = d.draws || [];
          SX.replace(list, h("div", { style: "max-height:260px;overflow:auto" }, draws.map(dr => h("div.hist-item", { onclick: () => { setText(dr.text || ""); SX.replace(banner, h("div.note.info.mb", `Loaded draw #${dr.draw} from ${sel.value} (recorded verdict: ${dr.verdict}${dr.reason ? " — " + fmt.trunc(dr.reason, 100) : ""}).`)); pickerOpen = false; SX.clear(drawPanel); } },
            h("span.mono.small", "#" + dr.draw), w.verdict(dr.verdict), h("span.pv", (dr.text || "").replace(/\s+/g, " ").slice(0, 140))))));
        };
        sel.addEventListener("change", loadList);
        if (ds.length) loadList(); else SX.replace(list, w.empty("No draw datasets"));
      } catch (e) { SX.replace(list, w.errorBox(e)); }
    }

    /* ---------- init ---------- */
    renderOverlay(); updateStatus(); drawHistory();
    ctx.onCleanup(() => { cancel(); saveDraft.cancel(); if (row !== null) SX.store.set("verify.draft." + row, ta.value); });
    if (rowQ === null) {
      SX.replace(rowInfo, w.note("Choose the release row whose statement the proof should close. The proof text is what follows the statement (it usually starts with “:= by”).", "info"));
      setTimeout(() => rowIn.focus(), 0);
      return;
    }
    row = rowQ;
    SX.pageNav = { prev: () => row > 0 && SX.go("#/verify?row=" + (row - 1)), next: () => SX.go("#/verify?row=" + (row + 1)) };
    drawHistory();
    SX.replace(rowInfo, w.loading());
    try {
      rowData = await SX.api.get("/row/" + row, null, { cache: 60000 });
      SX.replace(rowInfo, h("div",
        h("div.row-flex", w.constChip({ c: rowData.c, name: rowData.name, role: "target" }), rowData.status ? w.badge(rowData.status, rowData.status === "ok" ? "ok" : "warn") : null, h("span.muted.small", `${(rowData.premises || []).length} premises · ${rowData.module}`)),
        h("details.more.mt", { open: true }, h("summary", "Statement"), h("div.mt", w.spanned(rowData.statement && rowData.statement.text || "", rowData.statement && rowData.statement.spans || []))),
        (rowData.premises || []).length ? h("details.more.mt", h("summary", `Premises in the gold BASE (${rowData.premises.length})`), h("div.chips.mt", rowData.premises.map(p => w.constChip(p)))) : null));
      ctx.title("Verify · " + rowData.name);
    } catch (e) {
      SX.replace(rowInfo, w.errorBox(e, () => SX.dispatch()));
    }
    // initial text: handoff > draft > gold
    const handoff = q.handoff ? SX.store.sget("verify.handoff", null) : null;
    const draft = SX.store.get("verify.draft." + row, null);
    if (handoff && handoff.text !== undefined) {
      setText(handoff.text);
      SX.replace(banner, h("div.note.info.mb", "Loaded from ", h("b", handoff.from || "another page"), ". The recorded verdict is not re-used — press Run."));
      sessionStorage.removeItem("sx.verify.handoff");
    } else if (draft !== null && draft !== "") {
      setText(draft);
      SX.replace(banner, h("div.note.mb", "Restored your draft for this row. ", h("a", { href: "javascript:void 0", onclick: () => loadGold() }, "Load the gold proof instead")));
    } else if (rowData && rowData.proof && rowData.proof.text) {
      setText(rowData.proof.text);
      SX.replace(banner, h("div.note.mb", "Loaded the served (gold) proof — edit it and run."));
    }
    dirty = false;
  }, "verify");
})(window.SX);
