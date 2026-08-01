# pretty-printing — when the printer's output is input, and when it is only a picture

**Consumer:** GAP-M2-006 and `scmd/lean/hypo.py` — S7b's hypothesis-style substrate writes
`theorem τ (p₁ : β₁) … : target := π`, so every `BASE` slot's text has to be a type the verifier's
own scope accepts. Also GAP-M2-001's render decision, which has to choose between a stored `pp_type`
and a re-printed one.

## The one sentence

**`ppExpr` prints for a reader, not for a parser.** Its output depends on the scope it ran in, it
elides what it thinks is uninteresting, it omits what it thinks is inferable, and it renames what it
thinks is inaccessible. Each of those is right for a goal display and wrong for a string that has to
be read back — and every one of them was measured only after a substrate had been chosen on the
assumption that a printed type is a type.

Measured over 400 cited premises: the `pp_type` S2 stored elaborates as a binder type for **6.7%**
as-is and **43.5%** once its universes are bound **[m]**. The same premises re-printed in the root
scope reach **0.9925** through the `hypo.py` ladder **[m]**.

## 1. A printed name is relative to the open namespaces

`T-pp-is-namespace-relative`:

```
@Set.Iic : {α : Type u_1} → [Preorder α] → α → Set α
@Iic     : {α : Type u_1} → [Preorder α] → α → Set α        -- under `open Set in`
```

Same constant, same environment, two different strings — and the second resolves to nothing in a
bare `import Mathlib` scope. S2 dumped every type while elaborating its own module, with that
module's namespaces open, which is why `MeasureTheory.Lp` is stored as `Lp` and why reading the
corpus back gives `Unknown identifier 'Lp'`.

**The fix is not `pp.fullNames true`.** The shortening is computed *against the open scope*, so a
type printed in the root scope is by construction printed with names that resolve in the root scope
— the same scope that parses it back. Measured over 150 cited premises: root-scope re-printing takes
standalone elaboration from 0.450 to 0.807 at 70.4 tokens against 60.6, and adding `pp.fullNames`
on top changes the rate by nothing at all (0.783) **[m]**. The 106.4-token figure GAP-M2-006 first
quoted for `pp.fullNames` was `pp.fullNames` *plus* `pp.universes`; it is the universes that cost.

This is S7's own lesson one layer up. A mathlib **source** signature is not self-contained either —
7.7% elaborate standalone, because `variable`, `open` and local notation live in the file above it.
Neither half of a declaration travels alone.

## 2. `pp.proofs` and `pp.deepTerms` elide to a character the parser refuses

`T-pp-proofs-elides-to-an-unparseable-marker`:

```
⟨1, ⋯⟩ : { n // 0 < n }
⟨1, Decidable.byContradiction fun a => _check._proof_1 a⟩ : { n // 0 < n }   -- pp.proofs true
```

Both default to **false** in v4.31, and `⋯` is not something Lean will read back. `pp.proofs true`
removes the elision and is in `HYP_BASE_OPTIONS` for that reason — but note what it printed instead:
`_check._proof_1`, an auxiliary constant belonging to the command that just ran. Turning the elision
off makes the term visible; it does not make it portable. That is why the ladder verifies every rung
rather than trusting an option to have fixed things.

## 3. Binder types are omitted when the printer judges them inferable

`T-pp-omits-binder-types-it-thinks-are-inferable`:

```
∀ {m n : ℕ}, m ≤ n → ∃ k, n = m + k
∀ {m n : ℕ}, m ≤ n → ∃ (k : ℕ), n = m + k      -- pp.funBinderTypes true
```

Inferable *in the goal it came from*. Standing alone as a hypothesis type there is nothing to infer
from, and `FiniteDimensional.exists_is_basis_integral` — printed `∃ s b, ∀ (x : ↥s), …` — failed
with `cannot coerce to sort s` until `pp.funBinderTypes true` put the types back.

## 4. Inaccessible names are renamed, and turning the renaming off does not give you an identifier

`T-pp-sanitizes-shadowed-names-with-a-dagger`:

```
w✝ : ℕ    h✝ : 0 < w✝     ⊢ True
w.21 : ℕ  h.22 : 0 < w.21  ⊢ True      -- pp.sanitizeNames false
```

**`pp.sanitizeNames false` does not produce a parseable name.** It replaces the dagger with a dotted
numeric suffix, and `w.21` is a qualified name, not a local binder. So a type that mentions an
inaccessible binder is unrenderable either way — the option changes which unparseable string you
get. It is worth knowing precisely because the obvious reading of "sanitize" is backwards: the
sanitized form is the *readable* one, and neither form round-trips.

## 5. What the printer will not tell you: whether its output means the same thing

Nothing above is caught by asking "does this string parse". `example (h : β) : True := trivial`
establishes that `β` is *a* type, which is exactly the check that lets a shadowed rebinding, a
dropped coercion or a silently different instance through. The check `hypo.py` uses is

```lean
noncomputable example : β := @name
```

— the premise's own constant inhabiting the rendered type, which is true only if `β` parses,
elaborates *and* is defeq to what it claims to present. Two things about that command are not
decoration:

* **`noncomputable`.** A premise may be a `def`, and a plain `example` compiles its body: 9 of the
  first 200 sampled failed with "consider marking it as 'noncomputable'", which says nothing about
  the rendering. The modifier stops the code generator; the elaborator still runs.
* **`@`.** Without it the implicit arguments are instantiated with metavariables and the check
  becomes vacuous.

## 6. The cost, so the next stage does not have to rediscover it

Over the same 400 premises at ms16k, mean tokens per accepted rendering by ladder rung **[m]**:

| rung | n | mean tokens |
|---|---|---|
| `root` | 342 | 58.8 |
| `fix` (coercions, field notation, numeric types written out) | 14 | 75.1 |
| `analyze` (`pp.analyze`) | 16 | 77.3 |
| `analyzeI` (`+ checkInstances`) | 10 | 100.0 |
| `explicit` (`pp.explicit`) | 15 | **1193.8** |

`pp.explicit` is the most reliable rendering and the least usable one: it writes every implicit and
every instance argument, and a 1,882-token premise does not fit a `BASE` slot at any `Lp` this
project can afford. **Coverage and length are separate gates and the second is the binding one** —
`config/gates.toml`'s `hyp_rung_mix_report_only` exists so a bank drifting onto the last rung cannot
meet the coverage gate while quietly costing 500 tokens a slot.
