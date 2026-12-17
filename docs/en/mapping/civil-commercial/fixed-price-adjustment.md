# Construction Contracts: Fixed Pricing and Price Adjustment

## Task and Model

- Task: JG9.
- PR: [2004](https://github.com/lean-cn-law/lean-cn-law/pull/2004).
- Branch: `feat/construction-settlement-rules`.
- Baseline: `f9dcd6bc908a8b45fbc9f2315cadbc388396db5b`.
- Module: [FixedPriceAdjustment.lean](../../../../CnLaw/Semantics/CivilCommercial/Contracts/FixedPriceAdjustment.lean).
- Namespace: `CnLaw.Semantics.FixedPriceAdjustment`.

This module examines Article 9 of Judicial Interpretation
No. 12 of 2026 concerning fixed pricing, construction price
adjustment and the two statutory exceptions.

Article 23 governs temporal applicability.

The module does not implement the Article 10 proportional
valuation method, calculate adjustment amounts or quality
guarantee funds, determine payment priority, or adjudicate
applications for construction cost appraisal.

## 1. Legal Sources and Editions

| Source | Edition | Effective date | Declaration |
| --- | --- | --- | --- |
| Interpretation II, Article 9 | 2026-03-17 | 2026-06-30 | `art9Source` |
| Interpretation II, Article 23(1) | 2026-03-17 | 2026-06-30 | `art23p1Source` |
| Interpretation II, Article 23(2) | 2026-03-17 | 2026-06-30 | `art23p2Source` |
| Interpretation II, Article 23(3) | 2026-03-17 | 2026-06-30 | `art23p3Source` |
| Civil Code, Article 533(1) | 2020-05-28 | 2021-01-01 | `art533p1Source` |
| Civil Code, Article 533(2) | 2020-05-28 | 2021-01-01 | `art533p2Source` |
| Civil Code, Article 543 | 2020-05-28 | 2021-01-01 | `art543Source` |
| Interpretation I, Article 28 | 2020-12-25 | 2021-01-01 | `interp1Art28Source` |

Official sources:

- [SPC Interpretation II on Construction Contract Disputes](https://www.court.gov.cn/zixun/xiangqing/504221.html)
- [Civil Code of the People's Republic of China](https://www.court.gov.cn/zixun/xiangqing/233181.html)
- [SPC Interpretation I on Construction Contract Disputes](https://www.court.gov.cn/zixun/xiangqing/282111.html)

Interpretation II was adopted on 17 March 2026,
promulgated on 29 June 2026, and became effective
on 30 June 2026.

These dates serve different purposes and must not be conflated.

The Civil Code uses the registered identifier `cn_03_001`.

The two construction contract interpretations use pending
identifiers:

- `.pending "construction_contract_interp2" ...`
- `.pending "construction_contract_interp1" ...`

References:

- [Baseline corpus manifest](https://github.com/lean-cn-law/lean-cn-law/blob/f9dcd6bc908a8b45fbc9f2315cadbc388396db5b/corpus/manifest.json)
- [Baseline national law index](https://github.com/lean-cn-law/lean-cn-law/blob/f9dcd6bc908a8b45fbc9f2315cadbc388396db5b/reports/national_300_skeleton_index.json)

Corpus identifiers do not constitute formal registration
in the national law index.

The public index-page search did not identify either
registration key. Independent Norm alignment and conformance
verification are not claimed.

## 2. Interpretation and Scope

### 2.1 Fixed pricing and substantial price changes

`art9Reading` employs literal, systematic and purposive
interpretation.

Fixed pricing is not arbitrarily restricted to fixed
lump-sum pricing.

Whether a particular pricing arrangement constitutes
fixed pricing remains an external contractual and legal
assessment.

Labor costs and prices of major construction materials
are evaluated independently:

1. Did the change occur within the agreed construction period?
2. Was the change substantial?
3. Was it relied upon as a ground for the adjustment claim?

Either category may satisfy the price-change condition.
Simultaneous substantial changes in both categories are
not required.

No universal percentage threshold is introduced.
The model is not limited to price increases or decreases.

The extent of the agreed construction period, including
the effect of any valid extension, remains an external
contractual and legal assessment.

### 2.2 Agreement to the contrary

`otherAgreement` represents an applicable and legally
effective agreement covering the specific adjustment claim.

The existence of a supplemental agreement, pricing clause
or unilateral notice does not automatically establish
this exception.

Civil Code Article 543 provides the related general rule
on contractual modification by mutual agreement.

It does not replace examination of the validity or scope
of the particular agreement.

### 2.3 Change of circumstances

`hardshipModel` separately records:

- The substantive conditions for change of circumstances.
- Further conditions relevant to seeking judicial modification.

The substantive conditions comprise:

- A change after contract formation.
- A substantial change in the fundamental circumstances.
- Unforeseeability at contract formation.
- A change outside ordinary commercial risk.
- Manifest unfairness to a party if performance continues.

Further conditions concern the adversely affected claimant
and unsuccessful renegotiation within a reasonable period.

A substantial change in labor or material prices does not
automatically establish all conditions under Article 533.

See also
[Article 32 of the SPC Interpretation on the General Provisions of the Contract Book](https://www.court.gov.cn/zixun/xiangqing/419382.html)
for relevant legal assessment of commercial risk, abnormal
price changes, contractual modification and termination.

This module does not separately implement that provision's
complete adjudication rules.

A fixed-price agreement is not treated as automatically
excluding Civil Code Article 533.

### 2.4 Cost appraisal and price adjustment

Article 28 of Interpretation I addresses construction cost
appraisal requests under fixed pricing.

Article 9 of Interpretation II addresses requests for price
adjustment based on specified price changes.

These requests and legal effects are distinct.

The rejection of a price adjustment claim does not itself
determine every appraisal application.

Excluding Article 9's rejection rule does not establish
an entitlement to appraisal.

## 3. Statutory Enumerations and Shared Actions

### 3.1 Price-change categories

| Source expression | Typed representation |
| --- | --- |
| 人工费 — labor costs | `PriceKind.labor` |
| 主要建筑材料价格 — prices of major construction materials | `PriceKind.mainMaterials` |

`priceKindList` and `priceKindMapping` bind the enumerated
categories.

`priceKindEvidence` actually uses that list and connects
the separate evidence stored in `CaseFacts.labor` and
`CaseFacts.mainMaterials`.

`priceEvidence` combines them by three-valued disjunction.

`PriceKind` is a non-action type.

### 3.2 Exceptions

| Source expression | Typed representation |
| --- | --- |
| 当事人另有约定 — agreement to the contrary | `ExceptionKind.agreement` |
| 符合民法典第五百三十三条关于情势变更规定 — satisfaction of Article 533 | `ExceptionKind.hardship` |

`exceptionList` and `exceptionMapping` bind the two
expressly stated exceptions.

`exceptionEvidence` connects the applicable agreement
evidence and the actual substantive assessment from
`hardshipModel.expected`.

`ExceptionKind` represents categories of exception grounds,
not legal-action categories.

### 3.3 Claim action

| Source expression | Local representation | Shared actions |
| --- | --- | --- |
| 请求调整工程价款 — request construction price adjustment | `ClaimAction.requestPriceAdjustment` | `request`, `change` |

`claimActionMapping` binds the original expression.

`claimActionAdapter` provides the shared-action adaptation.

`claimEvidence` uses both the action list and adaptation
in the actual assessment.

The shared actions express semantic components of a request
for modification. They do not establish that modification
has already been granted.

Final remedies of modification or termination under
Article 533 are not independently enumerated or adjudicated
by this module.

## 4. Evidence and Legal Effects

| Evidence value | Meaning |
| --- | --- |
| `some true` | Confirmed |
| `some false` | Refuted |
| `none` | Unverified |

The actual claim uses `Option (Sum ClaimAction Unit)` to
distinguish the confirmed statutory request, a confirmed
different request, and an unverified request classification.

Three-valued conjunction preserves known negative facts.
Three-valued disjunction preserves known positive facts.

Unverified facts do not automatically become negative facts.

`baseTrigger` examines:

- The claimant's status as a contracting party.
- Fixed pricing.
- The actual price-adjustment request.
- At least one qualifying price-change category.

`adjustmentModel.expected` returns:

`TimeOutcome Bool × Option MeritsAssessment`

The first component determines temporal applicability.

| Temporal result | Meaning |
| --- | --- |
| `determined true` | Interpretation II applies temporally |
| `determined false` | Outside its temporal scope |
| `unknown unverifiedFact` | Unverified applicability facts |
| `unknown invalidDate` | Invalid calendar date |

Outside the temporal scope, the second component is `none`,
rather than a rejection on the merits.

`MeritsAssessment` preserves:

- `trigger`: underlying trigger conditions.
- `agreement`: agreement exception.
- `hardship`: substantive change-of-circumstances conditions.
- `hardshipJudicialRoute`: further judicial-request conditions.
- `refusal`: Article 9 rejection rule under the primary reading.
- `strictRefusal`: Article 9 rejection rule under the stricter reading.

| Rejection-rule result | Meaning |
| --- | --- |
| `some true` | Article 9's rejection rule is established |
| `some false` | Article 9's rejection rule is not established |
| `none` | The rejection assessment remains undetermined |

`some false` does not mean that price adjustment is granted.

The model does not output adjustment amounts, an automatic
entitlement to adjustment, or a final termination judgment.

## 5. Scenario, Boundary and Theorem Navigation

All theorems are in
`CnLaw.Semantics.FixedPriceAdjustment`.

| Scenario | Source | Theorem |
| --- | --- | --- |
| JG9-S1: enumerated price categories | Article 9 | `every_listed_price_kind` |
| JG9-S1: actual evidence bridge | Article 9 | `price_kind_bridge` |
| JG9-S1: timing, substantiality and reliance | Article 9 | `price_facts_true_iff` |
| JG9-S1: either price category | Article 9 | `either_price_kind_suffices` |
| JG9-S1: complete trigger | Article 9 | `base_trigger_iff` |
| Change outside agreed period | Article 9 | `price_change_outside_period` |
| Non-substantial change | Article 9 | `price_change_not_major` |
| Change not relied upon | Article 9 | `price_change_not_relied_on` |
| Claim and shared-action adaptation | Article 9 | `claim_action_adapter`, `adjustment_claim_recognized` |
| Different or unknown request | Article 9 | `other_claim_not_recognized`, `missing_claim_unknown` |
| JG9-S2: enumerated exceptions | Article 9 | `every_listed_exception`, `exception_bridge` |
| JG9-S2: rejection-rule specification | Article 9 | `refusal_iff` |
| JG9-S2: contrary agreement | Article 9; Civil Code 543 | `agreement_excludes_refusal` |
| Substantive change-of-circumstances conditions | Civil Code 533 | `hardship_substantive_iff` |
| Further judicial-request conditions | Civil Code 533 | `hardship_judicial_route_iff` |
| Commercial risk | Civil Code 533 | `commercial_risk_excludes_hardship` |
| Negotiation condition refuted | Civil Code 533 | `no_negotiation_failure_no_judicial_route` |
| Hardship excludes rejection rule | Article 9; Civil Code 533 | `hardship_excludes_refusal` |
| Unverified agreement | Article 9 | `unknown_agreement_preserved` |
| Unverified hardship | Article 9 | `unknown_hardship_preserved` |
| Underlying trigger refuted | Article 9 | `absent_trigger_excludes_refusal` |
| Stricter reading | Article 9; Civil Code 533 | `strict_refusal_iff` |
| Actual interpretive disagreement | Same | `interpretation_disagreement` |
| Valid acceptance date | Article 23 | `art23_valid_acceptance` |
| Invalid or missing date | Article 23 | `art23_invalid_acceptance`, `art23_missing_acceptance` |
| Not a newly accepted first-instance case | Article 23 | `art23_not_new_first_instance` |
| Outside scope without merits rejection | Article 23 | `outside_scope_no_merits` |
| Unknown scope without merits determination | Article 23 | `unknown_scope_no_merits` |
| Within temporal scope | Article 23 | `within_scope` |
| Actual LegalModel binding | Article 9 | `bound_model_is_actual_assessment` |

## 6. Non-vacuous Counterexamples

The source contains synthetic factual witnesses.

| Scenario | Rejection rule under primary reading |
| --- | --- |
| Substantial labor-cost change alone, remaining conditions satisfied | Established |
| Substantial major-material price change alone | Established |
| Both categories substantially changed | Established |
| Neither category substantially changed | Not established |
| Change outside agreed period | Not established |
| Period membership unverified | Undetermined |
| Substantiality unverified | Undetermined |
| Change not relied upon | Not established |
| Non-fixed pricing | Not established |
| Fixed-price agreement unverified | Undetermined |
| Applicable agreement to the contrary | Not established |
| Agreement unknown and hardship refuted | Undetermined |
| Substantive hardship conditions confirmed | Not established |
| Foreseeable change, remaining conditions satisfied | Established |
| No manifest unfairness, remaining conditions satisfied | Established |
| Commercial-risk assessment unknown | Undetermined |
| One exception established, other unknown | Not established |
| Both exceptions unknown | Undetermined |

Temporal boundaries:

| First-instance acceptance facts | Article 23 | Article 9 assessment |
| --- | --- | --- |
| 2026-06-29 | Outside scope | Absent |
| 2026-06-30 | Within scope | Evaluated |
| 2026-07-01 | Within scope | Evaluated |
| Missing date | Unknown | Absent |
| 2026-06-31 | Invalid date | Absent |
| 2026-02-29 | Invalid date | Absent |
| Case classification unknown | Unknown | Absent |
| Not a newly accepted first-instance case | Outside scope | Absent |

These are synthetic proof scenarios rather than actual
judicial decisions.

## 7. Alternative Interpretations and Neutral Review Questions

The primary reading distinguishes the substantive hardship
exception from the further conditions relevant to seeking
judicial modification.

A stricter reading incorporates those further conditions
into Article 9's hardship-exception assessment itself.

Both readings remain executable within the same grouped
assessment.

`interpretation_disagreement` and a non-vacuous witness
expose their possible disagreement.

Common facts:

- Fixed pricing and underlying trigger established.
- No applicable agreement to the contrary.
- Substantive hardship conditions established.
- The unsuccessful-renegotiation condition is refuted.

Under the primary reading, Article 9's rejection rule is
excluded.

Under the stricter reading, Article 9's rejection rule
is established.

Neither result independently adjudicates the ultimate
price-adjustment claim.

Neutral review questions:

1. Does Article 9's reference to Article 533 incorporate
   every further condition for seeking judicial modification?
2. What evidence establishes the agreed construction period
   when a valid extension has occurred?
3. How should major construction materials and substantial
   changes be assessed in light of project characteristics
   and contractual risk allocation?
4. How should the scope of a partial adjustment agreement
   be matched to the specific claim?
5. How should Article 9's rejection rule be separated from
   other grounds supporting a claim containing multiple bases?

These questions require legal review.

They are not classified here as confirmed legislative
defects. No defect identifier or global defect-ledger
change is introduced.

## 8. Official Case Review

The SPC's six accompanying
[Typical Construction Contract Dispute Cases](https://www.court.gov.cn/zixun/xiangqing/504211.html),
published on 29 June 2026, were checked.

No case directly corresponding to Article 9's fixed-price
adjustment rule and its two exceptions was identified
in that accompanying release.

Case Three concerns proportional valuation of completed
work under fixed lump-sum pricing. It relates to Article 10
and is not migrated into JG9.

This finding is limited to the reviewed official release
and the public search performed for this topic.

It does not assert that no relevant published judicial
decision exists elsewhere.
