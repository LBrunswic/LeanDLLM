"""scmdb_reader — read a scmd-bench database (`MANIFEST.json` format `scmdb/5`; `scmdb/1`–`/4` read too).

ONE FILE, standard library only, and deliberately independent of the builder (`scmdb`): consumers
vendor this file and pin a corpus by `database_id`. It is also the builder's VALIDATOR — `verify()`
re-derives every structural guarantee, the per-node digests and the premise partition with code
that shares nothing with the code that produced them. See docs/FORMAT.md for the format.
"""
from __future__ import annotations

import bisect
import hashlib
import json
import mmap
import re
import sys
from pathlib import Path

FORMAT = "scmdb/5"
FORMATS = ("scmdb/1", "scmdb/2", "scmdb/3", "scmdb/4", "scmdb/5")
GRAPHS = ("type", "type+ctor", "full")
TAGS = ("bvar", "sort", "const", "app", "lam", "pi", "let", "nat", "str", "mdata", "proj", "fvar", "mvar")
BINDERS = ("default", "implicit", "strictImplicit", "instImplicit")
KIDS = {3: (0, 1), 4: (2, 3), 5: (2, 3), 6: (1, 2, 3), 9: (1,), 10: (2,)}
PREMISE_RULES = ("v1", "v2", "v3")
#: corpus v5e (D10): a print or a row check is faithful iff it reads back as the stored term itself
IDENTITY = ("exact", "alpha", "alpha_univ")
_EQN_SUFFIX = re.compile(r"eq_[0-9_]*\Z|eq_def\Z|eq_unfold\Z")   # premise rule v3: an equation lemma's last component
ROLES = ("instance", "projection", "premise", "axiom", "constructor", "recursor", "class",
         "inductive", "quot", "definition")
REASONS = ("AUX_OF_PARENT", "GENERATED", "NO_VALUE", "SORRY", "NONSTANDARD_AXIOM", "EXCLUDED_BY_SPEC")


class FormatError(ValueError):
    pass


# --- scmdb/4 name identity, reimplemented here independently of the builder (`scmdb/names.py`) ---

def _ckey(kind: str, part) -> bytes:
    b = (part if kind == "s" else str(int(part))).encode("utf-8")
    return kind.encode("ascii") + len(b).to_bytes(4, "little") + b


def _letterlike(v: int) -> bool:
    return ((0x3B1 <= v <= 0x3C9 and v != 0x3BB) or (0x391 <= v <= 0x3A9 and v not in (0x3A0, 0x3A3))
            or 0x3CA <= v <= 0x3FB or 0x1F00 <= v <= 0x1FFE or 0x2100 <= v <= 0x214F
            or 0x1D49C <= v <= 0x1D59F or (0xC0 <= v <= 0xFF and v not in (0xD7, 0xF7))
            or 0x100 <= v <= 0x17F)


def _idfirst(c: str) -> bool:
    return ("a" <= c <= "z" or "A" <= c <= "Z" or c == "_" or _letterlike(ord(c)))


def _idrest(c: str) -> bool:
    v = ord(c)
    return (_idfirst(c) or "0" <= c <= "9" or c in "'!?" or 0x2080 <= v <= 0x2089
            or 0x2090 <= v <= 0x209C or 0x1D62 <= v <= 0x1D6A or v == 0x2C7C)


def _word_start(s: str, i: int) -> bool:
    """Whether an identifier starts at `s[i]`. It does after any character that cannot continue an
    identifier, and also after a run of identifier characters that does not BEGIN like one: the `?` of
    a named hole (`?hrec`), the `!` of a boolean negation (`!b`), a notation token ending in a
    subscript (`⋃₀cs`). Lean reads each of those as a token and then the identifier."""
    if not _idfirst(s[i]):
        return False
    k = i - 1
    while k >= 0 and _idrest(s[k]):
        k -= 1
    return k == i - 1 or not _idfirst(s[k + 1])


def display_parts(parts) -> str:
    """Lean's `Name.toString` (Init/Meta/Defs.lean at v4.33.1). Display only: never a key."""
    if not parts:
        return "[anonymous]"
    last = next((p for k, p in reversed(parts) if k == "s"), None)
    raw = (last is not None and ("✝" in last or last == "_inaccessible" or last == "_hyg")) or \
        list(parts) == [("s", "_")] or (parts[0][0] == "s" and parts[0][1][:1] in ("#", "?"))
    out = []
    for k, p in parts:
        if k == "n":
            out.append(str(int(p)))
        elif raw or (p and _idfirst(p[0]) and all(_idrest(c) for c in p[1:])) or "»" in p:
            out.append(p)
        else:
            out.append("«" + p + "»")
    return ".".join(out)


def user_parts(parts) -> tuple:
    """Lean's `privateToUserName?`: a private name `_private.<module>.<n>.<name>` as its author wrote
    it (everything after the first numeric component), any other name unchanged. The delaborator
    prints a private constant this way (`pp.privateNames false`)."""
    parts = tuple(parts)
    if parts and parts[0] == ("s", "_private"):
        k = next((j for j, (kind, _) in enumerate(parts) if kind == "n"), None)
        if k is not None:
            return parts[k + 1:]
    return parts


def _jsonl(p: Path):
    with open(p, encoding="utf-8") as fh:
        for line in fh:
            yield json.loads(line)


def _h(*parts: bytes) -> bytes:
    h = hashlib.blake2b(digest_size=16)
    for p in parts:
        h.update(len(p).to_bytes(4, "little") + p)
    return h.digest()


def has_comment(s: str) -> bool:
    """Whether Lean text holds a comment (`--`, `/-`) outside a string literal. Written here, apart
    from the builder, so the check does not trust the code that blanked the comments."""
    i, n, in_str = 0, len(s), False
    while i < n:
        c = s[i]
        if in_str:
            if c == "\\":
                i += 2
                continue
            if c == '"':
                in_str = False
        elif c == '"':
            in_str = True
        elif c in "-/" and i + 1 < n and s[i + 1] == "-":
            return True
        i += 1
    return False


CANONICAL_LOCAL = re.compile(r"^[xh][₀₁₂₃₄₅₆₇₈₉]+$")
TEXT_STATUSES = ("ok", "refused", "not_written", "elab_failed", "not_elaborated")


# --- proof references: the source's occurrences in a stored proof's own coordinates ---------------

def blank_comments(text: str, base: int, comments) -> str:
    """`text`, which starts at offset `base` of its file, with every character inside a comment span
    (`comments`, file offsets) replaced by a space, newlines kept."""
    out = list(text)
    for a, b in comments:
        for k in range(max(a, base), min(b, base + len(text))):
            if out[k - base] != "\n":
                out[k - base] = " "
    return "".join(out)


def _balanced(p: str, j: int) -> int:
    """The end of the parenthesised group that opens at `p[j]`, or -1."""
    depth = 0
    for k in range(j, len(p)):
        if p[k] == "(":
            depth += 1
        elif p[k] == ")":
            depth -= 1
            if depth == 0:
                return k + 1
    return -1


