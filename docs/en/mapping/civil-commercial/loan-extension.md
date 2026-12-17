---

## Early repayment and loan extension (Civil Code Arts. 677–678)

### 1. Normative sources

- Civil Code of the People's Republic of China, adopted
  2020-05-28, effective 2021-01-01, Arts. 543, 675, 677,
  678 and 680.
  [Official SPC text](https://www.court.gov.cn/zixun/xiangqing/233181.html).
- SPC Provisions on Several Issues Concerning the Application
  of Law in the Trial of Private Lending Cases, second revision,
  promulgated 2020-12-29, effective 2021-01-01,
  Arts. 1, 24, 25, 30 and 31.
  [Official CICC text](https://cicc.court.gov.cn/html/1/380/385/12844.html).

Sources checked on 2026-12-13.

Article 677 establishes actual-period interest calculation for
early repayment, subject to a different agreement.
Article 678 provides for an extension application before expiry
of the repayment term and the lender's consent.
Article 30 of the private-lending interpretation separately
addresses permission to repay early and a claim for interest
calculated over the actual borrowing period.

The corresponding provision was Article 31 in the August 2020
first revision. This module uses Article 30 of the second revision.

### 2. Scope and interface

Lean module:
`CnLaw.Semantics.CivilCommercial.Contracts.LoanExtension`

Namespace:
`CnLaw.Semantics.LoanExtension`

The module assumes an independently established effective
loan relationship. Formation, validity, the legal effect of
payment and allocation to principal are not reassessed here.

The existing `LoanRepaymentTerm` module resolves repayment
terms under Civil Code Arts. 675 and 510.
This module accepts its externally established last included
performance day, or another independently established effective
due date. It does not modify that module or duplicate term
resolution. No due date is invented for an unresolved term.

Dates are natural-number ordinals; zero is a valid origin.
The last included performance day must not be equated
automatically with the time after expiry.

For an event occurring on the due day, an externally established
finding concerning the actual cutoff is required. Missing
same-day timing evidence remains unresolved.

An agreement restricting early repayment and an agreement
governing interest calculation are separate inputs.
Neither is inferred from the other.

`InterestBasis.actualPeriod` identifies the applicable period.
It neither establishes a positive interest obligation nor
determines a legally recoverable rate or amount.

`ExtensionResult.canExtend` identifies the modeled
timely-application and lender-consent route under Art. 678.
It does not itself generate a replacement due date,
extinguish the debt or waive liability for delayed repayment.

### 3. Article 677: early repayment and interest basis

All theorem names below belong to
`CnLaw.Semantics.LoanExtension`.

| Theorem | Normative meaning |
| --- | --- |
| `art677_actual_period` | Valid chronology, early repayment and established absence of a different agreement select the actual borrowing interval. |
| `art677_other_agreement` | With other facts unchanged, a different agreement selects agreement review; removing it restores the actual-period basis. |
| `art677_after_due` | Repayment after the due day falls outside the early-repayment route. |
| `art677_due_day` | An established non-early repayment on the due day is outside the route; missing same-day evidence remains unresolved. |
| `art677_missing_agreement` | Missing evidence concerning a different interest agreement is not established absence. |
| `art677_missing_dates` | Missing repayment-date information cannot establish a definite interest period. |
| `art677_conflicting_dates` | Payment or maturity before the borrowing start is classified as a factual conflict. |

### 4. Integer-fen monetary projection

The following theorems verify an optional scenario with an
externally established constant daily interest amount and
whole-day counting. They do not prescribe a universal
statutory calculation method.

| Theorem | Verification |
| --- | --- |
| `actual_period_fen` | A valid interval and a nonnegative daily amount yield exact multiplication of whole days by the daily amount. |
| `zero_period_fen` | Zero whole days produce zero in this arithmetic projection. |
| `invalid_period_fen` | A reversed interval is rejected rather than silently truncated by natural-number subtraction. |
| `invalid_negative_fen` | A negative daily amount is rejected. |
| `missing_daily_fen` | A missing daily amount cannot produce a monetary result. |
| `other_agreement_not_automatically_priced` | A different agreement does not automatically produce or authorize an interest amount. |

Monetary values are integer fen represented by `Int`, without
floating-point arithmetic.

The daily amount, applicable day-count method, lawful rate
and rounding rules must be established independently.
Zero whole days do not necessarily imply zero statutory
interest. No intraday calculation rule is invented.

Civil Code Art. 680 and the applicable constraints in
Arts. 24, 25 and 31 of the private-lending interpretation
remain independent requirements.

### 5. Private-lending interpretation, Article 30

| Theorem | Normative meaning |
| --- | --- |
| `private_default_permission` | Where the interpretation applies and no different repayment restriction exists, default permission applies; a different agreement requires review and missing evidence remains unresolved. |
| `private_permission_scope` | Inapplicability or uncertainty about scope prevents direct reliance on this interpretation to establish permission. |
| `private_actual_claim` | Where the interpretation applies, the borrower requests actual-period calculation and that basis is established, the calculation basis is supported. |
| `private_claim_scope_and_request` | Distinguishes inapplicability, missing scope evidence, absence of the request and missing request evidence. |
| `private_other_agreement_review` | Reads Art. 30 paragraph 2 together with the Art. 677 agreement exception without automatically invalidating an agreement merely because a claim was made. |

Financial-institution lending and other excluded cases
must not be brought within the interpretation through
this module.

Applicability and temporal effect are externally
established legal and factual inputs.

### 6. Article 678: application and lender consent

| Theorem | Normative meaning |
| --- | --- |
| `application_before_due` | An application on a day before the due day precedes expiry. |
| `application_previous_day` | The day immediately preceding the due day is within the timely route. |
| `application_last_day` | Actual expiry status on the due day distinguishes timely, outside-route and unresolved applications. |
| `application_after_due` | An application after the due day falls outside the timely-application route. |
| `application_next_day` | The day immediately following the due day is outside that route. |
| `art678_timely_consent` | A timely application and established lender consent satisfy the modeled extension route. |
| `art678_application_alone` | A timely application with missing consent evidence or express refusal does not automatically extend the term. |
| `art678_outside_review` | A late application requires separate agreement and contract-modification review; invalidity is not presumed. |
| `art678_no_application` | Established absence of an application does not establish the Art. 678 application route. |
| `art678_missing_application` | Missing application evidence is neither established filing nor established absence. |
| `art678_missing_due` | Missing maturity evidence does not establish timeliness or lateness. |

Article 678 is not modeled as requiring the lender to give
consent before expiry of the original term. Nor is it
modeled as prohibiting subsequent contractual modification.

Agreements outside the timely-application route, negotiated
modifications without an application, identification of a
replacement term, retroactive effects and existing liability
for late repayment require separate assessment under Art. 543
and other applicable rules.

### 7. Non-vacuous witnesses and boundary counterexamples

| Theorem | Verification |
| --- | --- |
| `art677_boundary_witness` | Early repayment on the preceding day, changing only the different-agreement finding, non-early repayment on the due day, repayment on the following day, and exact calculation of 9 days times 7 fen as 63 fen. |
| `art678_boundary_witness` | A preceding-day application with consent, an application alone, express refusal, an application before actual expiry on the due day, unknown same-day timing, and a late application with consent. |

The domains of the universal theorems admit concrete
satisfying instances. Boundary witnesses supplement rather
than replace universal verification.

### 8. Interpretive boundaries and review

This is positive-rule modeling, not a finding of a
legislative defect.

Actual expiry, the legal characterization of same-day
repayment, the existence and validity of a different agreement,
lender consent, the replacement term and the legal effect of
agreements outside the timely route remain externally assessed.

Missing evidence is not treated as a negative finding.
Arithmetic does not replace legal interpretation.
An agreement outside the timely route is not presumed invalid.

No unsupported competing interpretation is presented as
established law. If independent legal review identifies a
substantive interpretive conflict, the project's No-Hiding
Rule requires representation through the interpretation
kernel and registration for review through the project's
public review process.

Task:
[loan-extension](https://github.com/orgs/lean-cn-law/projects/1/views/1?pane=issue&itemId=339670635).
