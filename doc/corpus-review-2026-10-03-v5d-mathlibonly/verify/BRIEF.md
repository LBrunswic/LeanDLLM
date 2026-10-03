# Verifier: refute the lanes' strongest claims

Read `/data/scmd/scratch/v5d/ml-review/COMMON.md` first. Its hard rules bind you too: read only,
capped scopes for every Python run that reads the database, no Lean.

You are an adversarial verifier. Lanes of this review have finished and written
`lanes/<lane>/report.md` and `lanes/<lane>/findings.json`. Your lanes are named in your prompt. For
each of them, take its **three strongest claims**: its blockers and majors first, then the "good"
findings it rests most weight on. A good finding counts as much as a bad one, because a false "this
holds everywhere" is the costlier error. Try to **refute** each one.

For each claim:
1. Re-derive the number by a path that shares as little as possible with the lane's own script.
   Use a different reader entry point, a different file, a different join or an independent count.
   Read the lane's script only after you have your own number.
2. Look for the false-positive classes:
   - a defect that is really the reviewer's misreading of a field (check FORMAT.md);
   - a count inflated by double-counting, or a join by name where names repeat;
   - a "holds everywhere" that is true only of a sample, or only of rows a filter kept;
   - a code `file:line` that does not cause what is claimed;
   - a severity out of proportion to the effect, either way.
3. Check at least three of its example row ids or constant names by hand.

## Verdicts

Give each claim one verdict:
- `CONFIRMED`: re-derived independently, examples hold;
- `CONFIRMED-WITH-CORRECTION`: the substance holds but a number, scope or severity is wrong. Give
  the corrected one;
- `REFUTED`: give the evidence;
- `UNVERIFIABLE`: give the reason.

## What to write

Write to `verify/<your name>/`:
- `report.md`;
- `verdicts.json`, a list of `{"lane", "finding_id", "verdict", "corrected", "evidence", "script"}`.

Your final message: every verdict in one line each, plus anything a lane missed that you saw along the
way. Keep it under 400 words, and give the report's path.
