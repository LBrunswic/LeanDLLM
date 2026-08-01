# infotrees — the elaborator's own record, and the flag that decides whether you get it

**Consumer:** S2's extraction (9,636 lost headers); GAP-M4-001 (a position-aware occurrence filter);
GAP-M1-002 (`scmd/lean/tactics.py`'s antichain); S15's repair loop.

## `infotree: "original"` returns no declarations. `"full"` does.

S2's most expensive discovery, reproduced in two probes over the same one-line theorem.

`T-infotree-original-drops-roots`:

```json
{"n_roots": 1, "root_kinds": ["TacticInfo"], "kinds": {"TacticInfo": 5}}
```

`T-infotree-full-keeps-roots`:

```json
{"n_roots": 2, "root_kinds": ["CommandInfo"],
 "kinds": {"CommandInfo": 2, "CompletionInfo": 5, "CustomInfo": 1,
           "MacroExpansionInfo": 2, "PartialTermInfo": 1, "TacticInfo": 5, "TermInfo": 16}}
```

**Zero `CommandInfo` under `"original"`, and `CommandInfo` is the declaration root.** There is no
cheaper rung: the "size ladder" question is closed, and what works instead is never RETAINING a full
infotree — a heavy-file admission gate, size-scaled timeouts, interleaved scheduling.

Note the second column of that comparison, which S2 did not need and S8 does: `"full"` carries
**16 `TermInfo` nodes** for a one-line theorem, and `TermInfo` is exactly what GAP-M4-001's fix
selects on. The flag that makes declaration extraction possible is the same flag that makes a
position-aware occurrence filter possible.

## The kinds, and what each is for here

| kind | why SCMD cares |
|---|---|
| `CommandInfo` | the declaration root — S2's whole extraction hangs off it |
| `TermInfo` | a term-position elaboration, carrying `isBinder`. `ident_atoms` selects on this; a case-alternative label produces **no** `TermInfo`, which is GAP-M4-001's fix |
| `TacticInfo` | one per tactic, nested (below) |
| `MacroExpansionInfo` | a syntax node that was rewritten before elaboration — the reason a span can be reported twice |
| `CompletionInfo`, `PartialTermInfo`, `CustomInfo` | editor support; nothing here reads them |

## Tactic spans NEST, so they do not tile the proof

`T-tactic-spans-are-nested` elaborates a four-line induction with `allTactics` and records the
`tactics` array. The reply contains **more tactic records than the proof has tactic lines**, because
a combinator appears alongside the tactics inside it: `induction … with` is reported, and so are the
`simp` and `omega` in its alternatives.

So "the spans tile the proof, no gaps and no overlaps" is false as stated. It holds only for the
maximal antichain, which `scmd/lean/tactics.py`'s `outermost()` computes — and the antichain must
also deduplicate identical ranges, because macro expansion makes the REPL report some spans twice.
§6's masking granularity is defined on that antichain: masking a combinator and its children
independently would produce overlapping masks.

The same probe records each tactic's `usedConstants`, which is the elaborator's own answer to "what
did this step actually use" and the weak signal GAP-M4-001 can lean on before the real fix lands —
a case-alternative label is never in `usedConstants`.

## The offset convention, since it is where a reimplementation goes wrong

`pos`/`endPos` are `{line, column}` with **1-indexed lines, 0-indexed columns, counted in
CODEPOINTS** — not bytes, not UTF-16 units. A byte-indexed implementation passes every ASCII test
and then misaligns every span on a line containing `𝕜` (1 codepoint, 4 bytes) or `∀` (3 bytes).
Python strings are codepoint-indexed, so the conversion is direct. See `errors-and-positions`, which
is not yet written — `OPEN.md`.
