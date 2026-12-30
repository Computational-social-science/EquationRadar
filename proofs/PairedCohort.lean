import Std

namespace EquationRadar.PairedCohort

def jointCount (trials : List (Bool × Bool)) (a b : Bool) : Nat :=
  (trials.filter (fun trial => trial.1 == a && trial.2 == b)).length

/-- The four disjoint joint outcome counts sum to the number of recorded trials. -/
theorem joint_partition (trials : List (Bool × Bool)) :
    jointCount trials true true + jointCount trials true false +
    jointCount trials false true + jointCount trials false false = trials.length := by
  induction trials with
  | nil => rfl
  | cons trial tail ih =>
    obtain ⟨a, b⟩ := trial
    cases a <;> cases b <;> simp [jointCount] at * <;> omega

/-- When the two arms share trial keys, their signed difference cancels shared successes. -/
theorem signed_paired_difference (leftOnly rightOnly both : Int) :
    (both + leftOnly) - (both + rightOnly) = leftOnly - rightOnly := by
  omega

/-- Repeating each seed of an equation multiplies its hit counts and seed count
    by the same positive factor. The normalized contrast remains equal by
    cross-multiplication, including when given weight 1 / equations. -/
theorem repeated_seeds_same_weight (left right seeds copies equations : Int)
    (hSeeds : 0 < seeds) (hCopies : 0 < copies) (hEquations : 0 < equations) :
    0 < seeds * equations ∧ 0 < (seeds * copies) * equations ∧
    (left - right) * ((seeds * copies) * equations) =
      (left * copies - right * copies) * (seeds * equations) := by
  refine ⟨Int.mul_pos hSeeds hEquations, Int.mul_pos (Int.mul_pos hSeeds hCopies) hEquations, ?_⟩
  rw [← Int.sub_mul]
  ac_rfl

#print axioms joint_partition
#print axioms signed_paired_difference
#print axioms repeated_seeds_same_weight

end EquationRadar.PairedCohort
