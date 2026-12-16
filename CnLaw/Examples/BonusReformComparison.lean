import CnLaw.Semantics.Economic.Taxation.IncomeTax

/-!
# 年终奖修法路径的纳税人层面比较

沿用 `IncomeTax` 已有的综合所得年度税率表与全年一次性奖金单独计税表，
固定全年经常性收入、总扣除与奖金（均以分计），比较三种制度：

* 现行规则：在合并计税与单独计税中选择税额较低者；
* 路径 A：取消单独计税，一律并入综合所得；
* 路径 B：保留单独计税，但奖金改按年度税率表独立计算，仍可与合并计税择优。

这里只回答同一模型、同一组收入与扣除下的税额和税后收入关系；
不评价量能课税、财政收入、行为反应或其他扣除的联动，
也不把任何路径宣称为法学上应采纳的结论。
-/

namespace CnLaw.Examples.BonusReformComparison

open CnLaw.Semantics.IncomeTax

/-- 现行规则下，纳税人在合并计税与单独计税中择优后的应纳税额。 -/
def statusQuoTaxFen (regular deduction bonus : Nat) : Nat :=
  min (totalTaxCombinedFen regular deduction bonus)
    (totalTaxSeparateFen regular deduction bonus)

/-- 路径 A：取消单独计税后，全部综合所得的应纳税额。 -/
def pathATaxFen (regular deduction bonus : Nat) : Nat :=
  totalTaxCombinedFen regular deduction bonus

/-- 路径 B 的独立计税分支：经常性所得与奖金分别套用年度税率表。 -/
def annualSeparateTaxFen (regular deduction bonus : Nat) : Nat :=
  comprehensiveTaxQuickFen (regular - deduction) + comprehensiveTaxQuickFen bonus

/-- 路径 B：保留独立计税分支，并允许与合并计税择优（取低）。 -/
def pathBTaxFen (regular deduction bonus : Nat) : Nat :=
  min (totalTaxCombinedFen regular deduction bonus)
    (annualSeparateTaxFen regular deduction bonus)

/-- 同一组收入与扣除下，现行择优规则的税后收入。 -/
def statusQuoNetFen (regular deduction bonus : Nat) : Nat :=
  regular + bonus - statusQuoTaxFen regular deduction bonus

/-- 路径 A 的税后收入。 -/
def pathANetFen (regular deduction bonus : Nat) : Nat :=
  regular + bonus - pathATaxFen regular deduction bonus

/-- 路径 B 的税后收入。 -/
def pathBNetFen (regular deduction bonus : Nat) : Nat :=
  regular + bonus - pathBTaxFen regular deduction bonus

/-- 扣除为零下限后，综合所得净额随收入总额不减。 -/
private theorem net_after_income_monotone (deduction : Nat) {income₁ income₂ : Nat}
    (hle : income₁ ≤ income₂) :
    income₁ - comprehensiveTaxQuickFen (income₁ - deduction) ≤
      income₂ - comprehensiveTaxQuickFen (income₂ - deduction) := by
  by_cases h₁ : income₁ ≤ deduction
  · have hbase₁ : income₁ - deduction = 0 := Nat.sub_eq_zero_of_le h₁
    rw [hbase₁]
    have hzero : comprehensiveTaxQuickFen 0 = 0 := by decide
    rw [hzero, Nat.sub_zero]
    by_cases h₂ : income₂ ≤ deduction
    · have hbase₂ : income₂ - deduction = 0 := Nat.sub_eq_zero_of_le h₂
      rw [hbase₂, hzero, Nat.sub_zero]
      exact hle
    · have hformula : income₂ - comprehensiveTaxQuickFen (income₂ - deduction) =
          deduction + (income₂ - deduction - comprehensiveTaxQuickFen (income₂ - deduction)) := by
        have := comprehensiveTaxQuickFen_le (income₂ - deduction)
        omega
      rw [hformula]
      calc
        income₁ ≤ deduction := h₁
        _ ≤ deduction +
            (income₂ - deduction - comprehensiveTaxQuickFen (income₂ - deduction)) :=
          Nat.le_add_right deduction _
  · have htaxable : income₁ - deduction ≤ income₂ - deduction :=
      Nat.sub_le_sub_right hle deduction
    have hnet := comprehensive_net_monotone htaxable
    unfold comprehensiveNetFen at hnet
    have hformula₁ : income₁ - comprehensiveTaxQuickFen (income₁ - deduction) =
        deduction + (income₁ - deduction - comprehensiveTaxQuickFen (income₁ - deduction)) := by
      have := comprehensiveTaxQuickFen_le (income₁ - deduction)
      omega
    have hformula₂ : income₂ - comprehensiveTaxQuickFen (income₂ - deduction) =
        deduction + (income₂ - deduction - comprehensiveTaxQuickFen (income₂ - deduction)) := by
      have := comprehensiveTaxQuickFen_le (income₂ - deduction)
      omega
    rw [hformula₁, hformula₂]
    exact Nat.add_le_add_left hnet deduction

