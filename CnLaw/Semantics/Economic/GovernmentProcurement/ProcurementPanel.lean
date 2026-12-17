import Lean

/-!
Numerical seat checks for ordinary competitive negotiation and inquiry panels.
Government Procurement Law (2014 amendment), Arts. 38(1) and 40(1), and
Ministry of Finance Order No. 74, Arts. 3 and 7. The caller verifies the
applicable version, procurement method, threshold, and the roster's roles.
-/

namespace CnLaw.Semantics.ProcurementPanel

inductive ProjectKind where
  | goods
  | services
  | works
  deriving Repr, DecidableEq

/-- Order No. 74, Art. 3: inquiry is limited to goods. -/
inductive PanelKind where
  | negotiation (project : ProjectKind)
  | inquiryForGoods
  deriving Repr, DecidableEq

inductive Scope where
  | pending
  | outside
  /-- The method is confirmed under the ordinary rules, including any required approval. -/
  | confirmed (panel : PanelKind)
  deriving Repr, DecidableEq

/-- Checked against the open tender amount threshold for goods and services,
or the tender scale threshold for government procurement works. -/
inductive Threshold where
  | below
  | reached
  deriving Repr, DecidableEq

def minimumSeats : Threshold → Nat
  | .below => 3
  | .reached => 5

/-- Role counts for the same roster, verified and deduplicated before entry. -/
structure Counts where
  total : Nat
  experts : Nat
  purchaserRepresentatives : Nat
  deriving Repr, DecidableEq

/-- The modeled composition has at least one purchaser representative and
its two disjoint role counts account for every seat. -/
def Counts.Valid (counts : Counts) : Prop :=
  0 < counts.purchaserRepresentatives ∧
    counts.experts + counts.purchaserRepresentatives = counts.total

instance (counts : Counts) : Decidable counts.Valid := by
  unfold Counts.Valid
  infer_instance

/-- Ceiling of two thirds of the total, computed exactly on natural numbers. -/
def minimumExperts (total : Nat) : Nat := (2 * total + 2) / 3

theorem expert_ratio_iff (total experts : Nat) :
    minimumExperts total ≤ experts ↔ 2 * total ≤ 3 * experts := by
  unfold minimumExperts
  omega

theorem expert_ratio_boundary (total : Nat) (positive : 0 < total) :
    0 < minimumExperts total ∧
      3 * (minimumExperts total - 1) < 2 * total ∧
      2 * total ≤ 3 * minimumExperts total := by
  unfold minimumExperts
  omega

theorem minimum_experts_leaves_representative_seat (total : Nat) (enough : 3 ≤ total) :
    minimumExperts total + 1 ≤ total := by
  unfold minimumExperts
  omega

structure SeatChecks where
  meetsMinimum : Bool
  odd : Bool
  meetsExpertRatio : Bool
  deriving Repr, DecidableEq

/-- Whether all three numerical tests pass. -/
def SeatChecks.passes (checks : SeatChecks) : Bool :=
  checks.meetsMinimum && checks.odd && checks.meetsExpertRatio

inductive Assessment where
  | pendingScope
  | outsideScope
  | pendingCounts
  | invalidCounts
  | pendingThreshold
  | checked (checks : SeatChecks)
  deriving Repr, DecidableEq

/-- A missing threshold determination is distinct from a below-threshold determination.
The same numerical rule applies once either type of panel has been confirmed. -/
def assess (scope : Scope) (threshold : Option Threshold) (counts : Option Counts) : Assessment :=
  match scope, counts with
  | .pending, _ => .pendingScope
  | .outside, _ => .outsideScope
  | .confirmed _, none => .pendingCounts
  | .confirmed _, some counts =>
    if counts.Valid then
      match threshold with
      | none => .pendingThreshold
      | some tier => .checked
          ⟨decide (minimumSeats tier ≤ counts.total), decide (counts.total % 2 = 1),
            decide (minimumExperts counts.total ≤ counts.experts)⟩
    else .invalidCounts

theorem pending_scope (threshold : Option Threshold) (counts : Option Counts) :
    assess .pending threshold counts = .pendingScope := rfl

