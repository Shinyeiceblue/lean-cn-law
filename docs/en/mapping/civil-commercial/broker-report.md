---

## Civil Code Article 962: Broker's Truthful Reporting Duty, Remuneration Bar and Compensation

### Legal sources and version

- Civil Code of the People's Republic of China, Article 962,
  both paragraphs, adopted on 28 May 2020 and effective
  from 1 January 2021.
- Related provisions: Articles 510, 963 and 964.
- Official Supreme People's Court text:
  https://www.court.gov.cn/zixun/xiangqing/233181.html
- Official Intellectual Property Court text:
  https://enipc.court.gov.cn/zh-cn/news/view-371.html
- Repository corpus: `corpus/civil_code_contracts.md`.
- Source verification date: 2026-12-13.

Related interpretation and judicial-practice material:

- SPC Interpretation on Several Issues Concerning the Application
  of the General Provisions of the Contract Book of the Civil Code,
  Fa Shi [2023] No. 13, effective from 5 December 2023.
  Article 5 concerns liability for third-party fraud or coercion;
  Article 63 concerns assessment of contractual damages.
  These provide related legal context, not replacement elements
  for Article 962.
  https://www.court.gov.cn/zixun/xiangqing/419382.html
- Shanghai First Intermediate People's Court, introductory article
  on common legal issues in real estate brokerage contracts,
  published on 20 February 2025. Its discussion of reporting,
  loyalty and the scope of disclosure duties provides practical
  reference material, not an authoritative judicial interpretation.
  https://www.a-court.gov.cn/xxfb/no1court_412/docs/202503/d_-5173.html

The reviewed sources do not establish a specific authoritative
resolution of the disputed grammatical scope of intentionality.
That question remains subject to external legal determination.

### Model and scope

Module: `CnLaw.Semantics.CivilCommercial.Contracts.BrokerReport`

Namespace: `CnLaw.Semantics.BrokerReport`

The model concerns a single established brokerage relationship
and the same client.

Article 962(1) establishes an independent truthful reporting duty.
Neither successful procurement, actual harm nor satisfaction of
paragraph two is a prerequisite for that duty.

Article 962(2) contains two independently sufficient causal branches:

1. Intentional concealment of material facts relating to contract
   formation, causing harm to the client's interests.
2. Supplying false information qualifying under the applicable
   legal interpretation, causing harm to the client's interests.

Either established branch triggers both the remuneration bar
and compensation liability. Successful procurement under Article
963 does not defeat those consequences.

Materiality, intentionality, factual accuracy, harm and causal
attribution are externally determined. Joint causal contributions
may be established without requiring either act to be the sole cause.

`Finding.no` means established absence.
`Finding.unknown` means an unresolved finding.
`Finding.yes` means established presence.

Missing evidence is not treated as an established negative.

`otherReportBreach` records other violations of paragraph one,
including inaccurate reporting that does not qualify under
paragraph two. It cannot independently trigger the special sanctions.

### Composition with the existing remuneration model

The module directly calls `BrokerRemuneration.assess`, without
duplicating or modifying the existing rules concerning remuneration,
equal allocation or necessary expenses under Articles 963–964.

- Established paragraph-two trigger: override the ordinary
  remuneration result with a bar.
- Established absence of that trigger: preserve the ordinary
  remuneration result without creating entitlement.
- Unresolved trigger: preserve an existing remuneration bar;
  otherwise require review of remuneration.

Failure to procure a contract still bars remuneration even when
neither causal-harm branch is established.

`ordinaryCosts` preserves only the ordinary expense assessment
under Articles 963–964. It does not establish an unconditional
right of a misconducting broker to recover necessary expenses.
Additional restrictions remain subject to separate review.

`compensableFen` records an externally assessed, nonnegative
integer-fen compensation amount. It neither duplicates losses
across branches nor automatically equates remuneration with damages.

`due none` means established liability with an undetermined amount.
`due (some 0)` records an externally assessed zero amount rather
than absence of the liability trigger. Any inconsistency with
established real-world harm requires external evidentiary review.
Missing, zero and one-fen amounts do not independently determine
the qualifying conduct or causal findings.

### Theorem-by-theorem mapping

All theorem names below belong to `CnLaw.Semantics.BrokerReport`.

