"""Assemble §6 of the review: the narrative (sec6_narrative.md) followed by the generated tables (tables.md),
spliced at TABLES_PLACEHOLDER of ../v5e-training-review-2026-10-18.md. Idempotent on the placeholder only."""
from pathlib import Path
EV = Path(__file__).resolve().parent
doc = EV.parent / "v5e-training-review-2026-10-18.md"
t = doc.read_text("utf-8")
if "TABLES_PLACEHOLDER" not in t:
    raise SystemExit("placeholder already replaced")
body = (EV / "sec6_narrative.md").read_text("utf-8").rstrip() + "\n\n### Tables\n\n" + (EV / "tables.md").read_text("utf-8")
doc.write_text(t.replace("TABLES_PLACEHOLDER", body), "utf-8")
print("assembled", doc)
