# What do the two annual-bonus reform paths mean for taxpayers at different incomes?

The [existing model](../../../../CnLaw/Semantics/Economic/Taxation/IncomeTax.lean) proves that the separate-tax formula reverses net pay at six bonus thresholds, and that replacing its quick deduction with the annual schedule removes the reversals in the bonus-only calculation. Three questions remain: do reversals persist when taxpayers already choose the cheaper method? Do the two reform paths remove them for every combination of regular income, deductions and bonus? Who pays more or less under each path?

The calculation follows the [Individual Income Tax Law](../../../../corpus/income_tax_law.md#L187-L201)'s annual comprehensive-income schedule and the separate-bonus rule extended through 31 December 2027 by the [tax authorities' announcement](https://shanghai.chinatax.gov.cn/zcfw/zcfgk/grsds/202308/t468460.html). It compares [Paths A and B in the reform proposal](../../../amendment-proposals.md#L18-L25). Paths A and B are counterfactual proposals, not enacted rules. Amounts are computed in fen and displayed in yuan.

## 1. Three cases compared

Fix a resident individual's annual regular comprehensive income `r`, total deductions `d`, and annual one-off bonus `b` in the same tax year. `d` includes the basic deduction, special deductions, special additional deductions and other deductions allowed by law; eligibility for each component is outside this comparison. Let `F` be tax under the annual schedule and `U` tax under the current separate-bonus formula.

| Regime | Annual tax | Meaning |
|---|---|---|
| Status quo | `min(F(r+b-d), F(r-d)+U(b))` | Both methods are available; the taxpayer chooses the lower tax, with taxable income floored at zero |
| Path A | `F(r+b-d)` | Repeal separate taxation; consolidate all income |
| Path B | `min(F(r+b-d), F(r-d)+F(b))` | Keep separate taxation, but compute bonus tax independently under the annual schedule; election remains available |

## 2. Results for all inputs

The [Lean comparison module](../../../../CnLaw/Examples/BonusReformComparison.lean) establishes these results:

| Theorem | Result |
|---|---|
| `pathA_net_monotone`, `pathB_net_monotone` | For any fixed regular income and deductions, increasing the bonus from `b₁` to `b₂` (`b₁ ≤ b₂`) never lowers after-tax income under either path. **Both paths eliminate the bonus-triggered reversal.** |
| `annual_table_bonus_tax_le_separate` | For every nonnegative bonus, annual-schedule tax `F(b)` is no greater than the current separate tax `U(b)`. |
| `pathB_tax_le_statusQuo`, `statusQuo_tax_le_pathA` | For every `r, d, b`, Path B tax is no greater than the optimal status-quo tax, which is no greater than Path A tax. |
| `pathB_tax_le_pathA` | For every `r, d, b`, Path B tax is no greater than Path A tax. |
| `pathB_net_ge_statusQuo`, `pathA_net_le_statusQuo`, `pathB_net_ge_pathA` | In after-tax income: **Path B ≥ optimal status quo ≥ Path A**. Path B never raises tax pointwise relative to the status quo (ties allowed); Path A can only leave tax unchanged or raise it, never cut it. |

These are universal statements over the model inputs, not sample results. The tax ordering and dominance relations above do not establish which path is preferable as fiscal policy: Path B gives up more revenue, and its distributional merits must be weighed against expenditure and other objectives.

## 3. Optimal election does not remove every status-quo cliff

Fix regular income at CNY **1,000,000**, total deductions at CNY **60,000**, and raise the annual bonus by CNY 1 at each threshold. Net income falls at all six points even though each resident individual chooses the cheaper method. The six component theorems are `statusQuo_cliff_36k` through `statusQuo_cliff_960k`; `statusQuo_all_six_cliffs_after_election` collects them.

| Bonus from → to (CNY) | Net before (CNY) | Net after (CNY) | Decline (CNY) |
|---:|---:|---:|---:|
| 36,000 → 36,001 | 791,840.00 | 789,530.90 | 2,309.10 |
| 144,000 → 144,001 | 886,730.00 | 873,530.80 | 13,199.20 |
| 300,000 → 300,001 | 998,330.00 | 984,580.75 | 13,749.25 |
| 420,000 → 420,001 | 1,074,580.00 | 1,055,330.70 | 19,249.30 |
| 660,000 → 660,001 | 1,223,330.00 | 1,193,080.65 | 30,249.35 |
| 960,000 → 960,001 | 1,388,080.00 | 1,300,080.55 | 87,999.45 |

This does not say that every taxpayer loses at all six thresholds. The number and size of surviving reversals depend on income composition. In `statusQuo_300k_no_cliff_at_100k_income`, regular income is CNY **100,000**, deductions are CNY **60,000**, and the bonus increases from CNY **300,000** to **300,001**; consolidation is selected at both points and net income rises from CNY **346,920.00** to **346,920.75**, with no reversal. In `statusQuo_960k_choice_switch_still_cliffs`, regular income is CNY **500,000**, deductions are CNY **60,000**, and the bonus increases from CNY **960,000** to **960,001**. The status quo initially selects separate taxation, switches to consolidation after the extra one yuan, and still lowers net income from CNY **1,052,080.00** to **1,011,920.55**, a decline of **40,159.45**. Thus election does not save every taxpayer here, and transferring the standalone formula's CNY 87,999.45 loss to this taxpayer would overstate the loss.

## 4. Distributional differences between the paths

Annual tax payable for three concrete cases; the first two rows are also stated in `reform_tax_contrasts`.

| Regular income / total deductions / bonus (CNY) | Optimal status quo | Path A | Path B |
|---|---:|---:|---:|
| 500,000 / 60,000 / 36,000 | 80,160.00 | 89,880.00 (+9,720) | 80,160.00 (0) |
| 500,000 / 60,000 / 144,000 | 93,270.00 | 122,280.00 (+29,010) | 90,960.00 (−2,310) |
| 560,000 / 60,000 / 960,001 | 475,080.45 | 475,080.45 (0) | 347,160.45 (−127,920) |

For a fixed taxpayer in the same year, both paths remove the reversal caused by a higher bonus. Their incidence is different. Path A removes an election right and raises or preserves tax for every taxpayer in this model. Path B never increases tax and gives larger cuts to some high-income and high-bonus combinations. Which path better serves ability-to-pay, horizontal equity or fiscal constraints requires doctrinal, economic and distributional review beyond this comparison.

## 5. Scope and reproduction

The comparison covers annual tax on a resident individual's comprehensive income and annual one-off bonus within the existing model. It does not determine whether a bonus qualifies as an annual one-off bonus, whether the once-per-year condition is met, or whether the rule continues after 31 December 2027. Charitable-donation limits, foreign tax credits, local surcharges, withholding and reconciliation procedures, other income categories, employer contributions, behavioural responses and avoidance, and population or aggregate-revenue estimates are excluded. Paths A and B are mathematical specifications of proposals already described in the repository; they are not presented as enacted law or as a recommendation.

From the repository root:

```sh
lake build CnLaw.Examples.BonusReformComparison
python3 -m unittest scripts/tests/test_bonus_reform_comparison.py
```

Lean compilation and the full axiom audit check the symbolic conclusions. A Python regression independently derives both quick-deduction schedules from the repository's official rate table and recomputes the reported witness amounts, pointwise dominance and fixed-income monotonicity. The finite numerical check corroborates examples; the universal results rest on the Lean kernel proofs.
