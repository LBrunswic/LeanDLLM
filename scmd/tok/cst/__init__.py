"""cst2k, the constitutional syntax tokenizer of corpus v5e (`doc/v5d-tokenizer-proposal-2026-09-29.md`,
adapted in `doc/v5e-cst2k-adaptation-2026-10-04.md`; interface: `doc/v5e-view-design-2026-10-04.md` §3).

- `lex`: Lean v4.33.1's lexer over Lean's own token table (global plus the scoped sets a text opens);
- `scopes`: which namespaces a declaration's text opens, read off its module's source (a stand-in);
- `symbols`: each lexeme classified: a constant is a HOLE, a local its index row, syntax a symbol;
- `encode`/`decode`: T2L templates over the base symbols, holes filled left to right;
- `fit`: the base (which symbols are rows) and the HF BPE merges;
- `tokenizer`: `Cst2k`, the interface the view and the model call.
"""
from scmd.tok.cst.tokenizer import Cst2k, EncodeRefusal, HOLE_ID, v_rule  # noqa: F401
from scmd.tok.cst.symbols import SymbolRefusal  # noqa: F401
