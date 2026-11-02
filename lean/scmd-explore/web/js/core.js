/* SCMD Explorer — core: DOM builder, text offsets (code points), colours, storage, router,
   tooltip, toasts. Classic script; everything hangs off window.SX. */
"use strict";
window.SX = window.SX || {};
(function (SX) {

  /* ---------------- DOM ---------------- */
  /** h('div.card#id', {attrs}, ...children). attrs: class, style (str|obj), on<Event>, dataset via
   *  data-*, any other attribute. Children: string | Node | array | null/false. */
  function h(sel, attrs, ...kids) {
    let tag = "div", id = null, cls = [];
    const m = String(sel).match(/^([a-zA-Z0-9-]*)((?:[.#][^.#]+)*)$/);
    if (m) {
      if (m[1]) tag = m[1];
      (m[2].match(/[.#][^.#]+/g) || []).forEach(p => p[0] === "#" ? (id = p.slice(1)) : cls.push(p.slice(1)));
    } else tag = sel;
    const el = document.createElement(tag);
    if (id) el.id = id;
    if (cls.length) el.className = cls.join(" ");
    if (attrs !== null && attrs !== undefined && (typeof attrs !== "object" || attrs instanceof Node || Array.isArray(attrs))) { kids.unshift(attrs); attrs = null; }
    if (attrs) {
      for (const [k, v] of Object.entries(attrs)) {
        if (v === null || v === undefined || v === false) continue;
        if (k === "class") el.className = (el.className ? el.className + " " : "") + v;
        else if (k === "style") { if (typeof v === "string") el.style.cssText = v; else Object.assign(el.style, v); }
        else if (k.startsWith("on") && typeof v === "function") el.addEventListener(k.slice(2).toLowerCase(), v);
        else if (k === "html") el.innerHTML = v;
        else if (k === "text") el.textContent = v;
        else if (k === "value") el.value = v;
        else if (k === "checked" || k === "disabled" || k === "selected" || k === "hidden" || k === "open") el[k] = !!v;
        else el.setAttribute(k, v === true ? "" : v);
      }
    }
    append(el, kids);
    return el;
  }
  function append(el, kids) {
    for (const k of kids) {
      if (k === null || k === undefined || k === false) continue;
      if (Array.isArray(k)) append(el, k);
      else if (k instanceof Node) el.appendChild(k);
      else el.appendChild(document.createTextNode(String(k)));
    }
    return el;
  }
  function clear(el) { while (el.firstChild) el.removeChild(el.firstChild); return el; }
  function replace(el, ...kids) { clear(el); append(el, kids); return el; }
  const $ = (s, r) => (r || document).querySelector(s);
  const $$ = (s, r) => Array.from((r || document).querySelectorAll(s));

  /* ---------------- text: code points ----------------
     The release and the API give every offset in CODE POINTS (Python/Lean convention); JS strings
     are UTF-16. Everything that slices text by an API offset goes through cps(). */
  const cpCache = new Map();
  function cps(text) {
    text = text == null ? "" : String(text);
    let a = cpCache.get(text);
    if (!a) {
      a = Array.from(text);
      if (cpCache.size > 200) cpCache.clear();
      cpCache.set(text, a);
    }
    return a;
  }
  function cpSlice(text, s, e) { return cps(text).slice(s, e).join(""); }
  /** code-point offset of (line 1-based, col 0-based code points) */
  function lineColToCp(text, line, col) {
    const a = cps(text); let l = 1, i = 0;
    while (i < a.length && l < line) { if (a[i] === "\n") l++; i++; }
    if (l < line) return a.length;
    let c = 0; while (i < a.length && c < col && a[i] !== "\n") { i++; c++; }
    return i;
  }
  function cpToLineCol(text, cp) {
    const a = cps(text); let line = 1, col = 0;
    for (let i = 0; i < Math.min(cp, a.length); i++) { if (a[i] === "\n") { line++; col = 0; } else col++; }
    return { line, col };
  }
  /** UTF-16 index of a code-point offset (for textarea selection). */
  function cpToU16(text, cp) { let n = 0; const a = cps(text); for (let i = 0; i < Math.min(cp, a.length); i++) n += a[i].length; return n; }
  function u16ToCp(text, u) { let n = 0, i = 0; const a = cps(text); while (i < a.length && n < u) { n += a[i].length; i++; } return i; }

  /** Split [0,len) into segments at every range boundary and newline. ranges: [{s,e,...}] in code
   *  points. Returns lines: [{n, s, e, segs:[{s,e,text,covers:[range]}]}] */
  function segmentLines(text, ranges) {
    const a = cps(text), len = a.length;
    const rs = (ranges || []).filter(r => r && r.e > r.s && r.s < len).map(r => Object.assign({}, r, { s: Math.max(0, r.s), e: Math.min(len, r.e) }));
    const cuts = new Set([0, len]);
    rs.forEach(r => { cuts.add(r.s); cuts.add(r.e); });
    for (let i = 0; i < len; i++) if (a[i] === "\n") { cuts.add(i); cuts.add(i + 1); }
    const pts = Array.from(cuts).sort((x, y) => x - y);
    // sweep: ranges sorted by start; active set
    const bySt = rs.slice().sort((x, y) => x.s - y.s || y.e - x.e);
    let ri = 0; let active = [];
    const lines = []; let cur = { n: 1, s: 0, e: 0, segs: [] };
    for (let k = 0; k < pts.length - 1; k++) {
      const s = pts[k], e = pts[k + 1];
      if (s === e) continue;
      while (ri < bySt.length && bySt[ri].s <= s) { active.push(bySt[ri]); ri++; }
      active = active.filter(r => r.e > s);
      const t = a.slice(s, e).join("");
      if (t === "\n") { cur.e = s; lines.push(cur); cur = { n: cur.n + 1, s: e, e: e, segs: [] }; continue; }
      cur.segs.push({ s, e, text: t, covers: active.filter(r => r.s <= s && r.e >= e) });
    }
    cur.e = len; lines.push(cur);
    return lines;
  }

  /* ---------------- formatting ---------------- */
  const fmt = {
    num(x, d) { if (x === null || x === undefined || x === "") return "—"; if (typeof x !== "number") return String(x); return d !== undefined ? x.toFixed(d) : x.toLocaleString("en-US"); },
    pct(x, d = 1) { return x === null || x === undefined ? "—" : (100 * x).toFixed(d) + "%"; },
    ms(x) { if (x === null || x === undefined) return "—"; if (x < 1) return x.toFixed(2) + " ms"; if (x < 1000) return Math.round(x) + " ms"; if (x < 60000) return (x / 1000).toFixed(2) + " s"; return (x / 60000).toFixed(1) + " min"; },
    mb(x) { if (x === null || x === undefined) return "—"; return x >= 1024 ? (x / 1024).toFixed(2) + " GB" : Math.round(x) + " MB"; },
    time(ts) { const d = new Date(ts); return d.toLocaleString(undefined, { month: "short", day: "numeric", hour: "2-digit", minute: "2-digit", second: "2-digit" }); },
    ago(ts) { const s = (Date.now() - ts) / 1000; if (s < 60) return Math.round(s) + "s ago"; if (s < 3600) return Math.round(s / 60) + "m ago"; if (s < 86400) return Math.round(s / 3600) + "h ago"; return Math.round(s / 86400) + "d ago"; },
    trunc(s, n) { s = String(s == null ? "" : s); return s.length > n ? s.slice(0, n - 1) + "…" : s; },
  };

  /* ---------------- colours ---------------- */
  function hashInt(x) {
    let hsh = 2166136261 >>> 0; const s = String(x);
    for (let i = 0; i < s.length; i++) { hsh ^= s.charCodeAt(i); hsh = Math.imul(hsh, 16777619) >>> 0; }
    hsh ^= hsh >>> 13; hsh = Math.imul(hsh, 0x5bd1e995) >>> 0; hsh ^= hsh >>> 15;
    return hsh >>> 0;
  }
  function hue(x) { return hashInt(x) % 360; }
  function isDark() {
    const t = document.documentElement.dataset.theme;
    if (t === "dark") return true; if (t === "light") return false;
    return window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches;
  }
  /** a hole's colours: [background, foreground] by constant id */
  function holeColors(c) {
    const hh = hue(c), d = isDark();
    return d ? [`hsl(${hh} 45% 22%)`, `hsl(${hh} 80% 80%)`] : [`hsl(${hh} 85% 91%)`, `hsl(${hh} 70% 28%)`];
  }
  function kindColor(kind) {
    const fixed = { special: null, sym: 220, symbol: 220, merge: 262, name: 200, ident: 200, local: 285, lit: 30, literal: 30, layout: null, space: null, keyword: 340, tactic: 160, notation: 140 };
    const d = isDark();
    const hh = kind in fixed ? fixed[kind] : hue("k:" + kind);
    if (hh === null) return d ? "hsl(220 10% 62%)" : "hsl(220 10% 45%)";
    return d ? `hsl(${hh} 70% 74%)` : `hsl(${hh} 62% 38%)`;
  }

  /* ---------------- misc utils ---------------- */
  function debounce(fn, ms) { let t; const f = (...a) => { clearTimeout(t); t = setTimeout(() => fn(...a), ms); }; f.cancel = () => clearTimeout(t); return f; }
  const store = {
    get(k, d) { try { const v = localStorage.getItem("sx." + k); return v === null ? d : JSON.parse(v); } catch (e) { return d; } },
    set(k, v) { try { localStorage.setItem("sx." + k, JSON.stringify(v)); } catch (e) { /* quota */ } },
    del(k) { try { localStorage.removeItem("sx." + k); } catch (e) { } },
    sget(k, d) { try { const v = sessionStorage.getItem("sx." + k); return v === null ? d : JSON.parse(v); } catch (e) { return d; } },
    sset(k, v) { try { sessionStorage.setItem("sx." + k, JSON.stringify(v)); } catch (e) { } },
  };
  function qs(obj) {
    const p = new URLSearchParams();
    for (const [k, v] of Object.entries(obj || {})) if (v !== null && v !== undefined && v !== "") p.set(k, v);
    const s = p.toString(); return s ? "?" + s : "";
  }
  async function copy(text) {
    try { await navigator.clipboard.writeText(text); toast("Copied"); }
    catch (e) {
      const ta = h("textarea", { style: "position:fixed;left:-9999px" }); ta.value = text; document.body.appendChild(ta); ta.select();
      try { document.execCommand("copy"); toast("Copied"); } catch (e2) { toast("Copy failed", "bad"); }
      ta.remove();
    }
  }
  async function sha256hex(text) {
    if (window.crypto && crypto.subtle) {
      const buf = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(text));
      return Array.from(new Uint8Array(buf)).map(b => b.toString(16).padStart(2, "0")).join("");
    }
    return null; // insecure context (plain http on LAN): subtle crypto is unavailable
  }
  /** mulberry32 PRNG */
  function rng(seed) { let a = seed >>> 0; return () => { a = (a + 0x6D2B79F5) >>> 0; let t = a; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }

  /* ---------------- toasts ---------------- */
  function toast(msg, tone) {
    const el = h("div.toast" + (tone ? "." + tone : ""), msg);
    $("#toasts").appendChild(el);
    setTimeout(() => { el.style.opacity = "0"; el.style.transition = "opacity .3s"; setTimeout(() => el.remove(), 320); }, 2200);
  }

  /* ---------------- tooltip ----------------
     Any element with data-tip (text) shows it; elements with data-c show the constant card,
     resolved lazily through SX.consts (api.js). */
  const tip = { el: null, cur: null, timer: null };
  function tipShow(target, content, ev) {
    const el = tip.el; replace(el, content); el.hidden = false;
    const r = target.getBoundingClientRect();
    const w = el.offsetWidth, hgt = el.offsetHeight;
    let x = Math.min(window.innerWidth - w - 8, Math.max(8, (ev ? ev.clientX : r.left) - 12));
    let y = r.bottom + 6; if (y + hgt > window.innerHeight - 8) y = r.top - hgt - 6;
    el.style.left = x + "px"; el.style.top = Math.max(8, y) + "px";
  }
  function tipHide() { if (tip.el) tip.el.hidden = true; tip.cur = null; clearTimeout(tip.timer); }
  function constTipContent(info, extra) {
    const kids = [h("div.t-name", info.name || ("#" + info.c))];
    const meta = [];
    if (info.kind) meta.push(h("span", info.kind));
    if (info.role) meta.push(h("span", "role " + info.role));
    if (info.c !== undefined && info.c !== null) meta.push(h("span", "c " + info.c));
    if (info.module) meta.push(h("span", info.module));
    kids.push(h("div.t-meta", meta));
    if (extra) kids.push(h("div.t-meta", extra));
    if (info.statement && info.statement.text) kids.push(h("div.t-stmt", fmt.trunc(info.statement.text, 420)));
    return kids;
  }
  function initTooltip() {
    tip.el = $("#tip");
    document.addEventListener("mouseover", ev => {
      const t = ev.target.closest && ev.target.closest("[data-tip],[data-c]");
      if (!t) { if (tip.cur) tipHide(); return; }
      if (t === tip.cur) return;
      tip.cur = t; clearTimeout(tip.timer);
      tip.timer = setTimeout(() => {
        if (tip.cur !== t) return;
        if (t.dataset.c !== undefined && t.dataset.c !== "" && t.dataset.c !== "null") {
          const c = +t.dataset.c;
          const known = { c, name: t.dataset.name || null, kind: t.dataset.kind || null, role: t.dataset.role || null };
          tipShow(t, constTipContent(known, t.dataset.tip || null), ev);
          if (SX.consts) SX.consts.get(c).then(info => {
            if (tip.cur === t && info) tipShow(t, constTipContent(Object.assign({}, known, info, { name: info.name || known.name }), t.dataset.tip || null), ev);
          }).catch(() => { });
        } else if (t.dataset.tip) {
          tipShow(t, h("div", { style: "white-space:pre-wrap" }, t.dataset.tip), ev);
        }
      }, 220);
    });
    document.addEventListener("scroll", tipHide, true);
    document.addEventListener("mousedown", tipHide);
  }

  /* ---------------- router ---------------- */
  const router = { routes: [], cleanup: null, current: null };
  function route(pattern, handler, navKey) { router.routes.push({ pattern, handler, navKey }); }
  function parseHash() {
    let hsh = location.hash.replace(/^#/, "") || "/";
    if (!hsh.startsWith("/")) hsh = "/" + hsh;
    const qi = hsh.indexOf("?");
    const path = qi >= 0 ? hsh.slice(0, qi) : hsh;
    const query = Object.fromEntries(new URLSearchParams(qi >= 0 ? hsh.slice(qi + 1) : ""));
    return { path, query };
  }
  function go(hash, replaceState) {
    if (!hash.startsWith("#")) hash = "#" + hash;
    if (replaceState) { history.replaceState(null, "", hash); dispatch(); }
    else if (location.hash === hash) dispatch();
    else location.hash = hash;
  }
  /** update the query of the current route without re-rendering the page */
  function setQuery(q) {
    const { path } = parseHash();
    history.replaceState(null, "", "#" + path + qs(q));
  }
  function setCrumbs(items) {
    const el = $("#crumbs"); clear(el);
    const all = [{ label: "Explorer", href: "#/" }].concat(items || []);
    all.forEach((it, i) => {
      if (i) el.appendChild(h("span.sep", "›"));
      el.appendChild(it.href && i < all.length - 1 ? h("a", { href: it.href }, it.label) : h("span", it.label));
    });
  }
  function dispatch() {
    const { path, query } = parseHash();
    tipHide();
    SX.pageNav = null;
    if (router.cleanup) { try { router.cleanup(); } catch (e) { console.error(e); } router.cleanup = null; }
    const main = $("#main");
    for (const r of router.routes) {
      const m = path.match(r.pattern);
      if (!m) continue;
      $$("#nav a").forEach(a => a.classList.toggle("active", a.dataset.nav === r.navKey));
      clear(main);
      const ctx = {
        params: m.slice(1).map(decodeURIComponent), query, path, mount: main,
        onCleanup(fn) { const prev = router.cleanup; router.cleanup = () => { if (prev) prev(); fn(); }; },
        title(t) { document.title = t ? t + " · SCMD Explorer" : "SCMD Explorer"; },
        crumbs: setCrumbs,
      };
      router.current = { navKey: r.navKey, ctx };
      try { const res = r.handler(ctx); if (res && res.catch) res.catch(err => { console.error(err); main.appendChild(SX.w.errorBox(err)); }); }
      catch (err) { console.error(err); main.appendChild(SX.w ? SX.w.errorBox(err) : h("pre", String(err))); }
      window.scrollTo(0, 0);
      return;
    }
    setCrumbs([{ label: "Not found" }]);
    replace(main, h("div.empty", "No page at ", h("code", path), ". ", h("a", { href: "#/" }, "Go home")));
  }

  Object.assign(SX, { h, append, clear, replace, $, $$, cps, cpSlice, lineColToCp, cpToLineCol, cpToU16, u16ToCp, segmentLines,
    fmt, hashInt, hue, holeColors, kindColor, isDark, debounce, store, qs, copy, sha256hex, rng, toast, tipHide, tipShow, initTooltip,
    constTipContent, router, route, go, dispatch, parseHash, setQuery, setCrumbs });
})(window.SX);