/-- 从收入总额减去两项税额后，再取两分支的较大净额。 -/
private theorem sub_min_eq_max_sub (income tax₁ tax₂ : Nat) :
    income - min tax₁ tax₂ = max (income - tax₁) (income - tax₂) := by
  omega

private theorem tax_le_regular (regular deduction : Nat) :
    comprehensiveTaxQuickFen (regular - deduction) ≤ regular := by
  have htax := comprehensiveTaxQuickFen_le (regular - deduction)
  have hdeduction : regular - deduction ≤ regular := Nat.sub_le regular deduction
  omega

/-- 路径 A：固定经常性收入与扣除，税后收入随奖金增加不减。 -/
theorem pathA_net_monotone (regular deduction : Nat) {bonus₁ bonus₂ : Nat}
    (hle : bonus₁ ≤ bonus₂) :
    pathANetFen regular deduction bonus₁ ≤ pathANetFen regular deduction bonus₂ := by
  unfold pathANetFen pathATaxFen totalTaxCombinedFen
  have hsum : regular + bonus₁ ≤ regular + bonus₂ := Nat.add_le_add_left hle regular
  exact net_after_income_monotone deduction hsum

/-- 路径 B 的“年度表独立计算”分支，其税后收入随奖金增加不减。 -/
private theorem annual_separate_net_monotone (regular deduction : Nat) {bonus₁ bonus₂ : Nat}
    (hle : bonus₁ ≤ bonus₂) :
    regular + bonus₁ - annualSeparateTaxFen regular deduction bonus₁ ≤
      regular + bonus₂ - annualSeparateTaxFen regular deduction bonus₂ := by
  unfold annualSeparateTaxFen
  have hnet := comprehensive_net_monotone hle
  unfold comprehensiveNetFen at hnet
  have hregular := tax_le_regular regular deduction
  have hbonus₁ := comprehensiveTaxQuickFen_le bonus₁
  have hbonus₂ := comprehensiveTaxQuickFen_le bonus₂
  have hformula₁ :
      regular + bonus₁ -
          (comprehensiveTaxQuickFen (regular - deduction) + comprehensiveTaxQuickFen bonus₁) =
        (regular - comprehensiveTaxQuickFen (regular - deduction)) +
          (bonus₁ - comprehensiveTaxQuickFen bonus₁) := by
    omega
  have hformula₂ :
      regular + bonus₂ -
          (comprehensiveTaxQuickFen (regular - deduction) + comprehensiveTaxQuickFen bonus₂) =
        (regular - comprehensiveTaxQuickFen (regular - deduction)) +
          (bonus₂ - comprehensiveTaxQuickFen bonus₂) := by
    omega
  rw [hformula₁, hformula₂]
  exact Nat.add_le_add_left hnet _

