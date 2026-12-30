import Std

namespace EquationRadar.ProfileAlignment

-- A is true and B is false. Mask entries refer to the three internal edges.
def u : List Bool := [true, true, true, false]
def v : List Bool := [true, false, true, false]
def firstMask : List Bool := [true, false, true]
def secondMask : List Bool := [true, false, false]

abbrev Pair := Bool × Bool

def pairs (words : List Bool) : List Pair :=
  words.zip (words.drop 1)

def sameWord (pair : Pair) : Bool := pair.1 == pair.2

def tagged (first second : List Bool) : List (Bool × Pair) :=
  firstMask.zip (pairs first) ++ secondMask.zip (pairs second)

def markedPairs (mask words : List Bool) : List Pair :=
  ((mask.zip (pairs words)).filter Prod.fst).map Prod.snd

/-- Both orders have five A's, three B's, two repeats and one marked repeat. -/
theorem pooled_counts (swapped : Bool) :
    let first := if swapped then v else u
    let second := if swapped then u else v
    let words := first ++ second
    words.count true = 5 ∧ words.count false = 3 ∧
      (tagged first second).countP (fun edge => sameWord edge.2) = 2 ∧
      (tagged first second).countP (fun edge => edge.1 && sameWord edge.2) = 1 := by
  cases swapped <;> decide

/-- Both orders have the same multiplicity for each ordered pair and mask value. -/
theorem tagged_pair_counts (marked left right : Bool) :
    (tagged u v).count (marked, (left, right)) =
      (tagged v u).count (marked, (left, right)) := by
  cases marked <;> cases left <;> cases right <;> decide

/-- Fixed endpoints preserve both outside edges for arbitrary neighboring words. -/
theorem outside_edges (before after : Bool) :
    [(some before, u.head?), (u.getLast?, some after)] =
      [(some before, v.head?), (v.getLast?, some after)] := by
  rfl

def repeatIndicator (pair : Pair) : Rat := if sameWord pair then 1 else 0

def errorSum (edges : List Pair) (p : Rat) : Rat :=
  (edges.map (fun pair => repeatIndicator pair - p)).sum

def centred (mask words : List Bool) (p : Rat) : Rat :=
  let marked := markedPairs mask words
  errorSum marked p - (marked.length : Rat) / 3 * errorSum (pairs words) p

private theorem error_sum (edges : List Pair) (p : Rat) :
    errorSum edges p = (edges.map repeatIndicator).sum - (edges.length : Rat) * p := by
  induction edges with
  | nil => simp [errorSum, Rat.sub_eq_add_neg, Rat.zero_add]
  | cons pair rest ih =>
    simp only [errorSum, List.map_cons, List.sum_cons, List.length_cons] at *
    rw [ih]
    have castOne : ((1 : Nat) : Rat) = 1 := rfl
    simp only [Rat.natCast_add, castOne, Rat.add_mul, Rat.one_mul,
      Rat.sub_eq_add_neg, Rat.neg_add]
    ac_rfl

private theorem centred_indicators (mask words : List Bool) (p : Rat)
    (threeEdges : (pairs words).length = 3) :
    centred mask words p =
      ((markedPairs mask words).map repeatIndicator).sum -
        ((markedPairs mask words).length : Rat) / 3 *
          ((pairs words).map repeatIndicator).sum := by
  let m : Rat := (markedPairs mask words).length
  let a := ((markedPairs mask words).map repeatIndicator).sum
  let b := ((pairs words).map repeatIndicator).sum
  rw [centred, error_sum, error_sum, threeEdges]
  change (a - m * p) - m / 3 * (b - 3 * p) = a - m / 3 * b
  have cancel : m / 3 * (3 * p) = m * p := by
    rw [← Rat.mul_assoc, Rat.div_mul_cancel (by decide : (3 : Rat) ≠ 0)]
  simp only [Rat.sub_eq_add_neg, Rat.mul_add, Rat.mul_neg, Rat.neg_add, Rat.neg_neg, cancel]
  rw [Rat.add_assoc, Rat.add_left_comm (-(m * p)), Rat.neg_add_cancel, Rat.add_zero]

/-- The orders have opposite centred sums, even with separate constant baselines. -/
theorem opposite_centred_sums (pFirst pSecond : Rat) :
    centred firstMask u pFirst + centred secondMask v pSecond = -(1 / 3 : Rat) ∧
    centred firstMask v pFirst + centred secondMask u pSecond = (1 / 3 : Rat) := by
  rw [centred_indicators firstMask u pFirst rfl, centred_indicators secondMask v pSecond rfl,
    centred_indicators firstMask v pFirst rfl, centred_indicators secondMask u pSecond rfl]
  decide +kernel

#print axioms pooled_counts
#print axioms tagged_pair_counts
#print axioms outside_edges
#print axioms opposite_centred_sums

end EquationRadar.ProfileAlignment
