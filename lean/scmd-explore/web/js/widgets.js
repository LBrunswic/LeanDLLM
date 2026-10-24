/* SCMD Explorer — reusable widgets. */
"use strict";
(function (SX) {
  const { h, fmt } = SX;
  const w = {};

  /* ---------------- cards & states ---------------- */
  w.card = function (title, body, opts) {
    opts = opts || {};
    const head = title === null ? null : h("div.card-h", typeof title === "string" ? h("h2", title) : title,
      opts.count !== undefined ? h("span.muted.small", opts.count) : null,
      opts.tools ? h("div.tools", opts.tools) : null);
    return h("section.card" + (opts.cls ? "." + opts.cls : ""), { id: opts.id || null }, head, h("div.card-b" + (opts.flush ? ".flush" : ""), body));
  };
  w.loading = (msg) => h("div.loading", h("span.spinner"), msg || "Loading…");
  w.skeleton = (n) => h("div", Array.from({ length: n || 4 }, (_, i) => h("div.skel", { style: `width:${60 + ((i * 37) % 40)}%` })));
  w.errorBox = function (err, retry) {
    const status = err && err.status ? `HTTP ${err.status}` : (err && err.status === 0 ? "network" : "");
    return h("div.err-box", { role: "alert" },
      h("div.msg", h("b", "Request failed" + (status ? " (" + status + ")" : "")), h("pre", String((err && err.message) || err))),
      retry ? h("button.btn", { onclick: retry }, "Retry") : null);
  };
  w.empty = (msg) => h("div.empty", msg);
  w.note = (msg, tone) => h("div.note" + (tone ? "." + tone : ""), msg);
  /** run an async loader into a container with loading / error / retry */
  w.load = async function (container, loader, render) {
    const run = async () => {
      SX.replace(container, w.loading());
      try { const d = await loader(); SX.clear(container); const out = render(d); if (out) SX.append(container, [out]); }
      catch (e) { console.warn(e); SX.replace(container, w.errorBox(e, run)); }
    };
    return run();
  };

  /* ---------------- badges & chips ---------------- */
  w.badge = (text, tone, opts) => h("span.badge" + (tone ? "." + tone : "") + (opts && opts.big ? ".big" : ""), { "data-tip": opts && opts.tip || null }, opts && opts.dot ? h("span.dot") : null, text);
  w.verdictTone = function (v) {
    v = String(v || "").toLowerCase();
    if (v === "accepted" || v === "ok" || v === "pass" || v === "closed" || v === "ready" || v === "idle" || v === "true") return "ok";
    if (v.startsWith("refused")) return "warn";
    if (v === "rejected" || v === "error" || v === "failed" || v === "fail" || v === "dead" || v === "refuted" || v === "false") return "bad";
    if (v === "busy" || v === "running" || v === "evidenced" || v === "queued") return "info";
    if (v === "open" || v === "not_written" || v === "pending") return "warn";
    return null;
  };
  w.verdict = (v, big) => w.badge(v || "—", w.verdictTone(v), { big, dot: true });
  const ROLE_HUE = { premise: 150, theorem: 150, definition: 220, def: 220, instance: 35, class: 290, inductive: 190, constructor: 175, ctor: 175, projection: 255, proj: 255, axiom: 0, target: 340, other: 210 };
  w.roleColor = function (role) {
    const hh = role in ROLE_HUE ? ROLE_HUE[role] : SX.hue("r:" + role);
    return SX.isDark() ? `hsl(${hh} 60% 62%)` : `hsl(${hh} 60% 42%)`;
  };
  /** item: number | {c,name,kind,role,...}. opts: {cls, label, extra, href, noLink, tip} */
  w.constChip = function (item, opts) {
    opts = opts || {};
    if (typeof item === "number" || typeof item === "string") item = { c: +item };
    if (item.c !== undefined && item.c !== null) SX.consts.prime(Object.assign({ partial: true }, item));
    const known = (item.c !== undefined && SX.consts.peek(item.c)) || {};
    const name = item.name || known.name;
    const role = item.role || known.role;
    const label = opts.label || name || ("#" + item.c);
    const el = h(opts.noLink ? "span" : "a", {
      class: "chip" + (opts.cls ? " " + opts.cls : "") + (name ? "" : " unresolved"),
      href: opts.noLink ? null : (opts.href || (item.c !== undefined && item.c !== null ? "#/const/" + item.c : null)),
      "data-c": item.c !== undefined && item.c !== null ? item.c : null, "data-name": name || null,
      "data-kind": item.kind || known.kind || null, "data-role": role || null, "data-tip": opts.tip || null,
    }, h("span.stripe", { style: role ? `background:${w.roleColor(role)}` : null }), h("span", label), opts.extra ? h("span.n", opts.extra) : null);
    return el;
  };
  /** group items by key, ordered by `order` then by count */
  w.chipGroups = function (items, key, opts) {
    opts = opts || {};
    const groups = new Map();
    (items || []).forEach(it => { const k = (typeof key === "function" ? key(it) : it[key]) || "—"; if (!groups.has(k)) groups.set(k, []); groups.get(k).push(it); });
    const order = opts.order || [];
    const ks = Array.from(groups.keys()).sort((a, b) => {
      const ia = order.indexOf(a), ib = order.indexOf(b);
      if (ia >= 0 || ib >= 0) return (ia < 0 ? 99 : ia) - (ib < 0 ? 99 : ib);
      return groups.get(b).length - groups.get(a).length || String(a).localeCompare(String(b));
    });
    if (!ks.length) return w.empty(opts.empty || "None");
    return h("div", ks.map(k => h("div.role-group", h("div.rg-h", h("span", { style: `color:${w.roleColor(k)}` }, "■ "), h("span", k), h("span.count", groups.get(k).length)),
      capped(groups.get(k), opts.cap || 48, it => (opts.chip || w.constChip)(it)))));
  };

  /** a chip list showing the first `cap` items and a "+N more" button for the rest */
  function capped(items, cap, mk) {
    const box = h("div.chips", items.slice(0, cap).map(mk));
    if (items.length > cap) {
      const more = h("button.chip", { type: "button", style: "font-family:var(--font-ui)" }, `+${items.length - cap} more`);
      more.onclick = () => { more.replaceWith(...items.slice(cap).map(mk)); };
      box.appendChild(more);
    }
    return box;
  }
  w.capped = capped;

  /* ---------------- text with spans ---------------- */
  /** A statement with release spans [{s,e,kind,c,name}] (code points). Leaf text links to the
   *  innermost span carrying a constant; hovering highlights the innermost `node` span. */
  w.spanned = function (text, spans, opts) {
    opts = opts || {};
    const pre = h("pre.code.pad" + (opts.wrap === false ? "" : ".wrap") + (opts.cls ? "." + opts.cls : ""));
    const lines = SX.segmentLines(text || "", (spans || []).map((s, i) => Object.assign({ i }, s)));
    lines.forEach((ln, li) => {
      if (li) pre.appendChild(document.createTextNode("\n"));
      ln.segs.forEach(seg => {
        if (!seg.covers.length) { pre.appendChild(document.createTextNode(seg.text)); return; }
        const byLen = seg.covers.slice().sort((a, b) => (a.e - a.s) - (b.e - b.s));
        const withC = byLen.find(s => s.c !== null && s.c !== undefined);
        const node = byLen.find(s => s.kind === "node") || byLen[byLen.length - 1];
        const kinds = Array.from(new Set(seg.covers.map(s => "k-" + String(s.kind).replace(/[^a-zA-Z0-9_-]/g, ""))));
        const el = h(withC ? "a" : "span", {
          class: "sp " + kinds.join(" ") + (withC ? " has-c" : ""),
          href: withC ? "#/const/" + withC.c : null,
          "data-c": withC ? withC.c : null, "data-name": withC ? withC.name : null,
          "data-tip": withC ? withC.kind : (byLen[0].kind === "bvar" || byLen[0].kind === "fvar" ? "bound variable" : null),
          "data-ns": node ? node.s : null, "data-ne": node ? node.e : null,
        }, seg.text);
        el.dataset.s = seg.s; el.dataset.e = seg.e;
        if (withC) SX.consts.prime({ c: withC.c, name: withC.name, partial: true });
        pre.appendChild(el);
      });
    });
    pre.addEventListener("mouseover", ev => {
      const t = ev.target.closest(".sp"); if (!t || t.dataset.ns === undefined) return;
      const ns = +t.dataset.ns, ne = +t.dataset.ne;
      pre.querySelectorAll(".sp.node-hl").forEach(e => e.classList.remove("node-hl"));
      pre.querySelectorAll(".sp").forEach(e => { if (+e.dataset.s >= ns && +e.dataset.e <= ne) e.classList.add("node-hl"); });
    });
    pre.addEventListener("mouseleave", () => pre.querySelectorAll(".sp.node-hl").forEach(e => e.classList.remove("node-hl")));
    return pre;
  };

  /** Code with line numbers and range highlights. ranges: [{s,e,cls,tip,c,name}] in code points.
   *  opts: {wrap, cls, window:{from,to} (line numbers, 1-based, inclusive) with folds, lineClass(n),
   *  focusLine, startLine, maxHeight} */
  w.codeLines = function (text, ranges, opts) {
    opts = opts || {};
    const box = h("div.code" + (opts.wrap ? ".wrap" : "") + (opts.cls ? "." + opts.cls : ""), { style: opts.maxHeight ? `max-height:${opts.maxHeight}` : null });
    const lines = SX.segmentLines(text || "", ranges || []);
    const body = h("div.lines");
    box.appendChild(body);
    const start = opts.startLine || 1;
    const renderLine = (ln) => {
      const t = h("span.t");
      ln.segs.forEach(seg => {
        if (!seg.covers.length) { t.appendChild(document.createTextNode(seg.text)); return; }
        const cls = seg.covers.map(r => r.cls).filter(Boolean).join(" ");
        const withC = seg.covers.find(r => r.c !== undefined && r.c !== null);
        const tipr = seg.covers.find(r => r.tip);
        t.appendChild(h(withC ? "a" : "span", { class: cls, href: withC ? "#/const/" + withC.c : null, "data-c": withC ? withC.c : null, "data-name": withC ? withC.name : null, "data-tip": tipr ? tipr.tip : null }, seg.text));
      });
      if (!ln.segs.length) t.appendChild(document.createTextNode(" "));
      const n = ln.n + start - 1;
      return h("div.ln" + (opts.lineClass ? opts.lineClass(n) : "") + (opts.focusLine === n ? ".focus" : ""), { "data-line": n }, h("span.g", n), t);
    };
    if (opts.window) {
      const { from, to } = opts.window;
      const addFold = (a, b, where) => {
        if (b < a) return;
        const f = h("div.fold", `⋯ ${b - a + 1} line${b > a ? "s" : ""} ${where} (click to expand)`);
        f.onclick = () => { const frag = document.createDocumentFragment(); lines.slice(a - 1, b).forEach(l => frag.appendChild(renderLine(l))); f.replaceWith(frag); };
        body.appendChild(f);
      };
      addFold(1, from - 1, "above");
      lines.slice(from - 1, to).forEach(l => body.appendChild(renderLine(l)));
      addFold(to + 1, lines.length, "below");
    } else lines.forEach(l => body.appendChild(renderLine(l)));
    box.scrollToLine = (n) => { const el = box.querySelector(`.ln[data-line="${n}"]`); if (el) box.scrollTop = el.offsetTop - box.clientHeight / 3; };
    return box;
  };

  /* ---------------- key/value, json ---------------- */
  w.kv = function (obj, opts) {
    opts = opts || {};
    const entries = Array.isArray(obj) ? obj : Object.entries(obj || {});
    if (!entries.length) return w.empty(opts.empty || "—");
    return h("div.kv", entries.map(([k, v]) => [h("div.k", k), h("div.v" + (opts.mono ? ".mono" : ""), v instanceof Node ? v : w.val(v))]));
  };
  w.val = function (v) {
    if (v === null || v === undefined) return h("span.muted", "—");
    if (typeof v === "boolean") return w.badge(String(v), v ? "ok" : null);
    if (typeof v === "number") return fmt.num(v);
    if (Array.isArray(v)) return v.length <= 12 && v.every(x => typeof x !== "object") ? h("code", JSON.stringify(v)) : w.jsonTree(v, 0);
    if (typeof v === "object") return w.jsonTree(v, 0);
    return String(v);
  };
  w.jsonTree = function (v, depth, key) {
    depth = depth || 0;
    const keyEl = key !== undefined ? [h("span.key", JSON.stringify(key)), ": "] : null;
    const scalar = (x) => {
      if (x === null) return h("span.nul", "null");
      if (typeof x === "string") return h("span.str", JSON.stringify(x));
      if (typeof x === "number") return h("span.num", String(x));
      if (typeof x === "boolean") return h("span.bool", String(x));
      return h("span", String(x));
    };
    if (v === null || typeof v !== "object") return h("div.jt" + (depth ? ".line" : ""), keyEl, scalar(v));
    const isArr = Array.isArray(v);
    const ents = isArr ? v.map((x, i) => [i, x]) : Object.entries(v);
    if (isArr && v.length && v.every(x => x === null || typeof x !== "object") && JSON.stringify(v).length < 160)
      return h("div.jt" + (depth ? ".line" : ""), keyEl, h("span.num", JSON.stringify(v)));
    const d = h("details", { open: depth < 1 && ents.length <= 40 });
    d.appendChild(h("summary", keyEl, h("span.muted", isArr ? `[${v.length}]` : `{${ents.length}}`)));
    let rendered = false;
    const fill = () => {
      if (rendered) return; rendered = true;
      const shown = ents.slice(0, 500);
      shown.forEach(([k, x]) => d.appendChild(w.jsonTree(x, depth + 1, isArr ? undefined : k)));
      if (ents.length > 500) d.appendChild(h("div.line.muted", `… ${ents.length - 500} more`));
    };
    if (d.open) fill(); else d.addEventListener("toggle", fill, { once: true });
    return depth ? h("div", { style: "margin-left:0" }, d) : h("div.jt", d);
  };

  /* ---------------- tables ---------------- */
  /** cols: [{key,label,render(row)->node|str, sort(row)->val, num, cls}] */
  w.table = function (cols, rows, opts) {
    opts = opts || {};
    let sortKey = opts.sortKey || null, sortDir = opts.sortDir || 1;
    const wrap = h("div.tbl-wrap", { style: opts.maxHeight ? `max-height:${opts.maxHeight}` : null });
    const draw = () => {
      let rs = rows.slice();
      if (sortKey) {
        const col = cols.find(c => c.key === sortKey);
        const f = col.sort || (r => r[col.key]);
        rs.sort((a, b) => { const x = f(a), y = f(b); return (x === y ? 0 : x === null || x === undefined ? 1 : y === null || y === undefined ? -1 : x < y ? -1 : 1) * sortDir; });
      }
      const thead = h("thead", h("tr", cols.map(c => {
        const th = h("th" + (c.num ? ".num" : "") + (opts.sortable !== false && c.sortable !== false ? ".sortable" : ""), c.label === undefined ? c.key : c.label,
          sortKey === c.key ? h("span.arrow", sortDir > 0 ? " ▲" : " ▼") : null);
        if (opts.sortable !== false && c.sortable !== false) th.onclick = () => { if (sortKey === c.key) sortDir = -sortDir; else { sortKey = c.key; sortDir = 1; } draw(); };
        return th;
      })));
      const tbody = h("tbody");
      if (!rs.length) tbody.appendChild(h("tr", h("td", { colspan: cols.length }, w.empty(opts.empty || "No rows"))));
      rs.forEach((r, i) => {
        const tr = h("tr" + (opts.onRow ? ".clickable" : ""), { class: opts.rowClass ? opts.rowClass(r) : null });
        cols.forEach(c => {
          const v = c.render ? c.render(r, i) : r[c.key];
          tr.appendChild(h("td" + (c.num ? ".num" : "") + (c.cls ? "." + c.cls : ""), v instanceof Node || Array.isArray(v) ? v : (v === null || v === undefined ? h("span.muted", "—") : String(typeof v === "number" ? fmt.num(v) : v))));
        });
        if (opts.onRow) tr.addEventListener("click", ev => { if (ev.target.closest("a,button,input,summary")) return; opts.onRow(r, tr, ev); });
        tbody.appendChild(tr);
      });
      SX.replace(wrap, h("table.tbl", thead, tbody));
    };
    draw();
    wrap.redraw = (newRows) => { if (newRows) rows = newRows; draw(); };
    return wrap;
  };

  /* ---------------- tabs, segmented ---------------- */
  /** defs: [{id,label,count,render:()=>node}] — renders lazily, keeps the panel */
  w.tabs = function (defs, initial, onChange) {
    const bar = h("div.tabs", { role: "tablist" });
    const panel = h("div.tab-panel");
    const cache = new Map();
    let cur = null;
    const show = (id) => {
      cur = id;
      SX.$$("button", bar).forEach(b => b.classList.toggle("on", b.dataset.id === id));
      const d = defs.find(x => x.id === id) || defs[0];
      if (!cache.has(d.id)) cache.set(d.id, d.render());
      SX.replace(panel, cache.get(d.id));
      if (onChange) onChange(id);
    };
    defs.forEach(d => bar.appendChild(h("button", { "data-id": d.id, role: "tab", onclick: () => show(d.id) }, d.label, d.count !== undefined ? h("span.count", d.count) : null)));
    const el = h("div", bar, panel);
    show(initial && defs.some(d => d.id === initial) ? initial : defs[0].id);
    el.show = show; el.current = () => cur;
    return el;
  };
  w.segCtl = function (options, value, onChange) {
    const el = h("div.seg", { role: "group" });
    const set = (v) => { value = v; SX.$$("button", el).forEach(b => b.classList.toggle("on", b.dataset.v === String(v))); };
    options.forEach(o => {
      const [v, label, tip] = Array.isArray(o) ? o : [o, o];
      el.appendChild(h("button", { type: "button", "data-v": v, "data-tip": tip || null, onclick: () => { set(v); onChange(v); } }, label));
    });
    set(value);
    el.set = set; el.get = () => value;
    return el;
  };

  /* ---------------- stats ---------------- */
  w.stat = (label, value, sub, tone) => h("div.stat" + (tone ? "." + tone : ""), h("div.l", label), h("div.v", value), sub ? h("div.s", sub) : null);
  w.progress = (frac, tone) => h("div.progress" + (tone ? "." + tone : ""), h("i", { style: `width:${Math.max(0, Math.min(1, frac || 0)) * 100}%` }));
  w.minibar = (frac) => h("span.minibar", h("i", { style: `width:${Math.max(0, Math.min(1, frac || 0)) * 100}%` }));
  w.copyBtn = (getText, label) => h("button.btn.small.ghost", { type: "button", "data-tip": "Copy to clipboard", onclick: () => SX.copy(typeof getText === "function" ? getText() : getText) }, label || "Copy");

  /* ---------------- heat strips (canvas) ---------------- */
  /** arr: 1D or 2D numeric. opts: {color(v,i,j)->css, cell, rowH, title, onHover(i,j,v)} */
  w.heat = function (arr, opts) {
    opts = opts || {};
    const is2 = Array.isArray(arr) && arr.length && Array.isArray(arr[0]);
    const rows = is2 ? arr : [arr || []];
    const nR = rows.length, nC = Math.max(1, ...rows.map(r => r.length));
    const rowH = opts.rowH || (is2 ? Math.max(2, Math.min(8, Math.floor(160 / nR))) : 16);
    const cv = h("canvas.strip");
    cv.width = nC; cv.height = nR;
    cv.style.height = Math.max(rowH * nR, is2 ? 20 : 16) + "px";
    const ctx = cv.getContext("2d");
    const col = opts.color || w.idColor;
    const img = ctx.createImageData(nC, nR);
    const probe = document.createElement("canvas").getContext("2d");
    const rgbCache = new Map();
    const toRgb = (css) => {
      let v = rgbCache.get(css); if (v) return v;
      probe.fillStyle = "#000"; probe.fillStyle = css; probe.fillRect(0, 0, 1, 1);
      const d = probe.getImageData(0, 0, 1, 1).data; v = [d[0], d[1], d[2], d[3]]; rgbCache.set(css, v); return v;
    };
    for (let i = 0; i < nR; i++) for (let j = 0; j < nC; j++) {
      const v = rows[i][j];
      const c = v === undefined ? [0, 0, 0, 0] : toRgb(col(v, j, i));
      const o = 4 * (i * nC + j); img.data[o] = c[0]; img.data[o + 1] = c[1]; img.data[o + 2] = c[2]; img.data[o + 3] = c[3];
    }
    ctx.putImageData(img, 0, 0);
    cv.addEventListener("mousemove", ev => {
      const r = cv.getBoundingClientRect();
      const j = Math.floor((ev.clientX - r.left) / r.width * nC), i = Math.floor((ev.clientY - r.top) / r.height * nR);
      if (j < 0 || j >= nC || i < 0 || i >= nR) return;
      const v = rows[i][j];
      const label = opts.label ? opts.label(v, j, i) : `${is2 ? `[${i}, ${j}]` : `[${j}]`} = ${v}`;
      SX.tipShow(cv, h("div.mono", label), ev);
      if (opts.onHover) opts.onHover(j, i, v);
    });
    cv.addEventListener("mouseleave", () => { SX.tipHide(); if (opts.onHover) opts.onHover(-1, -1, null); });
    return cv;
  };
  /** colour for a token id: pad / mask / special / hole / ordinary (hashed) */
  w.idColor = function (v) {
    const d = SX.isDark();
    if (v === 0) return d ? "#1d222c" : "#eceef2";
    if (v === 1) return d ? "#f0a742" : "#c26a00";
    if (v === -1) return d ? "#b593ff" : "#6b3fb8";
    if (v > 1 && v < 9) return d ? "#7c8cff" : "#3d5afe";
    const hh = SX.hue(v);
    return d ? `hsl(${hh} 35% 45%)` : `hsl(${hh} 45% 70%)`;
  };
  w.bitColor = function (v) { const d = SX.isDark(); return v ? (d ? "#7c8cff" : "#3d5afe") : (d ? "#1d222c" : "#eceef2"); };
  w.heatLegend = () => h("div.legend",
    [["pad (0)", w.idColor(0)], ["mask (1)", w.idColor(1)], ["special 2–8", w.idColor(3)], ["hole (−1)", w.idColor(-1)], ["token (hashed)", w.idColor(1234)]].map(([l, c]) => h("span", h("span.sw", { style: `background:${c}` }), l)));

  /* ---------------- diff ---------------- */
  function lcsDiff(a, b, eq) {
    const n = a.length, m = b.length;
    if (n * m > 4e6) return null;
    const dp = Array.from({ length: n + 1 }, () => new Uint32Array(m + 1));
    for (let i = n - 1; i >= 0; i--) for (let j = m - 1; j >= 0; j--) dp[i][j] = eq(a[i], b[j]) ? dp[i + 1][j + 1] + 1 : Math.max(dp[i + 1][j], dp[i][j + 1]);
    const out = []; let i = 0, j = 0;
    while (i < n && j < m) {
      if (eq(a[i], b[j])) { out.push(["=", a[i], b[j]]); i++; j++; }
      else if (dp[i + 1][j] >= dp[i][j + 1]) { out.push(["-", a[i]]); i++; }
      else { out.push(["+", b[j]]); j++; }
    }
    while (i < n) out.push(["-", a[i++]]);
    while (j < m) out.push(["+", b[j++]]);
    return out;
  }
  w.lcsDiff = lcsDiff;
  /** line diff of `from` (gold) → `to` (draw), with char-level marks inside paired changed lines */
  w.diff = function (from, to, opts) {
    opts = opts || {};
    const A = String(from || "").split("\n"), B = String(to || "").split("\n");
    const ops = lcsDiff(A, B, (x, y) => x.trimEnd() === y.trimEnd()) || [].concat(A.map(x => ["-", x]), B.map(x => ["+", x]));
    const box = h("div.code.diff" + (opts.wrap ? ".wrap" : ""), { style: opts.maxHeight ? `max-height:${opts.maxHeight}` : null });
    const body = h("div.lines"); box.appendChild(body);
    let na = 0, nb = 0, adds = 0, dels = 0;
    const charMarks = (x, y, tag) => {
      const ca = Array.from(x), cb = Array.from(y);
      const cd = lcsDiff(ca, cb, (p, q) => p === q);
      if (!cd) return [document.createTextNode(tag === "del" ? x : y)];
      const out = []; let buf = "", inMark = false;
      const flush = (mark) => { if (!buf) return; out.push(mark ? h(tag, buf) : document.createTextNode(buf)); buf = ""; };
      cd.forEach(([op, p, q]) => {
        if (op === "=") { if (inMark) { flush(true); inMark = false; } buf += tag === "del" ? p : q; }
        else if ((op === "-" && tag === "del") || (op === "+" && tag === "ins")) { if (!inMark) { flush(false); inMark = true; } buf += p; }
      });
      flush(inMark);
      return out;
    };
    for (let k = 0; k < ops.length; k++) {
      const [op, x] = ops[k];
      if (op === "=") { na++; nb++; body.appendChild(h("div.ln", h("span.g", nb), h("span.t", x || " "))); continue; }
      // pair a run of - with the following run of +
      const dl = [], al = [];
      while (k < ops.length && ops[k][0] === "-") dl.push(ops[k++][1]);
      while (k < ops.length && ops[k][0] === "+") al.push(ops[k++][1]);
      k--;
      dl.forEach((l, i) => { na++; dels++; body.appendChild(h("div.ln.del", h("span.g", "·"), h("span.t", i < al.length ? charMarks(l, al[i], "del") : (l || " ")))); });
      al.forEach((l, i) => { nb++; adds++; body.appendChild(h("div.ln.add", h("span.g", nb), h("span.t", i < dl.length ? charMarks(dl[i], l, "ins") : (l || " ")))); });
    }
    box.stats = { adds, dels };
    return box;
  };

  /* ---------------- misc ---------------- */
  /** pagination footer */
  w.pager = function (offset, limit, total, onGo) {
    const end = Math.min(total, offset + limit);
    return h("div.pager", h("span", total ? `${fmt.num(offset + 1)}–${fmt.num(end)} of ${fmt.num(total)}` : "0 results"), h("span.grow"),
      h("button.btn.small", { disabled: offset <= 0, onclick: () => onGo(Math.max(0, offset - limit)) }, "‹ Prev"),
      h("button.btn.small", { disabled: end >= total, onclick: () => onGo(offset + limit) }, "Next ›"));
  };
  /** a "jump to" input */
  w.jump = function (label, value, onGo, opts) {
    const inp = h("input.mono", { type: "number", min: 0, value: value === null || value === undefined ? "" : value, placeholder: label, style: opts && opts.width ? `width:${opts.width}` : null });
    inp.addEventListener("keydown", ev => { if (ev.key === "Enter" && inp.value !== "") onGo(+inp.value); });
    return h("label.field", label, h("div.row-flex", inp, h("button.btn.small", { type: "button", onclick: () => inp.value !== "" && onGo(+inp.value) }, "Go")));
  };
  /** fields that are not explicitly rendered by a page, shown as a JSON tree */
  w.extras = function (obj, known) {
    const rest = {}; Object.keys(obj || {}).forEach(k => { if (!known.includes(k)) rest[k] = obj[k]; });
    if (!Object.keys(rest).length) return null;
    return h("details.more.mt", h("summary", `Other fields (${Object.keys(rest).length})`), w.jsonTree(rest, 0));
  };

  SX.w = w;
})(window.SX);
