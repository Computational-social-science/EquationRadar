import Std

namespace EquationRadar

/-- The instantaneous value at a focal node with an unweighted list of incoming neighbours. -/
def aggregate {State : Type} (self : State → Rat) (pair : State → State → Rat)
    (focal : State) (neighbours : List State) : Rat :=
  self focal + (neighbours.map (pair focal)).sum

/--
The self term is shifted by d × k(focal) and each incoming pair by −k(focal).
For a positive reference degree d, choose k = c / d to implement any self shift c.
-/
def shiftedAggregate {State : Type} (self : State → Rat) (pair : State → State → Rat)
    (referenceDegree : Nat) (shiftPerNeighbour : State → Rat)
    (focal : State) (neighbours : List State) : Rat :=
  aggregate (fun state => self state + (referenceDegree : Rat) * shiftPerNeighbour state)
    (fun state neighbour => pair state neighbour - shiftPerNeighbour state)
    focal neighbours

private theorem shifted_sum {State : Type} (value : State → Rat) (shift : Rat)
    (neighbours : List State) :
    (neighbours.map (fun neighbour => value neighbour - shift)).sum =
      (neighbours.map value).sum - (neighbours.length : Rat) * shift := by
  induction neighbours with
  | nil =>
    simp only [List.map_nil, List.sum_nil, List.length_nil]
    grind
  | cons neighbour neighbours ih =>
    simp only [List.map_cons, List.sum_cons, List.length_cons, ih]
    grind

/-- The shift depends on the two degrees and the focal state, for any pair values. -/
theorem aggregate_shift_formula {State : Type} (self : State → Rat)
    (pair : State → State → Rat) (referenceDegree : Nat) (shiftPerNeighbour : State → Rat)
    (focal : State) (neighbours : List State) :
    shiftedAggregate self pair referenceDegree shiftPerNeighbour focal neighbours -
      aggregate self pair focal neighbours =
        ((referenceDegree : Rat) - (neighbours.length : Rat)) * shiftPerNeighbour focal := by
  unfold shiftedAggregate aggregate
  rw [shifted_sum]
  grind

/-- Positive reference degree represents any rational self shift with k = c / d. -/
theorem arbitrary_self_shift {State : Type} (self : State → Rat) (pair : State → State → Rat)
    (referenceDegree : Nat) (selfShift : State → Rat) (focal : State)
    (neighbours : List State) (positiveDegree : 0 < referenceDegree) :
    aggregate (fun state => self state + selfShift state)
      (fun state neighbour => pair state neighbour - selfShift state / (referenceDegree : Rat))
      focal neighbours =
    shiftedAggregate self pair referenceDegree
      (fun state => selfShift state / (referenceDegree : Rat)) focal neighbours := by
  have degreeNonzero : (referenceDegree : Rat) ≠ 0 := by
    intro h
    have equalCasts : (referenceDegree : Rat) = ((0 : Nat) : Rat) := h
    have := Rat.natCast_inj.mp equalCasts
    omega
  have cancel : (referenceDegree : Rat) * (selfShift focal / (referenceDegree : Rat)) =
      selfShift focal := by
    rw [Rat.mul_comm, Rat.div_mul_cancel degreeNonzero]
  unfold shiftedAggregate aggregate
  simp only [cancel]

/-- Every list with the reference degree has the same prediction under both decompositions. -/
theorem same_degree_indistinguishable {State : Type} (self : State → Rat)
    (pair : State → State → Rat) (referenceDegree : Nat) (shiftPerNeighbour : State → Rat)
    (focal : State) (neighbours : List State) (sameDegree : neighbours.length = referenceDegree) :
    shiftedAggregate self pair referenceDegree shiftPerNeighbour focal neighbours =
      aggregate self pair focal neighbours := by
  have difference := aggregate_shift_formula self pair referenceDegree shiftPerNeighbour
    focal neighbours
  rw [sameDegree] at difference
  grind

/-- At a given focal state, a degree change detects exactly the nonzero shifts. -/
theorem changed_degree_detectable_iff {State : Type} (self : State → Rat)
    (pair : State → State → Rat) (referenceDegree : Nat) (shiftPerNeighbour : State → Rat)
    (focal : State) (neighbours : List State) :
    shiftedAggregate self pair referenceDegree shiftPerNeighbour focal neighbours ≠
      aggregate self pair focal neighbours ↔
        neighbours.length ≠ referenceDegree ∧ shiftPerNeighbour focal ≠ 0 := by
  have difference := aggregate_shift_formula self pair referenceDegree shiftPerNeighbour
    focal neighbours
  have equalValues :
      shiftedAggregate self pair referenceDegree shiftPerNeighbour focal neighbours =
        aggregate self pair focal neighbours ↔
      ((referenceDegree : Rat) - (neighbours.length : Rat)) * shiftPerNeighbour focal = 0 := by
    rw [← difference]
    constructor <;> intro h <;> grind
  have equalDegrees :
      (referenceDegree : Rat) - (neighbours.length : Rat) = 0 ↔
        neighbours.length = referenceDegree := by
    constructor
    · intro h
      have equalCasts : (referenceDegree : Rat) = (neighbours.length : Rat) := by grind
      exact (Rat.natCast_inj.mp equalCasts).symm
    · intro h
      rw [h, Rat.sub_self]
  change (¬ _ = _) ↔ _
  rw [equalValues, Rat.mul_eq_zero, equalDegrees]
  exact not_or

