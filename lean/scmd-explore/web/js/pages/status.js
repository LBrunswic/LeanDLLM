/* Status / home page: datasets, index readiness, oracle workers, Lean surface registers. */
"use strict";
(function (SX) {
  const { h, w, fmt } = SX;

  function datasetCard(ds) {
    const known = ["id", "label", "release", "view"];
    return h("div.card.sunk", h("div.card-b",
      h("div.row-flex", h("b", ds.label || ds.id), h("code.small", ds.id), ds.default ? w.badge("default", "accent") : null),
      h("div.kv.mt", [
        ds.release ? [h("div.k", "release"), h("div.v.mono", ds.release)] : null,
        ds.view ? [h("div.k", "view"), h("div.v.mono", ds.view)] : null,
        Object.keys(ds).filter(k => !known.includes(k) && k !== "default" && (typeof ds[k] !== "object" || ds[k] === null)).map(k => [h("div.k", k), h("div.v.mono", w.val(ds[k]))]),
      ]),
      w.extras(Object.fromEntries(Object.entries(ds).filter(([k, v]) => typeof v === "object" && v !== null)), []),
      h("div.row-flex.mt",
        h("a.btn.small", { href: "#/search" }, "Search"),
        h("a.btn.small", { href: "#/row/0" + SX.qs({ ds: ds.id }) }, "Row 0"),
        ds.view ? h("a.btn.small", { href: "#/view/0" }, "View 0") : null)));
  }

  function render(d, box, ctx) {
    SX.clear(box);
    const idx = d.index || {};
    const ready = !!idx.ready;
    const or = d.oracle || {};
    const workers = or.workers || [];
    const reg = (d.surface && d.surface.registers) || {};
    const headline = d.surface && d.surface.headline;

    box.appendChild(h("div.stats.mb",
      w.stat("Index", ready ? "ready" : fmt.pct(idx.progress || 0, 0), idx.phase || (ready ? "SQLite index at /data/scmd/explorer/" : "building"), ready ? "ok" : "warn"),
      w.stat("Datasets", (d.datasets || []).length),
      w.stat("Oracle workers", workers.length, `${workers.filter(x => /busy|running/i.test(x.state)).length} busy · queue ${or.queue === undefined ? "—" : (typeof or.queue === "object" ? (or.queue.length !== undefined ? or.queue.length : JSON.stringify(or.queue)) : or.queue)}`),
      w.stat("Headline tier", headline || "—", "Lean surface register", headline === "open" ? "warn" : headline ? "ok" : null),
      w.stat("Claims open", reg.open === undefined ? "—" : reg.open, null, "warn"),
      w.stat("Evidenced", reg.evidenced === undefined ? "—" : reg.evidenced, null, "info"),
      w.stat("Closed", reg.closed === undefined ? "—" : reg.closed, null, "ok"),
      w.stat("Refuted", reg.refuted === undefined ? "—" : reg.refuted, null, "bad")));

    const left = h("div.stack");
    const right = h("div.stack");
    box.appendChild(h("div.grid.g-main", left, right));

    left.appendChild(w.card("Datasets", (d.datasets || []).length ? h("div.grid.g2", d.datasets.map(datasetCard)) : w.empty("The server reports no datasets"), { count: (d.datasets || []).length }));

    // index
    const idxBody = h("div",
      h("div.row-flex", w.verdict(ready ? "ready" : "building"), h("span.grow"), h("span.muted.small", fmt.pct(idx.progress || (ready ? 1 : 0), 1))),
      h("div.mt", w.progress(ready ? 1 : idx.progress, ready ? "ok" : null)),
      h("div.mt", w.kv(Object.entries(idx).filter(([k]) => k !== "ready" && k !== "progress"), { empty: "No further detail" })),
      ready ? null : w.note("Random access into the big JSONL files goes through a one-time SQLite index; row/const pages may fail or be slow until it is ready. This page polls every 3 s.", "info"));
    left.appendChild(w.card("Index", idxBody));

    // oracle
    const wt = w.table([
      { key: "module", label: "Module", render: r => h("code", r.module || "—"), cls: "mono" },
      { key: "state", label: "State", render: r => w.verdict(r.state) },
      { key: "rss_mb", label: "RSS", num: true, render: r => fmt.mb(r.rss_mb) },
      { key: "last_ms", label: "Last request", num: true, render: r => fmt.ms(r.last_ms) },
    ].concat(Object.keys(workers[0] || {}).filter(k => !["module", "state", "rss_mb", "last_ms"].includes(k)).map(k => ({ key: k, label: k, render: r => w.val(r[k]) }))), workers, { empty: "No oracle workers running" });
    const totalRss = workers.reduce((a, x) => a + (x.rss_mb || 0), 0);
    left.appendChild(w.card("Lean oracle", h("div", wt,
      h("div.ed-status", h("span", `${workers.length} worker${workers.length === 1 ? "" : "s"}`), h("span", `total RSS ${fmt.mb(totalRss)}`),
        h("span", "queue: ", typeof or.queue === "object" ? JSON.stringify(or.queue) : (or.queue === undefined ? "—" : String(or.queue))))), { flush: false, tools: h("a.btn.small", { href: "#/verify" }, "Open Verify") }));

    // surface registers
    const counts = ["open", "evidenced", "closed", "refuted"].map(k => [k, reg[k] || 0]);
    const total = counts.reduce((a, [, v]) => a + (typeof v === "number" ? v : 0), 0);
    const colors = { open: "var(--warn)", evidenced: "var(--info)", closed: "var(--ok)", refuted: "var(--bad)" };
    const premises = reg.premises || [];
    right.appendChild(w.card("Lean surface registers",
      h("div",
        h("div.row-flex", h("span.muted", "Headline tier"), w.verdict(headline || "—", true)),
        h("div.mt", h("div.bar-stack", counts.map(([k, v]) => h("i", { style: `width:${total ? 100 * v / total : 0}%;background:${colors[k]}`, "data-tip": `${k}: ${v}` })))),
        h("div.legend", counts.map(([k, v]) => h("span", h("span.sw", { style: `background:${colors[k]}` }), `${k} ${v}`))),
        h("div.sec-title.mt2", h("h3", "Premises"), h("span.count", premises.length)),
        premises.length ? h("div.stack", { style: "gap:6px" }, premises.map(p => premiseItem(p))) : w.empty("No premises listed"),
        w.extras(reg, ["open", "evidenced", "closed", "refuted", "premises"]),
        w.extras(d.surface || {}, ["registers", "headline"])),
      { tools: h("span.muted.small", "ScmdReal/Pipeline") }));

    right.appendChild(w.card("Quick links", h("div.stack", { style: "gap:8px" },
      h("div.row-flex", h("a.btn", { href: "#/search" }, "Search constants"), h("a.btn", { href: "#/row/0" }, "Row 0"), h("a.btn", { href: "#/view/0" }, "View example 0")),
      h("div.row-flex", h("a.btn", { href: "#/assemble?row=0" }, "Assemble row 0"), h("a.btn", { href: "#/draws" }, "Recorded draws"), h("a.btn", { href: "#/verify?row=0" }, "Verify row 0")),
      w.note(h("span", "Tip: press ", h("kbd", "/"), " anywhere to search; type ", h("code", "#123"), " to jump to row 123, ", h("code", "c:123"), " for a constant, ", h("code", "v:12"), " for a view example.")))));

    const rest = w.extras(d, ["datasets", "index", "oracle", "surface"]);
    if (rest) right.appendChild(w.card("Other", rest));
  }
  function premiseItem(p) {
    if (typeof p !== "object" || p === null) return h("div.chip.plain", String(p));
    const state = p.state || p.status || p.register;
    return h("div.row-flex", { style: "gap:8px;align-items:flex-start" }, state ? w.verdict(state) : null,
      h("div", { style: "min-width:0;flex:1" }, h("div.mono.small", { style: "font-weight:600" }, p.id || p.name || p.key || ""), p.text || p.statement || p.desc ? h("div.small.soft", p.text || p.statement || p.desc) : null,
        w.extras(p, ["state", "status", "register", "id", "name", "key", "text", "statement", "desc"])));
  }

  SX.route(/^\/$/, async (ctx) => {
    ctx.title("Status"); ctx.crumbs([{ label: "Status" }]);
    const head = h("div.page-head", h("div.title-block", h("h1", "Status"), h("div.sub", h("span", "Datasets, index, Lean oracle and the Lean surface registers"), h("span#st-upd.muted"))),
      h("div.actions", h("label.check", h("input#st-auto", { type: "checkbox", checked: true }), "Auto-refresh"), h("button.btn", { onclick: () => load() }, "Refresh")));
    const box = h("div", w.skeleton(6));
    ctx.mount.append(head, box);
    let timer = null, alive = true, lastErr = null;
    const load = async () => {
      try {
        const d = await SX.api.get("/status");
        if (!alive) return;
        lastErr = null; render(d, box, ctx);
        const u = SX.$("#st-upd"); if (u) u.textContent = "updated " + new Date().toLocaleTimeString();
        schedule(d.index && !d.index.ready ? 3000 : 10000);
      } catch (e) {
        if (!alive) return;
        if (!lastErr) SX.replace(box, w.errorBox(e, load)); lastErr = e;
        schedule(10000);
      }
    };
    const schedule = (ms) => { clearTimeout(timer); const a = SX.$("#st-auto"); if (a && a.checked) timer = setTimeout(load, ms); };
    ctx.onCleanup(() => { alive = false; clearTimeout(timer); });
    SX.$("#st-auto").addEventListener("change", ev => { if (ev.target.checked) load(); else clearTimeout(timer); });
    load();
  }, "status");
})(window.SX);
