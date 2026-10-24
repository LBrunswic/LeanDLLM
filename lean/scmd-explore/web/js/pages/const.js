/* Constant page. */
"use strict";
(function (SX) {
  const { h, w, fmt } = SX;
  SX.route(/^\/const\/(\d+)$/, async (ctx) => {
    const c = +ctx.params[0];
    ctx.title("Constant " + c);
    ctx.crumbs([{ label: "Constants", href: "#/search" }, { label: "c " + c }]);
    SX.pageNav = { prev: () => c > 0 && SX.go("#/const/" + (c - 1)), next: () => SX.go("#/const/" + (c + 1)) };
    const box = h("div", w.skeleton(6));
    ctx.mount.appendChild(box);
    w.load(box, () => SX.api.get("/const/" + c, null, { cache: 600000 }), d => {
      SX.consts.prime(Object.assign({ full: true }, d));
      ctx.title(d.name || "Constant " + c);
      ctx.crumbs([{ label: "Constants", href: "#/search" }, { label: d.module || "module", href: "#/search?module=" + encodeURIComponent(d.module || "") }, { label: d.name || "c " + c }]);
      const st = d.statement || {};
      const hasRow = d.row !== null && d.row !== undefined;
      const head = h("div.page-head",
        h("div.title-block", h("div.title-name", d.name || ("#" + c)),
          h("div.sub", h("span", "c ", h("b", c)), d.kind ? w.badge(d.kind) : null, d.role ? h("span.role-pill", { style: `--rc:${w.roleColor(d.role)}` }, d.role) : null,
            d.zone ? w.badge("zone " + d.zone, d.zone === "target" ? "accent" : "info") : null, d.module ? h("code.small", d.module) : null)),
        h("div.actions",
          h("button.btn", { disabled: c <= 0, onclick: SX.pageNav.prev, "data-tip": "Previous constant id ( [ )" }, "‹"),
          w.jump("const", c, n => SX.go("#/const/" + n), { width: "110px" }),
          h("button.btn", { onclick: SX.pageNav.next, "data-tip": "Next constant id ( ] )" }, "›"),
          hasRow ? h("a.btn", { href: "#/row/" + d.row }, "Row " + fmt.num(d.row)) : null,
          hasRow ? h("a.btn", { href: "#/assemble?row=" + d.row }, "Assemble") : null,
          hasRow ? h("a.btn.primary", { href: "#/verify?row=" + d.row }, "Verify") : null,
          d.name ? h("button.btn", { onclick: () => SX.copy(d.name) }, "Copy name") : null));
      const stmt = w.card("Statement", st.text ? h("div", w.spanned(st.text, st.spans), h("div.row-flex.mt", h("span.grow"), w.copyBtn(st.text))) : w.empty("No rendered statement for this constant"));
      const facts = w.card("Facts", w.kv([
        ["c", c], ["name", d.name ? h("code", d.name) : null], ["kind", d.kind], ["role", d.role], ["module", d.module ? h("a", { href: "#/search?module=" + encodeURIComponent(d.module) }, d.module) : null],
        ["zone", d.zone], ["release row", hasRow ? h("a", { href: "#/row/" + d.row }, fmt.num(d.row)) : h("span.muted", "not a row (no proof in the release)")],
        ["view universe", d.view_universe === null || d.view_universe === undefined ? h("span.muted", "not in the view universe") : h("span", "position ", h("b", fmt.num(d.view_universe)))],
      ]));
      const segs = d.segs ? w.card("Universe segments", h("div", Array.isArray(d.segs) && d.segs.every(x => typeof x === "number") ?
        h("div.chips", d.segs.map((s, i) => h("span.chip.plain", h("span.n", i), h("span", s)))) : w.jsonTree(d.segs, 0)), { count: Array.isArray(d.segs) ? d.segs.length : undefined }) : null;
      const rest = w.extras(d, ["c", "name", "kind", "role", "module", "zone", "statement", "row", "view_universe", "segs", "full", "partial"]);
      return h("div", head, h("div.grid.g-main", h("div.stack", stmt, segs), h("div.stack", facts, rest ? w.card("Other fields", rest) : null)));
    });
  }, "search");
})(window.SX);
