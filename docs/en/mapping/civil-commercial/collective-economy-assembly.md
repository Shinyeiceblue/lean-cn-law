## Rural Collective Economic Organization Law, Arts. 26–31, 57 and 61: convening, recall and voting in the members’ assembly

[The Rural Collective Economic Organization Law of the People’s Republic of China](https://flk.npc.gov.cn/) (adopted 28 June 2024, effective 1 May 2025, currently in force, `cn_03_024`; checked 15 December 2026). The national skeleton is `CnLawNational.S.CivilCommercial.S024`. Lean module: [`CnLaw/Semantics/CivilCommercial/CollectiveEconomy/MemberAssembly.lean`](../../../../CnLaw/Semantics/CivilCommercial/CollectiveEconomy/MemberAssembly.lean), namespace `CnLaw.Semantics.CivilCommercial.CollectiveEconomy`.

This topic covers only the organization and voting procedures of the members’ assembly, the members’ representative assembly and the council. The existing `CnLaw.Findings.NationalAudit.CivilCommercial` module already contains findings on the first-meeting bootstrap under Arts. 22, 27 and 29, the Art. 28 / Art. 22 registration mismatch, the Art. 40/42 distribution issue and the Art. 60 derivative-action threshold. This module does not repeat those theorem names and does not classify its candidates as `legislativeDefect`.

### 1. Article-by-article verification and public theorems

| Provision | Scenario and conclusion | Public theorems |
| --- | --- | --- |
| Art. 26(1) | The members’ assembly consists of all members with full civil capacity and is the organ of power. Its thirteen powers are registered item by item. Item 4 includes electing and recalling council members, supervisory board members or the supervisor. | `recallCouncil_is_assemblyPower` |
| Art. 26(2) | Important matters to be decided by the members’ assembly must first be studied and discussed by the township Party committee, the street Party working committee or the village Party organization. If the matter is important and no study has taken place, the prerequisite is missing; unknown facts remain undetermined. | `partyStudyBreach_eq_established_iff`, `partyStudy_boundary` |
| Art. 27(1) | All members must be notified ten days before the meeting. Nine days’ notice fails even if complete; ten days’ notice succeeds if complete. At least two thirds of the members with full civil capacity must attend. Online attendance and written proxy to another member of the same household with full civil capacity count; unresolved proxy facts remain undetermined. | `notice_boundary`, `presenceStatus_of_base`, `presenceStatus_proxy_unknown`, `presenceStatus_proxy_invalid`, `presenceStatus_proxy_overflow`, `presence_boundary` |
| Art. 27(2) | The assembly meets at least once a year, is convened by the council and presided over by the chairperson, a vice-chairperson or a member designated by the chairperson. If the council does not convene or no qualified presider exists, the organizational requirement fails. | `annualMeeting_boundary`, `councilSession_established_iff`, `councilSession_requires_council`, `councilSession_requires_presider`, `literalRecall_established_iff` |
| Art. 27(3) | One person, one vote. A decision requires the consent of at least two thirds of all members of the assembly, including the exact two-thirds endpoint. This model uses the number of members with full civil capacity as the base; that reading awaits legal review. | `twoThirdsReached_iff`, `twoThirdsRequired_le_iff`, `twoThirdsRequired_endpoint`, `decisionPasses_boundary` |
| Art. 28(2) | Generally one representative is elected for every five to fifteen households; the number of representatives must exceed twenty and include an appropriate number of women. Twenty fails; twenty-one succeeds. The household count for each representative is checked item by item. | `representativeCount_boundary`, `apportionmentValid_iff`, `apportionment_boundary` |
| Art. 28(3) | Representatives serve a five-year term and may be re-elected; the model fixes only the term length. | `representativeTermYears_eq` |
| Art. 28(4) | The representative assembly exercises part of the members’ assembly powers as provided by the articles of association, except items 1, 3, 8, 10 and 12. Item 4 (recall) is not reserved, but Art. 28 does not itself confer it; the articles must provide for it. | `reservedToMembersAssembly_iff`, `representativeCompetence_reserved`, `representativeCompetence_open`, `representativeCompetence_boundary` |
| Art. 28(5) | One person, one vote; a decision requires at least two thirds of all representatives. It shares the threshold computation with Art. 27(3), but the base is all representatives. | `representativeDecisionModel_iff`, `representativeCandidate_boundary` |
| Art. 29(1) | The council generally has three to seven members, an odd number. Three, five and seven satisfy; two, four, six and eight do not. The term is five years. The exact scope of close-relative recusal is not modelled. | `councilSizeValid_iff`, `councilSize_boundary`, `councilTermYears_eq` |
| Art. 29(2) | The chairperson is the legal representative; a vice-chairperson or member does not become legal representative under this paragraph. | `isLegalRepresentative_iff`, `legalRepresentative_boundary` |
| Art. 30(1)(1) | The council is accountable to the members’ assembly and the representative assembly, convenes and presides over them and reports to them. Failure of any one of the three duties breaches this item. The remaining items of Art. 30 are not modelled. | `councilDutyBreach_iff`, `councilDuty_boundary` |
| Art. 31 | A council meeting requires at least two thirds of council members; a decision requires a majority of all council members. A five-member council with four present and three in favour passes; three present or two in favour fails; a non-compliant size remains undetermined. | `councilQuorumRequired_le_iff`, `councilMajorityRequired_le_iff`, `councilThreshold_endpoint`, `councilMeetingPasses_iff`, `councilMeeting_boundary` |
| Art. 57(2) | The avoidance right must be exercised within one year of knowing or having reason to know the ground and no later than five years after the decision. The twelfth month after knowledge still permits exercise; the thirteenth does not. A late-knowledge case beyond five years from the decision is still barred by the five-year period. | `revocationTimely_iff`, `revocation_boundary` |
| Art. 61 | The literal objects are the articles of association, decisions of the members’ assembly and decisions of the representative assembly. Council decisions are outside the literal scope, so Art. 61 cannot directly order the council to convene. | `art61Reaches_councilDecision`, `art61Order_councilDecision`, `art61_boundary` |

### 2. Core candidate issue: recall when the council refuses to convene

Art. 26(4) gives the members’ assembly the power to recall council members. Art. 27(2), however, provides only that the council convenes the assembly and that the chairperson, a vice-chairperson or a member designated by the chairperson presides. If the council refuses to convene or refuses to designate a presider, the literal rule of Art. 27 denies the organizational requirement; even a two-thirds majority cannot form a recall decision. The Lean model proves this conditional relation in `literalRecall_requires_council` and `literalRecall_requires_presider`, and uses `literalRecall_positive_control` as a synthetic control: with the same sixty members and forty votes, the recall resolution is established when the council convenes and a qualified presider acts; changing only the council’s convening to “no”, or only the votes to thirty-nine, makes it fail.

This does not assert that current law necessarily lacks a remedy. It asserts that the literal text of Art. 27 supplies no alternative convening mechanism. The module sets out six candidate interpretations, all marked `unverified`:

| Candidate | Basis and open point | Status |
| --- | --- | --- |
| Literal: only the council may convene | Art. 27(2) | `unverified` |
| Alternative convener designated by the articles | Art. 20(3) allows the articles to state the organs; Art. 27(2) does not expressly permit an alternative convener | `unverified` |
| Supervisory board or supervisor convenes | Art. 26(5) and Art. 30(1) mention only council convocation | `unverified` |
| Township government, street office or county agriculture department orders convocation | Art. 61 literally covers only the articles and assembly/representative-assembly decisions | `unverified` |
| Members convene themselves | Art. 26 makes the assembly the organ of power; Art. 27(2) states no signature threshold or procedure | `unverified` |
| Representative assembly exercises item 4 | Art. 28(4) does not exclude item 4; but the representative assembly is itself convened by the council | `unverified` |

`candidate_outcomes_differ` retains its original proof: the literal reading and the articles-based alternative convener candidate reach opposite results on the same case. In that case, the council refuses to convene, but a convener designated by the articles has convened; notice, attendance, a qualified presider, one person one vote and forty of sixty votes are all satisfied. The literal reading denies a valid recall; the articles-based candidate affirms it. `no_verified_conclusion` shows that, because every candidate is unverified, the candidate set yields no unique current conclusion. The result demonstrates interpretive divergence and a pending-review state only; it does not present any candidate as current law or classify a legislative defect.

#### Pairwise separation of the six registered candidates within the model

The following results state only the **pairwise separation of the six registered `unverified` candidates within the model**: on each explicitly specified synthetic witness, one registered candidate's `holds` is true and another's is false, with both outcomes decided as `.established` or `.negated` rather than `.undetermined`. The witnesses consist of `councilWitness`, `charterWitness` and four derived witnesses. Each route activates only its own triggering facts and marks the corresponding trigger fields of the other candidates as negated. For example, `charterConvenes` (an alternative convener designated by the articles) and `charterConfersRecall` (authorization for the representative assembly to exercise recall) are distinct fields, while self-convocation requires both `membersSelfConvene` and `selfConvocationQualified` to hold. The representative witness also requires `representativeAssembly`, `charterConfersRecall` and `representativesConvene` to hold, with sixty representatives and forty votes in favour meeting the Art. 28(5) threshold. These synthetic facts do not assert that the six routes are mutually exclusive or coexist in reality, or which one is lawful.

Each of the fourteen new public theorems uses a common domain consisting of a specified witness together with `candidatePairDomain`, which collects the `applies` condition of each of the six candidates. Every witness therefore satisfies the candidates' applicability conditions:

| Synthetic witness | Candidate that holds → candidate that fails | Public theorems |
| --- | --- | --- |
| `councilWitness` (literal route only) | literal → supervisory, government-ordered, self-convocation | `candidate_disagree_literal_supervisory`, `candidate_disagree_literal_ordered`, `candidate_disagree_literal_self` |
| `charterWitness` (articles-based alternative convener only; the existing literal/charter theorem is described above) | charter → supervisory, government-ordered, self-convocation | `candidate_disagree_charter_supervisory`, `candidate_disagree_charter_ordered`, `candidate_disagree_charter_self` |
| `supervisoryWitness` (supervisory convocation only) | supervisory → government-ordered | `candidate_disagree_supervisory_ordered` |
| `orderedWitness` (government-ordered convocation only) | government-ordered → self-convocation | `candidate_disagree_ordered_self` |
| `selfWitness` (self-convocation only, with the qualification field satisfied) | self-convocation → supervisory | `candidate_disagree_supervisory_self` |
| `representativeWitness` (representative assembly only, authorized by the articles and convened) | representative → literal, charter, supervisory, government-ordered, self-convocation | `candidate_disagree_literal_representative`, `candidate_disagree_charter_representative`, `candidate_disagree_supervisory_representative`, `candidate_disagree_ordered_representative`, `candidate_disagree_self_representative` |

Together with the existing `candidate_outcomes_differ`, the fourteen new theorems give every one of the fifteen unordered pairs among the six candidates its own same-case `Interpretation.DisagreeOn` witness. These theorems prove only that the registered candidates take opposite truth values on the same synthetic case. They do not establish that the routes are mutually exclusive in reality, and they do not select, endorse or prefer any candidate.

### 3. Synthetic regressions

- Notice: nine days fails; ten days succeeds with complete notice; ten days with incomplete notice still fails.
- Attendance: with sixty members with full civil capacity, forty present satisfies two thirds; thirty-nine does not; thirty plus ten valid written proxies satisfies; unresolved proxies remain undetermined.
- Voting: sixty members require forty votes; thirty-nine fails; more votes than members is treated as inconsistent data and remains undetermined.
- Representative count: twenty fails, twenty-one succeeds; five or fifteen households per representative succeeds; four, sixteen or an empty list fails.
- Council: three, five and seven are compliant; four, six and eight are not. A five-member council with four present and three in favour passes; three present or two in favour fails.
- Avoidance right: the twelfth month after knowledge still permits exercise; the thirteenth bars it. The sixtieth month after the decision still permits exercise; the sixty-first bars it. Inconsistent chronology remains undetermined.
- Art. 61: unlawful articles, members’ assembly decisions and representative-assembly decisions trigger correction; council decisions do not.

### 4. Unmodelled boundaries and questions for legal review

Not modelled: confirmation of membership, the exact calculation of income distribution, registration, merger/division approval, representative election procedures, grounds for recall, litigation procedure, the exact scope of “close relatives”, and the open standards “appropriate number of women representatives” and “a relatively large number of members”. The remaining items of Art. 30, Arts. 58–60 and 62–64 are not developed here (Art. 60 already has an existing finding).

Questions for legal review:

1. Is “convened by the council” in Art. 27(2) exclusive? Can “organs” in Art. 20(3) be read to allow the articles to designate an alternative convener?
2. May the supervisory board or supervisor, the township government, the street office or the county agriculture department convene or order convocation? Can Art. 61 be extended by systematic interpretation to a council refusal?
3. If members convene themselves, what signature threshold, proportion and presider apply? May the articles fill a gap the Law leaves open?
4. May the representative assembly exercise the Art. 26(4) recall power under Art. 28(4)? If the representative assembly is itself convened by the council, does it face the same refusal problem?
5. After a court avoids a council decision refusing to convene under Art. 57, does that automatically create a duty to convene? Does the judgment include an order to convene?
6. Is the base “all members of the members’ assembly” in Art. 27(3) the same as “all members with full civil capacity” in Art. 26? This model uses the latter.
7. How are the “ten days” counted, how must notice be served, and what is the scope of “same household” for a written proxy?
8. What is the scope of “close relatives”, what exceptions does “generally” allow to the five-to-fifteen-household rule, and how is an “appropriate number of women representatives” determined?

All these questions await legal review. This module does not classify any candidate as a legislative defect, interpretive gap or deliberate leave, and does not present a formal result as an authoritative interpretation.