class ProofAlignment:
    """How a stored proof was made from its source region, re-derived from the two texts alone.

    The builder (`Canon.rewrite`) takes the declaration's value region with its comments blanked and
    changes it in exactly three ways: a local's written name becomes its canonical one, a line moves
    by whole columns so that the layout still parses after a rename changed a width, and a use of a
    nullary local notation is written out as `(rhs)`. So each SOURCE line is one proof line, after
    its leading spaces the same text except at identifier substitutions to a canonical name and at
    written-out notation. A written-out notation is its right-hand side's own text, so it can span
    lines: the proof then has more lines than its source, all of them inside the `(rhs)`. Anything
    else raises `FormatError`.

    `expansions` are the region offsets `(s, e)` of the private-macro (local notation) uses: the only
    places a written-out notation may stand. `pos(x)` maps a region offset to a proof offset, or None
    when `x` falls strictly inside a substituted identifier or a written-out notation. `written` holds
    each written-out notation's span in the PROOF, `(start, end)`, parentheses included."""

    def __init__(self, region: str, proof: str, expansions=()):
        starts = {}
        for s, e in expansions:
            starts[s] = max(starts.get(s, s), e)
        self.anchors_r, self.anchors_p, self.holes, self.written = [], [], [], []
        self.renames, self.n_subs, self.n_expanded, self.n_shifted = {}, 0, 0, 0
        P = proof
        ro = 0              # the region line's start
        pl = 0              # the proof line's start: always just after a newline of the proof
        lines = region.split("\n")
        for n, r in enumerate(lines):
            if pl > len(P):
                raise FormatError(f"the proof ends before its source's line {n + 1} of {len(lines)}")
            i = len(r) - len(r.lstrip(" "))
            j = pl
            while j < len(P) and P[j] == " ":
                j += 1
            self.n_shifted += (i != j - pl)
            self._anchor(ro + i, j)
            while i < len(r):
                if j >= len(P) or P[j] == "\n":
                    raise FormatError(f"a line ends early at {ro + i}: {r[i:i + 20]!r} against {P[j:j + 20]!r}")
                e = starts.get(ro + i)
                if e is not None and e - ro <= len(r) and r[i] != P[j] and P[j] == "(":
                    j2 = _balanced(P, j)          # the whole proof: a right-hand side may span lines
                    if j2 < 0:
                        raise FormatError(f"a written-out notation at {ro + i} does not close")
                    self.holes.append((ro + i, e))
                    self.written.append((j, j2))
                    i, j = e - ro, j2
                    self.n_expanded += 1
                    self._anchor(ro + i, j)
                    continue
                if _word_start(r, i) and _word_start(P, j):
                    i2, j2 = i + 1, j + 1
                    while i2 < len(r) and _idrest(r[i2]):
                        i2 += 1
                    while j2 < len(P) and _idrest(P[j2]):
                        j2 += 1
                    if r[i:i2] != P[j:j2] and CANONICAL_LOCAL.match(P[j:j2]):
                        # a local's written name can be DOTTED (`have Real.smul_max : …`, `let bI.num`,
                        # a pattern's `hχ'.symm`), and the rename replaces it whole. Take the fewest
                        # components after which source and proof go on alike, so `h.symm` stays a
                        # rename of `h` with its field kept
                        e = i2
                        while (e < len(r) and r[e] == "." and e + 1 < len(r) and _idfirst(r[e + 1])
                               and not (j2 < len(P) and P[j2] == r[e])):
                            e += 1
                            while e < len(r) and _idrest(r[e]):
                                e += 1
                        # `r` is one source line and `P` the whole proof: a line's end is the proof's `\n`
                        if (r[e] if e < len(r) else "\n") == (P[j2] if j2 < len(P) else "\n"):
                            i2 = e
                    w, c = r[i:i2], P[j:j2]
                    if w != c:
                        k = 0
                        if not CANONICAL_LOCAL.match(c):
                            # a notation token can end in identifier characters: `∫⋯∫⁻_s, f` is the
                            # token `∫⋯∫⁻_` then the local `s`, which this lexer reads as one `_s`.
                            # The rename is then of the part after the shared prefix
                            while k < min(len(w), len(c)) and w[k] == c[k]:
                                k += 1
                            if not (0 < k < len(w) and _idfirst(w[k]) and CANONICAL_LOCAL.match(c[k:])):
                                raise FormatError(f"{w!r} at {ro + i} became {c!r}, which is no canonical name")
                            w, c = w[k:], c[k:]
                        if self.renames.setdefault(w, c) != c:
                            raise FormatError(f"{w!r} became both {self.renames[w]!r} and {c!r}")
                        self.holes.append((ro + i + k, ro + i2))
                        self.n_subs += 1
                        self._anchor(ro + i2, j2)
                    i, j = i2, j2
                    continue
                if r[i] != P[j]:
                    raise FormatError(f"the proof differs from its source at {ro + i}: "
                                      f"{r[i:i + 20]!r} against {P[j:j + 20]!r}")
                i += 1
                j += 1
            if j < len(P) and P[j] != "\n":
                raise FormatError(f"a line ends early at {ro + i}: {r[i:i + 20]!r} against {P[j:j + 20]!r}")
            ro += len(r) + 1
            pl = j + 1
        if pl <= len(P):
            raise FormatError(f"the proof goes on after its source ends: {P[pl - 1:pl + 20]!r}")
        if len(set(self.renames.values())) != len(self.renames):
            raise FormatError("two written names share a canonical one")

    def _anchor(self, r: int, p: int) -> None:
        if self.anchors_r and self.anchors_r[-1] == r:
            self.anchors_p[-1] = p
        else:
            self.anchors_r.append(r)
            self.anchors_p.append(p)

    def pos(self, x: int) -> int | None:
        k = bisect.bisect_right(self.holes, (x, float("inf"))) - 1
        if k >= 0 and self.holes[k][0] < x < self.holes[k][1]:
            return None
        k = bisect.bisect_right(self.anchors_r, x) - 1
        if k < 0:
            return x
        return self.anchors_p[k] + (x - self.anchors_r[k])


