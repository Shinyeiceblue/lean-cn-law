---

## Civil Code Article 671: Breach of Loan Provision and Receipt Obligations

### 1. Module information

- Module: `CnLaw.Semantics.CivilCommercial.Contracts.LoanProvision`
- Namespace: `CnLaw.Semantics.LoanProvision`
- Law identifier: `cn_03_001`
- Principal coverage: both paragraphs of Article 671.
- Related provisions: Articles 679 and 680.
- Topic branch: `feat/loan-provision`
- Project item: 339683057.

### 2. Legal sources and versions

1. Civil Code of the People's Republic of China.
   - Adopted on 28 May 2020.
   - Effective from 1 January 2021.
   - Article 671: consequences of nonconforming provision
     and receipt of a loan.
   - Article 679: formation of natural-person loan contracts.
   - Article 680: interest-rate restrictions and interest agreements.
   - Supreme People's Court:
     https://www.court.gov.cn/zixun/xiangqing/233181.html
   - Official full text published by the Cyberspace Administration:
     https://www.cac.gov.cn/2020-06/01/c_15925617772683192.htm

2. Provisions of the Supreme People's Court on Several Issues
   Concerning the Application of Law in the Trial of Private
   Lending Cases.
   - Second revision adopted on 23 December 2020.
   - Promulgated on 29 December 2020.
   - Effective from 1 January 2021.
   - Article 1: scope and exclusion of relevant financial institutions.
   - Article 9: delivery events establishing natural-person loans.
   - Article 24: absent or unclear interest agreements.
   - Article 25: judicial protection ceiling for agreed rates.
   - China International Commercial Court:
     https://cicc.court.gov.cn/html/1/380/385/12844.html

Source review date: 13 December 2026.

The module uses these versions. Historical and transitional
applicability is not automatically determined.

### 3. Elements and formal representation

#### 3.1 Article 671(1): lender's compensation liability

This path concerns an established and effective contractual
loan obligation with ascertainable performance terms.

The elements are:

- An agreed provision date and amount.
- Nonconformity in either date or amount, or nonperformance.
- Legal responsibility attributable to the lender.
- Loss suffered by the borrower.
- Causation between the breach and loss.

Date and amount deviations are disjunctive, not cumulative.

`lenderTrigger` verifies these elements.
`compensation` returns an externally assessed compensable loss.

The scope of loss, foreseeability, mitigation and legal
responsibility are not inferred from integer comparisons.

#### 3.2 Article 671(2): borrower's interest obligation

The elements are:

- An established and effective contractual obligation.
- Nonconformity in the receipt date or amount, or nonreceipt.
- Legal responsibility attributable to the borrower.

`receiptTrigger` verifies this independent path.
`receiptBasis` returns the agreed date and amount rather
than the actual receipt date and amount.

Borrower loss is not a prerequisite for this paragraph.

A lender's failure to provide the loan does not automatically
establish a breach by the borrower. Each path requires its own
facts and assessment of responsibility.

This paragraph does not independently create an entitlement
to positive interest where no interest has been agreed.

#### 3.3 Article 679: formation of natural-person loans

Formation requires a lending agreement and legally recognized
actual provision of the loan.

Article 9 of the judicial interpretation distinguishes receipt
of cash, arrival of transferred funds, acquisition of rights
under negotiable instruments, acquisition of actual account
control, and completion of another agreed delivery method.

The legal assessment of those events is represented by
`deliveryDay`.

Neither signing an agreement nor issuing a transfer instruction
alone substitutes for actual provision.

Formation evidence is separate from the provision and receipt
records of the particular performance obligation under review.

This allows subsequent performance under an already formed
contract to be examined independently.

The contractual scope established by partial delivery requires
external assessment. One delivery does not automatically
establish the entire promised principal.

#### 3.4 Article 680 and interest-rate prerequisites

`rateStatus` distinguishes:

- No interest agreement: `noInterest`.
- Unclear interest terms between natural persons: `noInterest`.
- Interest requiring determination in other cases: `review`.
- Negative rates or invalid LPR inputs: `invalid`.
- Full agreed-rate applicability: `full`.
- Rates exceeding the private-lending ceiling: `excess`.

Where the selected current private-lending regime applies:

    agreed annual rate <= 4 * one-year LPR at contract formation

Equality with the ceiling permits the full agreed-rate path.

An excessive rate prevents unrestricted enforcement of the
agreed rate but preserves the agreed date and amount under
Article 671(2). It does not imply that all interest is
unrecoverable.

The private-lending ceiling is not automatically applied to
loans excluded under Article 1 of the judicial interpretation.
Other applicable rate regimes require external legal assessment.

### 4. Data semantics and defensive boundaries

- `Schedule.day`: chronological day ordinal, with zero permitted.
- `Schedule.fen`: exact integer fen, without floating-point values.
- `none` represents established nonperformance.
- `none` does not represent missing or incomplete evidence.
- A recorded performance event must have a positive amount.
- Zero and negative event amounts are invalid inputs rather
  than established breaches.
- Nonpositive agreed amounts prevent contractual outputs.
- Positive compensable loss is required for compensation.
- Rates and LPR share an exact integer scale.
- Rounding before the ceiling comparison is not permitted.
- No fixed rate precision or maximum integer range is imposed.

An absent output does not establish that every possible legal
claim is unavailable.

Missing evidence, factual conflicts, intraday deadlines and
allocation among multiple performance events require upstream
assessment.

### 5. Theorem mapping

All theorems below belong to
`CnLaw.Semantics.LoanProvision`.

