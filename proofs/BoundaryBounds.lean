import Std

namespace BoundaryBounds

/-- Weights use a common positive scale. Each affected within-tier edge is
independently retained within a segment or cut and moved across segments.
The two sums record the retained and cut weights, respectively. -/
inductive Allocation : List Int → Int → Int → Prop where
  | empty : Allocation [] 0 0
  | retain {weights : List Int} {within across weight : Int} :
      Allocation weights within across →
      Allocation (weight :: weights) (weight + within) across
  | cut {weights : List Int} {within across weight : Int} :
      Allocation weights within across →
      Allocation (weight :: weights) within (weight + across)

def lower : List Int → Int
  | [] => 0
  | weight :: rest => min weight 0 + lower rest

def upper : List Int → Int
  | [] => 0
  | weight :: rest => max weight 0 + upper rest

theorem withinBounds {weights : List Int} {within across : Int}
    (allocation : Allocation weights within across) :
    lower weights ≤ within ∧ within ≤ upper weights := by
  induction allocation with
  | empty => exact ⟨Int.le_refl 0, Int.le_refl 0⟩
  | @retain weights within across weight _ ih =>
    exact ⟨Int.add_le_add (Int.min_le_left weight 0) ih.1,
      Int.add_le_add (Int.le_max_left weight 0) ih.2⟩
  | @cut weights within across weight _ ih =>
    simpa only [lower, upper, Int.zero_add] using
      And.intro (Int.add_le_add (Int.min_le_right weight 0) ih.1)
        (Int.add_le_add (Int.le_max_right weight 0) ih.2)

theorem lowerAttained (weights : List Int) : ∃ across, Allocation weights (lower weights) across := by
  induction weights with
  | nil => exact ⟨0, .empty⟩
  | cons weight rest ih =>
    obtain ⟨across, allocation⟩ := ih
    by_cases nonpositive : weight ≤ 0
    · exact ⟨across, by
        simpa only [lower, Int.min_eq_left nonpositive] using
          Allocation.retain (weight := weight) allocation⟩
    · have nonnegative : 0 ≤ weight := by omega
      exact ⟨weight + across, by
        simpa only [lower, Int.min_eq_right nonnegative, Int.zero_add] using
          Allocation.cut (weight := weight) allocation⟩

theorem upperAttained (weights : List Int) : ∃ across, Allocation weights (upper weights) across := by
  induction weights with
  | nil => exact ⟨0, .empty⟩
  | cons weight rest ih =>
    obtain ⟨across, allocation⟩ := ih
    by_cases nonnegative : 0 ≤ weight
    · exact ⟨across, by
        simpa only [upper, Int.max_eq_left nonnegative] using
          Allocation.retain (weight := weight) allocation⟩
    · have nonpositive : weight ≤ 0 := by omega
      exact ⟨weight + across, by
        simpa only [upper, Int.max_eq_right nonpositive, Int.zero_add] using
          Allocation.cut (weight := weight) allocation⟩

/-- A fixed contribution from the other recordings preserves strict negativity
for every allocation exactly when the upper endpoint is still negative. -/
theorem allWithinNegativeIff (weights : List Int) (fixed : Int) :
    (∀ within across, Allocation weights within across → fixed + within < 0) ↔
      fixed + upper weights < 0 := by
  constructor
  · intro every
    obtain ⟨across, allocation⟩ := upperAttained weights
    exact every (upper weights) across allocation
  · intro endpoint within across allocation
    exact Int.lt_of_le_of_lt
      (Int.add_le_add_left (withinBounds allocation).2 fixed) endpoint

theorem conservation {weights : List Int} {within across : Int}
    (allocation : Allocation weights within across) :
    within + across = weights.sum := by
  induction allocation with
  | empty => rfl
  | retain allocation ih => rw [List.sum_cons, Int.add_assoc, ih]
  | cut allocation ih => rw [List.sum_cons, Int.add_left_comm, ih]

/-- A zero value for the unknown contribution can give the wrong sign. -/
theorem zeroImputationCounterexample :
    (-1 : Int) + 0 < 0 ∧ Allocation [-2, 3] 0 1 ∧
      Allocation [-2, 3] 3 (-2) ∧ 0 < (-1 : Int) + 3 := by
  exact ⟨by decide, .cut (.cut .empty), .cut (.retain .empty), by decide⟩

#print axioms withinBounds
#print axioms lowerAttained
#print axioms upperAttained
#print axioms allWithinNegativeIff
#print axioms conservation
#print axioms zeroImputationCounterexample

end BoundaryBounds