theorem outside_scope (threshold : Option Threshold) (counts : Option Counts) :
    assess .outside threshold counts = .outsideScope := rfl

theorem missing_counts (panel : PanelKind) (threshold : Option Threshold) :
    assess (.confirmed panel) threshold none = .pendingCounts := rfl

theorem invalid_counts_iff (panel : PanelKind) (threshold : Option Threshold) (c : Counts) :
    assess (.confirmed panel) threshold (some c) = .invalidCounts ↔
      c.purchaserRepresentatives = 0 ∨ c.experts + c.purchaserRepresentatives ≠ c.total := by
  by_cases h : c.Valid
  · have positive := h.1
    have sum := h.2
    cases threshold <;> simp [assess, h, Nat.ne_of_gt positive, sum]
  · have invalid : c.purchaserRepresentatives = 0 ∨
        c.experts + c.purchaserRepresentatives ≠ c.total := by
      unfold Counts.Valid at h
      omega
    simp [assess, h, invalid]

theorem pending_threshold_iff (panel : PanelKind) (threshold : Option Threshold) (c : Counts) :
    assess (.confirmed panel) threshold (some c) = .pendingThreshold ↔
      c.Valid ∧ threshold = none := by
  cases threshold <;> by_cases h : c.Valid <;> simp [assess, h]

private theorem decide_eq_flag (p : Prop) [Decidable p] (flag : Bool) :
    decide p = flag ↔ (flag = true ↔ p) := by
  cases flag <;> simp

theorem checked_iff (panel : PanelKind) (tier : Threshold) (c : Counts) (checks : SeatChecks) :
    assess (.confirmed panel) (some tier) (some c) = .checked checks ↔
      (c.Valid ∧
        (checks.meetsMinimum = true ↔ minimumSeats tier ≤ c.total) ∧
        (checks.odd = true ↔ c.total % 2 = 1) ∧
        (checks.meetsExpertRatio = true ↔ 2 * c.total ≤ 3 * c.experts)) := by
  by_cases h : c.Valid
  · cases checks
    simp [assess, h, decide_eq_flag, expert_ratio_iff]
  · simp [assess, h]

theorem passes_iff (panel : PanelKind) (tier : Threshold) (c : Counts) :
    (∃ checks, assess (.confirmed panel) (some tier) (some c) = .checked checks ∧
      checks.passes = true) ↔
      c.Valid ∧ minimumSeats tier ≤ c.total ∧ c.total % 2 = 1 ∧
        2 * c.total ≤ 3 * c.experts := by
  constructor
  · rintro ⟨checks, result, passes⟩
    have ⟨valid, size, parity, ratio⟩ := (checked_iff panel tier c checks).1 result
    simpa [SeatChecks.passes, size, parity, ratio, and_assoc] using And.intro valid passes
  · rintro ⟨valid, size, parity, ratio⟩
    refine ⟨⟨true, true, true⟩, (checked_iff panel tier c _).2 ?_, rfl⟩
    simp [valid, size, parity, ratio]

theorem same_numerical_rule (first second : PanelKind) (threshold : Option Threshold)
    (counts : Option Counts) :
    assess (.confirmed first) threshold counts = assess (.confirmed second) threshold counts := by
  cases counts <;> rfl

theorem goods_examples :
    assess (.confirmed (.negotiation .goods)) (some .below) (some ⟨3, 2, 1⟩) =
      .checked ⟨true, true, true⟩ ∧
    assess (.confirmed (.negotiation .goods)) (some .reached) (some ⟨3, 2, 1⟩) =
      .checked ⟨false, true, true⟩ ∧
    assess (.confirmed .inquiryForGoods) (some .reached) (some ⟨5, 3, 2⟩) =
      .checked ⟨true, true, false⟩ ∧
    assess (.confirmed .inquiryForGoods) (some .reached) (some ⟨5, 4, 1⟩) =
      .checked ⟨true, true, true⟩ ∧
    assess (.confirmed .inquiryForGoods) (some .reached) (some ⟨6, 4, 2⟩) =
      .checked ⟨true, false, true⟩ := by decide

end CnLaw.Semantics.ProcurementPanel