class Database:
    def __init__(self, path):
        self.path = Path(path)
        self.manifest = json.loads((self.path / "MANIFEST.json").read_text())
        if self.manifest.get("format") not in FORMATS:
            raise FormatError(f"{self.path}: format {self.manifest.get('format')!r}, reader reads {FORMATS}")
        if sys.byteorder != "little":
            raise FormatError("columns are little-endian; this reader does not byteswap")
        self._maps = []
        cols = {}
        for name, code, suf in [("tag", "b", "u8"), *((f"f{k}", "q", "i64") for k in range(5)),
                                ("lvl", "q", "i64")]:
            cols[name] = self._mmap(self.path / "dag" / f"{name}.{suf}", code)
        self.tag = cols["tag"]
        self.F = [cols[f"f{k}"] for k in range(5)]
        self.lvl = cols["lvl"]
        self._names = self._levels = self._strs = self._consts = self._nstr = None

    def _mmap(self, p: Path, code: str):
        if p.stat().st_size == 0:
            return memoryview(b"").cast(code)
        with open(p, "rb") as fh:
            m = mmap.mmap(fh.fileno(), 0, access=mmap.ACCESS_READ)
        self._maps.append(m)
        return memoryview(m).cast(code)

    # ---- tables ------------------------------------------------------------------------------
    @property
    def database_id(self) -> str:
        return self.manifest["database_id"]

    @property
    def names(self) -> list:
        if self._names is None:
            self._names = [None, *_jsonl(self.path / "names.jsonl")]
        return self._names

    def name(self, i: int) -> str:
        if self._nstr is None:
            self._nstr = {0: ""}
        s = self._nstr.get(i)
        if s is None:
            chain = []
            j = i
            while j and j not in self._nstr:
                chain.append(j)
                j = self.names[j][0]
            for j in reversed(chain):
                p = self._nstr[self.names[j][0]]
                part = self.names[j][2]
                self._nstr[j] = (p + "." if p else "") + str(part)
            s = self._nstr[i]
        return s

    @property
    def levels(self) -> list:
        if self._levels is None:
            self._levels = list(_jsonl(self.path / "levels.jsonl"))
        return self._levels

    @property
    def strs(self) -> list:
        if self._strs is None:
            self._strs = list(_jsonl(self.path / "dag" / "strs.jsonl"))
        return self._strs

    @property
    def constants(self) -> list:
        if self._consts is None:
            self._consts = list(_jsonl(self.path / "constants.jsonl"))
        return self._consts

    def rows(self):
        return _jsonl(self.path / "rows.jsonl")

    def exclusions(self):
        return _jsonl(self.path / "exclusions.jsonl")

    # ---- the text layer (scmdb/4, corpus_v5d): statements and proofs as TEXT ------------------
    @property
    def has_text(self) -> bool:
        return bool((self.manifest.get("text") or {}).get("text_layer"))

    def renders(self):
        """Every render: `{c, form, level, status, text, spans, locals, tries, err}`, code points."""
        return _jsonl(self.path / "text" / "renders.jsonl")

    def text_rows(self):
        """One per row of `rows()`, in order: `{row, c, module, status, stmt, proof, renamed, check,
        raw, tags}`. `status` is `ok`, `refused`, `not_written`, `elab_failed` or `not_elaborated`."""
        return _jsonl(self.path / "text" / "rows.jsonl")

    def render(self, c: int, form: str | None = None) -> dict | None:
        """A constant's render: `form` given, or `stmt` before `sig`."""
        if getattr(self, "_renders", None) is None:
            self._renders = {(r["c"], r["form"]): r for r in self.renders()}
        forms = (form,) if form else ("stmt", "sig")
        return next((self._renders[(c, f)] for f in forms if (c, f) in self._renders), None)

    def row_text(self, i: int) -> dict:
        """Row `i`'s text: its text row, with the statement's render beside it."""
        if getattr(self, "_trows", None) is None:
            self._trows = list(self.text_rows())
        t = dict(self._trows[i])
        t["statement"] = self.render(t["c"], t["stmt"]) if t.get("stmt") else None
        return t

    def source(self, module: str) -> str:
        return (self.path / "text" / "src" / f"{module}.lean").read_text()

    def module_records(self, module: str):
        """A module's text records (`decl`, `occ`, `local`, `comment`, `tactic`, `macro`, `render`,
        `row`, `check`), offsets in code points of `source(module)`."""
        return _jsonl(self.path / "text" / "modules" / f"{module}.jsonl")

    def _module(self, module: str) -> dict:
        """One module's records, indexed for proof references (the last module asked for is kept):
        its source, the `decl` records by constant, its comment spans, every other span record by
        `(kind, command)`, and the local-notation uses (private macros) by command."""
        cache = getattr(self, "_modcache", None)
        if cache is not None and cache[0] == module:
            return cache[1]
        decls, comments, by_cmd, notation = {}, [], {}, {}
        for o in self.module_records(module):
            t = o["t"]
            if t == "decl":
                for c in o["consts"]:
                    decls.setdefault(c, []).append(o)
            elif t == "comment":
                comments.append((o["s"], o["e"]))
            elif "cmd" in o and "s" in o:
                by_cmd.setdefault((t, o["cmd"]), []).append(o)
                if t == "macro" and o["kind"] and o["kind"][0] == ["s", "_private"]:
                    notation.setdefault(o["cmd"], []).append((o["s"], o["e"]))
        m = {"src": self.source(module), "decls": decls, "comments": comments, "by_cmd": by_cmd,
             "notation": notation}
        self._modcache = (module, m)
        return m

    def proof_alignment(self, t: dict) -> tuple:
        """Text row `t`'s proof against its source: `(ProofAlignment, s, e, module index, decl)`, where
        `[s, e)` is the source span the proof was made from (the declaration's value region to the
        end of its command). Raises FormatError when the proof is not that span rewritten as
        `ProofAlignment` allows."""
        m = self._module(t["module"])
        ds = [d for d in m["decls"].get(t["c"], ()) if "value" in d["regions"]]
        if len(ds) != 1:
            raise FormatError(f"row {t['row']}: {len(ds)} declarations with a value carry constant {t['c']}")
        d = ds[0]
        s, e = d["regions"]["value"][0], d["e"]
        region = blank_comments(m["src"][s:e], s, [c for c in m["comments"] if c[1] > s and c[0] < e])
        uses = [(a - s, b - s) for a, b in m["notation"].get(d["cmd"], ()) if s <= a and b <= e]
        return ProofAlignment(region, t["proof"], uses), s, e, m, d

    def proof_records_of(self, t: dict, kinds=("occ",)) -> list | None:
        """Text row `t`'s source records of the given kinds (`occ`, `tactic`, `local`, `macro`) whose
        span lies in the source span its proof was made from, with `s`/`e` mapped into the proof's
        own code points and every other field kept. None for a row with no proof. Raises FormatError
        if the proof cannot be aligned, or a record's end falls inside a renamed name or a
        written-out notation (a record's ends are syntax boundaries, so none should).

        With `occ`, a written-out local notation's own references come too. The source records the
        constants its right-hand side spells only through the notation, over the whole use, and the
        written-out text exists only in the proof. So they are the row check's references
        (`row_refs`) inside each written-out span (`ProofAlignment.written`), already in the proof's
        code points, marked `"row": true`."""
        if not t.get("proof"):
            return None
        al, s, e, m, d = self.proof_alignment(t)
        out = []
        for k in kinds:
            for o in m["by_cmd"].get((k, d["cmd"]), ()):
                if not (s <= o["s"] and o["e"] <= e):
                    continue
                a, b = al.pos(o["s"] - s), al.pos(o["e"] - s)
                if a is None or b is None:
                    raise FormatError(f"row {t['row']}: the {k} record at {o['s']} ends inside a rewritten name")
                out.append({**o, "s": a, "e": b})
        if "occ" in kinds and al.written:
            for o in t.get("row_refs") or ():
                if any(a <= o["s"] and o["e"] <= b for a, b in al.written):
                    out.append({"t": "occ", "cmd": d["cmd"], **o, "row": True})
        return out

    def proof_refs_of(self, t: dict, locals_too: bool = False) -> list | None:
        """The references inside text row `t`'s proof, in the proof's own code points.

        They are the declaration's `occ` records in the source span its proof was made from
        (`proof_records_of`): each constant (and each local, with `locals_too`) the elaborator's info
        trees recorded there, with every field kept (`const` or `fvar`, `prov`, `kind`, `original`,
        `macro`, `tactic`, `binder`). An `original` occurrence reads exactly the source's text at its
        mapped span (`verify` checks it); a synthetic one spans the syntax a macro or notation made
        it from. Inside a written-out local notation they are the row check's (`"row": true`). None
        for a row with no proof."""
        recs = self.proof_records_of(t, ("occ",))
        if recs is None:
            return None
        return [o for o in recs if "const" in o or locals_too]

    def statement_refs_of(self, t: dict) -> list | None:
        """The references in text row `t`'s statement: its render's spans that name a constant,
        `[s, e, kind, const_id, pos]` in the statement text's code points (`head`, `head_abbrev`,
        `notation`, `label`). None when the row has no statement text."""
        r = self.render(t["c"], t["stmt"]) if t.get("stmt") else None
        if r is None or r.get("text") is None:
            return None
        return [sp for sp in r["spans"] if sp[3] is not None]

    def ambient(self):
        return _jsonl(self.path / "ambient.jsonl")

    # ---- expressions --------------------------------------------------------------------------
    def __len__(self) -> int:
        return len(self.tag)

    def node(self, i: int) -> tuple:
        """(tag, *fields) with names as strings and children as ids — the decoded view."""
        t = self.tag[i]
        f = [self.F[k][i] for k in range(5)]
        if t == 0:
            return ("bvar", f[0])
        if t == 1:
            return ("sort", f[0])
        if t == 2:
            return ("const", self.name(f[0]), tuple(self.lvl[f[1]:f[1] + f[2]]))
        if t == 3:
            return ("app", f[0], f[1])
        if t in (4, 5):
            return (TAGS[t], self.name(f[0]), BINDERS[f[1]], f[2], f[3])
        if t == 6:
            return ("let", self.name(f[0]), f[1], f[2], f[3], bool(f[4]))
        if t == 7:
            return ("nat", int(self.strs[f[0]]))
        if t == 8:
            return ("str", self.strs[f[0]])
        if t == 9:
            return ("mdata", json.loads(self.strs[f[0]]), f[1])
        if t == 10:
            return ("proj", self.name(f[0]), f[1], f[2])
        return (TAGS[t],)

    def merkle_of(self, i: int) -> bytes:
        """The stored 16-byte merkle digest of node i (identical terms <=> equal digests)."""
        if not hasattr(self, "_mk"):
            self._mk = self._mmap(self.path / "dag" / "merkle.b16", "B")
        return bytes(self._mk[16 * i:16 * i + 16])

    def alpha_of(self, i: int) -> bytes:
        """The stored 16-byte alpha digest of node i (alpha-equivalent terms <=> equal digests)."""
        if not hasattr(self, "_al"):
            self._al = self._mmap(self.path / "dag" / "alpha.b16", "B")
        return bytes(self._al[16 * i:16 * i + 16])

    def children(self, i: int) -> tuple:
        return tuple(self.F[k][i] for k in KIDS.get(self.tag[i], ()))

    def reachable(self, root: int) -> set:
        seen, st = set(), [root]
        while st:
            v = st.pop()
            if v not in seen:
                seen.add(v)
                st.extend(self.children(v))
        return seen

    def const_names(self, root: int) -> set:
        """Name ids of every const node under `root`."""
        return {self.F[0][v] for v in self.reachable(root) if self.tag[v] == 2}

    def tree(self, root: int, budget: int = 1_000_000):
        """Nested-tuple TREE view (sharing expanded). Refuses above `budget` nodes rather than
        silently materialising an exponential term."""
        count = 0

        def go(i):
            nonlocal count
            count += 1
            if count > budget:
                raise OverflowError(f"tree of {root} exceeds {budget} nodes")
            n = self.node(i)
            kids = KIDS.get(self.tag[i], ())
            if not kids:
                return n
            n = list(n)
            for k in kids:
                n[1 + k] = go(self.F[k][i])
            return tuple(n)
        return go(root)

    # ---- the declaration base (Article 12): closure and the cross-database key ------------------
    def constructors(self) -> dict:
        """inductive const id -> its constructors' const ids (a constructor's name is its type's name
        plus one component)."""
        if not hasattr(self, "_ctors"):
            by_name = self._by_name()
            out: dict = {}
            for c in self.constants:
                if c["kind"] == "ctor":
                    p = by_name.get(self.names[c["name"]][0])
                    if p is not None:
                        out.setdefault(p, []).append(c["id"])
            self._ctors = out
        return self._ctors

    def _non_internal(self, ids, memo: dict) -> set:
        C = self.constants
        out = set()
        for x in ids:
            if not self._expands(x):
                out.add(x)
                continue
            if x not in memo:
                acc, seen, st = set(), {x}, list(C[x]["refs"])
                while st:
                    r = st.pop()
                    if r in seen:
                        continue
                    seen.add(r)
                    if self._expands(r):
                        st.extend(C[r]["refs"])
                    else:
                        acc.add(r)
                memo[x] = acc
            out |= memo[x]
        return out

    def closure(self, seed, k: int | None = None, graph: str = "type+ctor") -> dict:
        """{const_id: depth} for every constant within depth k of `seed` (depth 1 = the seed itself;
        k=None = the whole closure). Edges, internal auxiliaries always replaced by what they reach:
          type       a constant -> the constants its TYPE mentions (`type_refs`)
          type+ctor  also an inductive/structure/class -> its constructors and THEIR types (its
                     fields; a structure's own type does not mention them)
          full       a constant -> `refs` (type AND value: definitions unfold into their bodies), and
                     an inductive -> its constructors and their `refs` (Lean's used-constants of an
                     inductive is its type only), so type ⊆ type+ctor ⊆ full for every seed"""
        if graph not in GRAPHS:
            raise ValueError(f"graph {graph!r}; one of {GRAPHS}")
        C = self.constants
        if "type_refs" not in C[0]:
            raise FormatError(f"closure needs type_refs (format scmdb/3; this is "
                              f"{self.manifest['format']})")
        ctors = self.constructors() if graph != "type" else {}
        memo: dict = {}

        def step(x):
            c = C[x]
            col = "refs" if graph == "full" else "type_refs"
            nxt = set(c[col])
            for y in ctors.get(x, ()):
                nxt.add(y)
                nxt |= set(C[y][col])
            nxt.discard(x)
            return self._non_internal(nxt, memo)
        depth = {x: 1 for x in self._non_internal(set(seed), memo)}
        frontier, d = list(depth), 1
        while frontier and (k is None or d < k):
            d += 1
            nxt = set()
            for x in frontier:
                nxt |= step(x)
            frontier = [x for x in nxt if x not in depth]
            for x in frontier:
                depth[x] = d
        return depth

    # ---- scmdb/4: names by components, and declarations by decl_uid ----------------------------
    def parts(self, i: int) -> tuple:
        """Name id i as its components, ((kind, part), ...)."""
        out = []
        while i:
            parent, kind, part = self.names[i][:3]
            out.append((kind, part))
            i = parent
        return tuple(reversed(out))

    def name_key(self, i: int) -> bytes:
        if not hasattr(self, "_nk"):
            self._nk = {0: b""}
        k = self._nk.get(i)
        if k is None:
            parent, kind, part = self.names[i][:3]
            k = self._nk[i] = self.name_key(parent) + _ckey(kind, part)
        return k

    def display(self, i: int) -> str:
        """Name id i as Lean prints it. Display only: `name_key`/`decl_uid` are the keys."""
        return display_parts(self.parts(i))

    def rederive_decl_uid(self, c: dict) -> str:
        mk = b"" if c.get("is_reserved") else b"".join(_ckey("s", x) for x in c["module"].split("."))
        tm = self.merkle_of(c["type"]) if c["type"] is not None else b""
        return hashlib.blake2b(b"decl_uid/1\x00" + mk + b"\x00" + self.name_key(c["name"]) + b"\x00" + tm,
                               digest_size=16).hexdigest()

    def decl_uid(self, i: int) -> str:
        """Constant i's identity across databases (scmdb/4): module, name and type merkle. A
        `const_id` is only a position within ONE database."""
        return self.constants[i]["decl_uid"]

    def by_uid(self, uid: str):
        """The const id with this `decl_uid`, or None."""
        if not hasattr(self, "_by_uid"):
            self._by_uid = {c["decl_uid"]: c["id"] for c in self.constants}
        return self._by_uid.get(uid)

    def key(self, i: int) -> tuple:
        """The scmdb/3 CROSS-DATABASE key of constant i: (full name, merkle of its type, hex). It
        cannot tell two same-named declarations with identical types apart, which the FLT workspace
        has; scmdb/4 databases should be joined by `decl_uid`."""
        c = self.constants[i]
        return (self.name(c["name"]), self.merkle_of(c["type"]).hex() if c["type"] is not None else "")

    def lookup(self, key: tuple):
        """const id with this cross-database key, or None (absent, or present with a DIFFERENT type —
        a pin mismatch, which a join must refuse rather than paper over)."""
        if not hasattr(self, "_by_str"):
            self._by_str = {self.name(c["name"]): c["id"] for c in self.constants}
        i = self._by_str.get(key[0])
        return i if i is not None and self.key(i) == key else None

    # ---- premise rule v3: equation lemmas are kept, not dissolved -------------------------------
    def _eqn_parents(self) -> list:
        """For each constant, the declaration it is an equation lemma of under premise rule v3, else
        None: its last name component is `eq_<n>`, `eq_def` or `eq_unfold`, and its parent name is a
        NON-internal constant of this database (docs/FORMAT.md); or (Phase B) a definition's `eqns`,
        the lemmas Lean answered for it, lists it, when the name rule gave it no parent. Re-derived
        here, independently of the builder (`scmdb/stages/examples.py`)."""
        if not hasattr(self, "_eqp"):
            by_name = self._by_name()
            out = [None] * len(self.constants)
            for c in self.constants:
                ps = self.parts(c["user_name"])
                if ps and ps[-1][0] == "s" and _EQN_SUFFIX.match(str(ps[-1][1])):
                    p = by_name.get(self.names[c["name"]][0])
                    if p is not None and not self.constants[p]["is_internal"]:
                        out[c["id"]] = p
            for c in self.constants:
                for i in c.get("eqns") or ():
                    if out[i] is None:
                        out[i] = c["id"]
            self._eqp = out
        return self._eqp

    def _expands(self, x: int) -> bool:
        """Whether constant x is replaced by what it reaches, under this database's premise rule:
        every internal auxiliary up to v2; under v3 an equation lemma of a non-internal declaration
        is kept as a constant of its own."""
        if not self.constants[x]["is_internal"]:
            return False
        return self.manifest.get("premise_rule") != "v3" or self._eqn_parents()[x] is None

    # ---- scmdb/5: the relations tables, re-derived ---------------------------------------------
    def relation_rows(self, name: str) -> list:
        """The lines of `relations/<name>.jsonl` (scmdb/5), parsed."""
        p = self.path / "relations" / f"{name}.jsonl"
        return [json.loads(l) for l in p.read_text().splitlines()] if p.exists() else []

    def _rederive_equations(self) -> list:
        eqp, acc = self._eqn_parents(), {}
        for i, d in enumerate(eqp):
            if d is not None:
                acc.setdefault(d, []).append(i)
        return [{"decl": d, "lemmas": sorted(acc[d])} for d in sorted(acc)]

    def _rederive_aliases(self) -> list:
        """Aliases from the DECODED dag (names as strings), independently of the builder."""
        by_str = {self.name(c["name"]): c["id"] for c in self.constants}
        out = []

        def spine(v):
            args = []
            while self.node(v)[0] == "app":
                _, f, a = self.node(v)
                args.append(a)
                v = f
            return v, args[::-1]

        for c in self.constants:
            v = c["value"]
            if v is None:
                continue
            nd = self.node(v)
            if nd[0] == "const":
                t = by_str.get(nd[1])
                if (t is not None and t != c["id"]
                        and self.merkle_of(self.constants[t]["type"]) == self.merkle_of(c["type"])):
                    out.append({"alias": c["id"], "target": t, "kind": "alias"})
                continue
            lam, b = 0, v
            while self.node(b)[0] == "lam":
                b, lam = self.node(b)[4], lam + 1
            h, args = spine(b)
            hn = self.node(h)
            if hn[0] != "const" or hn[1] not in ("Iff.mp", "Iff.mpr") or len(args) not in (3, 4):
                continue
            own = lam - (1 if len(args) == 4 else 0)
            if len(args) == 4 and self.node(args[3]) != ("bvar", 0):
                continue
            h2, a2 = spine(args[2])
            n2 = self.node(h2)
            want = [("bvar", lam - 1 - k) for k in range(own)]
            if n2[0] != "const" or [self.node(x) for x in a2] != want:
                continue
            t = by_str.get(n2[1])
            if t is not None and t != c["id"]:
                out.append({"alias": c["id"], "target": t,
                            "kind": "iff_mp" if hn[1] == "Iff.mp" else "iff_mpr"})
        return sorted(out, key=lambda a: a["alias"])

    def _verify_relations(self, check) -> None:
        m = self.manifest
        feats = set(m.get("features") or ())
        want = {"premise_rule_" + str(m.get("premise_rule")), "relations"}
        if self.has_text:
            want.add("text_layer")
        generated = [c for c in self.constants if c.get("generated")]
        if generated:
            want.add("eqns")
        # `row_check_kernel` is the builder's statement of how the rows were checked; the text checks
        # hold it to account (`rows_checked_against_the_kernel_type`)
        check("features_declared", feats - {"row_check_kernel"} == want,
              features=sorted(feats), expected=sorted(want))
        if generated:
            # (corpus v5e, `eqns`) a generated constant is an equation lemma of a database definition, or
            # a constant such a lemma mentions; and every definition a row shows has lemmas
            is_eqn = lambda c: bool(_EQN_SUFFIX.match(str(self.parts(c["name"])[-1][1])))
            # reached from an equation lemma through generated constants, at any depth: a splitter's
            # `_sparseCasesOn_1` is mentioned by the splitter, which the lemma mentions
            gen_ids = {c["id"] for c in generated}
            mentioned, todo = set(), [r for c in generated if is_eqn(c) for r in c["refs"]]
            while todo:
                r = todo.pop()
                if r not in mentioned:
                    mentioned.add(r)
                    if r in gen_ids:
                        todo.extend(self.constants[r]["refs"])
            stray = [display_parts(self.parts(c["name"])) for c in generated
                     if not is_eqn(c) and c["id"] not in mentioned]
            check("generated_constants_are_equations", not stray, bad=stray[:5], n_bad=len(stray),
                  n_generated=len(generated))
            have = {r["decl"] for r in self.relation_rows("equations")}
            # a definition a reader could be shown, as the eqns stage asks (Eqns.lean `eqnCandidate`): not
            # an internal detail (`_auto_1`), a matcher, a no-confusion, a reserved name or an auxiliary
            # recursor; instances and projections have their own roles
            showable = lambda c: (c["kind"] == "def" and not (c["is_internal"] or c["is_matcher"]
                                  or c["is_no_confusion"] or c["is_reserved"] or c["is_aux_recursor"]))
            referenced, shown = set(), set()
            for r in self.rows():
                for x, role, side in r["references"]:
                    referenced.add(x)
                    if role == "definition" and showable(self.constants[x]):
                        shown.add(x)
            # one step further: a referenced constant is shown by its statement, with the definitions in it
            # (`omega`'s certificate lemmas state facts about definitions no row references)
            step = {y for x in referenced for y in self.constants[x]["type_refs"]
                    if showable(self.constants[y]) and self.role(self.constants[y]) == "definition"} - shown
            missing = sorted((shown | step) - have)
            check("referenced_definitions_have_equations",
                  len(missing) <= 0.01 * max(1, len(shown | step)),
                  n_referenced=len(shown), n_statement_step=len(step), n_missing=len(missing),
                  missing=[display_parts(self.parts(self.constants[x]["name"])) for x in missing[:10]])
        if (self.path / "relations" / "structures.jsonl").exists():
            # (corpus v5e Phase B) each structure row re-derived from its constant's `structure`, and every
            # projection's `proj` names a constructor of a structure whose fields list it at that index
            want_s = []
            for c in self.constants:
                st = c.get("structure")
                if st is not None:
                    ctors = c.get("ctors") or []
                    want_s.append({"struct": c["id"], "ctor": ctors[0] if len(ctors) == 1 else None,
                                   "fields": st["fields"], "parents": st["parents"],
                                   "is_class": bool(c.get("is_class"))})
            got_s = self.relation_rows("structures")
            check("structures_rederived", got_s == want_s, n=len(want_s), n_stored=len(got_s))
            field_at = {}
            for r in want_s:
                if r["ctor"] is not None:
                    for k, f in enumerate(r["fields"]):
                        field_at[(r["ctor"], k)] = f
            struct_ctors = {r["ctor"] for r in want_s}
            bad_p = [c["id"] for c in self.constants if c.get("proj") is not None
                     and c["proj"][0] in struct_ctors
                     and field_at.get((c["proj"][0], c["proj"][2])) != c["id"]]
            check("projections_are_their_structures_fields", not bad_p, bad=bad_p[:5], n_bad=len(bad_p),
                  n_projections=sum(1 for c in self.constants if c.get("proj") is not None))
        got_e = self.relation_rows("equations")
        der_e = self._rederive_equations()
        check("equations_index_rederived", got_e == der_e, n=len(der_e), n_stored=len(got_e))
        got_a = self.relation_rows("aliases")
        der_a = self._rederive_aliases()
        bad = [a for a in got_a if a not in der_a] + [a for a in der_a if a not in got_a]
        check("aliases_rederived", not bad, n=len(der_a), bad=bad[:5], n_bad=len(bad))

    # ---- roles (premise rule v2) ---------------------------------------------------------------
    @staticmethod
    def role(c: dict) -> str:
        """The v2 role of a constant (docs/FORMAT.md) — first match wins."""
        for r, test in (("instance", c["is_instance"]), ("projection", c["is_projection"]),
                        ("premise", c["is_prop_type"]), ("axiom", c["kind"] == "axiom"),
                        ("constructor", c["kind"] == "ctor"),
                        ("recursor", c["kind"] == "rec" or c["is_aux_recursor"]),
                        ("class", c["kind"] == "induct" and c["is_class"]),
                        ("inductive", c["kind"] == "induct"), ("quot", c["kind"] == "quot")):
            if test:
                return r
        return "definition"

    def side_constants(self, root: int, self_id: int, expand) -> set:
        """Const ids a statement/proof reaches: its const nodes, internal auxiliaries replaced by
        what they reach (`expand`), the declaration itself excluded."""
        by_name = self._by_name()
        acc = set()
        for n in self.const_names(root):
            x = by_name[n]
            acc |= expand(x) if self._expands(x) else {x}
        acc.discard(self_id)
        return acc

    def _by_name(self) -> dict:
        if not hasattr(self, "_bn"):
            self._bn = {c["name"]: c["id"] for c in self.constants}
        return self._bn

    def _verify_references(self, rows, C, expand, m, check) -> None:
        """THE CONSTITUTION'S INVARIANT (Articles 1-3): every constant a statement or proof uses is a
        reference of its row — premise, vocabulary, or one of the corpus's DECLARED ambient names —
        with its role and side re-derived here from the DAG."""
        bad_refs, not_ref, amb_rows, bad_eqs = [], [], 0, []
        for r in rows:
            i = r["const"]
            on_s = self.side_constants(r["statement"], i, expand)
            on_p = self.side_constants(r["proof"], i, expand)
            want = [[x, self.role(C[x]), (1 if x in on_s else 0) | (2 if x in on_p else 0)]
                    for x in sorted(on_s | on_p)]
            if want != r["references"]:
                bad_refs.append(r["name"])
            if m.get("premise_rule") == "v3":
                eqp = self._eqn_parents()
                eqs = [[x, sd] for x, _, sd in want if eqp[x] is not None]
                if eqs != r.get("equations") or sorted({eqp[x] for x, sd in eqs if sd & 2}) != r.get("unfolds"):
                    bad_eqs.append(r["name"])
            if (on_s | on_p) - set(r["premises"]) - set(r["vocabulary"]) - set(r["ambient"]):
                not_ref.append(r["name"])
            amb_rows += bool(r["ambient"])
        check("references_rederived", not bad_refs, bad=bad_refs[:5], n_bad=len(bad_refs))
        if m.get("premise_rule") == "v3":
            check("unfolds_rederived", not bad_eqs, bad=bad_eqs[:5], n_bad=len(bad_eqs))
        check("every_const_node_is_a_reference", not not_ref, bad=not_ref[:5], n_bad=len(not_ref))
        declared = set(m["boundary"]["ambient_constants"])
        undeclared = {self.name(C[x]["name"]) for r in rows for x in r["ambient"]} - declared
        check("row_ambient_is_declared", not undeclared, n_rows_with_ambient=amb_rows,
              undeclared=sorted(undeclared)[:10])

    # ---- verification -------------------------------------------------------------------------
    def _verify_text(self, rows, check) -> None:
        """The text layer's guarantees, each re-derived from the files alone."""
        C = self.constants
        R = list(self.renders())
        T = list(self.text_rows())
        check("text_rows_aligned", len(T) == len(rows) and all(t["row"] == i and t["c"] == r["const"]
              for i, (t, r) in enumerate(zip(T, rows))), n_rows=len(rows), n_text_rows=len(T))
        byc = {(r["c"], r["form"]) for r in R}
        bad_status = [t["row"] for t in T if t["status"] not in TEXT_STATUSES
                      or (t["status"] == "ok" and not (t.get("proof") and (t["c"], t.get("stmt")) in byc))]
        check("text_status_accounted", not bad_status, bad=bad_status[:5],
              counts={s: sum(t["status"] == s for t in T) for s in TEXT_STATUSES})
        bad_ref = [r["c"] for r in R if not 0 <= r["c"] < len(C)
                   or any(sp[3] is not None and not 0 <= sp[3] < len(C) for sp in r["spans"])]
        check("render_refs_resolve", not bad_ref, bad=bad_ref[:5], n_renders=len(R))
        # every span lies inside its text, and a HEAD span's text is its constant's own name, as
        # Lean prints it (`@` and a universe suffix `.{u}` aside); an abbreviated head is a dotted
        # suffix of it. So a span that points at the wrong constant fails, however it got there.
        ill, wrong = [], []
        for r in R:
            n = len(r["text"])
            ill += [(r["c"], r["form"], a, b) for a, b, *_ in (*r["spans"], *r["locals"])
                    if not 0 <= a <= b <= n]
            for a, b, kind, c, _ in r["spans"]:
                if kind not in ("head", "head_abbrev") or c is None or not (0 <= c < len(C) and 0 <= a <= b <= n):
                    continue
                t = r["text"][a:b]
                t = (t[1:] if t.startswith("@") else t).split(".{")[0]
                d = display_parts(user_parts(self.parts(C[c]["name"])))
                if not (t == d if kind == "head" else (t != "" and d.endswith("." + t))):
                    wrong.append((r["c"], r["form"], t, d))
        check("render_spans_in_range", not ill, bad=ill[:5], n_bad=len(ill))
        check("render_heads_resolve", not wrong, bad=wrong[:5], n_bad=len(wrong),
              n_heads=sum(sp[2] in ("head", "head_abbrev") for r in R for sp in r["spans"]))
        dup = len(byc) != len(R)
        check("one_render_per_constant_and_form", not dup)
        # every constant a row references has a render record (its text, or the refusal saying why
        # not), whatever its role: a view may show any of them as a BASE slot
        have = {c for c, _ in byc}
        unrendered = sorted({c for r in rows for c, _role, _side in r.get("references", ())} - have)
        check("references_rendered", not unrendered, n_bad=len(unrendered), bad=unrendered[:10])
        commented = ([("render", r["c"]) for r in R if has_comment(r["text"])]
                     + [("proof", t["row"]) for t in T if t.get("proof") and has_comment(t["proof"])])
        check("text_has_no_comment", not commented, bad=commented[:5])
        # the verdicts that count as faithful: identity with the stored type when the rows were checked
        # against it (`row_check_kernel`, corpus v5e, D10); v5d's wider set otherwise
        kernel = "row_check_kernel" in (self.manifest.get("features") or ())
        ok_st = (IDENTITY if kernel else ("exact", "alpha", "alpha_norm", "alpha_univ", "alpha_aux", "defeq_inst"))
        if kernel:
            not_identity = [t["row"] for t in T if t.get("status") == "ok" and t.get("check") not in IDENTITY]
            check("rows_checked_against_the_kernel_type", not not_identity, bad=not_identity[:5],
                  n_bad=len(not_identity))
        noncanon = [(r["c"], loc[3]) for r in R if r["status"] in ok_st for loc in r["locals"]
                    if not CANONICAL_LOCAL.match(display_parts(loc[3])) and "_scmdb" not in display_parts(loc[3])]
        noncanon += [(t["row"], b) for t in T for _, b in (t.get("renamed") or []) if not CANONICAL_LOCAL.match(b)]
        check("locals_are_canonical", not noncanon, bad=noncanon[:5], n_bad=len(noncanon))
        # the source records: every occurrence comes from the elaborator's info trees, or (`syntax`)
        # from an identifier of the command's syntax that no info node accounts for, which Lean's own
        # resolver resolved (GAP-M2-036), never from matching text. Each names a constant of this
        # database; every span lies inside its file; and the file is the one the records were made
        # from, since every offset depends on it
        provs = {"term", "field", "auxlocal", "fvar", "option", "docelab", "syntax"}
        bad_prov, bad_const, bad_span, bad_file, n_occ = [], [], [], [], 0
        for f in sorted((self.path / "text" / "modules").glob("*.jsonl")):
            mod = f.name[:-len(".jsonl")]
            chars = None
            for o in _jsonl(f):
                if o["t"] == "file":
                    chars = o["chars"]
                    src = (self.path / "text" / "src" / f"{mod}.lean").read_bytes()
                    if hashlib.sha256(src).hexdigest() != o["sha256"] or len(src) != o["bytes"]:
                        bad_file.append(mod)
                    continue
                if o["t"] == "occ":
                    n_occ += 1
                    if o["prov"] not in provs:
                        bad_prov.append((mod, o["s"], o["prov"]))
                    c = o.get("const")
                    if (o["prov"] in ("term", "field", "auxlocal", "syntax")
                            and not (isinstance(c, int) and 0 <= c < len(C))):
                        bad_const.append((mod, o["s"], c))
                if "s" in o and chars is not None and not 0 <= o["s"] <= o["e"] <= chars:
                    bad_span.append((mod, o["t"], o["s"], o["e"]))
        # a written-out notation's references, which the row check recorded in the proof itself
        # (`row_refs`): from the info trees like every other, each naming a constant of this
        # database, and inside its proof
        bad_rr, n_rr = [], 0
        for t in T:
            for o in t.get("row_refs") or ():
                n_rr += 1
                c = o.get("const")
                if (o.get("prov") not in provs or not (isinstance(c, int) and 0 <= c < len(C))
                        or not 0 <= o["s"] <= o["e"] <= len(t.get("proof") or "")):
                    bad_rr.append((t["row"], o.get("s"), o.get("prov"), c))
        check("source_files_match", not bad_file, bad=bad_file[:5])
        check("occurrences_from_info_trees", not bad_prov, bad=bad_prov[:5], n_occ=n_occ)
        check("row_references_resolve", not bad_rr, bad=bad_rr[:5], n_row_refs=n_rr,
              n_rows=sum(1 for t in T if "row_refs" in t))
        check("occurrences_resolve", not bad_const, bad=bad_const[:5])
        check("source_spans_in_range", not bad_span, bad=bad_span[:5])
        # every served proof is its source span with comments blanked, rewritten only by the
        # canonical rename, the layout moves that keep it parsing, and written-out local notation
        # (`ProofAlignment`); and every constant the info trees recorded in it reads the same text
        # at its mapped span. So a proof's references are exact in the proof's own coordinates.
        bad_align, bad_map, n_ok, n_mapped, n_subs, n_out = [], [], 0, 0, 0, 0
        no_rr, n_placed = [], 0
        for t in sorted((t for t in T if t["status"] == "ok"), key=lambda t: (t["module"], t["row"])):
            n_ok += 1
            try:
                al, s, e, mrec, d = self.proof_alignment(t)
            except FormatError as ex:
                bad_align.append((t["row"], str(ex)[:160]))
                continue
            n_subs += al.n_subs
            n_out += al.n_expanded
            # a proof that writes out local notation carries its row check's references, or the
            # constants the written-out text spells would have no span of their own
            if al.n_expanded and "row_refs" not in t:
                no_rr.append(t["row"])
            n_placed += sum(1 for o in t.get("row_refs") or ()
                            if any(a <= o["s"] and o["e"] <= b for a, b in al.written))
            for o in mrec["by_cmd"].get(("occ", d["cmd"]), ()):
                if "const" not in o or not (s <= o["s"] and o["e"] <= e):
                    continue
                a, b = al.pos(o["s"] - s), al.pos(o["e"] - s)
                if a is None or b is None or (o["original"] and t["proof"][a:b] != mrec["src"][o["s"]:o["e"]]):
                    bad_map.append((t["row"], o["s"], mrec["src"][o["s"]:o["e"]][:40]))
                else:
                    n_mapped += 1
        self._modcache = None
        check("proof_is_rewritten_source", not bad_align, bad=bad_align[:5], n_bad=len(bad_align),
              n_rows=n_ok, n_renamed=n_subs, n_written_out=n_out)
        check("proof_references_map", not bad_map, bad=bad_map[:5], n_bad=len(bad_map), n_mapped=n_mapped)
        check("written_out_rows_have_row_refs", not no_rr, bad=no_rr[:5], n_bad=len(no_rr),
              n_placed=n_placed)

    def verify(self, digests: bool = True) -> dict:
        """Every check the release gate runs. Returns {check: {"ok": bool, ...}}."""
        out = {}
        m = self.manifest

        def check(name, ok, **info):
            out[name] = {"ok": bool(ok), **info}

        # files and database_id, each file hashed in chunks: at v5d's scale a column is tens of GB
        def sha256_of(p: Path) -> str:
            h = hashlib.sha256()
            with open(p, "rb") as fh:
                for chunk in iter(lambda: fh.read(1 << 22), b""):
                    h.update(chunk)
            return h.hexdigest()
        got = {rel: sha256_of(self.path / rel) for rel in m["files"]}
        idobj = {"files": m["files"], "format": m["format"]}
        if m["format"] != "scmdb/1":
            idobj["boundary"] = m["boundary"]           # format 2 folds the boundary into the id
        canon = json.dumps(idobj, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()
        check("files_sha256", got == m["files"], n_files=len(got))
        check("database_id", hashlib.sha256(canon).hexdigest() == m["database_id"])

        # levels
        L = self.levels
        nn = len(self.names) - 1
        bad = 0
        for i, l in enumerate(L):
            t = l[0]
            if t in ("succ", "max", "imax"):
                bad += not all(0 <= x < i for x in l[1:])
            elif t == "param":
                bad += not 0 < l[1] <= nn
            elif t not in ("zero", "mvar"):
                bad += 1
        check("levels_well_formed", bad == 0, n=len(L), bad=bad)
        check("zero_level_mvars", sum(l[0] == "mvar" for l in L) == 0)

        # expressions: children strictly below, fields in range, no fvar/mvar
        N = len(self)
        bad = fv = 0
        ns, nstr, nlvl = nn, len(self.strs), len(self.lvl)
        for i in range(N):
            t = self.tag[i]
            f0, f1, f2 = self.F[0][i], self.F[1][i], self.F[2][i]
            for k in KIDS.get(t, ()):
                c = self.F[k][i]
                if not 0 <= c < i:
                    bad += 1
            if t == 1 and not 0 <= f0 < len(L):
                bad += 1
            elif t == 2 and not (0 < f0 <= ns and 0 <= f1 and f1 + f2 <= nlvl):
                bad += 1
            elif t in (4, 5, 6, 10) and not 0 <= f0 <= ns:
                bad += 1
            elif t in (7, 8, 9) and not 0 <= f0 < nstr:
                bad += 1
            elif t > 12 or t < 0:
                bad += 1
            fv += t in (11, 12)
        check("dag_topological_and_in_range", bad == 0, n_exprs=N, bad=bad)
        check("zero_fvar_mvar", fv == 0, n=fv)

        # digests, recomputed from the format definition. scmdb/4 hashes a name by its COMPONENTS;
        # earlier formats hashed the joined string, which is not injective
        v4 = m["format"] in ("scmdb/4", "scmdb/5")     # scmdb/4's name identity, kept by every later format

        def nb(i: int) -> bytes:
            return self.name_key(i) if v4 else self.name(i).encode()
        if digests:
            lh = []
            for l in L:
                t = l[0]
                if t in ("succ", "max", "imax"):
                    lh.append(_h(t.encode(), *(lh[x] for x in l[1:])))
                elif t == "param":
                    lh.append(_h(b"param", nb(l[1])))
                else:
                    lh.append(_h(t.encode()))
            # Each node's STORED digest is checked against the digest of its payload, taken with
            # its children's STORED digests. Children are below their parents, so by induction
            # every stored digest is then the one a recomputation from the leaves gives, and the
            # check needs no second copy of the digests: at v5d's scale that copy was 38 GB.
            mk = self._mmap(self.path / "dag" / "merkle.b16", "B")
            al = self._mmap(self.path / "dag" / "alpha.b16", "B")
            M, A = mk, al
            bad_m = bad_a = 0
            for i in range(N):
                t = self.tag[i]
                kids = KIDS.get(t, ())
                pm, pa = [bytes([t])], [bytes([t])]
                for k in range(5):
                    v = self.F[k][i]
                    if k in kids:
                        pm.append(bytes(M[16 * v:16 * v + 16]))
                        pa.append(bytes(A[16 * v:16 * v + 16]))
                    elif k == 0 and t in (2, 4, 5, 6, 10):
                        b = nb(v)
                        pm.append(b)
                        if t not in (4, 5, 6):         # alpha drops binder and let names only
                            pa.append(b)
                    elif t == 2 and k in (1, 2):
                        pass
                    elif k == 0 and t == 1:
                        pm.append(lh[v])
                        pa.append(lh[v])
                    elif k == 0 and t in (7, 8, 9):
                        b = self.strs[v].encode()
                        pm.append(b)
                        pa.append(b)
                    else:
                        b = v.to_bytes(8, "little", signed=True)
                        pm.append(b)
                        pa.append(b)
                if t == 2:
                    f1, f2 = self.F[1][i], self.F[2][i]
                    for u in self.lvl[f1:f1 + f2]:
                        pm.append(lh[u])
                        pa.append(lh[u])
                bad_m += _h(*pm) != M[16 * i:16 * i + 16]
                bad_a += _h(*pa) != A[16 * i:16 * i + 16]
            check("merkle", len(mk) == 16 * N and bad_m == 0, bad=bad_m)
            check("alpha", len(al) == 16 * N and bad_a == 0, bad=bad_a)

        # constants
        C = self.constants
        zone = [c["zone"] for c in C]
        ok = all(c["id"] == i for i, c in enumerate(C))
        ok &= all(0 <= r < len(C) for c in C for r in c["refs"])
        ok &= all(c[k] is None or 0 <= c[k] < N for c in C for k in ("type", "value"))
        check("constants_well_formed", ok, n=len(C))
        if m["format"] in ("scmdb/4", "scmdb/5"):
            # const_id order is by name COMPONENTS (a number before a string, strings by code point)
            def sk(i):
                return tuple((1, p) if k == "s" else (0, int(p)) for k, p in self.parts(C[i]["name"]))
            unsorted = sum(1 for i in range(1, len(C)) if sk(i - 1) > sk(i))
            check("constants_sorted_by_components", unsorted == 0, n_out_of_order=unsorted)
            # decl_uid re-derived without builder code, and unique
            bad_uid = [self.name(c["name"]) for c in C if self.rederive_decl_uid(c) != c.get("decl_uid")]
            uids = [c.get("decl_uid") for c in C]
            check("decl_uid_rederived_unique", not bad_uid and len(set(uids)) == len(uids),
                  bad=bad_uid[:10], n_bad=len(bad_uid), n_duplicate=len(uids) - len(set(uids)))
        by_name = {c["name"]: c["id"] for c in C}
        mism, bad_tr, bad_role = [], [], []
        decl_base = m["format"] not in ("scmdb/1", "scmdb/2")
        for c in C:
            if decl_base:
                want_tr = sorted({by_name.get(n, -1) for n in self.const_names(c["type"])}) \
                    if c["type"] is not None else []
                if want_tr != c["type_refs"] or not set(c["type_refs"]) <= set(c["refs"]):
                    bad_tr.append(self.name(c["name"]))
                if self.role(c) != c["role"]:
                    bad_role.append(self.name(c["name"]))
            if c["zone"] == "ambient" or c["type"] is None:
                continue
            seen = self.const_names(c["type"])
            if c["value"] is not None:
                seen |= self.const_names(c["value"])
            ids = {by_name.get(n, -1) for n in seen}
            want = set(c["refs"])
            full = c["value"] is not None or not c["has_value"]
            if (ids != want) if full else not ids <= want:
                mism.append(self.name(c["name"]))
        check("python_refs_equal_lean_refs", not mism, mismatches=mism[:10], n_mismatch=len(mism))
        if decl_base:
            # Article 12: the statement graph and the roles are stored, and re-derived here
            check("type_refs_rederived", not bad_tr, bad=bad_tr[:10], n_bad=len(bad_tr))
            check("roles_rederived", not bad_role, bad=bad_role[:10], n_bad=len(bad_role))

        # the ambient theory
        amb = {a["id"] for a in self.ambient()}
        check("ambient_is_the_non_boundary_zone", amb == {i for i, z in enumerate(zone) if z == "ambient"})
        closed = all(zone[r] == "ambient" for i in amb for r in C[i]["refs"])
        if m["format"] == "scmdb/1":
            check("ambient_closed", closed)
        else:
            # format 2: A is a declared list of TOKENS (amendment row 3); what they mention stays in
            # the boundary, so closure is reported, not required
            check("ambient_closure_reported", True, closed=closed)
        if m["format"] != "scmdb/1":
            b = m["boundary"]
            declared = set(b["ambient_constants"])
            got = {self.name(C[i]["name"]) for i in amb}
            # A is exactly what the spec names: nothing is ambient by falling outside the boundary
            check("ambient_is_declared", got == declared, n_ambient=len(got),
                  undeclared=sorted(got - declared)[:10], n_undeclared=len(got - declared))
            check("constitutional_flag_consistent",
                  m["constitutional"] == (b["premise"] == ["**"]),
                  constitutional=m["constitutional"])

        # rows + exclusions account for every target theorem, per module
        rows = list(self.rows())
        excl = list(self.exclusions())
        per_mod: dict = {}
        for c in C:
            if c["zone"] == "target" and c["kind"] == "thm":
                per_mod.setdefault(c["module"], [0, 0])[0] += 1
        for r in rows:
            per_mod.setdefault(r["module"], [0, 0])[1] += 1
        for e in excl:
            per_mod.setdefault(e["module"], [0, 0])[1] += 1
        acc = [m_ for m_, (a, b) in per_mod.items() if a != b]
        check("every_target_theorem_accounted", not acc, bad_modules=acc[:5])
        covered = [r["const"] for r in rows] + [e["const"] for e in excl]
        check("rows_and_exclusions_disjoint", len(covered) == len(set(covered)))
        reasons = {}
        for e in excl:
            reasons[e["reason"]] = reasons.get(e["reason"], 0) + 1
        check("exclusion_reasons_enumerated", set(reasons) <= set(REASONS), reasons=reasons)
        check("no_value_canary", reasons.get("NO_VALUE", 0) == 0)
        check("rows_have_statement_and_proof",
              all(r["statement"] == C[r["const"]]["type"] and r["proof"] == C[r["const"]]["value"]
                  and r["proof"] is not None for r in rows), n_rows=len(rows))

        # the premise partition, re-derived (memoised expansion; the builder uses a worklist)
        rule = m.get("premise_rule")
        if rule not in PREMISE_RULES:
            check("premise_rule_known", False, rule=rule)
        else:
            memo: dict = {}

            def expand(i, stack=()):
                """non-internal constants reachable from internal constant i through internals"""
                if i in memo:
                    return memo[i]
                if i in stack:
                    return set()
                acc_ = set()
                for r in C[i]["refs"]:
                    if self._expands(r):
                        acc_ |= expand(r, (*stack, i))
                    else:
                        acc_.add(r)
                if not stack or i not in stack:
                    memo[i] = acc_
                return acc_
            bad_rows = []
            for r in rows:
                i = r["const"]
                reach = set()
                for x in C[i]["refs"]:
                    reach |= expand(x) if self._expands(x) else {x}
                reach.discard(i)
                P = sorted(x for x in reach if zone[x] != "ambient" and C[x]["is_prop_type"]
                           and not C[x]["is_projection"] and not C[x]["is_instance"])
                V = sorted(x for x in reach if zone[x] != "ambient" and x not in set(P))
                Amb = sorted(x for x in reach if zone[x] == "ambient")
                if (P, V, Amb) != (r["premises"], r["vocabulary"], r["ambient"]):
                    bad_rows.append(r["name"])
            check("premise_partition_rederived", not bad_rows, bad=bad_rows[:5], n_bad=len(bad_rows))
            if rule != "v1":
                self._verify_references(rows, C, expand, m, check)
        if self.has_text:
            self._verify_text(rows, check)
        if m.get("format") == "scmdb/5":
            self._verify_relations(check)
        if (self.path / "RELEASE.json").exists():
            rel = json.loads((self.path / "RELEASE.json").read_text())
            bad = [f for f, h in rel.get("files", {}).items()
                   if not (self.path / f).exists()
                   or hashlib.sha256((self.path / f).read_bytes()).hexdigest() != h]
            check("release_files_bound", rel.get("database_id") == m["database_id"] and not bad,
                  bad=bad[:5], n_files=len(rel.get("files", {})))
        out["_summary"] = {"ok": all(v["ok"] for v in out.values()), "database_id": m["database_id"],
                           "constitutional": bool(m.get("constitutional")),
                           "n_rows": len(rows), "n_exclusions": len(excl)}
        return out


if __name__ == "__main__":
    db = Database(sys.argv[1])
    res = db.verify(digests="--no-digests" not in sys.argv)
    for k, v in res.items():
        print(f"{'OK ' if v['ok'] else 'BAD'} {k} {({x: y for x, y in v.items() if x != 'ok'})}")
    sys.exit(0 if res["_summary"]["ok"] else 1)