/-- 路径 B：两分支优化后，税后收入随奖金增加不减。 -/
theorem pathB_net_monotone (regular deduction : Nat) {bonus₁ bonus₂ : Nat}
    (hle : bonus₁ ≤ bonus₂) :
    pathBNetFen regular deduction bonus₁ ≤ pathBNetFen regular deduction bonus₂ := by
  unfold pathBNetFen pathBTaxFen totalTaxCombinedFen annualSeparateTaxFen
  rw [sub_min_eq_max_sub, sub_min_eq_max_sub]
  apply Nat.max_le.mpr
  constructor
  · exact Nat.le_trans (pathA_net_monotone regular deduction hle) (Nat.le_max_left _ _)
  · exact Nat.le_trans (annual_separate_net_monotone regular deduction hle) (Nat.le_max_right _ _)

/-- 年度表独立计税的税额，对任意奖金金额均不高于现行单月速算扣除表。 -/
theorem annual_table_bonus_tax_le_separate (bonus : Nat) :
    comprehensiveTaxQuickFen bonus ≤ bonusSeparateTaxFen bonus := by
  unfold comprehensiveTaxQuickFen bonusSeparateTaxFen
  repeat' first | split | omega

/-- 路径 B 对任意收入、扣除与奖金均不提高税额，至少可与现行择优规则持平。 -/
theorem pathB_tax_le_statusQuo (regular deduction bonus : Nat) :
    pathBTaxFen regular deduction bonus ≤ statusQuoTaxFen regular deduction bonus := by
  unfold pathBTaxFen statusQuoTaxFen totalTaxSeparateFen annualSeparateTaxFen
  have hbonus := annual_table_bonus_tax_le_separate bonus
  omega

/-- 路径 B 对任意收入、扣除与奖金均不高于路径 A 的税额。 -/
theorem pathB_tax_le_pathA (regular deduction bonus : Nat) :
    pathBTaxFen regular deduction bonus ≤ pathATaxFen regular deduction bonus :=
  Nat.min_le_left _ _

/-- 现行择优规则对任意收入、扣除与奖金均不高于路径 A 的税额。 -/
theorem statusQuo_tax_le_pathA (regular deduction bonus : Nat) :
    statusQuoTaxFen regular deduction bonus ≤ pathATaxFen regular deduction bonus :=
  Nat.min_le_left _ _

/-- 路径 B 的税后收入对任意收入、扣除与奖金均不低于现行择优规则。 -/
theorem pathB_net_ge_statusQuo (regular deduction bonus : Nat) :
    statusQuoNetFen regular deduction bonus ≤ pathBNetFen regular deduction bonus := by
  unfold statusQuoNetFen pathBNetFen
  have htax := pathB_tax_le_statusQuo regular deduction bonus
  omega

/-- 路径 A 的税后收入对任意收入、扣除与奖金均不高于现行择优规则。 -/
theorem pathA_net_le_statusQuo (regular deduction bonus : Nat) :
    pathANetFen regular deduction bonus ≤ statusQuoNetFen regular deduction bonus := by
  unfold pathANetFen statusQuoNetFen
  have htax := statusQuo_tax_le_pathA regular deduction bonus
  omega

/-- 路径 B 的税后收入对任意收入、扣除与奖金均不低于路径 A。 -/
theorem pathB_net_ge_pathA (regular deduction bonus : Nat) :
    pathANetFen regular deduction bonus ≤ pathBNetFen regular deduction bonus := by
  unfold pathANetFen pathBNetFen
  have htax := pathB_tax_le_pathA regular deduction bonus
  omega

/-!
以下六个见证固定全年经常性收入 1,000,000 元、总扣除 60,000 元，
只把奖金从各档门槛增加 1 元。即使每个居民个人都在现行规则下择优，
六处税后收入仍严格下降。金额单位为分。
-/

