import Std

namespace EquationRadar.PositionPartition

/-- A paired seed and recording cell has two squared errors and one shared mask. -/
structure Row where
  flagged : Bool
  baselineSquaredError : Rat
  candidateSquaredError : Rat

def Row.change (row : Row) : Rat :=
  row.candidateSquaredError - row.baselineSquaredError

/-- Divide by the total number of paired cells. An empty pool contributes zero. -/
def normalize (count : Nat) (total : Rat) : Rat :=
  if count = 0 then 0 else total / (count : Rat)

def pooledMSE (rows : List Row) (squaredError : Row → Rat) : Rat :=
  normalize rows.length (rows.map squaredError).sum

/-- The contribution from a mask value is measured per row of the full pool. -/
def partitionContribution (rows : List Row) (flagged : Bool) : Rat :=
  normalize rows.length ((rows.filter (fun row => row.flagged == flagged)).map Row.change).sum

private theorem sum_difference (rows : List Row) :
    (rows.map Row.candidateSquaredError).sum - (rows.map Row.baselineSquaredError).sum =
      (rows.map Row.change).sum := by
  induction rows with
  | nil => simp [Rat.sub_self]
  | cons row rest ih =>
    simp only [List.map_cons, List.sum_cons]
    rw [← ih, Row.change]
    grind

private theorem sum_partition (rows : List Row) :
    (rows.map Row.change).sum =
      ((rows.filter (fun row => row.flagged == true)).map Row.change).sum +
        ((rows.filter (fun row => row.flagged == false)).map Row.change).sum := by
  induction rows with
  | nil => simp [Rat.zero_add]
  | cons row rest ih =>
    simp only [List.map_cons, List.sum_cons, List.filter_cons]
    rw [ih]
    cases row with
    | mk flagged baseline candidate => cases flagged <;> simp <;> grind

/-- The pooled candidate-minus-baseline MSE is the sum of two partition contributions. -/
theorem pooled_mse_difference (rows : List Row) :
    pooledMSE rows Row.candidateSquaredError - pooledMSE rows Row.baselineSquaredError =
      partitionContribution rows true + partitionContribution rows false := by
  by_cases empty : rows.length = 0
  · simp [pooledMSE, partitionContribution, normalize, empty, Rat.sub_self, Rat.zero_add]
  · simp only [pooledMSE, partitionContribution, normalize, empty, ite_false, Rat.div_def]
    rw [← Rat.add_mul, ← sum_partition, ← sum_difference]
    grind

/-- One flagged increase of 9 outweighs two unflagged decreases totaling 5. -/
theorem flagged_change_outweighs_remaining :
    let rows : List Row := [⟨true, 0, 9⟩, ⟨false, 1, 0⟩, ⟨false, 4, 0⟩]
    partitionContribution rows true = 3 ∧
      partitionContribution rows false = -(5 / 3) ∧
      pooledMSE rows Row.candidateSquaredError - pooledMSE rows Row.baselineSquaredError =
        4 / 3 := by
  decide +kernel

#print axioms pooled_mse_difference
#print axioms flagged_change_outweighs_remaining

end EquationRadar.PositionPartition
