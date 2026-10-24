/* Assembly / sampling page: the per-load BASE assembly for one row, collated arrays, noise. */
"use strict";
(function (SX) {
  const { h, w, fmt } = SX;
  const DEF = { seed: 20261004, epoch: 0, arm: "pilot40m-v6" };
  const ARMS = ["pilot40m-v6", "pilot40m-v6-none", "main150m-v6", "ar40m-v6"];
  const ROLES = ["gold", "distractor", "context"];
  const roleVar = r => `var(--role-${r}, var(--fg-mute))`;

  function slotsStrip(slots, kb) {
    const arr = new Array(kb || slots.length).fill(null);
    slots.forEach(s => { if (s.j < arr.length) arr[s.j] = s; });
    const css = getComputedStyle(document.documentElement);
    const col = { gold: css.getPropertyValue("--role-gold").trim() || "#14804a", distractor: css.getPropertyValue("--role-distractor").trim() || "#c26a00", context: css.getPropertyValue("--role-context").trim() || "#1f6fb2" };
    return w.heat(arr.map((s, j) => j), {
      rowH: 22,
      color: j => arr[j] ? (col[arr[j].role] || "#888") : (SX.isDark() ? "#1d222c" : "#eceef2"),
      label: j => arr[j] ? `slot ${j} · ${arr[j].role} · ${arr[j].name} · len ${arr[j].len}` : `slot ${j} · empty (pad)`,
    });
  }

  function arrayBlock(name, v, opts) {
    opts = opts || {};
    const is2 = Array.isArray(v) && v.length && Array.isArray(v[0]);
    const flat = is2 ? v.flat() : v;
    const isBits = flat.every(x => x === 0 || x === 1 || x === true || x === false);
    const nOn = isBits ? flat.filter(Boolean).length : flat.filter(x => x !== 0).length;
    const shape = is2 ? `${v.length}×${Math.max(...v.map(r => r.length))}` : String(v.length);
    return h("div.strip-row",
      h("span.nm", { "data-tip": name }, name),
      w.heat(isBits ? v.map(r => Array.isArray(r) ? r.map(Number) : Number(r)) : v, { color: isBits ? w.bitColor : w.idColor }),
      h("span.meta", `[${shape}] ${isBits ? fmt.pct(nOn / Math.max(1, flat.length), 0) + " on" : nOn + " ≠0"}`));
  }

  function collatedCard(col) {
    if (!col) return w.card("Collated", w.empty("No collated arrays"));
    const rows = [];
    const walk = (prefix, obj) => {
      Object.entries(obj).forEach(([k, v]) => {
        const nm = prefix ? prefix + "." + k : k;
        if (k === "premise_shapes") return;
        if (Array.isArray(v) && v.length && (typeof v[0] === "number" || typeof v[0] === "boolean" || (Array.isArray(v[0]) && v[0].every(x => typeof x === "number" || typeof x === "boolean")))) rows.push(arrayBlock(nm, v));
        else if (v && typeof v === "object" && !Array.isArray(v)) walk(nm, v);
        else rows.push(h("div.strip-row", h("span.nm", nm), h("span.mono.small", JSON.stringify(v)), h("span.meta")));
      });
    };
    walk("", col);
    return w.card("Collated arrays", h("div",
      col.premise_shapes ? h("div.mb", h("div.sec-title", h("h3", "Shapes")), w.kv(typeof col.premise_shapes === "object" && !Array.isArray(col.premise_shapes) ? Object.entries(col.premise_shapes).map(([k, v]) => [k, h("code", JSON.stringify(v))]) : [["premise_shapes", h("code", JSON.stringify(col.premise_shapes))]])) : null,
      h("div.strip-wrap", rows), w.heatLegend()), { tools: h("span.muted.small", "hover a strip for index/value") });
  }

  function slotsCard(d) {
    const slots = d.slots || [];
    let roleF = "all";
    const holder = h("div");
    const draw = () => {
      const rs = slots.filter(s => roleF === "all" || s.role === roleF);
      holder.replaceChildren(w.table([
        { key: "j", label: "j", num: true },
        { key: "role", label: "Role", render: s => h("span.role-pill", { style: `--rc:${roleVar(s.role)}` }, s.role) },
        { key: "name", label: "Constant", render: s => w.constChip({ c: s.c, name: s.name, role: s.kind_role }) },
        { key: "kind_role", label: "Kind role", render: s => s.kind_role ? w.badge(s.kind_role) : null },
        { key: "handle", label: "Handle", render: s => h("code", s.handle === undefined ? "—" : String(s.handle)) },
        { key: "len", label: "Len", num: true, cls: "nowrap", render: s => h("span.nowrap", { "data-tip": `len ${s.len} of own_len ${s.own_len}${s.own_len > s.len ? " — truncated" : ""}` }, fmt.num(s.len), " ", w.minibar(s.own_len ? s.len / s.own_len : 1)) },
        { key: "own_len", label: "Own len", num: true, render: s => h("span", { style: s.own_len > s.len ? "color:var(--warn);font-weight:600" : null }, fmt.num(s.own_len)) },
        { key: "view_text", label: "View text", sortable: false, render: s => s.view_text ? h("details.more", h("summary", fmt.trunc(s.view_text.replace(/\s+/g, " "), 60)), h("pre.code.pad.wrap.mt", s.view_text)) : null },
      ], rs, { rowClass: s => "role-" + s.role, maxHeight: "560px", empty: "No slots with this role" }));
    };
    draw();
    const counts = Object.fromEntries(ROLES.map(r => [r, slots.filter(s => s.role === r).length]));
    const ctl = w.segCtl([["all", `all ${slots.length}`]].concat(ROLES.map(r => [r, `${r} ${counts[r]}`])), "all", v => { roleF = v; draw(); });
    return w.card("BASE slots", h("div", h("div.mb", slotsStrip(slots, d.k_bucket),
      h("div.legend", ROLES.map(r => h("span", h("span.sw", { style: `background:${roleVar(r)}` }), r)), h("span", h("span.sw", { style: "background:var(--bg-sunk);border:1px solid var(--border)" }), "empty slot (pad to K bucket)"))), holder),
      { tools: ctl, count: `${slots.length} of K=${d.k_bucket}` });
  }

  function noiseCard(row, defSeed) {
    const tIn = h("input", { type: "range", min: 0, max: 1, step: 0.01, value: 0.5, style: "width:260px" });
    const tOut = h("b.mono", "0.50");
    const seedIn = h("input.mono", { type: "number", value: defSeed });
    const fracOut = h("span.muted.small");
    const stripBox = h("div");
    const tokBox = h("div.card.sunk.mt", { style: "box-shadow:none" }, w.loading("Loading decoded proof from the view…"));
    let view = null, seq = 0, anim = null;
    SX.api.get("/view", { row }, { cache: 60000 }).then(v => { view = v; refresh(); }).catch(e => { SX.replace(tokBox, h("div.card-b", w.note("This row's proof tokens are not available from the view (" + e.message + "); showing the mask bits only.", "warn"))); view = false; });
    const refresh = async () => {
      const t = +tIn.value; tOut.textContent = t.toFixed(2);
      const my = ++seq;
      try {
        const d = await SX.api.get("/noise", { row, t, seed: seedIn.value }, { cache: 120000, fast: true });
        if (my !== seq) return;
        const mask = d.mask || [];
        fracOut.textContent = `masked ${mask.filter(Boolean).length} / ${mask.length} = ${fmt.pct(d.masked_frac !== undefined ? d.masked_frac : mask.filter(Boolean).length / Math.max(1, mask.length), 1)} at t = ${(+d.t).toFixed(2)}`;
        SX.replace(stripBox, h("div.strip-row", h("span.nm", "mask"), w.heat(mask.map(Number), { color: w.bitColor, rowH: 18, label: (v, j) => `proof position ${j}: ${v ? "masked" : "kept"}` }), h("span.meta", mask.length + " pos")));
        if (view && view.proof) {
          const masked = mask.map(Boolean);
          SX.replace(tokBox, SX.tokenStream(view.proof, { masked }));
          if ((view.proof.tokens || []).length !== mask.length) tokBox.appendChild(h("div.card-b", w.note(`mask has ${mask.length} positions, decoded proof has ${(view.proof.tokens || []).length} tokens — aligned by index.`, "info")));
        }
      } catch (e) { if (my === seq) SX.replace(stripBox, w.errorBox(e, refresh)); }
    };
    const deb = SX.debounce(refresh, 90);
    tIn.addEventListener("input", () => { tOut.textContent = (+tIn.value).toFixed(2); deb(); });
    seedIn.addEventListener("change", refresh);
    const animBtn = h("button.btn.small", { onclick: () => {
      if (anim) { clearInterval(anim); anim = null; animBtn.textContent = "▶ Sweep t"; return; }
      animBtn.textContent = "■ Stop"; tIn.value = 0;
      anim = setInterval(() => { const v = Math.min(1, +tIn.value + 0.02); tIn.value = v; refresh(); if (v >= 1) { clearInterval(anim); anim = null; animBtn.textContent = "▶ Sweep t"; } }, 120);
    } }, "▶ Sweep t");
    refresh();
    const card = w.card("Noise (forward process)", h("div",
      h("div.form-row", h("label.field", "t (mask rate)", h("div.row-flex", tIn, tOut)), h("label.field", "noise seed", seedIn), animBtn, h("span.grow"), fracOut),
      h("div.mt", stripBox), tokBox), { tools: h("span.muted.small", "GET /api/noise") });
    card.stop = () => { if (anim) clearInterval(anim); deb.cancel(); };
    return card;
  }

  SX.route(/^\/assemble$/, async (ctx) => {
    const q = ctx.query;
    const row = q.row !== undefined && q.row !== "" ? +q.row : null;
    const seed = q.seed !== undefined ? +q.seed : DEF.seed, epoch = q.epoch !== undefined ? +q.epoch : DEF.epoch, arm = q.arm || DEF.arm;
    ctx.title("Sampling" + (row !== null ? " · row " + row : ""));
    ctx.crumbs([{ label: "Sampling", href: "#/assemble" }].concat(row !== null ? [{ label: "row " + row, href: "#/row/" + row }, { label: `seed ${seed} · epoch ${epoch}` }] : []));
    const rowIn = h("input.mono", { type: "number", min: 0, value: row === null ? "" : row, placeholder: "release row", required: true });
    const seedIn = h("input.mono", { type: "number", value: seed, style: "width:130px" });
    const epIn = h("input.mono", { type: "number", min: 0, value: epoch, style: "width:80px" });
    const armIn = h("input.mono", { type: "text", list: "sx-arms", value: arm, style: "width:170px" });
    const submit = () => { if (rowIn.value === "") { rowIn.focus(); return; } SX.go("#/assemble" + SX.qs({ row: rowIn.value, seed: seedIn.value, epoch: epIn.value, arm: armIn.value })); };
    const form = h("form.form-row", { onsubmit: ev => { ev.preventDefault(); submit(); } },
      h("label.field", "Row", rowIn), h("label.field", "Seed", seedIn), h("label.field", "Epoch", epIn), h("label.field", "Arm", armIn),
      h("button.btn.primary", { type: "submit" }, "Assemble"),
      h("button.btn", { type: "button", onclick: () => { seedIn.value = DEF.seed; epIn.value = DEF.epoch; armIn.value = DEF.arm; submit(); }, "data-tip": "The evaluation load: seed 20261004, epoch 0" }, "Eval load"),
      h("button.btn", { type: "button", onclick: () => { epIn.value = (+epIn.value || 0) + 1; submit(); }, "data-tip": "Same row, next epoch (a fresh π and distractor draw)" }, "Epoch +1"),
      h("datalist#sx-arms", ARMS.map(a => h("option", { value: a }))));
    ctx.mount.append(h("div.page-head", h("div.title-block", h("h1", "Sampling — per-load assembly"),
      h("div.sub", "BASE slots (gold / distractor / context), π, K bucket, collated arrays and noise masks, from the Python assembler.")),
      row !== null ? h("div.actions", h("button.btn", { disabled: row <= 0, onclick: () => SX.pageNav.prev() }, "‹ row"), h("button.btn", { onclick: () => SX.pageNav.next() }, "row ›"), h("a.btn", { href: "#/row/" + row }, "Row page"), h("a.btn", { href: "#/view?row=" + row }, "View")) : null),
      w.card(null, form));
    if (row === null) { ctx.mount.appendChild(h("div.mt", w.empty("Choose a release row (e.g. 0) and press Assemble. Defaults are the evaluation load: seed 20261004, epoch 0, arm pilot40m-v6."))); setTimeout(() => rowIn.focus(), 0); return; }
    const go2 = r => SX.go("#/assemble" + SX.qs({ row: r, seed, epoch, arm }));
    SX.pageNav = { prev: () => row > 0 && go2(row - 1), next: () => go2(row + 1) };
    const box = h("div.mt", w.skeleton(8));
    ctx.mount.appendChild(box);
    let noise = null;
    ctx.onCleanup(() => noise && noise.stop());
    const t0 = performance.now();
    w.load(box, () => SX.api.get("/assemble", { row, seed, epoch, arm }, { timeout: 180000 }), d => {
      const rt = performance.now() - t0;
      const slots = d.slots || [];
      const counts = Object.fromEntries(ROLES.map(r => [r, slots.filter(s => s.role === r).length]));
      const timing = d.timing_ms;
      const timingText = typeof timing === "number" ? fmt.ms(timing) : timing && typeof timing === "object" ? fmt.ms(Object.values(timing).reduce((a, b) => a + (+b || 0), 0)) : "—";
      const stats = h("div.stats.mb",
        w.stat("K bucket", d.k_bucket === undefined ? "—" : d.k_bucket, `${slots.length} slots filled`),
        w.stat("Gold", counts.gold, "premises", "ok"), w.stat("Distractor", counts.distractor, null, "warn"), w.stat("Context", counts.context, null, "info"),
        w.stat("Core", d.core ? d.core.n : "—", d.core && d.core.sha ? h("code.small", { "data-tip": d.core.sha }, fmt.trunc(d.core.sha, 18)) : null),
        w.stat("BASE allowed", d.base ? fmt.num(d.base.allowed_count) : "—", d.base && d.base.digest ? h("code.small", { "data-tip": "BASE digest " + d.base.digest }, fmt.trunc(d.base.digest, 18)) : null),
        w.stat("Assembler", timingText, "round trip " + fmt.ms(rt)));
      const piCard = w.card("π and BASE", h("div",
        d.base ? h("div.mb", w.kv([["digest", h("code", d.base.digest)], ["allowed_count", fmt.num(d.base.allowed_count)]].concat(Object.entries(d.base).filter(([k]) => k !== "digest" && k !== "allowed_count")))) : null,
        d.pi ? h("div", Object.entries(d.pi).map(([k, v]) => Array.isArray(v) && v.every(x => typeof x === "number") && v.length > 12 ?
          h("div.strip-row.mb", h("span.nm", "π." + k), w.heat(v, { color: x => `hsl(${(x * 360 / Math.max(1, v.length)) | 0} 55% ${SX.isDark() ? 50 : 62}%)`, rowH: 16, label: (x, j) => `π.${k}[${j}] = ${x}` }), h("span.meta", v.length)) :
          h("div.kv.mb", h("div.k", "π." + k), h("div.v.mono", typeof v === "object" ? (JSON.stringify(v).length < 200 ? JSON.stringify(v) : w.jsonTree(v, 0)) : String(v))))) : w.empty("No π in the response"),
        typeof timing === "object" && timing ? h("div.mt", h("div.sec-title", h("h3", "Timing")), w.kv(Object.entries(timing).map(([k, v]) => [k, fmt.ms(+v)]))) : null));
      noise = noiseCard(row, seed);
      const rest = w.extras(d, ["k_bucket", "slots", "core", "base", "pi", "collated", "timing_ms", "row", "c", "name", "seed", "epoch", "arm"]);
      return h("div",
        d.name ? h("div.row-flex.mb", h("span.muted", "Target"), w.constChip({ c: d.c, name: d.name, role: "target" }), h("span.muted.small", `seed ${seed} · epoch ${epoch} · ${arm}`)) : null,
        stats,
        h("div.grid.g-main", h("div.stack", slotsCard(d), collatedCard(d.collated)), h("div.stack", piCard, noise, rest ? w.card("Other fields", rest) : null)));
    });
  }, "assemble");
})(window.SX);
