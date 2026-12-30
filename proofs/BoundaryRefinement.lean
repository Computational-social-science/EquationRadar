import Std

namespace BoundaryRefinement

/-- The four disjoint labels for an adjacent word pair under tier refinement. -/
inductive PairClass where
  | inside     -- I: within one timed segment
  | moved      -- M: two segments in the same tier
  | sameCode   -- S: two tiers with the same speaker code
  | codeChange -- C: two different speaker codes
  deriving DecidableEq

/-- The signed pair weight after clearing denominators by a common positive factor. -/
abbrev WeightedPair := PairClass × Int

def weightSum (includes : PairClass → Bool) : List WeightedPair → Int
  | [] => 0
  | (label, weight) :: rest =>
      (if includes label then weight else 0) + weightSum includes rest

def atom (label : PairClass) (pairs : List WeightedPair) : Int :=
  weightSum (fun candidate => decide (candidate = label)) pairs

def oldIsWithin : PairClass → Bool
  | .inside => true
  | .moved => true
  | .sameCode => false
  | .codeChange => false

def newIsWithin : PairClass → Bool
  | .inside => true
  | _ => false

def oldWithin := weightSum oldIsWithin
def newWithin := weightSum newIsWithin
def oldAcross := weightSum (fun label => !(oldIsWithin label))
def newAcross := weightSum (fun label => !(newIsWithin label))

/-- Each pair contributes to one atom and one side of each boundary rule. -/
theorem accounting (pairs : List WeightedPair) :
    oldWithin pairs = atom .inside pairs + atom .moved pairs ∧
    newWithin pairs = atom .inside pairs ∧
    oldAcross pairs = atom .sameCode pairs + atom .codeChange pairs ∧
    newAcross pairs = atom .moved pairs + atom .sameCode pairs + atom .codeChange pairs := by
  induction pairs with
  | nil => exact ⟨rfl, rfl, rfl, rfl⟩
  | cons pair rest ih =>
    rcases pair with ⟨label, weight⟩
    rcases ih with ⟨oldWithinRest, newWithinRest, oldAcrossRest, newAcrossRest⟩
    cases label <;>
      refine ⟨?_, ?_, ?_, ?_⟩ <;>
      simp_all [oldWithin, newWithin, oldAcross, newAcross, atom, weightSum,
        oldIsWithin, newIsWithin, Int.add_assoc, Int.add_left_comm, Int.add_comm]

theorem signedShifts (pairs : List WeightedPair) :
    newWithin pairs - oldWithin pairs = -(atom .moved pairs) ∧
    newAcross pairs - oldAcross pairs = atom .moved pairs := by
  rcases accounting pairs with ⟨oldWithinEq, newWithinEq, oldAcrossEq, newAcrossEq⟩
  constructor
  · rw [newWithinEq, oldWithinEq, ← Int.sub_sub, Int.sub_self, Int.zero_sub]
  · rw [newAcrossEq, oldAcrossEq, Int.add_assoc, Int.add_sub_cancel]

theorem totalInvariant (pairs : List WeightedPair) :
    newWithin pairs + newAcross pairs = oldWithin pairs + oldAcross pairs := by
  rcases accounting pairs with ⟨oldWithinEq, newWithinEq, oldAcrossEq, newAcrossEq⟩
  rw [newWithinEq, newAcrossEq, oldWithinEq, oldAcrossEq, Int.add_assoc, Int.add_assoc]

/-- This applies in particular when the original within sum is strictly negative. -/
theorem newWithinNegativeIff (pairs : List WeightedPair) :
    newWithin pairs < 0 ↔ oldWithin pairs < atom .moved pairs := by
  rcases accounting pairs with ⟨oldWithinEq, newWithinEq, _, _⟩
  rw [newWithinEq, oldWithinEq]
  constructor
  · intro negative
    simpa only [Int.zero_add] using Int.add_lt_add_right negative (atom .moved pairs)
  · intro smaller
    apply Int.lt_of_add_lt_add_right (b := atom .moved pairs) (c := 0)
    simpa only [Int.zero_add] using smaller

theorem newWithinZeroIff (pairs : List WeightedPair) :
    newWithin pairs = 0 ↔ oldWithin pairs = atom .moved pairs := by
  rcases accounting pairs with ⟨oldWithinEq, newWithinEq, _, _⟩
  rw [newWithinEq, oldWithinEq]
  constructor
  · intro zero
    rw [zero, Int.zero_add]
  · intro atBoundary
    apply Int.add_left_cancel (a := atom .moved pairs)
    rwa [Int.add_comm (atom .moved pairs), Int.add_zero]

theorem withinUnchangedIff (pairs : List WeightedPair) :
    newWithin pairs = oldWithin pairs ↔ atom .moved pairs = 0 := by
  rcases accounting pairs with ⟨oldWithinEq, newWithinEq, _, _⟩
  rw [newWithinEq, oldWithinEq]
  constructor
  · intro unchanged
    exact Int.add_left_cancel (unchanged.symm.trans (Int.add_zero _).symm)
  · intro zero
    rw [zero, Int.add_zero]

private def witness : List WeightedPair :=
  [(.inside, 1), (.moved, -4), (.sameCode, 5), (.codeChange, -1)]

theorem witnessValues :
    atom .moved witness = -4 ∧ oldWithin witness = -3 ∧ newWithin witness = 1 ∧
    oldAcross witness = 4 ∧ newAcross witness = 0 := by
  decide

/-- A deliberately wrong unchanged-within claim fails on the witness. -/
theorem witnessRejectsUnchangedWithin : newWithin witness ≠ oldWithin witness := by
  decide

#print axioms accounting
#print axioms signedShifts
#print axioms totalInvariant
#print axioms newWithinNegativeIff
#print axioms newWithinZeroIff
#print axioms withinUnchangedIff
#print axioms witnessValues
#print axioms witnessRejectsUnchangedWithin

end BoundaryRefinement
