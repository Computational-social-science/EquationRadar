import Std

namespace EquationRadar.ChannelTransfer

/-- The controls are the residual contrasts from the nonzero indexed shifts.
The theorems use a nonempty list so its arithmetic mean has a denominator. -/
def mean (controls : List Rat) : Rat :=
  controls.sum / (controls.length : Rat)

private theorem sum_advantage (designated : Rat) (controls : List Rat) :
    (controls.map (designated - ·)).sum =
      designated * (controls.length : Rat) - controls.sum := by
  induction controls with
  | nil => simp <;> decide +kernel
  | cons x xs ih =>
    simp [ih, Rat.natCast_add, Rat.mul_add]
    grind

/-- Averaging the paired advantages equals subtracting the mean control
within the same meeting. -/
theorem mean_paired_advantage (designated : Rat) (controls : List Rat)
    (h : controls ≠ []) :
    designated - mean controls = mean (controls.map (designated - ·)) := by
  have lengthPos : 0 < (controls.length : Rat) :=
    Rat.natCast_pos.mpr (List.length_pos_iff.mpr h)
  have nonzero : (controls.length : Rat) ≠ 0 := by grind
  simp [mean, sum_advantage, Rat.div_def]
  grind [Rat.mul_assoc, Rat.mul_inv_cancel]

private theorem sum_advantage_nonnegative (designated : Rat) (controls : List Rat)
    (h : ∀ control ∈ controls, control < designated) :
    0 ≤ (controls.map (designated - ·)).sum := by
  induction controls with
  | nil => simp
  | cons x xs ih =>
    have hx := h x (by simp)
    have ht := ih (fun c hc => h c (by simp [hc]))
    simp
    grind

/-- If the designated contrast exceeds every rotated contrast, its mean
advantage is positive. -/
theorem mean_advantage_pos_of_all (designated : Rat) (controls : List Rat)
    (hne : controls ≠ []) (h : ∀ control ∈ controls, control < designated) :
    0 < designated - mean controls := by
  rw [mean_paired_advantage designated controls hne]
  cases controls with
  | nil => contradiction
  | cons x xs =>
    have hx := h x (by simp)
    have ht := sum_advantage_nonnegative designated xs (fun c hc => h c (by simp [hc]))
    have lengthPos : 0 < ((x :: xs).length : Rat) := Rat.natCast_pos.mpr (by simp)
    simp only [mean, List.map_cons, List.sum_cons, Rat.div_def]
    have sumPos : 0 < designated - x + (xs.map (designated - ·)).sum := by grind
    grind [Rat.mul_pos, Rat.inv_pos]

/-- Only the positions in the ordered roster participate in the cycle. -/
def rotate {n : Nat} (start shift : Fin n) : Fin n := start + shift

private theorem wrap_value {n a : Nat} (h : n ≤ a) (hu : a < n + n) :
    a % n = a - n := by
  rw [Nat.mod_eq_sub_mod h, Nat.mod_eq_of_lt (by omega : a - n < n)]

/-- Distinct shifts from one starting index visit distinct channels. -/
theorem cycle_injective {n : Nat} (start : Fin n) :
    Function.Injective (rotate start) := by
  intro x y h
  have e := congrArg Fin.val h
  simp only [rotate, Fin.val_add] at e
  by_cases hx : start.val + x.val < n
  · rw [Nat.mod_eq_of_lt hx] at e
    by_cases hy : start.val + y.val < n
    · rw [Nat.mod_eq_of_lt hy] at e
      apply Fin.ext
      omega
    · rw [wrap_value (by omega) (by have := start.isLt; have := y.isLt; omega)] at e
      have := x.isLt
      have := y.isLt
      omega
  · rw [wrap_value (by omega) (by have := start.isLt; have := x.isLt; omega)] at e
    by_cases hy : start.val + y.val < n
    · rw [Nat.mod_eq_of_lt hy] at e
      have := x.isLt
      have := y.isLt
      omega
    · rw [wrap_value (by omega) (by have := start.isLt; have := y.isLt; omega)] at e
      apply Fin.ext
      omega

/-- Every channel is reached by some shift of any starting index. -/
theorem cycle_surjective {n : Nat} (start : Fin n) :
    Function.Surjective (rotate start) := by
  intro target
  have hs := start.isLt
  have ht := target.isLt
  by_cases before : start.val ≤ target.val
  · refine ⟨⟨target.val - start.val, by omega⟩, Fin.ext ?_⟩
    simp only [rotate, Fin.val_add]
    rw [show start.val + (target.val - start.val) = target.val by omega,
      Nat.mod_eq_of_lt ht]
  · refine ⟨⟨target.val + n - start.val, by omega⟩, Fin.ext ?_⟩
    simp only [rotate, Fin.val_add]
    rw [show start.val + (target.val + n - start.val) = target.val + n by omega,
      Nat.add_mod_right, Nat.mod_eq_of_lt ht]

/-- Applying a fixed shift to the whole indexed roster is one-to-one. -/
theorem shift_injective {n : Nat} (shift : Fin n) :
    Function.Injective (fun start => rotate start shift) := by
  intro a b h
  apply cycle_injective shift
  apply Fin.ext
  have e := congrArg Fin.val h
  simpa only [rotate, Fin.val_add, Nat.add_comm shift.val] using e

/-- A good mean can coexist with losing to one control. -/
example : 0 < (2 : Rat) - mean [0, 3] ∧ (2 : Rat) < 3 := by
  decide +kernel

example : ([0, 1, 2, 3, 4] : List (Fin 5)).map (rotate 3) = [3, 4, 0, 1, 2] := by
  decide +kernel

#print axioms mean_paired_advantage
#print axioms mean_advantage_pos_of_all
#print axioms cycle_injective
#print axioms cycle_surjective
#print axioms shift_injective

end EquationRadar.ChannelTransfer