theorem statusQuo_cliff_36k :
    statusQuoNetFen 100_000_000 6_000_000 3_600_000 = 79_184_000 ∧
    statusQuoNetFen 100_000_000 6_000_000 3_600_100 = 78_953_090 ∧
    statusQuoNetFen 100_000_000 6_000_000 3_600_100 <
      statusQuoNetFen 100_000_000 6_000_000 3_600_000 := by decide

theorem statusQuo_cliff_144k :
    statusQuoNetFen 100_000_000 6_000_000 14_400_000 = 88_673_000 ∧
    statusQuoNetFen 100_000_000 6_000_000 14_400_100 = 87_353_080 ∧
    statusQuoNetFen 100_000_000 6_000_000 14_400_100 <
      statusQuoNetFen 100_000_000 6_000_000 14_400_000 := by decide

theorem statusQuo_cliff_300k :
    statusQuoNetFen 100_000_000 6_000_000 30_000_000 = 99_833_000 ∧
    statusQuoNetFen 100_000_000 6_000_000 30_000_100 = 98_458_075 ∧
    statusQuoNetFen 100_000_000 6_000_000 30_000_100 <
      statusQuoNetFen 100_000_000 6_000_000 30_000_000 := by decide

theorem statusQuo_cliff_420k :
    statusQuoNetFen 100_000_000 6_000_000 42_000_000 = 107_458_000 ∧
    statusQuoNetFen 100_000_000 6_000_000 42_000_100 = 105_533_070 ∧
    statusQuoNetFen 100_000_000 6_000_000 42_000_100 <
      statusQuoNetFen 100_000_000 6_000_000 42_000_000 := by decide

theorem statusQuo_cliff_660k :
    statusQuoNetFen 100_000_000 6_000_000 66_000_000 = 122_333_000 ∧
    statusQuoNetFen 100_000_000 6_000_000 66_000_100 = 119_308_065 ∧
    statusQuoNetFen 100_000_000 6_000_000 66_000_100 <
      statusQuoNetFen 100_000_000 6_000_000 66_000_000 := by decide

theorem statusQuo_cliff_960k :
    statusQuoNetFen 100_000_000 6_000_000 96_000_000 = 138_808_000 ∧
    statusQuoNetFen 100_000_000 6_000_000 96_000_100 = 130_008_055 ∧
    statusQuoNetFen 100_000_000 6_000_000 96_000_100 <
      statusQuoNetFen 100_000_000 6_000_000 96_000_000 := by decide

/-- 汇总：在固定收入与扣除下，现行规则即使择优，六处奖金门槛仍全部倒挂。 -/
theorem statusQuo_all_six_cliffs_after_election :
    statusQuoNetFen 100_000_000 6_000_000 3_600_100 <
      statusQuoNetFen 100_000_000 6_000_000 3_600_000 ∧
    statusQuoNetFen 100_000_000 6_000_000 14_400_100 <
      statusQuoNetFen 100_000_000 6_000_000 14_400_000 ∧
    statusQuoNetFen 100_000_000 6_000_000 30_000_100 <
      statusQuoNetFen 100_000_000 6_000_000 30_000_000 ∧
    statusQuoNetFen 100_000_000 6_000_000 42_000_100 <
      statusQuoNetFen 100_000_000 6_000_000 42_000_000 ∧
    statusQuoNetFen 100_000_000 6_000_000 66_000_100 <
      statusQuoNetFen 100_000_000 6_000_000 66_000_000 ∧
    statusQuoNetFen 100_000_000 6_000_000 96_000_100 <
      statusQuoNetFen 100_000_000 6_000_000 96_000_000 :=
  ⟨statusQuo_cliff_36k.2.2, statusQuo_cliff_144k.2.2, statusQuo_cliff_300k.2.2,
    statusQuo_cliff_420k.2.2, statusQuo_cliff_660k.2.2, statusQuo_cliff_960k.2.2⟩

