# shiv2019treepe — Novel positional encodings to enable tree-based transformers

Vighnesh Leonardo Shiv, Chris Quirk (Microsoft Research, Redmond)
NeurIPS 2019 · **no arXiv preprint, so no `pdf/<id>.pdf` archive** — the NeurIPS proceedings copy
is open access.

**Retrievable source** (checked 2026-08-17; 11 pp.):

- Landing page: <https://papers.nips.cc/paper/9376-novel-positional-encodings-to-enable-tree-based-transformers>
- Direct PDF: <https://proceedings.neurips.cc/paper/2019/file/6e0917469214d8fbd8c517dcdc6b8dcf-Paper.pdf>
- Author copy: <https://www.microsoft.com/en-us/research/wp-content/uploads/2019/10/shiv_quirk_neurips_2019.pdf>

```
curl -sSL -o shiv2019.pdf https://proceedings.neurips.cc/paper/2019/file/6e0917469214d8fbd8c517dcdc6b8dcf-Paper.pdf
```

Quotes below are from the proceedings copy and, being outside `references/pdf/`, are **not** covered
by `tests/unit/test_refs_quotes.py`; they were hand-checked once on 2026-08-17. Note that the
two-column title block prints Quirk's affiliation first; the paper's author order is
Shiv then Quirk, which is what the key follows.

## Substantiates

- **The answer to "where should the depth tag go?" — candidate C8's design question.**
  `sig_terms_factory` currently emits each key atom twice, bare and depth-prefixed (`3:Eq/3`),
  which spends vocabulary and sequence length to encode a number. This paper's alternative is to put
  the tree position in the *positional encoding* instead of in the token: a node's position is the
  sequence of branch choices from the root, realised as a sequence of transforms applied to the
  root's encoding. Structure moves out of the token stream and into the geometry, at no token cost.
- **It is the citation for "a transformer can consume a tree without becoming a tree model".** The
  claim is that with these encodings information percolates fully across the graph in a single
  layer — which is the property `alon2020bottleneck` says message passing lacks, obtained by giving
  up locality rather than by adding depth. For SCMD, whose premise encoder is already a transformer
  over a `(B·K, Lp)` reshape, this is the cheapest architectural route from "tokens that describe a
  tree" to "tokens positioned in a tree".
- **`references/INDEX.md`'s Tier G.2 lane covers positional schemes for *sequences* and has nothing
  on structural positions.** This entry is the gap-filler, and it is why lane I.5 is in this tier
  rather than folded into G.2.

## Verified quotes

The construction, abstract:

> "a method to extend transformers to tree-structured data, enabling sequence-totree, tree-to-sequence, and tree-to-tree mappings. Our approach abstracts the" — abstract

> "positional encoding scheme to represent node positions within trees." — abstract

The evaluation and its headline, abstract:

> "We evaluated our model in tree-to-tree program translation and sequence-to-tree semantic" — abstract

> "our results include a 22% absolute increase in accuracy on a JavaScript to" — abstract

The single-layer percolation claim, §1:

> "positional encodings for tree-structured data" — §1

> "Using these encodings, we can apply transformers to tree-structured domains, allowing information to percolate fully across the graph in a single layer." — §1

> "This can potentially extend the transformer to settings ranging from natural language parse trees to program abstract syntax trees." — §1

The two properties of the original scheme that are being abstracted, §2:

> "The transformer's original positional encoding scheme has two key properties. First, every position has a unique positional encoding, allowing the model to attend to any given absolute position." — §2

And the framing the review borrows:

> "Positional encodings address the power limitations of bag-of-words representations by upgrading" — §2

## Caveats

- **Scale and setting: tree-to-tree program translation and sequence-to-tree semantic parsing,
  NeurIPS 2019, small models by current standards.** The 22% figure is on a JavaScript-to-CoffeeScript
  translation task and transfers to nothing here.
- **Trees, not DAGs.** The encoding is a path of branch choices from a unique root, which presumes
  every node has exactly one parent. A shared subterm in a Lean `Expr` has several, so the scheme
  and `paliwal2019graphrepr`'s subexpression sharing are *incompatible as stated* — you can have
  tree positions or you can have sharing, not obviously both. That tension is real, unresolved in
  the literature, and the review records it rather than hiding it.
- **It changes the positional encoding, which for SCMD means touching `scmd/model/encoder.py` and
  therefore `[S9]`'s invariance suite** (`main_perm_rel_err_fp32`, 4.93e-07 of headroom against
  1e-5) and P5's bitwise-resume guarantee. That is a materially larger blast radius than any
  encoding-only candidate, and the menu prices it accordingly.
- **NO_PDF, so its quotes are hand-checked once and never re-checked** — the standing cost recorded
  in `references/INDEX.md` and `tests/unit/test_refs_library.py`.
