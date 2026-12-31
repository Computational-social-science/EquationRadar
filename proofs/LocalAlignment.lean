import Std

namespace EquationRadar.LocalAlignment

/-- A run supplies its internal adjacent pairs. A shift changes only the
labels attached to these slots. The pair list has no wraparound edge. -/
def adjacentPairs (words : List α) : List (α × α) :=
  words.zip (words.drop 1)

theorem adjacentPairs_length (words : List α) :
    (adjacentPairs words).length = words.length - 1 := by
  simp [adjacentPairs, Nat.min_eq_right (Nat.sub_le ..)]

theorem adjacentPairs_get (words : List α) (i : Nat) (hi : i < (adjacentPairs words).length) :
    (adjacentPairs words)[i] =
      (words[i]'(by rw [adjacentPairs_length] at hi; omega),
       words[i + 1]'(by rw [adjacentPairs_length] at hi; omega)) := by
  simp [adjacentPairs, List.getElem_zip]

private theorem add_sub_shift (i j : Fin n) : i + j - j = i := by
  apply Fin.ext
  rw [Fin.val_sub, Fin.val_add, Nat.add_mod_mod]
  have hj := j.isLt
  have grouped : (n - j.val) + (i.val + j.val) = i.val + n := by omega
  rw [grouped, Nat.add_mod_right, Nat.mod_eq_of_lt i.isLt]

private theorem sub_add_shift (i j : Fin n) : i - j + j = i := by
  apply Fin.ext
  rw [Fin.val_add, Fin.val_sub, Nat.mod_add_mod]
  have hj := j.isLt
  have grouped : ((n - j.val) + i.val) + j.val = i.val + n := by omega
  rw [grouped, Nat.add_mod_right, Nat.mod_eq_of_lt i.isLt]

private theorem nodup_ofFn_of_injective {f : Fin n → α}
    (injective : ∀ ⦃i j⦄, f i = f j → i = j) : (List.ofFn f).Nodup := by
  rw [List.nodup_iff_eq_of_getElem_eq]
  intro i j hi hj h
  simp only [List.getElem_ofFn] at h
  exact congrArg Fin.val (injective h)

/-- At each edge, enumerating shifts 0 through n-1 visits every label
position once, including when different positions carry equal labels. -/
theorem shift_indices_perm (edge : Fin n) :
    (List.ofFn fun shift : Fin n => shift + edge).Perm (List.finRange n) := by
  have injective : ∀ ⦃i j : Fin n⦄, i + edge = j + edge → i = j := by
    intro i j h
    simpa only [add_sub_shift] using congrArg (fun x : Fin n => x - edge) h
  apply (List.perm_ext_iff_of_nodup
    (nodup_ofFn_of_injective injective)
    (nodup_ofFn_of_injective (f := fun i : Fin n => i) fun {_ _} h => h)).2
  intro i
  constructor
  · intro _
    exact List.mem_finRange i
  · intro _
    exact List.mem_ofFn.mpr ⟨i - edge, sub_add_shift i edge⟩

private theorem sum_perm {xs ys : List Rat} (h : xs.Perm ys) : xs.sum = ys.sum := by
  induction h with
  | nil => rfl
  | cons _ _ ih => simp only [List.sum_cons, ih]
  | swap _ _ _ => simp only [List.sum_cons, ← Rat.add_assoc, Rat.add_comm]
  | trans _ _ ih₁ ih₂ => exact ih₁.trans ih₂

private theorem sum_add (xs : List α) (f g : α → Rat) :
    (xs.map (fun i => f i + g i)).sum = (xs.map f).sum + (xs.map g).sum := by
  induction xs with
  | nil => simp only [List.map_nil, List.sum_nil, Rat.zero_add]
  | cons i xs ih =>
    simp only [List.map_cons, List.sum_cons, ih]
    ac_rfl

private theorem sum_mul (xs : List α) (f : α → Rat) (c : Rat) :
    (xs.map (fun i => f i * c)).sum = (xs.map f).sum * c := by
  induction xs with
  | nil => simp
  | cons i xs ih => simp only [List.map_cons, List.sum_cons, ih, Rat.add_mul]

private theorem sum_swap (xs : List α) (ys : List β) (f : α → β → Rat) :
    (xs.map (fun i => (ys.map (f i)).sum)).sum =
      (ys.map (fun j => (xs.map (fun i => f i j)).sum)).sum := by
  induction xs with
  | nil =>
    simp only [List.map_nil, List.sum_nil]
    induction ys with
    | nil => rfl
    | cons j ys ih =>
      exact (Rat.zero_add 0).symm.trans (congrArg (fun x : Rat => 0 + x) ih)
  | cons i xs ih =>
    simp only [List.map_cons, List.sum_cons]
    rw [ih, sum_add]

def edgeSum (f : Fin n → Rat) : Rat :=
  ((List.finRange n).map f).sum

def indicator (b : Bool) : Rat := if b then 1 else 0

def boundaryCount (b : Fin n → Bool) : Rat :=
  edgeSum fun i => indicator (b i)

private theorem sum_indicators_eq_count (xs : List α) (b : α → Bool) :
    (xs.map (fun i => indicator (b i))).sum = (xs.countP b : Rat) := by
  induction xs with
  | nil => rfl
  | cons i xs ih =>
    simp only [List.map_cons, List.sum_cons, List.countP_cons, Rat.natCast_add, ih]
    cases b i <;> simp [indicator, Rat.add_comm]

theorem boundaryCount_eq_count (b : Fin n → Bool) :
    boundaryCount b = ((List.finRange n).countP b : Rat) :=
  sum_indicators_eq_count (List.finRange n) b

theorem nonboundary_count (b : Fin n → Bool) :
    ((List.finRange n).countP (fun i => !(b i)) : Rat) = (n : Rat) - boundaryCount b := by
  have h := List.length_eq_countP_add_countP b (l := List.finRange n)
  have sizes := congrArg (fun k : Nat => (k : Rat)) h
  rw [List.length_finRange, Rat.natCast_add] at sizes
  rw [boundaryCount_eq_count]
  grind

def shiftScore (b : Fin n → Bool) (e : Fin n → Rat) (shift : Fin n) : Rat :=
  edgeSum fun i => indicator (b (shift + i)) * e i

def observedScore (b : Fin n → Bool) (e : Fin n → Rat) : Rat :=
  edgeSum fun i => indicator (b i) * e i

def centeredScore (b : Fin n → Bool) (e : Fin n → Rat) : Rat :=
  edgeSum fun i => (indicator (b i) - boundaryCount b / (n : Rat)) * e i

private theorem shift_label_sum (b : Fin n → Bool) (i : Fin n) :
    edgeSum (fun shift => indicator (b (shift + i))) = boundaryCount b := by
  have h := sum_perm ((shift_indices_perm i).map (fun j => indicator (b j)))
  simpa only [edgeSum, boundaryCount, List.finRange, List.map_ofFn, Function.comp_def] using h

/-- The mean uses all n offsets, including zero. Residuals stay at their
original pair slots during every shift. -/
theorem mean_shift_score (b : Fin n → Bool) (e : Fin n → Rat) :
    edgeSum (shiftScore b e) / (n : Rat) = boundaryCount b / (n : Rat) * edgeSum e := by
  have total : edgeSum (shiftScore b e) = edgeSum e * boundaryCount b := by
    unfold shiftScore edgeSum
    rw [sum_swap]
    simp only [sum_mul]
    change ((List.finRange n).map fun i =>
      edgeSum (fun shift => indicator (b (shift + i))) * e i).sum = _
    simp only [shift_label_sum]
    simpa only [Rat.mul_comm (boundaryCount b) (e _)] using
      sum_mul (List.finRange n) e (boundaryCount b)
  rw [total]
  rw [Rat.div_def, Rat.div_def, Rat.mul_assoc, Rat.mul_comm (edgeSum e)]

private theorem centered_expansion (b : Fin n → Bool) (e : Fin n → Rat) :
    centeredScore b e = observedScore b e - boundaryCount b / (n : Rat) * edgeSum e := by
  let c := boundaryCount b / (n : Rat)
  change edgeSum (fun i => (indicator (b i) - c) * e i) = _
  unfold edgeSum observedScore
  simp only [Rat.sub_eq_add_neg, Rat.add_mul, sum_add]
  have pull : ((List.finRange n).map fun i => (-c) * e i).sum =
      -c * ((List.finRange n).map e).sum := by
    simpa only [Rat.mul_comm (-c) _] using sum_mul (List.finRange n) e (-c)
  rw [pull]
  simp only [Rat.neg_mul]
  rfl

/-- For n actual adjacent pairs, the observed score minus the average
over all circular shifts of the boundary labels is the centered sum.
The positive run size makes the denominator an ordinary mean. -/
theorem observed_sub_mean_shift_eq_centered (_hn : 0 < n) (b : Fin n → Bool)
    (e : Fin n → Rat) :
    observedScore b e - edgeSum (shiftScore b e) / (n : Rat) = centeredScore b e := by
  rw [mean_shift_score, centered_expansion]

def nonboundaryScore (b : Fin n → Bool) (e : Fin n → Rat) : Rat :=
  edgeSum fun i => indicator (!(b i)) * e i

private theorem score_partition (b : Fin n → Bool) (e : Fin n → Rat) :
    observedScore b e + nonboundaryScore b e = edgeSum e := by
  unfold observedScore nonboundaryScore edgeSum
  rw [← sum_add]
  congr 1
  apply List.map_congr_left
  intro i _
  cases b i <;> simp [indicator, Rat.zero_add, Rat.add_zero]

private theorem means_algebra (N B S T : Rat) (hN : N ≠ 0) (hB : B ≠ 0)
    (hC : N - B ≠ 0) :
    S - B / N * (S + T) = B * (N - B) / N * (S / B - T / (N - B)) := by
  have hb := Rat.div_mul_cancel (a := S) hB
  have hc := Rat.div_mul_cancel (a := T) hC
  simp only [Rat.div_def] at hb hc ⊢
  -- Clearing the remaining denominator requires the positive run size.
  have hn := Rat.inv_mul_cancel N hN
  grind

/-- With both strata present, the same contrast is the difference of their
means, scaled by the product of their sizes divided by the run size. -/
theorem centered_eq_scaled_mean_difference (b : Fin n → Bool) (e : Fin n → Rat)
    (both : 0 < boundaryCount b ∧ boundaryCount b < (n : Rat)) :
    centeredScore b e =
      boundaryCount b * ((n : Rat) - boundaryCount b) / (n : Rat) *
        (observedScore b e / boundaryCount b -
          nonboundaryScore b e / ((n : Rat) - boundaryCount b)) := by
  rw [centered_expansion, ← score_partition b e]
  have runPositive : 0 < (n : Rat) := by grind
  exact means_algebra _ _ _ _ (Rat.ne_of_gt runPositive) (Rat.ne_of_gt both.1)
    (Rat.ne_of_gt ((Rat.lt_iff_sub_pos _ _).mp both.2))

private def exampleBoundary (i : Fin 3) : Bool := i.val == 0
private def exampleResidual (i : Fin 3) : Rat :=
  if i.val == 0 then -1 / 2 else if i.val == 1 then 1 / 4 else 1 / 2

theorem negative_witness :
    observedScore exampleBoundary exampleResidual -
      edgeSum (shiftScore exampleBoundary exampleResidual) / (3 : Rat) = -7 / 12 ∧
    centeredScore exampleBoundary exampleResidual = -7 / 12 := by
  decide +kernel

#print axioms adjacentPairs_get
#print axioms boundaryCount_eq_count
#print axioms nonboundary_count
#print axioms shift_indices_perm
#print axioms observed_sub_mean_shift_eq_centered
#print axioms centered_eq_scaled_mean_difference
#print axioms negative_witness

end EquationRadar.LocalAlignment
