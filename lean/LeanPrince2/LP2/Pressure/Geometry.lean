import LP2.Ptx.Actuator
/-!
# LP2.Pressure.Geometry — the input geometry of attention, and the latency budget as a function of it

The pressure's two halves are both functions of the geometry: the accuracy tolerance (in `model-real`, over ℝ) and
the latency budget (here, in SM clocks). The budget is a declared requirement, not a measurement: what Leo asks
of a solution. It is written with the break points of the hardware: work comes in tiles of `64 × 64` keys by
queries (the warp reads a key tile of 64 columns, 8 lanes by 8 keys; a row tile is 64 queries), a head of width `d`
costs `d/64` of a tile, the GPU runs `sms` tiles at a time, and a launch has a fixed floor.
-/

namespace LP2.Pressure

/-- The geometry of one attention: `BH` heads, `n` queries, `s` keys, head width `d`, causal or not, the scale. -/
structure Geometry where
  BH : Nat
  n : Nat
  s : Nat
  d : Nat
  causal : Bool
  sc : UInt32
  deriving DecidableEq, Repr, Inhabited

/-- Key tiles of 64 a row tile of 64 queries folds: all, or (causal) those up to its diagonal. -/
def rowTiles (g : Geometry) (r : Nat) : Nat :=
  let all := (g.s + 63) / 64
  if g.causal then min all (r + 1) else all

/-- Tiles of `64 × 64` pairs per head, summed over the row tiles, times heads. -/
def tiles (g : Geometry) : Nat :=
  g.BH * ((List.range ((g.n + 63) / 64)).foldl (fun acc r => acc + rowTiles g r) 0)

/-- The declared latency budget. -/
structure Budget where
  version : String
  provenance : String
  /-- SM clocks a launch may cost before any tile. -/
  floor : Nat
  /-- SM clocks per `64 × 64 × 64` tile, elapsed, when `sms` tiles run at once. -/
  perTile : Nat
  sms : Nat := 76
  deriving Repr

/-- Elapsed SM clocks allowed for the geometry: the floor, then the tiles in waves of `sms`, each `d/64` tiles wide. -/
def budget (b : Budget) (g : Geometry) : Nat :=
  b.floor + ((tiles g + b.sms - 1) / b.sms) * b.perTile * g.d / 64

/-- The longest chain of key tiles one row tile folds: under a causal mask the last row tile, else every row tile. -/
def longestRow (g : Geometry) : Nat := rowTiles g (((g.n + 63) / 64) - 1)

/-- A proposed refinement (2026-10-19, not Leo's declared budget): a row tile is one CTA's sequential chain, so when
the geometry offers fewer chains than SMs the elapsed time is the longest chain, not the tile count over `sms`.
`max (⌈tiles/sms⌉) (longestRow)` is the break point the measurements of `logs/ft3` show: at one head the causal
mask halves the tiles and does not shorten the launch. -/
def budgetCP (b : Budget) (g : Geometry) : Nat :=
  b.floor + max ((tiles g + b.sms - 1) / b.sms) (longestRow g) * b.perTile * g.d / 64

/-- Leo's budget of 2026-10-19: the 2026-10-18 calibration of the d64 flash kernel at 21 % of the FP32 peak gives
about 19 500 SM clocks per tile per SM (`4·64³ / (256 · 0.21)`); the requirement allows 25 % more, and one launch
floor of 40 000 clocks (the one-CTA launch measured 26 865). A solution that needs more than this at a geometry is
not a solution at that geometry, whatever its flops. -/
def leo : Budget :=
  { version := "2026-10-19", provenance := "declared from calib/calib-v4-fit.txt (d64, η 213 ‰) with 25 % slack",
    floor := 40000, perTile := 24400 }

end LP2.Pressure