/-- A degree-two model tested at degree four shifts by minus the original self shift. -/
theorem degree_two_to_four_shift {State : Type} (self : State → Rat)
    (pair : State → State → Rat) (shiftPerNeighbour : State → Rat)
    (focal : State) (neighbours : List State) (degreeFour : neighbours.length = 4) :
    shiftedAggregate self pair 2 shiftPerNeighbour focal neighbours -
      aggregate self pair focal neighbours = -(2 * shiftPerNeighbour focal) := by
  rw [aggregate_shift_formula, degreeFour]
  grind

theorem degree_two_to_four_detectable_iff {State : Type} (self : State → Rat)
    (pair : State → State → Rat) (shiftPerNeighbour : State → Rat)
    (focal : State) (neighbours : List State) (degreeFour : neighbours.length = 4) :
    shiftedAggregate self pair 2 shiftPerNeighbour focal neighbours ≠
      aggregate self pair focal neighbours ↔ shiftPerNeighbour focal ≠ 0 := by
  rw [changed_degree_detectable_iff, degreeFour]
  simp

/-- A zero shift at the tested state (including a zero of a nonzero function) is invisible. -/
theorem zero_shift_indistinguishable {State : Type} (self : State → Rat)
    (pair : State → State → Rat) (referenceDegree : Nat) (shiftPerNeighbour : State → Rat)
    (focal : State) (neighbours : List State) (zeroShift : shiftPerNeighbour focal = 0) :
    shiftedAggregate self pair referenceDegree shiftPerNeighbour focal neighbours =
      aggregate self pair focal neighbours := by
  have difference := aggregate_shift_formula self pair referenceDegree shiftPerNeighbour
    focal neighbours
  rw [zeroShift] at difference
  grind

/-- Keep the focal state and all other contributions fixed while crossing two neighbour levels. -/
def fourCorner {Left Right : Type} (value : Left → Right → Rat)
    (leftLow leftHigh : Left) (rightLow rightHigh : Right) : Rat :=
  value leftHigh rightHigh - value leftHigh rightLow -
    value leftLow rightHigh + value leftLow rightLow

/-- Every additive pairwise law gives zero under the crossed contrast. -/
theorem additive_four_corner_zero {Left Right : Type} (base : Rat)
    (left : Left → Rat) (right : Right → Rat)
    (leftLow leftHigh : Left) (rightLow rightHigh : Right) :
    fourCorner (fun u v => base + left u + right v) leftLow leftHigh rightLow rightHigh = 0 := by
  unfold fourCorner
  grind

/-- This includes the full aggregate with any fixed list of other neighbours. -/
theorem aggregate_four_corner_zero {State : Type} (self : State → Rat)
    (pair : State → State → Rat) (focal : State) (otherNeighbours : List State)
    (leftLow leftHigh rightLow rightHigh : State) :
    fourCorner (fun left right => aggregate self pair focal (left :: right :: otherNeighbours))
      leftLow leftHigh rightLow rightHigh = 0 := by
  unfold fourCorner aggregate
  simp only [List.map_cons, List.sum_cons]
  grind

/-- A square of the sum violates additivity in the unit rectangle. -/
theorem squared_sum_four_corner :
    fourCorner (fun (u v : Rat) => (u + v) * (u + v)) 0 1 0 1 = 2 := by
  decide +kernel

theorem squared_sum_four_corner_nonzero :
    fourCorner (fun (u v : Rat) => (u + v) * (u + v)) 0 1 0 1 ≠ 0 := by
  decide +kernel

/-- Sign reversal changes the value by twice the contribution, with intrinsic value fixed. -/
theorem opposite_shift_difference (intrinsic contribution : Rat) :
    (intrinsic + contribution) - (intrinsic - contribution) = 2 * contribution := by
  grind

theorem opposite_shift_indistinguishable_iff (intrinsic contribution : Rat) :
    intrinsic + contribution = intrinsic - contribution ↔ contribution = 0 := by
  grind

/-- Exact controls with nonconstant terms and a nonintegral neighbour shift. -/
private def exampleSelf (x : Rat) : Rat := 2 * x
private def examplePair (x y : Rat) : Rat := x * y
private def exampleShift (x : Rat) : Rat := x / 2

example : shiftedAggregate exampleSelf examplePair 2 exampleShift 1 [2, 3] = 7 := by
  decide +kernel

example : aggregate exampleSelf examplePair 1 [2, 3, 4, 5] = 16 ∧
    shiftedAggregate exampleSelf examplePair 2 exampleShift 1 [2, 3, 4, 5] = 15 := by
  decide +kernel

/-- Counterexample to the rule that every degree change separates two decompositions. -/
theorem degree_change_alone_insufficient :
    ([2, 3, 4, 5] : List Rat).length ≠ 2 ∧
      shiftedAggregate exampleSelf examplePair 2 exampleShift 0 [2, 3, 4, 5] =
        aggregate exampleSelf examplePair 0 [2, 3, 4, 5] := by
  decide +kernel

example : ((5 / 3 : Rat) + 1 / 6) ≠ (5 / 3 - 1 / 6) := by decide +kernel
example : ((5 / 3 : Rat) + 0) = (5 / 3 - 0) := by decide +kernel

#print axioms aggregate_shift_formula
#print axioms arbitrary_self_shift
#print axioms same_degree_indistinguishable
#print axioms changed_degree_detectable_iff
#print axioms degree_two_to_four_shift
#print axioms degree_two_to_four_detectable_iff
#print axioms zero_shift_indistinguishable
#print axioms additive_four_corner_zero
#print axioms aggregate_four_corner_zero
#print axioms squared_sum_four_corner
#print axioms squared_sum_four_corner_nonzero
#print axioms opposite_shift_difference
#print axioms opposite_shift_indistinguishable_iff
#print axioms degree_change_alone_insufficient

end EquationRadar
