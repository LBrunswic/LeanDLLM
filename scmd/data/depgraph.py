"""The premise-slot dependency graph and the signature-atom bags — S30's run-time channels.

WHY THESE ARE COMPUTED AT COLLATE TIME AND NOT BAKED INTO THE SHARD
───────────────────────────────────────────────────────────────────
A slate's distractors are re-drawn every epoch (`ScmdDataset.__getitem__` is pure in
`(seed, epoch, id)`), so any structure AMONG the K slots is a property of the drawn slate, not of
the stored example — a shard array could carry edges among gold slots only, which is exactly the
subset a model must not be able to tell apart from the rest. Both channels here are therefore
plain lookups keyed by the REAL names assembly already carries (`Assembled.decl`,
`Assembled.names`), resolved against artifacts whose bytes are sha-pinned at run start:
`deps_v3/deps.jsonl` (the library dependency graph S3 built and, until S30, nothing consumed) and
`sigkeys_v1/sigkeys.jsonl` (the DiscrTree key bank `tools/measure/signature_keys.py --export`
writes). `doc/graph-tokenizer-wl.md` §4 is the measurement behind the choice of object: the
library graph, not the term graph.

THE LEAKAGE RULE, WHICH IS A GATE ROW AND NOT A PREFERENCE
──────────────────────────────────────────────────────────
`[S30].thresholds.gnn_no_target_dep_edge`. The target's own row in `deps.jsonl` IS the label the
pointer head is trained to produce — `gold_deps` is derived from it — so an adjacency that draws
any edge from that row hands the model its answer and every graph-arm number is void.
`slot_adjacency` therefore never reads `dep_index[decl]`: node 0 (the target) exists in the
geometry so the refiner has a slot for the target summary, and it has NO incident edges. Edges
run among premise slots only — slot i cites slot j — which is information about the LIBRARY, the
same for gold and distractor slots alike.

`import scmd` stays light: nothing here imports torch, and numpy is imported inside functions,
matching `scmd.data.dataset`'s discipline.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Mapping, Sequence

#: Per-slot signature-atom budget: the conclusion's depth-8 prefix plus four binders at depth 4,
#: the exact caps `sigkeys-export` renders (`--keep 8 --tele-keep 4`). A slot with more binders
#: contributes its first four — the telescope's top levels, which is the representation the
#: discrimination tree itself uses at every internal node.
SIG_ATOMS_MAX = 24
#: Padding id in `slot_sig`. Real atom ids start at 1; the embedding's row 0 is the zero vector
#: by convention (`padding_idx=0`), so a padded position contributes nothing to a bag sum.
SIG_PAD = 0


def load_dep_index(deps_path: Path | str) -> dict[str, frozenset[str]]:
    """`full_name -> frozenset(deps)` over every declaration in the deps artifact.

    The whole library graph: ~221k names, one dict, loaded once per run. Names are the REAL
    mathlib names — the same population `Assembled.names` carries — never the randomised
    `slot_names`, which exist precisely so the model cannot read them.
    """
    idx: dict[str, frozenset[str]] = {}
    with Path(deps_path).open("r", encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            for r in json.loads(line).get("decls") or ():
                idx[r["full_name"]] = frozenset(r.get("deps") or ())
    return idx


def slot_adjacency(decl: str, names: Sequence[str],
                   dep_index: Mapping[str, frozenset[str]], *, k_max: int) -> Any:
    """`(k_max+1, k_max+1)` bool: node 0 = target (edgeless, see module docstring), node 1+s =
    slot s. `adj[1+i, 1+j]` iff premise `names[i]` lists `names[j]` in its OWN dep row.

    Directed as stored; the refiner symmetrises. Self-edges excluded (a premise citing itself is
    a resolver artifact, not structure). Slots past `len(names)` stay all-False — the pad-inertness
    the [S30] gate asserts.
    """
    import numpy as np

    adj = np.zeros((k_max + 1, k_max + 1), dtype=bool)
    k = min(len(names), k_max)
    deps_of = [dep_index.get(names[i]) for i in range(k)]
    for i in range(k):
        di = deps_of[i]
        if not di:
            continue
        for j in range(k):
            if i != j and names[j] in di:
                adj[1 + i, 1 + j] = True
    return adj


def load_sig_index(sigkeys_path: Path | str, *, vocab_size: int = 4096,
                   atoms_max: int = SIG_ATOMS_MAX) -> tuple[dict[str, int], dict[str, tuple[int, ...]]]:
    """`(atom -> id, name -> atom ids)` from the sigkeys_v1 artifact.

    The vocabulary is derived from the artifact itself, deterministically: atoms ranked by
    `(-count, atom)`, the top `vocab_size - 1` assigned ids `1..`, id 0 reserved for padding.
    An atom outside the vocabulary is DROPPED rather than mapped to an UNK — a bag-of-symbols
    channel has no use for a count of "something rare happened", and the drop keeps the tail from
    aliasing onto one id. Per name, atoms are the conclusion keys then each binder path in order,
    truncated to `atoms_max` — duplicates kept, because the channel is a multiset by design
    (`doc/graph-tokenizer-wl.md` §2: the multiset is the signal).
    """
    rows: list[tuple[str, list[str]]] = []
    counts: dict[str, int] = {}
    with Path(sigkeys_path).open("r", encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            r = json.loads(line)
            atoms = [a.strip() for a in r.get("conclusion_keys") or () if a.strip()]
            for b in r.get("binder_keys") or ():
                atoms.extend(a.strip() for a in b if a.strip())
            atoms = atoms[:atoms_max]
            rows.append((r["name"], atoms))
            for a in atoms:
                counts[a] = counts.get(a, 0) + 1
    ranked = sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))[: max(0, vocab_size - 1)]
    vocab = {a: i + 1 for i, (a, _) in enumerate(ranked)}
    index = {name: tuple(vocab[a] for a in atoms if a in vocab) for name, atoms in rows}
    return vocab, index


def slot_sig_ids(decl: str, names: Sequence[str],
                 sig_index: Mapping[str, Sequence[int]], *, k_max: int,
                 atoms_max: int = SIG_ATOMS_MAX) -> Any:
    """`(k_max+1, atoms_max)` int32: row 0 = the target's own atoms (its statement's signature is
    the model's information, not its answer), row 1+s = slot s. `SIG_PAD` fills."""
    import numpy as np

    out = np.full((k_max + 1, atoms_max), SIG_PAD, dtype=np.int32)
    rows = [decl, *list(names)[:k_max]]
    for r, name in enumerate(rows):
        ids = list(sig_index.get(name) or ())[:atoms_max]
        if ids:
            out[r, : len(ids)] = ids
    return out