| Theorem | Legal source or verification purpose |
| --- | --- |
| `lender_trigger_iff` | Article 671(1): complete compensation prerequisites |
| `receipt_trigger_iff` | Article 671(2): independent receipt prerequisites |
| `art671_paths` | Both paragraphs: exact characterization of compensation and agreed interest basis |
| `conforming_event_no_mismatch` | Exact conformity excludes deviation |
| `absent_event_mismatch` | Established nonperformance constitutes deviation |
| `invalid_event_no_mismatch` | Nonpositive event amounts are not valid breach inputs |
| `no_causal_loss_no_compensation` | Compensation requires causation |
| `nonpositive_loss_no_compensation` | Nonpositive loss produces no compensation output |
| `conforming_provision_no_compensation` | Conforming provision excludes this compensation path |
| `conforming_receipt_no_special_interest` | Conforming receipt excludes this special interest path |
| `borrower_not_responsible_no_special_interest` | Nonattributable receipt deviation does not automatically trigger liability |
| `receipt_independent_of_lender_loss` | Receipt liability is independent of lender breach and borrower loss |
| `compensation_independent_of_receipt` | Compensation is independent of receipt breach |
| `natural_without_delivery_unformed` | Article 679: absence of actual provision prevents formation |
| `natural_with_delivery_formed` | Article 679: established agreement and actual provision establish formation |
| `unformed_contract_blocks_paths` | Unformed contracts do not enter these contractual breach paths |
| `ineffective_contract_blocks_paths` | Ineffective contracts do not enter these contractual breach paths |
| `invalid_agreement_blocks_paths` | Invalid agreed amounts prevent outputs |
| `private_cap_exact` | Interpretation Article 25: exact fourfold LPR ceiling |
| `no_agreement_no_interest` | Article 680 and interpretation Article 24: no agreement, no interest |
| `natural_unclear_no_interest` | Unclear interest terms between natural persons |
| `other_unclear_requires_review` | External determination of unclear terms in other cases |
| `full_interest_basis_iff` | Full agreed-rate path requires both rate approval and receipt basis |
| `normal_performance_example` | Conforming performance triggers neither special path |
| `lender_date_only_boundaries` | One-day deviations in provision dates |
| `lender_amount_only_boundaries` | One-fen deviations in provision amounts |
| `borrower_date_only_boundaries` | One-day deviations in receipt dates |
| `borrower_amount_only_boundaries` | One-fen deviations in receipt amounts |
| `causal_single_variable_counterexample` | Removing causation alone prevents compensation |
| `both_paths_nonvacuous` | Satisfiable witness for both independent paths |
| `nonperformance_paths_example` | Independent examples of established nonperformance |
| `invalid_amount_examples` | Negative and zero amount examples |
| `formation_single_variable_counterexample` | Changing actual-delivery formation evidence alone |
| `rate_boundary_examples` | Below, at and above the rate ceiling |
| `invalid_rate_examples` | Negative rates, invalid LPR and zero rates |
| `excessive_rate_preserves_receipt_basis` | Excessive rates do not erase the agreed interest basis |

### 6. Boundary cases and counterexamples

The common example uses agreed day 10, an amount of 100 fen,
and externally assessed compensable loss of 20 fen.

| Scenario | Expected model result |
| --- | --- |
| Provision and receipt both on day 10 for 100 fen | Neither special liability path |
| Provision date alone changes to day 9 or 11 | Compensation of 20 fen if other elements hold |
| Provision amount alone changes to 99 or 101 fen | Compensation of 20 fen if other elements hold |
| Receipt date alone changes to day 9 or 11 | Agreed basis remains day 10 and 100 fen |
| Receipt amount alone changes to 99 or 101 fen | Agreed basis remains day 10 and 100 fen |
| Nonconforming provision without causation | No compensation output |
| Independent provision and receipt breaches coexist | Each path assessed separately |
| Natural-person loan without actual provision | No established-contract breach path |
| Negative or zero event amount | Invalid input, not a valid deviation |
| LPR 100 and agreed rate 399 | Full agreed-rate path permitted |
| LPR 100 and agreed rate 400 | Equality permitted |
| LPR 100 and agreed rate 401 | Full-rate path blocked; agreed basis retained |

Rate values are hypothetical numbers expressed in a common
exact scale. They are not historical published LPR quotations.

### 7. Interpretive limitations and legal review

This is positive rule verification. It asserts no established
legislative defect.

Independent legal assessment remains necessary for:

1. Whether early or excessive provision or early receipt
   constitutes breach in the particular circumstances.
2. The contractual scope established by partial delivery.
3. Preliminary-contract or precontractual liability before
   formation of a natural-person loan contract.
4. Quantification when Article 671(2) interacts with other
   interest, actual-principal and breach rules.
5. The recoverable portion of interest exceeding the ceiling.
6. Allocation, set-off and prevention of double recovery
   when both parties bear responsibility.

External assessments of responsibility, formation scope and
applicable law represent these issues. Undetermined legal
interpretations are not treated as verified conclusions.

If independent legal review establishes a material interpretive
disagreement, the repository's No-Hiding Rule requires explicit
representation through the interpretation kernel and registration
for review rather than artificial restriction of the input domain.

Related project item:
https://github.com/orgs/lean-cn-law/projects/1/views/1?pane=issue&itemId=339683057

### 8. Coverage registration

The representative theorem for Article 671 is `art671_paths`.

It characterizes the outputs under both paragraphs and,
together with `lender_trigger_iff` and `receipt_trigger_iff`,
provides verification of their complete modeled prerequisites.

Articles 679 and 680 and the private-lending judicial
interpretation supply related legal prerequisites. They are not
registered as independently completed article coverage here.

The module does not modify existing loan modules or duplicate
Article 675 repayment-term rules.

Global registration, axiom auditing and independent legal
review are handled through the project's public review process.
