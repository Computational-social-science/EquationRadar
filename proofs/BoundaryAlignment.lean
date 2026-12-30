import Std

namespace BoundaryAlignment

-- A is true and B is false. Slots and left-edge indices are one-based.
def observed : List Bool :=
  [true, false, true, true, true, true, false, false, true, false, true, false, false]

def codes : List Nat := [3, 4, 1, 1, 1, 1, 4, 2, 2, 2, 2, 1, 2]

def code1Slots : List Nat := [3, 4, 5, 6, 12]
def code2Slots : List Nat := [8, 9, 10, 11, 13]

def orderedPairs (positions : List Nat) : List (Nat × Nat) :=
  positions.flatMap fun p => ((positions.filter (p < ·)).map (p, ·))

theorem mem_orderedPairs (positions : List Nat) (p q : Nat) :
    (p, q) ∈ orderedPairs positions ↔ p ∈ positions ∧ q ∈ positions ∧ p < q := by
  simp only [orderedPairs, List.mem_flatMap, List.mem_map, List.mem_filter,
    decide_eq_true_eq, Prod.mk.injEq, and_assoc]
  constructor
  · rintro ⟨p', hp, q', hq, before, rfl, rfl⟩
    exact ⟨hp, hq, before⟩
  · rintro ⟨hp, hq, before⟩
    exact ⟨p, hp, q, hq, before, rfl, rfl⟩

