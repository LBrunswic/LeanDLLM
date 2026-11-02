# ICLR 2026 submission — SCMD

Written from scratch 2026-08-26. **Not** derived from the workshop draft at `doc/paper-diffulm/`,
which stays on disk as history: that paper's spine was superposition theory + evaluation
stratification + a negative scale result, and this one's is the **view** (§3), the **representation**
(§4) and the **sampler** (§5). Prose reused from it is marked at the point of reuse.

## Build

```
make            # -> build/main.pdf, draft mode: \pending sites render in red
make camera     # \camerareadytrue: \pending renders as an em-dash
make check      # re-derive every \meas{} from the artifact it names
make pending    # how many placeholders remain, per section
```

`latexmk`, `pdflatex` and `biber` are already installed on node1. The style files
(`iclr2026_conference.sty`, `.bst`, `fancyhdr.sty`, `natbib.sty`) are the **official** ICLR 2026
template, fetched 2026-08-26 from `github.com/ICLR/Master-Template`.

## Page budget

ICLR 2026: **strict 9 pages** for the main text; references and appendices are unlimited. The main
text currently ends exactly at the bottom of page 9. **Anything added must displace something** —
check with `make` and confirm the Reproducibility Statement still starts page 10.

## Number discipline

Every figure is one of three things and never a fourth:

- `\meas{value}{artifact}` — measured, and `tools/check_numbers.py` re-derives it from the named
  artifact. Six sites re-derive today; the rest report `UNVERIFIED`, which is a to-do list, not a
  pass. Adding a resolver to `RESOLVERS` is the unit of progress.
- `\der{value}` — derived; the arithmetic is shown in the surrounding text.
- `\pending{what}` — the experiment has not landed. Visible in the draft.

**A value that cannot be re-derived must be `\pending`, not `\meas`.** And nothing measured on the
borrowed GPU may be quoted as wall-clock, MFU, epochs/day or peak VRAM — those are node1-only claims
and node1's card is out for repair.

## Bibliography

`refs.bib` is **generated** — `python3 tools/extract_bib.py` extracts exactly the cited keys from
`references/scmd.bib`, whose consistency with `references/INDEX.md` and the notes tree is asserted by
`tests/unit/test_refs_library.py`. Do not hand-edit it; add the citation and re-run. The script
reports any key the library does not carry.

## What is still owed

See the plan at `~/.claude/plans/we-need-to-write-delightful-parnas.md`. In short: the E-family and
entropy/error-budget sampler arms, the `[S30]` micro screen for the view ablation, the
constant-unfolding arms, the gold-control ceiling on `heldout600`, and the terminal-checkpoint cells
of §6.3. The entropy-control and error-budget samplers **do not exist yet** — they must be built and
pre-registered before they run.