| Lean theorem | Legal basis and verified property |
|---|---|
| `conj_yes` | Conjunction of legal elements is affirmative exactly when both findings are affirmative. |
| `disj_yes` | Alternative branches are affirmative exactly when at least one finding is affirmative. |
| `report_breach_iff` | Article 962(1): an affirmative breach of the reporting duty exists exactly when at least one reporting-breach finding is affirmative. |
| `reporting_independent_of_outcome` | Article 962(1): with reporting facts fixed, changing the ordinary remuneration and expense assessment cannot change the reporting-duty status. |
| `trigger_yes` | Article 962(2): the special trigger is affirmative exactly when either qualifying conduct and its corresponding attributable harm are both established. |
| `article962` | Representative theorem for Article 962(2): the remuneration bar and compensation liability coexist exactly when at least one qualifying causal branch is established. |
| `no_trigger_no_override` | Established absence of the special trigger preserves ordinary remuneration and does not trigger paragraph-two compensation liability. |
| `no_causal_harm` | Established absence of attributable harm in both branches preserves ordinary remuneration and does not trigger paragraph-two compensation liability. |
| `existing_bar_preserved` | Articles 962 and 964: an existing remuneration bar survives a negative or unresolved special trigger. |
| `unresolved_trigger_reviews` | An unresolved trigger requires review of remuneration and compensation when remuneration is not already barred. |
| `success_still_barred` | Articles 962 and 963: successful procurement does not prevent the remuneration bar and compensation liability when the special trigger is established. |
| `no_harm_failure_still_barred` | Articles 962 and 964: failure to procure a contract continues to bar remuneration when both causal-harm findings are negative. |
| `ordinary_costs_preserved` | Articles 963 and 964: the ordinary expense result is preserved without adjudicating final expense recovery following misconduct. |
| `either_branch_sufficient` | Either established causal branch independently triggers both consequences despite uncertainty in the other branch. |
| `no_cross_branch_causation` | Qualifying concealment without attributable harm cannot be combined with harm attributable only to nonqualifying conduct. |
| `other_breach_not_automatic_sanction` | Other paragraph-one reporting breaches do not automatically trigger paragraph-two sanctions. |
| `unknown_false_information` | Unresolved qualification of false information remains under review even with established corresponding harm and a one-fen amount. |
| `compensation_amount_boundaries` | Established liability preserves the distinction between an unknown amount, zero fen and one fen without inferring causation from amount. |
| `amount_not_causation` | An arbitrary positive integer-fen amount cannot replace the causal element. |
| `intent_scope_disagreement` | Two unverified readings of intentionality produce opposite special-liability conclusions on a shared case involving nonintentional false information and harm. |
| `scope_candidates_not_current` | Neither unverified candidate belongs to the current acceptable rule set. |

### Legal review: scope of intentionality

The outstanding interpretive question is whether intentionality
in Article 962(2) also modifies the supplying of false information.

The module uses `CnLaw.Kernel.Interpretation` to preserve two
hypothetical readings:

- `scopeCandidate false`: intentionality is required only for
  the concealment branch.
- `scopeCandidate true`: intentionality is required for both branches.

Both candidates are marked `.unverified`, use the `.literal`
method, and identify their basis as `.counterfactualOrDraft`.
These labels describe hypothetical semantic comparisons, not
authenticated authoritative interpretations.

Their shared witness involves false information supplied without
intent, causing harm, in a comparison domain excluding concealment.

The candidates disagree on paragraph-two special liability.
The independent truthful reporting duty remains applicable.

`intent_scope_disagreement` establishes a difference between the
candidate semantics, not a confirmed legislative defect in current law.
The operative model selects neither candidate and instead receives
an external legal determination.

Review reference:
https://github.com/orgs/lean-cn-law/projects/1/views/1?pane=issue&itemId=339664250

Subsequent review registration is tracked on the public collaboration board.

### Limitations

The model does not cover circumvention under Article 965,
application of mandate-contract rules under Article 966,
other contractual or tort liability, restitution procedures for
remuneration already paid, detailed damages calculation,
burdens of proof or contributory fault.

Absence of the paragraph-two trigger does not establish full
contractual performance or exclude compensation, remuneration
reduction or other remedies under independent legal provisions.

Formal proofs establish logical properties of the encoded rules
and supplied findings. They do not replace factual adjudication
or authoritative legal interpretation.
