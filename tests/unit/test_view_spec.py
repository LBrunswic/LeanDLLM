"""A view spec names everything a view decides, and `view_id` moves when any one of them moves."""
from __future__ import annotations

import copy

import pytest

from scmd.data.view.spec import SpecError, ViewSpec, view_id

RAW = {
    "view": {"name": "t", "database_id": "a" * 64},
    "tokenizer": {"key": "ms16k", "certified": False},
    "geometry": {"lt": 128, "ly": 384, "lp": 80, "k_choices": [8, 16, 32, 64], "k_max": 64},
    "references": {"term": "pointer", "field_notation": "text"},
    "slots": {"depth2": "anonymous"},
    "splits": {"spec": "config/views/splits/t.toml"},
}


def test_defaults_point_at_terms_and_aliases_and_write_the_rest_as_text():
    s = ViewSpec.from_dict(RAW)
    assert s.references == {"alias": "pointer", "field_notation": "text", "leading_dot": "text",
                            "term": "pointer"}
    assert s.statuses == ("ok",) and s.depth2 == "anonymous"


@pytest.mark.parametrize("mutate", [
    lambda r: r["view"].update(database_id="xyz"),                      # not a database_id
    lambda r: r["geometry"].update(k_choices=[8, 128]),                 # past k_max
    lambda r: r["references"].update(notation="pointer"),               # a non-denoting kind
    lambda r: r["references"].update(term="handle"),                    # an unknown policy
    lambda r: r["slots"].update(depth2="name"),                         # names in slots, undeclared
    lambda r: r.pop("tokenizer"),
])
def test_a_bad_spec_is_refused(mutate):
    raw = copy.deepcopy(RAW)
    mutate(raw)
    with pytest.raises(SpecError):
        ViewSpec.from_dict(raw)


def test_names_in_slots_only_as_a_declared_control_arm():
    raw = copy.deepcopy(RAW)
    raw["slots"] = {"depth2": "name", "non_compliant_control_arm": True}
    assert ViewSpec.from_dict(raw).depth2 == "name"


def test_view_id_moves_with_each_input():
    s = ViewSpec.from_dict(RAW)
    base = view_id(s, "t" * 64, "s" * 64, code="c" * 64)
    assert base == view_id(ViewSpec.from_dict(copy.deepcopy(RAW)), "t" * 64, "s" * 64, code="c" * 64)
    moved = {view_id(s, "u" * 64, "s" * 64, code="c" * 64),
             view_id(s, "t" * 64, "r" * 64, code="c" * 64),
             view_id(s, "t" * 64, "s" * 64, code="d" * 64)}
    for mutate in (lambda r: r["view"].update(database_id="b" * 64),
                   lambda r: r["geometry"].update(lp=96),
                   lambda r: r["references"].update(field_notation="pointer")):
        raw = copy.deepcopy(RAW)
        mutate(raw)
        moved.add(view_id(ViewSpec.from_dict(raw), "t" * 64, "s" * 64, code="c" * 64))
    assert base not in moved and len(moved) == 6
