/* SCMD Explorer — API client (exactly the API CONTRACT) and the ?mock=1 fixture server. */
"use strict";
(function (SX) {
  const MOCK = (() => { const v = new URLSearchParams(location.search).get("mock"); return v !== null && v !== "0" && v !== "false"; })();
  const BASE = "api";   // relative: the page is served at the server root

  class ApiError extends Error {
    constructor(msg, status, body) { super(msg); this.status = status; this.body = body; }
  }

  const getCache = new Map();   // url → {t, data}
  const inflight = new Map();

  async function request(method, path, params, body, opts) {
    opts = opts || {};
    const url = BASE + path + (params ? SX.qs(params) : "");
    if (MOCK) {
      await new Promise(r => setTimeout(r, opts.fast ? 20 : 60 + Math.random() * 160));
      const res = await mock(method, path, params || {}, body);
      if (res && res.__status) throw new ApiError(res.error || "error", res.__status, res);
      return res;
    }
    const ctl = new AbortController();
    const to = setTimeout(() => ctl.abort(), opts.timeout || 120000);
    let resp;
    try {
      resp = await fetch(url, {
        method, signal: ctl.signal,
        headers: body !== undefined ? { "Content-Type": "application/json" } : undefined,
        body: body !== undefined ? JSON.stringify(body) : undefined,
      });
    } catch (e) {
      clearTimeout(to);
      throw new ApiError(e.name === "AbortError" ? `request timed out: ${method} ${url}` : `network error: ${e.message} (${method} ${url})`, 0);
    }
    clearTimeout(to);
    const text = await resp.text();
    let data = null;
    try { data = text ? JSON.parse(text) : null; } catch (e) {
      throw new ApiError(`bad JSON from ${url} (HTTP ${resp.status}): ${SX.fmt.trunc(text, 300)}`, resp.status);
    }
    if (!resp.ok || (data && typeof data === "object" && !Array.isArray(data) && data.error && Object.keys(data).length === 1)) {
      throw new ApiError((data && data.error) || `HTTP ${resp.status}`, resp.status, data);
    }
    return data;
  }

  const api = {
    mock: MOCK,
    ApiError,
    /** GET with a small in-memory cache (opts.cache: ms; default 0 = no cache) */
    get(path, params, opts) {
      opts = opts || {};
      const key = path + SX.qs(params || {});
      if (opts.cache) {
        const hit = getCache.get(key);
        if (hit && Date.now() - hit.t < opts.cache) return Promise.resolve(hit.data);
        if (inflight.has(key)) return inflight.get(key);
      }
      const p = request("GET", path, params, undefined, opts).then(d => {
        if (opts.cache) { getCache.set(key, { t: Date.now(), data: d }); if (getCache.size > 400) getCache.delete(getCache.keys().next().value); }
        return d;
      }).finally(() => inflight.delete(key));
      if (opts.cache) inflight.set(key, p);
      return p;
    },
    post(path, body, opts) { return request("POST", path, null, body, opts); },
  };

  /* -------- constant cache: hover cards resolve names lazily -------- */
  const cmap = new Map();
  SX.consts = {
    prime(info) { if (info && info.c !== undefined && info.c !== null) { const o = cmap.get(info.c); if (!o || (o.partial && !info.partial)) cmap.set(info.c, Object.assign({}, o || {}, info)); } },
    peek(c) { return cmap.get(c); },
    get(c) {
      const o = cmap.get(c);
      if (o && !o.partial && o.full) return Promise.resolve(o);
      return api.get("/const/" + c, null, { cache: 600000, fast: true }).then(d => { const v = Object.assign({}, o || {}, d, { full: true }); cmap.set(c, v); return v; })
        .catch(e => { if (o) return o; throw e; });
    },
  };

  /* ================= MOCK SERVER ================= */
  const fixtures = new Map();
  // the fixture files that exist (mock/_gen/make_fixtures.py + hand-written): never probe for others
  const FIXTURES = new Set(["status", "consts", "draws"].concat([0, 1, 2, 3, 4, 5, 6, 7].map(i => "row-" + i), [7, 22, 23, 24, 25, 26, 27, 28].map(c => "const-" + c)));
  function fx(name) {
    if (!FIXTURES.has(name)) return Promise.resolve(null);
    if (!fixtures.has(name)) fixtures.set(name, fetch("static/mock/" + name + ".json").then(r => r.ok ? r.json() : null).catch(() => null));
    return fixtures.get(name);
  }
  const notFound = msg => ({ __status: 404, error: msg });
  const MOCK_ROWS = [0, 1, 2, 3, 4, 5, 6, 7];
  let mockIndex = 0.35;
  const jobs = new Map();

  function tokenizeLean(text) {
    // a stand-in for cst2k decode: identifiers, numbers, layout, symbols
    const re = /(\n *)|( +)|([A-Za-z_À-ɏͰ-Ͽἀ-῿℀-⅏𝒜-𝔷][A-Za-z0-9_'!?À-ɏͰ-Ͽ₀-ₜᵢ-ᵪ℀-⅏.]*)|([0-9]+)|(:=|<\||\|>|->|<;>|[^\sA-Za-z0-9_])/gu;
    const out = []; let m;
    while ((m = re.exec(text))) {
      if (m[1]) out.push({ str: m[1], kind: "layout" });
      else if (m[2]) out.push({ str: m[2], kind: "layout" });
      else if (m[3]) out.push({ str: m[3], kind: /^[xh][₀-₉]+$/.test(m[3]) ? "local" : "name" });
      else if (m[4]) out.push({ str: m[4], kind: "literal" });
      else out.push({ str: m[5], kind: "symbol" });
    }
    return out;
  }
  async function mockView(i) {
    const row = await fx("row-" + i);
    if (!row) return notFound(`view example ${i} is not in the mock fixtures (0..7)`);
    const consts = (await fx("consts")) || [];
    const byName = new Map(consts.map(c => [c.name, c]));
    const lastByName = new Map(); consts.forEach(c => { const l = c.name.split(".").pop(); if (!lastByName.has(l)) lastByName.set(l, c); });
    const enc = (text, isProof) => {
      const toks = [{ id: isProof ? 5 : 2, str: isProof ? "⟨proof⟩" : "⟨target⟩", kind: "special" }];
      for (const t of tokenizeLean(text)) {
        let tok = { id: SX.hashInt(t.str) % 2257 + 9, str: t.str, kind: t.kind };
        if (t.kind === "name") {
          const c = byName.get(t.str) || (isProof ? lastByName.get(t.str) : null);
          if (c) tok = { id: -1, str: t.str, kind: "hole", hole: { c: c.c, name: c.name } };
          else if (t.str.length > 6) tok.kind = "merge";
        }
        if (t.kind === "layout") tok.id = t.str.startsWith("\n") ? 2257 + t.str.length : 9;
        toks.push(tok);
      }
      toks.push({ id: 6, str: "⟨eos⟩", kind: "special" });
      return { ids: toks.map(t => t.id), text, tokens: toks };
    };
    const target = enc(row.statement.text, false);
    const proof = enc(row.proof.text.replace(/^:=\s*/, ""), true);
    const holes = proof.tokens.filter(t => t.hole).map(t => t.hole.c);
    const links = []; proof.tokens.forEach((t, k) => { if (t.hole) links.push(k, k + 1, links.length / 4, 1); });
    const slinks = []; target.tokens.forEach((t, k) => { if (t.hole) slinks.push(k, k + 1, slinks.length / 4, 0); });
    return {
      i, row: row.row, c: row.c, family: row.check === "exact" ? 1 : 0, module: row.module,
      split: { init: "train", mathlib: i % 5 === 3 ? "test" : i % 5 === 4 ? "valid" : "train", p2m: "train", std: "train" },
      target, proof,
      w: Array.from(new Set(holes)).sort((a, b) => a - b),
      d1: row.statement.spans.filter(s => s.c !== null && s.kind === "head").map(s => s.c),
      spans: [4, 9, 10, 41, 42, 94, 95, 112],
      stmt_links: slinks, proof_links: links,
      n_examples: 556042,
    };
  }
  async function mockAssemble(p) {
    const r = +p.row;
    const row = await fx("row-" + r);
    if (!row) return notFound(`row ${r} is not in the mock fixtures (0..7)`);
    const consts = (await fx("consts")) || [];
    const seed = +(p.seed || 20261004), epoch = +(p.epoch || 0);
    const rnd = SX.rng(seed * 1009 + epoch * 7919 + r);
    const gold = row.premises.slice(0, 40);
    const ctx = row.references.filter(x => x.role === "definition" || x.role === "class").slice(0, 6);
    const pool = consts.filter(c => !gold.some(g => g.c === c.c) && !ctx.some(g => g.c === c.c));
    const nd = Math.max(2, Math.round(gold.length * (0.6 + rnd())));
    const distr = []; for (let k = 0; k < nd && pool.length; k++) distr.push(pool.splice(Math.floor(rnd() * pool.length), 1)[0]);
    let slots = [].concat(gold.map(g => ({ g, role: "gold" })), distr.map(g => ({ g, role: "distractor" })), ctx.map(g => ({ g, role: "context" })));
    for (let k = slots.length - 1; k > 0; k--) { const j = Math.floor(rnd() * (k + 1)); [slots[k], slots[j]] = [slots[j], slots[k]]; }
    const kb = [8, 16, 32, 64, 128].find(k => k >= slots.length) || 128;
    const Lp = 80;
    slots = slots.map((s, j) => {
      const own = 6 + Math.floor(rnd() * 70);
      return { j, c: s.g.c, name: s.g.name || ("#" + s.g.c), role: s.role, kind_role: s.g.role || s.g.kind || "theorem",
        handle: "p" + (j + 1), len: Math.min(Lp, own), own_len: own,
        view_text: (s.g.name || "c" + s.g.c) + " : ∀ {x₀ : Type*} [inst : Monoid x₀] (x₁ x₂ : x₀), x₁ * x₂ = x₂ * x₁ → " + "x₁ ∣ x₂".repeat(1 + Math.floor(rnd() * 3)) };
    });
    const view = await mockView(r).catch(() => null);
    const tgt = view && view.target ? view.target.ids : []; const prf = view && view.proof ? view.proof.ids : [];
    const Lt = 64, Ly = 128;
    const pad = (a, n) => a.slice(0, n).concat(new Array(Math.max(0, n - a.length)).fill(0));
    const prem = slots.map(s => pad(new Array(s.len).fill(0).map((_, k) => 9 + ((s.c * 31 + k * 7) % 2200)), Lp));
    for (let k = slots.length; k < kb; k++) prem.push(new Array(Lp).fill(0));
    return {
      row: r, c: row.c, name: row.name, seed, epoch, arm: p.arm || "pilot40m-v6",
      k_bucket: kb, slots,
      core: { n: 2 + (r % 3), sha: "c0" + SX.hashInt("core" + r).toString(16).padStart(8, "0") + "9e1f" },
      base: { digest: SX.hashInt("base" + seed + ":" + r + ":" + epoch).toString(16).padStart(8, "0") + SX.hashInt("b2" + r).toString(16).padStart(8, "0"), allowed_count: gold.length + distr.length + ctx.length + 412 },
      pi: { perm: slots.map(s => s.j).sort(() => rnd() - 0.5), gold_positions: slots.filter(s => s.role === "gold").map(s => s.j), rule: "shuffle(seed,epoch,row)" },
      collated: {
        target: pad(tgt, Lt), proof: pad(prf, Ly),
        premise_shapes: { premises: [kb, Lp], target: [Lt], proof: [Ly] },
        premises: prem,
        masks: {
          target_valid: pad(tgt.map(() => 1), Lt), proof_valid: pad(prf.map(() => 1), Ly),
          slot_valid: new Array(kb).fill(0).map((_, k) => k < slots.length ? 1 : 0),
          slot_gold: new Array(kb).fill(0).map((_, k) => k < slots.length && slots[k].role === "gold" ? 1 : 0),
          premise_valid: prem.map((row2) => row2.map(x => x ? 1 : 0)),
        },
      },
      timing_ms: { load: 3.1 + rnd() * 4, assemble: 0.6 + rnd(), collate: 0.3 + rnd() * 0.4 },
    };
  }
  function mockNoise(p, n) {
    const t = Math.max(0, Math.min(1, +p.t || 0)), seed = +(p.seed || 1);
    const rnd = SX.rng(seed * 7 + (+p.row || 0));
    const mask = new Array(n).fill(0).map(() => rnd() < t ? 1 : 0);
    return { t, mask, masked_frac: mask.reduce((a, b) => a + b, 0) / Math.max(1, n) };
  }
  async function mockVerify(body) {
    const row = await fx("row-" + body.row);
    const proof = String(body.proof || "");
    const t0 = 2 + Math.random() * 30;
    const res = { errors: [], refs: [], cites: [], cites_outside: [], tactics: [], axioms: [], goals: [] };
    const base = new Set((row ? row.premises : []).map(p => p.name));
    const refsAll = new Map(((await fx("consts")) || []).map(c => [c.name, c]));
    if (row) row.references.forEach(r => r.name && refsAll.set(r.name, r));
    const a = SX.cps(proof);
    // brackets
    const stack = []; const pairs = { "(": ")", "[": "]", "{": "}", "⟨": "⟩" }; const closers = new Set(Object.values(pairs));
    for (let i = 0; i < a.length; i++) {
      if (pairs[a[i]]) stack.push([a[i], i]);
      else if (closers.has(a[i])) {
        const top = stack.pop();
        if (!top || pairs[top[0]] !== a[i]) { const lc = SX.cpToLineCol(proof, i); res.errors.push({ line: lc.line, col: lc.col, s: "error", cls: "parse", text: `unexpected token '${a[i]}'; expected term` }); break; }
      }
    }
    if (!res.errors.length && stack.length) { const [ch, i] = stack.pop(); const lc = SX.cpToLineCol(proof, i); res.errors.push({ line: lc.line, col: lc.col, s: "error", cls: "parse", text: `unterminated '${ch}': expected '${pairs[ch]}'` }); }
    // identifiers
    const re = /[A-Za-z_][A-Za-z0-9_'.₀-₉]*/g; let m; const seen = new Set();
    const TACS = new Set(["by", "rw", "simp", "only", "exact", "apply", "intro", "intros", "rintro", "rfl", "norm_num", "linarith", "omega", "decide", "constructor", "cases", "rcases", "obtain", "induction", "all_goals", "aesop", "ring", "field_simp", "refine", "use", "have", "show", "calc", "at", "with", "using", "fun", "sorry", "trivial", "positivity", "gcongr", "ext", "funext", "congr", "unfold", "dsimp", "simpa", "tauto", "nlinarith", "push_cast", "exact_mod_cast", "split", "left", "right", "contradiction", "exfalso", "by_contra", "subst", "specialize", "rwa", "assumption", "infer_instance"]);
    const tacs = new Map();
    while ((m = re.exec(proof))) {
      const w = m[0]; const s = SX.cps(proof.slice(0, m.index)).length, e = s + SX.cps(w).length;
      if (TACS.has(w)) { tacs.set(w, (tacs.get(w) || 0) + 1); continue; }
      if (/^[xh][₀-₉]+$/.test(w) || /^(Or|And|True|False|Nat|Iff)$/.test(w)) continue;
      const hit = refsAll.get(w) || (row && row.name.split(".").slice(0, -1).length ? refsAll.get(row.name.split(".").slice(0, -1).join(".") + "." + w) : null);
      if (hit) {
        const inside = base.has(hit.name);
        res.refs.push({ s, e, name: hit.name, kind: hit.kind || hit.role || "const", inside_base: inside });
        if (!seen.has(hit.name)) { seen.add(hit.name); res.cites.push(hit.name); if (!inside && (hit.role === "premise" || hit.kind === "thm")) res.cites_outside.push(hit.name); }
      } else if (w.includes(".") && !/^[a-z]/.test(w)) {
        const lc = SX.cpToLineCol(proof, s);
        res.errors.push({ line: lc.line, col: lc.col, endLine: lc.line, endCol: lc.col + (e - s), s: "error", cls: "elab", text: `unknown identifier '${w}'` });
      }
    }
    res.tactics = Array.from(tacs, ([name, count]) => ({ name, count }));
    const sorry = /\bsorry\b/.test(proof);
    if (sorry) { const i = proof.indexOf("sorry"); const lc = SX.cpToLineCol(proof, SX.cps(proof.slice(0, i)).length); res.errors.push({ line: lc.line, col: lc.col, endLine: lc.line, endCol: lc.col + 5, s: "warning", cls: "sorry", text: "declaration uses 'sorry'" }); }
    const gold = row ? row.proof.text.trim() : null;
    let verdict, reason, status;
    if (!proof.trim()) { verdict = "refused_text"; status = "empty"; reason = "refused_text: empty proof"; }
    else if (/\b(native_decide|admit)\b/.test(proof)) { verdict = "refused_text"; status = "text_guard"; reason = "refused_text: forbidden token (native_decide/admit)"; }
    else if (res.errors.some(e => e.cls === "parse")) { verdict = "rejected"; status = "parse_error"; reason = "parse_error: " + res.errors[0].text; }
    else if (body.base === "eval" && res.cites_outside.length) { verdict = "refused_citation"; status = "cites_outside"; reason = "refused_citation: cites outside BASE: " + res.cites_outside.join(", "); }
    else if (res.errors.some(e => e.s === "error")) { verdict = "rejected"; status = "elab_error"; reason = "elab_error: " + res.errors.find(e => e.s === "error").text; }
    else if (sorry) { verdict = "rejected"; status = "sorry"; reason = "sorry: declaration uses 'sorry'"; }
    else if (body.mode === "syntax") { verdict = "accepted"; status = "parsed"; reason = "syntax: parses"; }
    else if (gold && proof.trim() === gold) { verdict = "accepted"; status = "ok"; reason = "kernel: closed, axioms ok"; }
    else if (Math.random() < 0.5) { verdict = "accepted"; status = "ok"; reason = "kernel: closed, axioms ok"; }
    else {
      verdict = "rejected"; status = "elab_error";
      const ln = Math.max(1, proof.split("\n").length);
      reason = "elab_error: unsolved goals";
      res.errors.push({ line: ln, col: 2, s: "error", cls: "unsolved", text: "unsolved goals\nx₀ : Multiset ℕ+\nh₀ : ADEInequality.Admissible x₀\n⊢ 1 < ADEInequality.sumInv x₀" });
    }
    if (verdict === "accepted" && body.mode !== "syntax") res.axioms = row ? row.axioms : ["propext"];
    if (body.mode !== "syntax") {
      const lines = proof.split("\n");
      lines.forEach((l, k) => {
        const tm = l.trim().match(/^(?:·\s*)?([a-z_]+)/);
        if (tm && TACS.has(tm[1]) && tm[1] !== "by") res.goals.push({ line: k + 1, col: l.search(/\S/), tactic: l.trim(), before: ["x₀ : Multiset ℕ+", "h₀ : ADEInequality.Admissible x₀", "⊢ 1 < ADEInequality.sumInv x₀"].join("\n"), after: k === lines.length - 1 ? "no goals" : "x₀ : Multiset ℕ+\n⊢ 1 < ADEInequality.sumInv {2, 3, 5}" });
      });
    }
    const load = body.mode === "kernel" ? 400 + Math.random() * 900 : 30 + Math.random() * 40;
    const reqms = body.mode === "kernel" ? 200 + Math.random() * 1800 : 5 + Math.random() * 20;
    const predicted = verdict === "accepted" ? "accepted" : verdict;
    return Object.assign(res, {
      verdict, reason, status, mode: body.mode, base: body.base,
      timings: { queue_ms: t0, load_ms: load, request_ms: reqms, total_ms: t0 + load + reqms },
      model: { predicted, classified: status, blame: res.errors.length ? (res.errors[0].cls === "parse" ? "text" : "proof") : null },
      parity: { python_verdict: verdict, agree: true },
    });
  }

  async function mock(method, path, p, body) {
    let m;
    if (path === "/status") {
      const st = await fx("status");
      mockIndex = Math.min(1, mockIndex + 0.08);
      st.index = { ready: mockIndex >= 1, progress: mockIndex, phase: mockIndex >= 1 ? "ready" : "indexing rows.jsonl", rows_indexed: Math.round(981826 * mockIndex), rows_total: 981826 };
      st.oracle.workers.forEach(w => { w.last_ms = Math.round(200 + Math.random() * 3000); w.rss_mb = Math.round(w.rss_mb * (0.98 + Math.random() * 0.04)); });
      return st;
    }
    if (path === "/search") {
      const all = (await fx("consts")) || [];
      const q = (p.q || "").toLowerCase(); const lim = +(p.limit || 50);
      let res = all.filter(c => !q || c.name.toLowerCase().includes(q));
      if (p.kind) res = res.filter(c => c.kind === p.kind || c.role === p.kind);
      if (p.in_view === "1" || p.in_view === "true") res = res.filter(c => c.view !== null);
      if (p.in_view === "0" || p.in_view === "false") res = res.filter(c => c.view === null);
      if (p.module) res = res.filter(c => (c.module || "").startsWith(p.module));
      res.sort((a, b) => {
        const ap = a.name.toLowerCase().startsWith(q) || a.name.toLowerCase().split(".").pop().startsWith(q);
        const bp = b.name.toLowerCase().startsWith(q) || b.name.toLowerCase().split(".").pop().startsWith(q);
        return (bp - ap) || a.name.length - b.name.length || a.name.localeCompare(b.name);
      });
      return { results: res.slice(0, lim), total: res.length, took_ms: 3 + Math.random() * 20 };
    }
    if ((m = path.match(/^\/row\/(\d+)$/))) {
      const r = await fx("row-" + m[1]);
      return r ? Object.assign({ ds: p.ds || "v6b" }, r) : notFound(`row ${m[1]} is not in the mock fixtures (rows ${MOCK_ROWS.join(", ")})`);
    }
    if ((m = path.match(/^\/const\/(\d+)$/))) {
      const c = +m[1];
      const f = await fx("const-" + c); if (f) return f;
      const all = (await fx("consts")) || []; const e = all.find(x => x.c === c);
      if (!e) return notFound(`constant ${c} not in mock fixtures`);
      return { c, name: e.name, kind: e.kind, role: e.role, module: e.module, zone: "ambient", statement: { text: "", spans: [] }, row: e.row, view_universe: 1000 + (c % 5000), segs: [0, 12, 30] };
    }
    if ((m = path.match(/^\/view\/(\d+)$/))) return mockView(+m[1]);
    if (path === "/view") { if (p.row === undefined) return { __status: 400, error: "row= required" }; return mockView(+p.row); }
    if (path === "/assemble") return mockAssemble(p);
    if (path === "/noise") {
      const v = await mockView(+p.row || 0); const n = v && v.proof ? v.proof.ids.length : 64;
      return mockNoise(p, n);
    }
    if (path === "/draws/datasets") return { datasets: ((await fx("draws")) || {}).datasets || [] };
    if (path === "/draws/targets") {
      const d = (await fx("draws")) || {}; const per = (d.targets || {})[p.dataset];
      if (!per) return notFound(`dataset ${p.dataset} not in mock fixtures`);
      const q = (p.q || "").toLowerCase();
      const all = Object.values(per).map(t => ({ target: t.target, row: t.row, c: t.c, n: t.draws.length, accepted: t.draws.filter(x => x.verdict === "accepted").length, pass_at: t.pass_at }));
      const f = all.filter(t => !q || t.target.toLowerCase().includes(q));
      const off = +(p.offset || 0), lim = +(p.limit || 100);
      return { dataset: p.dataset, total: f.length, offset: off, targets: f.slice(off, off + lim) };
    }
    if (path === "/draws") {
      const d = (await fx("draws")) || {}; const per = (d.targets || {})[p.dataset];
      if (!per) return notFound(`dataset ${p.dataset} not in mock fixtures`);
      const t = per[p.target]; if (!t) return notFound(`target ${p.target} has no draws in ${p.dataset}`);
      const lim = +(p.limit || 1000);
      return Object.assign({}, t, { draws: t.draws.slice(0, lim), n: t.draws.length, accepted: t.draws.filter(x => x.verdict === "accepted").length });
    }
    if (path === "/verify" && method === "POST") {
      if (body.row === undefined || body.row === null || body.row === "") return { __status: 400, error: "row is required" };
      const res = mockVerify(body);
      if (body.mode === "kernel") { const id = "j" + Date.now().toString(36); jobs.set(id, { polls: 0, res }); return { job: id, state: "queued", position: 1 }; }
      return res;
    }
    if ((m = path.match(/^\/verify\/jobs\/(.+)$/))) {
      const j = jobs.get(m[1]); if (!j) return notFound("no such job");
      j.polls++;
      if (j.polls < 3) return { job: m[1], state: j.polls < 2 ? "queued" : "running", position: j.polls < 2 ? 1 : 0 };
      jobs.delete(m[1]);
      return Object.assign({ job: m[1], state: "done" }, await j.res);
    }
    return notFound(`mock: no handler for ${method} ${path}`);
  }

  SX.api = api;
})(window.SX);
