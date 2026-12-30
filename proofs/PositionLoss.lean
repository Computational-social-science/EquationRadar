import Std

namespace EquationRadar.PositionLoss

/-- The signed errors at one position, with equal weight per recording. -/
abbrev Position := List Rat

/-- The arithmetic mean for a nonempty position. The empty list contributes zero. -/
def meanError (errors : Position) : Rat :=
  errors.sum / errors.length

def squaredLoss (errors : Position) : Rat :=
  (errors.map (fun error => error ^ 2)).sum

def centeredSquaredLoss (errors : Position) (center : Rat) : Rat :=
  (errors.map (fun error => (error - center) ^ 2)).sum

def meanSquaredContribution (errors : Position) : Rat :=
  (errors.length : Rat) * meanError errors ^ 2

private theorem expand_centered_loss (errors : Position) (center : Rat) :
    centeredSquaredLoss errors center =
      squaredLoss errors - 2 * center * errors.sum + (errors.length : Rat) * center ^ 2 := by
  induction errors with
  | nil => simp [centeredSquaredLoss, squaredLoss, Rat.sub_self, Rat.zero_add]
  | cons error rest ih =>
    simp only [centeredSquaredLoss, squaredLoss, List.map_cons, List.sum_cons,
      List.length_cons, Rat.natCast_add] at ih ⊢
    grind

private theorem sum_eq_length_mul_mean (errors : Position) :
    errors.sum = (errors.length : Rat) * meanError errors := by
  cases errors with
  | nil => simp [meanError]
  | cons error rest =>
    have countNeZero : (((error :: rest).length : Nat) : Rat) ≠ 0 := by
      exact fun h => Nat.noConfusion (Rat.natCast_eq_zero_iff.mp h)
    rw [meanError, Rat.mul_comm]
    exact (Rat.div_mul_cancel countNeZero).symm

/-- A position's squared error is the mean contribution plus dispersion across recordings. -/
theorem position_decomposition (errors : Position) :
    squaredLoss errors =
      meanSquaredContribution errors + centeredSquaredLoss errors (meanError errors) := by
  rw [expand_centered_loss, meanSquaredContribution]
  have sumAtMean := sum_eq_length_mul_mean errors
  grind

private theorem centered_loss_nonneg (errors : Position) (center : Rat) :
    0 ≤ centeredSquaredLoss errors center := by
  induction errors with
  | nil => simp [centeredSquaredLoss]
  | cons error rest ih =>
    have squareNonneg : 0 ≤ (error - center) ^ 2 := by
      rcases Rat.nonneg_total (error - center) with nonneg | negNonneg
      · exact Rat.pow_nonneg nonneg
      · have square := Rat.pow_nonneg (n := 2) negNonneg
        have sameSquare : (-(error - center)) ^ 2 = (error - center) ^ 2 := by grind
        exact sameSquare ▸ square
    exact Rat.add_nonneg squareNonneg ih

/-- Agreement of mean trajectories gives a lower bound on recording-level squared loss. -/
theorem mean_contribution_le_position_loss (errors : Position) :
    meanSquaredContribution errors ≤ squaredLoss errors := by
  rw [position_decomposition errors]
  have nonneg := centered_loss_nonneg errors (meanError errors)
  grind

/-- Sum the position identities over any list of bins, including the pilot's ten bins. -/
theorem profile_decomposition (positions : List Position) :
    (positions.map squaredLoss).sum =
      (positions.map meanSquaredContribution).sum +
        (positions.map (fun errors => centeredSquaredLoss errors (meanError errors))).sum := by
  induction positions with
  | nil => simp [Rat.zero_add]
  | cons errors rest ih =>
    simp only [List.map_cons, List.sum_cons]
    rw [position_decomposition errors, ih]
    grind

/-- Two signed errors cancel in the mean while incurring squared loss of 18. -/
theorem perfect_mean_with_nonzero_loss :
    meanError [3, -3] = 0 ∧ meanSquaredContribution [3, -3] = 0 ∧
      squaredLoss [3, -3] = 18 := by
  simp only [meanError, meanSquaredContribution, squaredLoss, List.map_cons,
    List.map_nil, List.sum_cons, List.sum_nil, List.length_cons, List.length_nil]
  grind

#print axioms position_decomposition
#print axioms mean_contribution_le_position_loss
#print axioms profile_decomposition
#print axioms perfect_mean_with_nonzero_loss

end EquationRadar.PositionLoss