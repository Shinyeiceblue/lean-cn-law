---

## Anti-Drug Law, Article 2 — statutory definition of narcotics and the boundary of lawful use

[PRC Anti-Drug Law](https://flk.npc.gov.cn/), adopted 29 December 2007, effective 1 June 2008 (`cn_04_051`; checked 15 December 2026).
Module `CnLaw.Semantics.Administrative.DrugControl.Definitions`, theorem namespace `CnLaw.Semantics.DrugControlDefinitions`.
Linked to [legal review claim #444](https://github.com/lean-cn-law/lean-cn-law/issues/444).

| Provision | Scenario and result | Public theorems |
| --- | --- | --- |
| Art. 2(1) | The definition first lists opium, heroin, methamphetamine (ice), morphine, cannabis and cocaine; any other substance must satisfy all three conditions: State-regulated, addiction-forming, and a narcotic or psychotropic drug. | `drugStatus_iff` |
| Art. 2(2) | When any of medical treatment, teaching or research needs is met and the conduct is lawful, the five activities of production, operation, use, storage and transport share the same permission condition. The prohibition of illegal conduct in Art. 21(3) is cited only as systemic support. | `permissions2p2_iff`, `permissions2p2_uniform` |
| Arts. 2(1), 2(2) | Tests two parallel readings side by side: classifying narcotics by substance scope, and excluding lawful-use situations from the term “narcotics”. Both are `unverified`, do not enter the current rule set, and disagree on a synthetic case. | `scopeCandidates_disagree_and_pending` |

Model boundary: the officially published statutory text covers only the Anti-Drug Law and does not contain the text of Criminal Law Art. 357, so no cross-statute quotation is invented and no divergence between the two definitions is decided. Whether another substance belongs to the open category is an externally determined fact; no control list, addiction threshold or quantity threshold is invented. All theorems are anti-false-positive checks, not defects entered into the ledger, and await legal review; candidate readings are not classified as legislative defects, interpretive gaps or constructive leave. Independent Norm comparison and legal review remain pending.