-- Choose the only B in code 1 and the two A's in code 2.
-- Codes 3 and 4 keep their unique word types, including the two debuts.
def order (onlyB : Nat) (twoAs : Nat × Nat) : List Bool :=
  (List.range' 1 codes.length).map fun slot =>
    match codes[slot - 1]?.getD 0 with
    | 1 => slot != onlyB
    | 2 => slot == twoAs.1 || slot == twoAs.2
    | 3 => true
    | _ => false

def orders : List (List Bool) :=
  code1Slots.flatMap fun onlyB => (orderedPairs code2Slots).map (order onlyB)

theorem mem_orders (words : List Bool) :
    words ∈ orders ↔
      ∃ b ∈ code1Slots, ∃ p ∈ code2Slots, ∃ q ∈ code2Slots, p < q ∧
        order b (p, q) = words := by
  constructor
  · intro member
    obtain ⟨b, hb, member⟩ := List.mem_flatMap.mp member
    obtain ⟨⟨p, q⟩, hpair, rfl⟩ := List.mem_map.mp member
    obtain ⟨hp, hq, before⟩ := (mem_orderedPairs code2Slots p q).mp hpair
    exact ⟨b, hb, p, hp, q, hq, before, rfl⟩
  · rintro ⟨b, hb, p, hp, q, hq, before, rfl⟩
    have pair := (mem_orderedPairs code2Slots p q).mpr ⟨hp, hq, before⟩
    exact List.mem_flatMap.mpr ⟨b, hb, List.mem_map.mpr ⟨(p, q), pair, rfl⟩⟩

def sameInventories (words : List Bool) : Bool :=
  (words.length == codes.length) && (words.take 2 == observed.take 2) &&
    (([1, 2, 3, 4] : List Nat).all fun code =>
    let inventory := fun (xs : List Bool) (word : Bool) =>
      (codes.zip xs).countP fun pair => pair.1 == code && pair.2 == word
    inventory words true == inventory observed true &&
    inventory words false == inventory observed false)

theorem m2_support :
    orders.length = 50 ∧ orders.Nodup ∧ observed ∈ orders ∧
    orders.all sameInventories = true := by
  decide

def edges : List Nat := List.range' 1 (codes.length - 1)

def adjacentMatch (words : List Bool) (edge : Nat) : Bool :=
  words[edge - 1]? == words[edge]?

def adjacentNumerators : List Nat :=
  edges.map fun edge => orders.countP (adjacentMatch · edge)

theorem adjacent_match_numerators :
    adjacentNumerators = [0, 10, 30, 30, 30, 10, 30, 20, 20, 20, 22, 22] := by
  decide

def run1Edges : List Nat := [3, 4, 5]
def run2Edges : List Nat := [8, 9, 10]

def equalCode (edge : Nat) : Bool :=
  codes[edge - 1]? == codes[edge]?

def mandatoryCrossings : List Nat := edges.filter fun edge => !equalCode edge

-- A tier increments exactly at these edges. Choose two breaks in run 1
-- and one break in run 2, independent of the six mandatory crossings.
def crossingsFor (p q r : Nat) : List Nat :=
  edges.filter fun e => mandatoryCrossings.contains e || e == p || e == q || e == r

def arrangements : List (List Nat) :=
  (orderedPairs run1Edges).flatMap fun (p, q) => run2Edges.map (crossingsFor p q)

theorem mem_arrangements (crossings : List Nat) :
    crossings ∈ arrangements ↔
      ∃ p ∈ run1Edges, ∃ q ∈ run1Edges, ∃ r ∈ run2Edges, p < q ∧
        crossingsFor p q r = crossings := by
  constructor
  · intro member
    obtain ⟨⟨p, q⟩, hpair, member⟩ := List.mem_flatMap.mp member
    obtain ⟨r, hr, rfl⟩ := List.mem_map.mp member
    obtain ⟨hp, hq, before⟩ := (mem_orderedPairs run1Edges p q).mp hpair
    exact ⟨p, hp, q, hq, r, hr, before, rfl⟩
  · rintro ⟨p, hp, q, hq, r, hr, before, rfl⟩
    have pair := (mem_orderedPairs run1Edges p q).mpr ⟨hp, hq, before⟩
    exact List.mem_flatMap.mpr ⟨(p, q), pair, List.mem_map.mpr ⟨r, hr, rfl⟩⟩

theorem nine_arrangements :
    arrangements.length = 9 ∧ arrangements.Nodup ∧
      mandatoryCrossings = [1, 2, 6, 7, 11, 12] := by
  decide

-- Residuals are observed minus expected adjacent matches, scaled by 50.
def scaledResiduals (numerators : List Nat) : List Int :=
  edges.map fun edge =>
    (if adjacentMatch observed edge then (50 : Int) else 0) -
      (numerators[edge - 1]?.getD 0 : Int)

def edgeSum (residuals : List Int) (selected : List Nat) : Int :=
  (selected.map fun edge => residuals[edge - 1]?.getD 0).sum

-- In order: within tiers, across with equal code, across with different code.
def excess (residuals : List Int) (crossings : List Nat) : Int × Int × Int :=
  (edgeSum residuals (edges.filter fun e => !crossings.contains e),
    edgeSum residuals (crossings.filter equalCode),
    edgeSum residuals (crossings.filter fun e => !equalCode e))

theorem excess_in_every_arrangement :
    arrangements.map (excess (scaledResiduals adjacentNumerators)) =
      List.replicate 9 (-20, 20, 6) := by
  rw [adjacent_match_numerators]
  decide

-- Equal-code crossing opportunities, all crossing opportunities, equal-code
-- crossing excess and total crossing excess, in that order.
def crossingSummary (residuals : List Int) (crossings : List Nat) : Nat × Nat × Int × Int :=
  let sameCode := crossings.filter equalCode
  (sameCode.length, crossings.length, edgeSum residuals sameCode, edgeSum residuals crossings)

theorem share_in_every_arrangement :
    arrangements.map (crossingSummary (scaledResiduals adjacentNumerators)) =
      List.replicate 9 (3, 9, 20, 26) := by
  rw [adjacent_match_numerators]
  decide

def runResiduals (residuals : List Int) (run : List Nat) : List Int :=
  run.map fun edge => residuals[edge - 1]?.getD 0

-- The numerator of each residual minus its run mean. Each run has three edges.
def centeredNumerators (residuals : List Int) : List Int :=
  residuals.map fun x => (residuals.length : Int) * x - residuals.sum

theorem zero_contrast_within_each_run :
    let first := runResiduals (scaledResiduals adjacentNumerators) run1Edges
    let second := runResiduals (scaledResiduals adjacentNumerators) run2Edges
    first = [20, 20, 20] ∧ second = [-20, -20, -20] ∧
      centeredNumerators first = [0, 0, 0] ∧
      centeredNumerators second = [0, 0, 0] := by
  rw [adjacent_match_numerators]
  decide

#print axioms mem_orders
#print axioms m2_support
#print axioms adjacent_match_numerators
#print axioms mem_arrangements
#print axioms nine_arrangements
#print axioms excess_in_every_arrangement
#print axioms share_in_every_arrangement
#print axioms zero_contrast_within_each_run

end BoundaryAlignment
