"""The GPU knowledge base is internally consistent, and its fixture is attested.

`references/gpu/` is the second knowledge base in this repo, and it fails differently from the Lean
one. The Lean KB's failure mode is *staleness* — a probe goes red when Lean changes. This one's is
**transfer**: a figure taken on the laptop's RTX 4090 *Laptop* is a different part, and it is wrong
here in a way that reads as right.

These tests are the cheap half — structure, not behaviour, so they run in the `unit` tier on any
host and import no torch. They mirror `tests/unit/test_refs_library.py`'s contract: a note nobody
links is a note nobody reads, a probe reply with no probe is a number with no producer, and a
`[local]` source with no archived PDF is a `[fetched]` one wearing the stronger label.

THE ONE THAT EARNED ITS PLACE IS `test_every_recorded_draw_carries_an_idle_attestation`.
On 2026-08-04 the owed G-6 second draw came back ~2.2x faster than the committed fixture on every
SDPA row, with two `math` entries that had read `null` running fine. The fixture's own `_hosts`
block was the evidence: its `A-D` entry carried **no `foreign_compute_apps` key at all**, where `E`'s
did and read `[]`, and it was stamped 79 s before the E attempt already known to have shared the card
with an `arch_bench` sweep. A draw recorded before its own idle guard existed cannot be told from a
contaminated one by its contents -- only by the attestation beside it. That is now a checked
property rather than a thing to remember.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent.parent
GPU = REPO / "references" / "gpu"
FIXTURE = REPO / "tests" / "fixtures" / "gpu_probes" / "replies.json"

#: A draw kept deliberately as evidence of contention rather than as a measurement of the card.
#: `sustained.md` section 3 and `attention.md` section 6 are written from these.
CONTAMINATED = "-CONTAMINATED"


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def _replies() -> dict:
    return json.loads(_read(FIXTURE))


def _probe_ids() -> set[str]:
    """The ids `gpu_probes.py` can actually produce, read from its own registry lines."""
    src = _read(REPO / "tools" / "measure" / "gpu_probes.py")
    return set(re.findall(r'"([A-F]-[a-z0-9-]+)"', src))


# ── the notes ────────────────────────────────────────────────────────────────────────────────────

def test_every_note_is_linked_from_the_index():
    """INDEX.md says "This is the place to look before rediscovering". An unlinked note is not."""
    index = _read(GPU / "INDEX.md")
    for note in sorted((GPU / "notes").glob("*.md")):
        assert f"notes/{note.name}" in index, f"{note.name} is not linked from references/gpu/INDEX.md"


def test_every_note_names_its_consumer():
    """The KB's own rule: "a note is written only when something in this repo needs it, and every
    note names that consumer on a `**Consumer:**` line". A note with no consumer is a CUDA tutorial,
    which this deliberately is not."""
    for note in sorted((GPU / "notes").glob("*.md")):
        assert "**Consumer:**" in _read(note), f"{note.name} does not name a consumer"


def test_the_index_links_only_notes_that_exist():
    index = _read(GPU / "INDEX.md")
    for name in sorted(set(re.findall(r"notes/([a-z0-9_-]+\.md)", index))):
        assert (GPU / "notes" / name).exists(), f"INDEX.md links notes/{name}, which does not exist"


# ── the sources ──────────────────────────────────────────────────────────────────────────────────

def test_every_local_source_names_a_pdf_that_is_archived():
    """`[local]` means "re-derivable offline from references/gpu/pdf/ with pdftotext -- the
    strongest kind". The label is the claim; this checks the file behind it is there.

    A source may name its file either by path or by arXiv id, so both spellings count.
    """
    text = _read(GPU / "sources.md")
    archived = {p.name for p in (GPU / "pdf").glob("*.pdf")}
    local = [ln for ln in text.splitlines() if ln.startswith("## S-") and "**[local]**" in ln]
    assert local, "no [local] rows found in sources.md -- the parser is broken, not the file"

    body = re.split(r"^## ", text, flags=re.M)
    for section in body[1:]:
        head = section.splitlines()[0]
        if "**[local]**" not in head:
            continue
        ids = set(re.findall(r"references/gpu/pdf/([A-Za-z0-9._-]+\.pdf)", section))
        ids |= {f for f in archived
                for arx in re.findall(r"arXiv:([0-9]{4}\.[0-9]{4,5})", section) if f.startswith(arx)}
        assert ids & archived, f"[local] source '{head[:60]}' names no archived PDF"


def test_every_archived_pdf_is_claimed_by_a_local_source():
    """The mirror. An orphan PDF in a directory the size hook allowlists is a 5 MB blob nobody can
    justify -- the exact thing `.githooks/large-allowlist` exists to prevent."""
    text = _read(GPU / "sources.md")
    for pdf in sorted((GPU / "pdf").glob("*.pdf")):
        stem = pdf.name.split("-")[0]
        assert pdf.name in text or stem in text, \
            f"{pdf.name} is archived but no source in sources.md claims it"


def test_the_gpu_pdfs_are_allowlisted_past_the_size_hook():
    """These three are ~5.6 MB and cannot be committed without this line. They sit outside
    `references/pdf/` deliberately: every file there must be claimed by a `scmd.bib` entry
    (`test_refs_library.py`), and vendor documentation is not bibliography."""
    allow = _read(REPO / ".githooks" / "large-allowlist").splitlines()
    assert "references/gpu/pdf/*.pdf" in allow, "the GPU PDF allowlist glob is gone or narrowed"


# ── the fixture ──────────────────────────────────────────────────────────────────────────────────

def test_every_recorded_reply_has_a_probe_that_can_produce_it():
    """A reply with no producer is a number nobody can re-derive. `-CONTAMINATED` entries are
    superseded draws of a real probe, so they resolve to the base id."""
    ids = _probe_ids()
    assert len(ids) >= 10, f"the probe-registry parser found only {len(ids)} ids"
    for name in _replies()["probes"]:
        base = name.split(CONTAMINATED)[0]
        assert base in ids, f"fixture records {name!r}, which gpu_probes.py cannot produce"


def test_every_recorded_draw_carries_an_idle_attestation():
    """THE ONE THAT CAUGHT SOMETHING. See this module's docstring.

    Both tools measure a card they assume they own, and a benchmark sharing the card reads exactly
    like a thermal curve (finding 2). `foreign_compute_apps` is the guard's record that it looked.
    An entry without the key was taken before the guard existed and is un-attested BY CONSTRUCTION --
    so it may be kept as evidence, but it may not sit in the fixture as a measurement.
    """
    hosts = _replies()["_hosts"]
    unattested = [k for k, v in hosts.items() if "foreign_compute_apps" not in v]
    assert all(CONTAMINATED.lower().strip("-") in k.lower() for k in unattested), (
        f"these recorded draws carry no idle attestation and are not marked contaminated: "
        f"{unattested}. A draw the guard did not check cannot be distinguished from a contended one "
        f"by its contents -- only by this key."
    )


def test_a_contaminated_draw_is_kept_beside_the_clean_one_it_supersedes():
    """Deleting the bad draw deletes the evidence for the note written from it. Both
    `sustained.md` section 3 and `attention.md` section 6 are arguments FROM a contended
    measurement, and neither survives its own source being tidied away."""
    probes = _replies()["probes"]
    contaminated = [k for k in probes if k.endswith(CONTAMINATED)]
    assert contaminated, "no superseded draws kept -- did someone tidy the evidence away?"
    for name in contaminated:
        base = name[: -len(CONTAMINATED)]
        assert base in probes, f"{name} supersedes {base}, which is not in the fixture"


def test_the_fixture_states_the_host_it_was_pinned_to():
    """Every throughput number in this project is a property of one die under one driver. `gpu24`
    already refuses a card under 23 GB; this is the same rule applied to the facts."""
    pinned = _replies()["_pinned"]
    for key in ("host", "gpu", "driver", "torch", "cuda", "python"):
        assert pinned.get(key), f"_pinned is missing {key!r}"
    assert pinned["host"] == "node1", "the GPU KB is pinned to node1 by design (INDEX.md)"


@pytest.mark.parametrize("claim,probe,path,expect,tol", [
    # INDEX.md's findings are the KB's headline. Each of these is a number a note argues from, so a
    # silent fixture edit that moved one would make a note wrong with nothing going red.
    ("finding 6 -- the reshape is 23.6x a materialised mask", "D-mask-cost", ("speedup",), 23.70, 0.05),
    ("finding 3 -- the L2 is 72 MiB", "C-l2-cliff", ("l2_mib",), 72.0, 0.0),
    ("finding 7 -- Ada consumer holds 1536 threads/SM", "A-occupancy-ceiling",
     ("max_threads_per_sm",), 1536, 0.0),
])
def test_a_headline_finding_matches_the_reply_it_cites(claim, probe, path, expect, tol):
    reply = _replies()["probes"][probe]
    for key in path:
        reply = reply[key]
    assert abs(reply - expect) <= max(tol * expect, 1e-9), \
        f"{claim}: fixture says {reply}, the note argues from {expect}"
