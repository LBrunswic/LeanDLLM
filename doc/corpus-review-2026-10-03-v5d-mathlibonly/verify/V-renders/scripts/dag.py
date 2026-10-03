"""V-renders: my own reader of the DAG columns (numpy memmap) and a small pretty-printer.
Independent of scmdb_reader: decodes tag/f0..f4/lvl/strs per FORMAT.md's table."""
import json
import numpy as np
from array import array

REL = "/data/scmd/scratch/v5d/ml-review/release"
TAGS = ["bvar", "sort", "const", "app", "lam", "pi", "let", "nat", "str", "mdata", "proj"]
BI = ["", "{", "⦃", "["]  # Lean BinderInfo: default, implicit, strictImplicit, instImplicit


class Dag:
    def __init__(self):
        d = f"{REL}/dag"
        self.tag = np.memmap(f"{d}/tag.u8", dtype=np.uint8, mode="r")
        self.F = [np.memmap(f"{d}/f{k}.i64", dtype="<i8", mode="r") for k in range(5)]
        self.lvl = np.memmap(f"{d}/lvl.i64", dtype="<i8", mode="r")
        self.strs = [json.loads(l) for l in open(f"{d}/strs.jsonl", encoding="utf-8")]
        self.parent = array("l", [0])
        self.part = [None]
        with open(f"{REL}/names.jsonl", encoding="utf-8") as fh:
            for line in fh:
                p, k, s = json.loads(line)[:3]
                self.parent.append(p)
                self.part.append(s)
        self._ns = {0: ""}

    def name(self, i):
        s = self._ns.get(i)
        if s is None:
            p = self.parent[i]
            ps = self.name(p)
            s = (ps + "." if ps else "") + str(self.part[i])
            self._ns[i] = s
        return s

    def node(self, i):
        t = int(self.tag[i])
        return t, [int(self.F[k][i]) for k in range(5)]

    def kids(self, i):
        t, f = self.node(i)
        if t == 3:
            return (f[0], f[1])
        if t in (4, 5):
            return (f[2], f[3])
        if t == 6:
            return (f[1], f[2], f[3])
        if t == 9:
            return (f[1],)
        if t == 10:
            return (f[2],)
        return ()

    def reach(self, root):
        seen, st = set(), [root]
        while st:
            v = st.pop()
            if v in seen:
                continue
            seen.add(v)
            st.extend(self.kids(v))
        return seen

    def const_names(self, root):
        return {int(self.F[0][v]) for v in self.reach(root) if self.tag[v] == 2}

    def has_mdata(self, root):
        out = []
        for v in self.reach(root):
            if self.tag[v] == 9:
                out.append((v, self.strs[int(self.F[0][v])]))
        return out

    def app_spine(self, i):
        args = []
        while self.tag[i] == 3:
            args.append(int(self.F[1][i]))
            i = int(self.F[0][i])
        return i, args[::-1]

    def telescope(self, i):
        """top-level pi binders [(name, bi, type)] and the body"""
        bs = []
        while self.tag[i] == 5:
            _, f = self.node(i)
            bs.append((self.name(f[0]), f[1], f[2]))
            i = f[3]
        return bs, i

    def head_const(self, i):
        while self.tag[i] == 9:
            i = int(self.F[1][i])
        h, _ = self.app_spine(i)
        while self.tag[h] == 9:
            h = int(self.F[1][h])
        if self.tag[h] == 2:
            return int(self.F[0][h])
        return None

    def ends_in_sort(self, i):
        _, body = self.telescope(i)
        return self.tag[body] == 1

    def pp(self, i, ctx=(), budget=None):
        """Explicit-ish print: every app argument shown, binders named, de Bruijn resolved."""
        b = [budget or 4000]

        def go(i, ctx):
            if b[0] <= 0:
                return "…"
            b[0] -= 1
            t, f = self.node(i)
            if t == 0:
                k = f[0]
                return ctx[-1 - k] if k < len(ctx) else f"#{k}"
            if t == 1:
                return "Sort"
            if t == 2:
                return self.name(f[0])
            if t == 3:
                h, args = self.app_spine(i)
                return "(" + " ".join([go(h, ctx)] + [go(a, ctx) for a in args]) + ")"
            if t in (4, 5):
                n = self.name(f[0]) or "_"
                o, c = {0: ("(", ")"), 1: ("{", "}"), 2: ("⦃", "⦄"), 3: ("[", "]")}[f[1]]  # Lean BinderInfo order: default, implicit, strictImplicit, instImplicit
                kw = "fun" if t == 4 else "∀"
                return f"{kw} {o}{n} : {go(f[2], ctx)}{c}, {go(f[3], ctx + (n,))}"
            if t == 6:
                n = self.name(f[0])
                return f"let {n} : {go(f[1], ctx)} := {go(f[2], ctx)}; {go(f[3], ctx + (n,))}"
            if t == 7:
                return str(self.strs[f[0]])
            if t == 8:
                return json.dumps(self.strs[f[0]])
            if t == 9:
                return f"[mdata {self.strs[f[0]]}]" + go(f[1], ctx)
            if t == 10:
                return f"{go(f[2], ctx)}.{f[1] + 1}"
            return "?"
        return go(i, tuple(ctx))