/--
并非每个收入结构在每一档都受损。固定经常性收入 100,000 元、总扣除 60,000 元，
奖金 300,000 元增至 300,001 元时，两期现行规则都选合并计税，税后收入
反而从 346,920.00 元增至 346,920.75 元。
-/
theorem statusQuo_300k_no_cliff_at_100k_income :
    totalTaxCombinedFen 10_000_000 6_000_000 30_000_000 = 5_308_000 ∧
    totalTaxSeparateFen 10_000_000 6_000_000 30_000_000 = 6_007_000 ∧
    statusQuoTaxFen 10_000_000 6_000_000 30_000_000 = 5_308_000 ∧
    totalTaxCombinedFen 10_000_000 6_000_000 30_000_100 = 5_308_025 ∧
    totalTaxSeparateFen 10_000_000 6_000_000 30_000_100 = 7_382_025 ∧
    statusQuoTaxFen 10_000_000 6_000_000 30_000_100 = 5_308_025 ∧
    statusQuoNetFen 10_000_000 6_000_000 30_000_000 = 34_692_000 ∧
    statusQuoNetFen 10_000_000 6_000_000 30_000_100 = 34_692_075 ∧
    statusQuoNetFen 10_000_000 6_000_000 30_000_000 <
      statusQuoNetFen 10_000_000 6_000_000 30_000_100 := by decide

/--
换一组收入后，最后一处倒挂的幅度也会变。固定经常性收入 500,000 元、
总扣除 60,000 元、奖金 960,000 元时，现行规则选单独计税；奖金多 1 元后
改选合并计税，税后收入仍从 1,052,080.00 元降至 1,011,920.55 元。
-/
theorem statusQuo_960k_choice_switch_still_cliffs :
    totalTaxCombinedFen 50_000_000 6_000_000 96_000_000 = 44_808_000 ∧
    totalTaxSeparateFen 50_000_000 6_000_000 96_000_000 = 40_792_000 ∧
    statusQuoTaxFen 50_000_000 6_000_000 96_000_000 = 40_792_000 ∧
    totalTaxCombinedFen 50_000_000 6_000_000 96_000_100 = 44_808_045 ∧
    totalTaxSeparateFen 50_000_000 6_000_000 96_000_100 = 49_592_045 ∧
    statusQuoTaxFen 50_000_000 6_000_000 96_000_100 = 44_808_045 ∧
    statusQuoNetFen 50_000_000 6_000_000 96_000_000 = 105_208_000 ∧
    statusQuoNetFen 50_000_000 6_000_000 96_000_100 = 101_192_055 ∧
    statusQuoNetFen 50_000_000 6_000_000 96_000_100 <
      statusQuoNetFen 50_000_000 6_000_000 96_000_000 := by decide

/--
三种收入情形显示路径差异。前两组固定经常性收入 500,000 元、总扣除 60,000 元。
路径 A 在这两种情形均加税；路径 B 一种持平、一种减税。
第三组固定经常性收入 560,000 元、总扣除 60,000 元、奖金 960,001 元，
路径 B 比现行择优规则少缴 127,920 元。
-/
theorem reform_tax_contrasts :
    statusQuoTaxFen 50_000_000 6_000_000 3_600_000 = 8_016_000 ∧
    pathATaxFen 50_000_000 6_000_000 3_600_000 = 8_988_000 ∧
    pathBTaxFen 50_000_000 6_000_000 3_600_000 = 8_016_000 ∧
    statusQuoTaxFen 50_000_000 6_000_000 14_400_000 = 9_327_000 ∧
    pathATaxFen 50_000_000 6_000_000 14_400_000 = 12_228_000 ∧
    pathBTaxFen 50_000_000 6_000_000 14_400_000 = 9_096_000 ∧
    statusQuoTaxFen 56_000_000 6_000_000 96_000_100 = 47_508_045 ∧
    pathATaxFen 56_000_000 6_000_000 96_000_100 = 47_508_045 ∧
    pathBTaxFen 56_000_000 6_000_000 96_000_100 = 34_716_045 := by decide

end CnLaw.Examples.BonusReformComparison
