"""A slot's ROLE is its row KIND (design §5, as corrected 2026-10-04), never its gold, distractor or
context status. The ids are the model's role table (`corpus/v5e-model`, `scmd/model/encoder.py`):

    0 pad (a padded slot)    4 structure or inductive    8 instance
    1 the target stream      5 class                     9 axiom or opaque
    2 theorem                6 constructor              10 other (recursors, quotients,
    3 definition             7 projection                  auxiliary recursors)

`n_roles = 11`; `premise_role` pads with 0. (The design doc's first §5 numbered the kinds from 0 with
the target at 0 and no pad row; the coordinator's correction of 2026-10-04 adopts the model's layout.)

The kind is read from the database's own columns, first match wins: an instance (`is_instance`,
whatever its declaration kind) is 8; a projection (`is_projection`) 7; a `ctor` 6 (a Prop-valued
structure's constructor too, which the database files under role `premise`); an `induct` 5 when it
is a class, else 4; an `axiom` or `opaque` 9; a `thm` 2; a `def` filed as a recursor (`casesOn`,
`recOn`, `brecOn`) 10, any other `def` 3; `rec` and `quot` 10.
"""
from __future__ import annotations

from typing import Final

PAD: Final[int] = 0
TARGET: Final[int] = 1
THEOREM: Final[int] = 2
DEFINITION: Final[int] = 3
INDUCTIVE: Final[int] = 4
CLASS: Final[int] = 5
CONSTRUCTOR: Final[int] = 6
PROJECTION: Final[int] = 7
INSTANCE: Final[int] = 8
AXIOM: Final[int] = 9
OTHER: Final[int] = 10
N_ROLES: Final[int] = 11
NAMES: Final[tuple[str, ...]] = ("pad", "target", "theorem", "definition", "structure_or_inductive",
                                 "class", "constructor", "projection", "instance", "axiom_or_opaque",
                                 "other")


def role_of(kind: str, db_role: str, *, is_instance: bool, is_projection: bool, is_class: bool) -> int:
    if is_instance:
        return INSTANCE
    if is_projection:
        return PROJECTION
    if kind == "ctor":
        return CONSTRUCTOR
    if kind == "induct":
        return CLASS if is_class else INDUCTIVE
    if kind in ("axiom", "opaque"):
        return AXIOM
    if kind == "thm":
        return THEOREM
    if kind == "def":
        return OTHER if db_role == "recursor" else DEFINITION
    return OTHER
