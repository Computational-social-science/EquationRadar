import Std

namespace EquationRadar.ProfileArea

/-- Number of groups with clipped error at most the left endpoint of a cell. -/
def wins (cell : Nat) : List Nat → Nat
  | [] => 0
  | error :: rest => (if error ≤ cell then 1 else 0) + wins cell rest

/-- The rectangle sum numerator on cells of width 1 / denom. Errors are nonnegative
integer numerators in that same denominator and may exceed denom. -/
def rectangles (denom : Nat) (errors : List Nat) : Nat :=
  ((List.range denom).map (fun cell => wins cell errors)).sum

private theorem add_group (cells : List Nat) (error : Nat) (errors : List Nat) :
    (cells.map (fun cell => wins cell (error :: errors))).sum =
      (cells.map (fun cell => if error ≤ cell then 1 else 0)).sum +
        (cells.map (fun cell => wins cell errors)).sum := by
  induction cells with
  | nil => simp
  | cons cell tail ih =>
    simp only [List.map_cons, List.sum_cons]
    rw [ih]
    simp only [wins]
    omega

private theorem group_cells (denom error : Nat) :
    ((List.range denom).map (fun cell => if error ≤ cell then 1 else 0)).sum =
      denom - error := by
  induction denom with
  | zero => simp
  | succ denom ih =>
    simp only [List.range_succ, List.map_append, List.sum_append, List.map_cons,
      List.map_nil, List.sum_cons, List.sum_nil, Nat.add_zero, ih]
    split <;> omega

/-- The exact common-denominator identity. Divide both sums by denom times the number
of groups to obtain empirical success area and mean clipped retained mass. All rational
errors admit a common denominator. A jump at a cell endpoint has zero width. -/
theorem rectangle_numerator (denom : Nat) (errors : List Nat) :
    rectangles denom errors = (errors.map (fun error => denom - error)).sum := by
  induction errors with
  | nil =>
    unfold rectangles
    induction List.range denom with
    | nil => rfl
    | cons cell cells ih =>
      simp only [List.map_cons, List.sum_cons, ih]
      rfl
  | cons error rest ih =>
    unfold rectangles at *
    rw [add_group, group_cells, ih]
    rfl

theorem empirical_success_area (denom : Nat) (errors : List Nat) :
    (rectangles denom errors : Rat) / (denom * errors.length : Nat) =
      ((errors.map (fun error => denom - error)).sum : Rat) / (denom * errors.length : Nat) := by
  rw [rectangle_numerator]

#print axioms empirical_success_area

end EquationRadar.ProfileArea
