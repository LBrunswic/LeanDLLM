"""WP-M B06 (V02-05): `scmd/tok/cst/lex.py`'s docstring names the Lean of every committed token table.

The docstring says which Lean the lexer's rules and token table are. It named v4.33.1 (`819816b2`)
alone, while `cst2k_v6`'s `tokens.json` was dumped at v4.34.0 (`293d5d0c`), so a reader of the
module could not tell that the two artifacts lex against different tables. This holds the prose to
the artifacts: every committed `cst2k*` table's githash is named, and its CARD agrees with it.
"""
from __future__ import annotations

import json
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]


def test_lex_docstring_names_the_lean_githash_of_every_committed_cst2k_token_table():
    from scmd.tok.cst import lex
    doc = lex.__doc__
    arts = sorted(p for p in (REPO / "scmd" / "tok" / "artifacts").glob("cst2k*")
                  if (p / "tokens.json").is_file())
    assert arts, "no committed cst2k* artifact carries a tokens.json"
    for art in arts:
        table = json.loads((art / "tokens.json").read_text(encoding="utf-8"))
        card = json.loads((art / "CARD.json").read_text(encoding="utf-8"))
        githash = table["lean_githash"]
        assert card["token_table"]["lean_githash"] == githash, (
            f"{art.name}: CARD.json's token_table.lean_githash {card['token_table']['lean_githash']} "
            f"is not its tokens.json's {githash}")
        assert githash[:8] in doc, (
            f"lex.py's docstring does not name {art.name}'s token-table githash {githash[:8]}: it "
            f"says which Lean the rules and the table are, so a table at another githash must be "
            f"named there with the toolchain it came from")
