# v5e deep view (`[S43h]` arm 3, `none_deep`) — build record, 2026-10-13

Status: IN PROGRESS. This file is completed by the last commit of the series on branch
`v5e/deep-view` (plan `cozy-humming-stardust` §B, §D step 4). Each commit below adds its section.

## 4a · NC-20 is checked for every cutoff policy

`audit2.audit` re-dealt the context (the `[S43e]` row `cutoff_proof_independent`, NC-20) only when
the spec's policy was `sym_total`; under any other policy the row read `true` with nothing compared.
The policy now runs in ONE place, `V5eAssembler.context()`, which `plan` deals with; the audit's
check (`audit2.context_mismatch`) re-deals through the same method from the target and a shuffled
BASE, for every policy. Test: `tests/unit/test_view_audit2_nc20.py` (passes under `sym_total` and
`p5`; bites under both when the plan-time context reads more than the cutoff is given). Inert: the
`sym_total` branch is the same call with the same arguments.
