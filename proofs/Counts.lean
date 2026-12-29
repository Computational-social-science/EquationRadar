import Std

/-! Counting guarantees for released benchmark tables with incomplete cells. -/
namespace EquationRadar

/-- Any assignment of missing binary outcomes lies between the two endpoints.
    Rates below share a fixed, strictly positive planned denominator. -/
theorem planned_interval (hits present planned extra : Nat)
    (valid : hits ≤ present) (complete : present ≤ planned)
    (limit : extra ≤ planned - present) :
    hits ≤ hits + extra ∧ hits + extra ≤ hits + (planned - present) ∧
    hits + (planned - present) ≤ planned := by
  omega

/-- Robust strict ordering even if every unobserved outcome favours the rival. -/
theorem robust_order (a b missingB x y : Nat)
    (hb : y ≤ missingB) (gap : b + missingB < a) :
    b + y < a + x := by
  omega

/-- On the same trials, concordant successes cannot change the ordering. -/
theorem paired_order (both onlyA onlyB : Nat) :
    both + onlyA > both + onlyB ↔ onlyA > onlyB := by
  omega

/-- The number of exclusive successes determines the absolute paired gap. -/
theorem paired_gap (both onlyA onlyB : Nat) :
    (both + onlyA) - (both + onlyB) = onlyA - onlyB := by
  omega

/-- Equation success requires all points to pass. One failing point suffices. -/
theorem point_counterexample (xs : List Bool) (bad : false ∈ xs) :
    xs.all id = false := by
  induction xs with
  | nil => simp at bad
  | cons x xs ih =>
    cases x with
    | false => simp
    | true =>
      simp at bad
      simp [ih bad]

#print axioms planned_interval
#print axioms robust_order
#print axioms paired_order
#print axioms paired_gap
#print axioms point_counterexample

end EquationRadar
