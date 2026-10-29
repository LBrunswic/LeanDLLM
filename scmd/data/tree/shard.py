"""The `scmd-tree/1` sidecar reader: `TreeShard(path).example(i)` → `TreeExample` (types.py).

Memmapped and read-only, like `scmd.data.view.shard2.Shard2`. Indexed by the VIEW's example index
`i`: the sidecar has one tree per view example (a refused row is a root escape, D6), so a tree
consumer reads the view and the sidecar with the same `i` and the same splits.

THE LOAD GUARD (view §1.6, §5 "refuse to load"): a sidecar is refused unless every pin it recorded
matches what it is loaded against —
* its vocabulary: `vocab.json`'s sha = the manifest's `vocab_sha` (the alphabet and the legality
  table, re-derived at load) AND the whole document's sha = `vocab_doc_sha` (`vocab.grammar_sha`:
  the grammar, the re-inflation tables and the auto fills too, which `vocab_sha` does not cover);
* the view: `view_id`, the sha256 of the view's `manifest.json`, of `examples/const.i64` and of
  `examples/proof_holes.i32` (from the view manifest's own `files`), the tokenizer id, and the view's
  `const.i64` equal to the sidecar's copy element for element;
* the splits (`splits.json`'s sha256) and, when the caller names one, the evaluation population's
  sha (`population_sha`, the fixture's `names_sha256`): it must be one the build PINNED —
  `population_shas` (R20 / R11: a v6 sidecar pins one population per slice, `build.population_pins`)
  or, on a sidecar built before R20, the scalar `population_sha` it carried. A caller naming several
  (`scmd.train.tree`: every population of the view's fixture) is refused unless every one is pinned.
`verify=True` also re-hashes every sidecar file against the manifest.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Iterable

from scmd.data.tree import vocab as VB
from scmd.data.tree.types import FORMAT, TreeExample

PER_NODE = {"cons": "i32", "leaf_kind": "u8", "leaf_val": "i32", "parent": "i32", "child": "u16",
            "slot": "u16", "after": "i32", "auto": "u8", "rule": "u8"}


class SidecarMismatch(ValueError):
    """A sidecar loaded against a view, splits, population or vocabulary it was not built for."""


def _sha256(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


class TreeShard:
    def __init__(self, path: str | Path, *, view: Any = None,
                 population_sha: str | Iterable[str] | None = None, verify: bool = False):
        import numpy as np
        self.dir = Path(path)
        self.manifest = json.loads((self.dir / "manifest.json").read_text(encoding="utf-8"))
        m = self.manifest
        if m.get("format") != FORMAT:
            raise SidecarMismatch(f"{path}: format {m.get('format')!r}, this reader reads {FORMAT}")
        if verify:
            bad = [f for f, h in m["files"].items() if _sha256(self.dir / f) != h]
            if bad:
                raise SidecarMismatch(f"{path}: files differ from the manifest: {bad[:5]}")
        self.vocab = VB.load(self.dir / "vocab.json", expect_sha=m["vocab_sha"])
        if VB.grammar_sha(self.vocab) != m.get("vocab_doc_sha"):
            raise SidecarMismatch(f"{path}: vocab.json's grammar is not the one the build recorded "
                                  f"(vocab_doc_sha {str(m.get('vocab_doc_sha'))[:16]})")
        t = self.dir / "tree"
        self.off = np.fromfile(t / "nodes.off", dtype=np.int64)
        dt = {"i32": np.int32, "u8": np.uint8, "u16": np.uint16}
        self.cols = {f: np.memmap(t / f"{f}.{d}", dtype=dt[d], mode="r") for f, d in PER_NODE.items()}
        self.tok = np.memmap(t / "tok.i32", dtype=np.int32, mode="r").reshape(-1, 2)
        self.const = np.fromfile(t / "const.i64", dtype=np.int64)
        self.ledger = np.fromfile(t / "ledger.u8", dtype=np.uint8)
        if len(self.off) != len(self.const) + 1 or int(self.off[-1]) != len(self.cols["cons"]):
            raise SidecarMismatch(f"{path}: offsets do not cover the node arrays")
        if population_sha is not None:
            asked = [population_sha] if isinstance(population_sha, str) else sorted(population_sha)
            pinned = self.population_shas()
            if not asked or any(x not in pinned for x in asked):
                if "population_shas" in m:
                    raise SidecarMismatch(f"{path}: built for populations "
                                          f"{ {k: str(v)[:16] for k, v in sorted(m['population_shas'].items())} }, "
                                          f"asked for {[str(x)[:16] for x in asked]}")
                raise SidecarMismatch(f"{path}: built for population {str(m.get('population_sha'))[:16]}, "
                                      f"asked for {[str(x)[:16] for x in asked]}")
        if view is not None:
            self.check_view(view)

    def population_shas(self) -> frozenset[str]:
        """Every evaluation population's sha the build pinned: the manifest's `population_shas`
        values (R20), and the scalar `population_sha` of a sidecar built before them."""
        m = self.manifest
        out = {str(v) for v in (m.get("population_shas") or {}).values()}
        if m.get("population_sha"):
            out.add(str(m["population_sha"]))
        return frozenset(out)

    def check_view(self, view: Any) -> None:
        """Refuse a view (`Shard2`) this sidecar was not built on (module docstring)."""
        import numpy as np
        m, vm = self.manifest, view.manifest
        want = {
            "view_id": (m["view_id"], vm["view"]["view_id"]),
            "view manifest.json": (m["view_manifest_sha256"], _sha256(Path(view.dir) / "manifest.json")),
            "examples/const.i64": (m["view_const_sha256"], vm["files"]["examples/const.i64"]),
            "examples/proof_holes.i32": (m["view_proof_holes_sha256"], vm["files"]["examples/proof_holes.i32"]),
            "tokenizer_id": (m["tokenizer_id"], vm["tokenizer"]["tokenizer_id"]),
            "splits.json": (m["splits_sha256"], _sha256(Path(view.dir) / "splits.json")),
        }
        bad = [k for k, (a, b) in want.items() if a != b]
        if bad:
            raise SidecarMismatch(f"{self.dir}: built on a different view ({', '.join(bad)})")
        if len(view.const) != len(self.const) or not np.array_equal(np.asarray(view.const), self.const):
            raise SidecarMismatch(f"{self.dir}: const ids differ from the view's")

    def __len__(self) -> int:
        return len(self.const)

    def n_nodes(self, i: int) -> int:
        return int(self.off[i + 1] - self.off[i])

    def ledger_class(self, i: int) -> str:
        from scmd.data.tree.leaves import LEDGER
        return LEDGER[int(self.ledger[i])]

    def example(self, i: int) -> TreeExample:
        a, b = int(self.off[i]), int(self.off[i + 1])
        c = {f: self.cols[f][a:b].tolist() for f in PER_NODE}
        ex = TreeExample(i=int(i), const_id=int(self.const[i]), cons=c["cons"], leaf_kind=c["leaf_kind"],
                         leaf_val=c["leaf_val"], parent=c["parent"], child=c["child"], slot=c["slot"],
                         after=c["after"], auto=[bool(x) for x in c["auto"]])
        return ex

    def tok_ranges(self, i: int):
        """Per node `[first, last)` in the view's proof ids, -1 where it covers none."""
        return self.tok[int(self.off[i]):int(self.off[i + 1])]
