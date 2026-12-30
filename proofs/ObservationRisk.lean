import Std

namespace EquationRadar.ObservationRisk

/-- Integer count avoids casting at each inductive step. -/
def size : List Int → Int
  | [] => 0
  | _ :: ys => 1 + size ys

def squares (ys : List Int) : Int :=
  (ys.map (fun y => y * y)).sum

/-- q² times the squared loss for a common forecast p/q. -/
def clearedLoss (ys : List Int) (p q : Int) : Int :=
  (ys.map (fun y => (q * y - p) * (q * y - p))).sum

theorem size_agrees (ys : List Int) : size ys = ys.length := by
  induction ys with
  | nil => simp [size]
  | cons y ys ih => simp [size, ih] <;> omega

theorem loss_expand (ys : List Int) (p q : Int) :
    clearedLoss ys p q = q*q*squares ys - 2*p*q*ys.sum + size ys*p*p := by
  induction ys with
  | nil => simp [clearedLoss, squares, size]
  | cons y ys ih =>
    unfold clearedLoss squares at ih ⊢
    simp only [List.map_cons, List.sum_cons, size]
    rw [ih]
    grind

/--
For a nonempty class of observations and q ≠ 0, divide by size · q² to
recover the usual decomposition. The identity also holds before division.
-/
theorem excess_is_square (ys : List Int) (p q : Int) :
    size ys * clearedLoss ys p q -
      q*q*(size ys * squares ys - ys.sum * ys.sum) =
    (size ys*p - q*ys.sum) * (size ys*p - q*ys.sum) := by
  rw [loss_expand]
  grind

theorem common_forecast_floor (ys : List Int) (p q : Int) :
    q*q*(size ys * squares ys - ys.sum * ys.sum) ≤ size ys * clearedLoss ys p q := by
  have id := excess_is_square ys p q
  have nn : 0 ≤ (size ys*p - q*ys.sum) * (size ys*p - q*ys.sum) := by
    by_cases pos : 0 ≤ size ys*p - q*ys.sum
    · exact Int.mul_nonneg pos pos
    · have neg : 0 ≤ -(size ys*p - q*ys.sum) := by omega
      have square := Int.mul_nonneg neg neg
      simpa only [Int.neg_mul_neg] using square
  omega

theorem mean_attains_floor (ys : List Int) :
    size ys * clearedLoss ys ys.sum (size ys) =
      size ys * size ys * (size ys * squares ys - ys.sum * ys.sum) := by
  have id := excess_is_square ys ys.sum (size ys)
  simp only [Int.sub_self, Int.mul_zero] at id
  omega

example : clearedLoss [2, 3] 5 2 = 2 := by decide

#print axioms size_agrees
#print axioms loss_expand
#print axioms excess_is_square
#print axioms common_forecast_floor
#print axioms mean_attains_floor

end EquationRadar.ObservationRisk
