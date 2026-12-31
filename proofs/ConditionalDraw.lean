import Std

namespace EquationRadar.ConditionalDraw

/-- Before a free slot, the number of eligible copies for its speaker is the
number released at earlier fixed first occurrences less the number of earlier
free slots for that speaker. Both inputs depend on the conditioning data. -/
def eligibleCount (released used : Nat) : Nat := released - used

theorem eligibleCount_unique {released used a b : Nat}
    (ha : a + used = released) (hb : b + used = released) :
    a = b ∧ a = eligibleCount released used := by
  unfold eligibleCount
  omega

/-- Positive branch sizes in chronological order, including size one at
forced slots if those slots are represented explicitly. -/
def historyMass (sizes : List Nat) : Rat :=
  (sizes.map fun (size : Nat) => (1 : Rat) / (size : Rat)).prod

/-- Multiplication of the conditional probabilities fixes the mass of every
legal labelled history whose successive branch sizes are the supplied sizes. -/
inductive UniformSteps : List Nat → List Rat → Prop
  | nil : UniformSteps [] []
  | next {n : Nat} {ns : List Nat} {p : Rat} {ps : List Rat}
      (positive : 0 < n) (uniform : p = 1 / (n : Rat))
      (later : UniformSteps ns ps) : UniformSteps (n :: ns) (p :: ps)

theorem uniformSteps_mass {sizes : List Nat} {probs : List Rat}
    (h : UniformSteps sizes probs) : probs.prod = historyMass sizes := by
  induction h with
  | nil => rfl
  | next _ uniform _ ih =>
    simp [historyMass, uniform, ih]

def factorial : Nat → Nat
  | 0 => 1
  | n + 1 => (n + 1) * factorial n

def fibreSize (remaining : List Nat) : Nat :=
  (remaining.map factorial).prod

/-- Each coordinate counts unused labelled copies in one word–speaker
class. For a specified observable order, a free slot chooses one copy
from its prescribed class. All remaining copies of that class are
eligible once the forced first occurrence has passed. -/
inductive TakeCopy : List Nat → List Nat → Nat → Prop
  | here (n : Nat) (later : List Nat) : TakeCopy ((n + 1) :: later) (n :: later) (n + 1)
  | there (m : Nat) {before after : List Nat} {choices : Nat}
      (step : TakeCopy before after choices) : TakeCopy (m :: before) (m :: after) choices

theorem takeCopy_fibre {before after : List Nat} {choices : Nat}
    (step : TakeCopy before after choices) :
    choices * fibreSize after = fibreSize before := by
  induction step with
  | here n later => simp [fibreSize, factorial, Nat.mul_assoc]
  | there m _ ih =>
    simp only [fibreSize, List.map_cons, List.prod_cons] at ih ⊢
    rw [Nat.mul_left_comm, ih]

/-- The observable order prescribes a complete class sequence. The list
of branch sizes for its labellings follows the remaining class counts.
The terminal state requires all counts to be zero. -/
inductive CompleteUse : List Nat → List Nat → Prop
  | done {remaining : List Nat} (empty : ∀ x ∈ remaining, x = 0) :
      CompleteUse remaining []
  | next {before after : List Nat} {choices : Nat} {sizes : List Nat}
      (step : TakeCopy before after choices) (later : CompleteUse after sizes) :
      CompleteUse before (choices :: sizes)

private theorem exhausted_fibre {remaining : List Nat}
    (empty : ∀ x ∈ remaining, x = 0) : fibreSize remaining = 1 := by
  induction remaining with
  | nil => rfl
  | cons n tail ih =>
    have hn := empty n (by simp)
    have ht : ∀ x ∈ tail, x = 0 := fun x hx => empty x (by simp [hx])
    change factorial n * fibreSize tail = 1
    rw [hn, factorial, ih ht]

theorem completeUse_count {remaining sizes : List Nat}
    (h : CompleteUse remaining sizes) : sizes.prod = fibreSize remaining := by
  induction h with
  | done empty => exact (exhausted_fibre empty).symm
  | next step _ ih => rw [List.prod_cons, ih, takeCopy_fibre step]

/-- Total fibre mass when every labelled history has mass `weight`. -/
def observableMass (labelBranches : List Nat) (weight : Rat) : Rat :=
  (labelBranches.prod : Rat) * weight

/-- Every legal observable order uses the same class counts, hence the
same number of labelled histories. With the common chronological pool
sizes its marginal mass is independent of the order.

The assumptions are that the sampler draws uniformly among available
distinct labels, each free slot of an observable order prescribes its
word–speaker class, every unused label in that class is available there,
and all remaining labels are used. The theorem is conditional on those
properties of the application. -/
theorem observableMass_constant {remaining left right pools : List Nat}
    (hleft : CompleteUse remaining left) (hright : CompleteUse remaining right) :
    observableMass left (historyMass pools) =
      observableMass right (historyMass pools) := by
  unfold observableMass
  rw [completeUse_count hleft, completeUse_count hright]

#print axioms eligibleCount_unique
#print axioms uniformSteps_mass
#print axioms completeUse_count
#print axioms observableMass_constant

end EquationRadar.ConditionalDraw
