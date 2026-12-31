import Std

namespace EquationRadar.CellLoss

/-- Total squared error for a single prediction on a cell containing
`k` positive and `n - k` negative binary outcomes. -/
def pairLoss (n k p : Rat) : Rat :=
  k * (1 - p) ^ 2 + (n - k) * p ^ 2

/-- The squared error of the cell's positive fraction, weighted by its size. -/
def cellLoss (n k p : Rat) : Rat :=
  n * (p - k / n) ^ 2

/-- For a nonempty cell, the within-cell variation does not depend on the
candidate prediction. The data interpretation assumes `0 ≤ k ≤ n`. -/
theorem pair_loss_decomposition (n k p : Rat) (hn : 0 < n) :
    pairLoss n k p = cellLoss n k p + k * (n - k) / n := by
  have hnz : n ≠ 0 := by grind
  have fraction_mul : k / n * n = k := Rat.div_mul_cancel hnz
  have variation_mul : (k * (n - k)) / n * n = k * (n - k) :=
    Rat.div_mul_cancel hnz
  unfold pairLoss cellLoss
  grind

/-- For predictions constant within the same cell, the weighted squared
error of the cell's fraction preserves the difference in pair losses. -/
theorem candidate_loss_difference (n k p q : Rat) (hn : 0 < n) :
    pairLoss n k p - pairLoss n k q = cellLoss n k p - cellLoss n k q := by
  rw [pair_loss_decomposition n k p hn, pair_loss_decomposition n k q hn]
  grind

#print axioms pair_loss_decomposition
#print axioms candidate_loss_difference

end EquationRadar.CellLoss
