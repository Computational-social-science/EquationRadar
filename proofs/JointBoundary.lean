import Std

namespace EquationRadar.JointBoundary

inductive Cell where
  | neither | audioOnly | transcriptOnly | both
  deriving DecidableEq

/-- Classification takes place after choosing the common eligible pair list. -/
def cell : Bool → Bool → Cell
  | false, false => .neither
  | true, false => .audioOnly
  | false, true => .transcriptOnly
  | true, true => .both

/-- The four cells have exactly one inverse image each. As each position
has a single pair of Boolean marks, membership is exhaustive and disjoint. -/
theorem cell_membership (audio transcript : Bool) :
    (cell audio transcript = .neither ↔ audio = false ∧ transcript = false) ∧
    (cell audio transcript = .audioOnly ↔ audio = true ∧ transcript = false) ∧
    (cell audio transcript = .transcriptOnly ↔ audio = false ∧ transcript = true) ∧
    (cell audio transcript = .both ↔ audio = true ∧ transcript = true) := by
  cases audio <;> cases transcript <;> decide

/-- Weights can represent unit counts, observed repeat indicators, or
per-pair expected repeats under a supplied conditional reference. -/
def cellMass {α : Type} (mark : α → Cell) (weight : α → Rat)
    (c : Cell) (eligible : List α) : Rat :=
  ((eligible.filter fun x => decide (mark x = c)).map weight).sum

/-- Every eligible pair contributes its weight exactly once to the four cells. -/
theorem mass_conserved {α : Type} (mark : α → Cell) (weight : α → Rat)
    (eligible : List α) :
    cellMass mark weight .neither eligible +
    cellMass mark weight .audioOnly eligible +
    cellMass mark weight .transcriptOnly eligible +
    cellMass mark weight .both eligible = (eligible.map weight).sum := by
  induction eligible with
  | nil => simp [cellMass] <;> decide +kernel
  | cons x tail ih =>
    cases h : mark x <;> simp [cellMass, h] at ih ⊢ <;> grind

def cellCount {α : Type} (mark : α → Cell) (c : Cell) (eligible : List α) : Nat :=
  (eligible.filter fun x => decide (mark x = c)).length

theorem count_conserved {α : Type} (mark : α → Cell) (eligible : List α) :
    cellCount mark .neither eligible +
    cellCount mark .audioOnly eligible +
    cellCount mark .transcriptOnly eligible +
    cellCount mark .both eligible = eligible.length := by
  induction eligible with
  | nil => rfl
  | cons x tail ih =>
    cases h : mark x <;> simp [cellCount, h] at ih ⊢ <;> omega

structure Totals where
  n : Nat
  hits : Rat
  expected : Rat

/-- Adjusted repeat fraction. An empty cell has undefined support. -/
def adjusted (t : Totals) : Option Rat :=
  if t.n = 0 then none else some ((t.hits - t.expected) / (t.n : Rat))

def contrast (left right : Totals) : Option Rat := do
  let l ← adjusted left
  let r ← adjusted right
  pure (l - r)

def excessDifference (audioOnly transcriptOnly neither : Totals) : Option Rat := do
  let a ← contrast audioOnly neither
  let t ← contrast transcriptOnly neither
  pure (a - t)

/-- At the meeting level and on common support, subtracting the exclusive
contrasts cancels the same neither-cell adjusted rate. The two exclusive
denominators can differ. A shared scale of 10,000 preserves the equality. -/
theorem common_baseline_cancels (audioOnly transcriptOnly neither : Totals)
    (ha : audioOnly.n ≠ 0) (ht : transcriptOnly.n ≠ 0) (hn : neither.n ≠ 0) :
    excessDifference audioOnly transcriptOnly neither = contrast audioOnly transcriptOnly := by
  simp [excessDifference, contrast, adjusted, ha, ht, hn]
  grind

private def fixture : List (Bool × Bool × Rat) :=
  [(false, false, 1/4), (true, false, 1/2), (false, true, 1/5), (true, true, 3/4),
   (true, false, 1/8)]

private def fixtureMark (x : Bool × Bool × Rat) : Cell := cell x.1 x.2.1

example : cellCount fixtureMark .audioOnly fixture = 2 := by decide
example : cellMass fixtureMark (fun x => x.2.2) .transcriptOnly fixture = 1/5 := by
  simp [cellMass, fixtureMark, fixture, cell] <;> decide +kernel
example : cellMass fixtureMark (fun x => x.2.2) .both fixture = 3/4 := by
  simp [cellMass, fixtureMark, fixture, cell] <;> decide +kernel
example : cellMass fixtureMark (fun x => x.2.2) .audioOnly fixture ≠ 1/2 := by
  simp [cellMass, fixtureMark, fixture, cell] <;> decide +kernel

example : excessDifference ⟨3, 2, 1/2⟩ ⟨5, 1, 1/2⟩ ⟨4, 1, 1/2⟩ = some (2/5) := by
  decide +kernel

example : excessDifference ⟨3, 2, 1/2⟩ ⟨5, 1, 1/2⟩ ⟨0, 0, 0⟩ = none := by
  decide

#print axioms cell_membership
#print axioms mass_conserved
#print axioms count_conserved
#print axioms common_baseline_cancels

end EquationRadar.JointBoundary
