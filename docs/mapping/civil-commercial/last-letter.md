---

## 遗书按自书遗嘱对待的条件及边界

### 规范依据

- [《中华人民共和国民法典》第1134条](https://ipc.court.gov.cn/zh-cn/news/view-371.html)。
- [最高人民法院关于适用《中华人民共和国民法典》继承编的解释（一）第27条](https://www.court.gov.cn/zixun/xiangqing/282091.html)，法释〔2020〕23号。
- 上述规范均自2021年1月1日起施行。
- 仓库语料：`corpus/civil_code_succession.md`、
  `corpus/civil_code_succession_interp1.md`。

### 模型与核验范围

Lean 模块：`CnLaw.Semantics.CivilCommercial.Succession.LastLetter`。

定理命名空间：`CnLaw.Semantics.LastLetter`。

复用 `WillFormalityRequirements` 的 `WillDate`、
`hasCompleteYMD` 和 `isFormallyValidWill`。

第27条明示条件分别为遗书中特定内容涉及死后个人财产处分、
确属死者真实意思、本人签名、完整注明年月日及无相反证据。

`literal27` 独立核验上述条件；`formal1134` 独立核验亲笔
书写、本人签名及完整年月日。

事实状态区分 `.yes`、`.no`、`.pending`。
确定不满足优先于待核；不得以待核替代已确认满足。
`noContraryEvidence` 为正向条件，存在相反证据时取 `.no`，
未完成核验时取 `.pending`。

| 核验情形 | `assess` 输出 |
|---|---|
| 第27条明示条件存在确定不满足项 | `.unmet` |
| 无确定不满足项，但明示条件尚未全部确认 | `.pending` |
| 第27条明示条件及第1134条形式条件均确认满足 | `.mayTreat` |
| 第27条明示条件满足，但亲笔书写未获确认 | `.legalReview` |

`.mayTreat` 仅保留可以按自书遗嘱对待的裁量性质，
不表示必须认定为遗嘱或遗嘱最终有效。

### 定理映射

| Lean 定理 | 核验内容 |
|---|---|
| `both_yes_iff` | 两项事实的合取满足，当且仅当两项均满足。 |
| `both_no_iff` | 两项事实的合取不满足，当且仅当至少一项确定不满足。 |
| `finding_pending_iff` | 待核当且仅当既非确认满足亦非确认不满足。 |
| `dateFact_yes_iff` | 日期核验满足当且仅当年月日完整。 |
| `dateFact_no_iff` | 日期核验不满足当且仅当年月日不完整。 |
| `literal27_yes_iff` | 第27条明示条件满足，当且仅当五项条件均确认满足。 |
| `literal27_no_iff` | 第27条明示条件不满足，当且仅当至少一项确定不满足。 |
| `literal27_pending_iff` | 第27条明示条件待核，当且仅当未全部确认且无确定不满足项。 |
| `art1134_form_iff` | 第1134条形式核验通过，当且仅当亲笔书写、本人签名及完整年月日均获确认。 |
| `literal27_handwriting_independent` | 仅改变亲笔书写事实不影响第27条明示条件核验结果。 |
| `assessment_may_treat_iff` | 可以对待分支当且仅当第27条明示条件及第1134条形式条件均通过核验。 |
| `assessment_unmet_iff` | 不满足分支当且仅当第27条明示条件确定不满足。 |
| `assessment_pending_iff` | 待核分支当且仅当第27条明示条件待核。 |
| `assessment_review_iff` | 法学复核分支当且仅当第27条明示条件满足但第1134条形式核验未通过。 |
| `handwriting_review_iff` | 法学复核分支当且仅当第27条明示条件满足且亲笔书写未获确认。 |
| `contrary_evidence_switch` | 固定其他四项明示条件均满足，仅改变相反证据状态，分别得到满足、不满足和待核。 |
| `contrary_evidence_treatment_switch` | 固定处分内容、真实意思及第1134条形式条件均满足，仅改变相反证据状态，分别得到可以对待、不满足和待核。 |
| `missing_date_blocks_both` | 年、月、日任一项确定缺失，第27条明示条件不满足且第1134条形式核验不通过。 |
| `assessLetter_append` | 任意内容列表拼接的逐项核验结果等于分别核验后的结果拼接。 |
| `partial_content_treatment` | 对任意前后内容，满足两项核验的内容可以对待；相邻的不涉及死后个人财产处分内容不因此纳入该路径。 |
| `contrary_evidence_examples` | 固定其他条件，具体展示无相反证据、存在相反证据及证据待核的三种结果。 |
| `handwriting_boundary_examples` | 具体展示第27条明示条件满足但非亲笔时第1134条形式核验失败；非亲笔和亲笔待核均进入法学复核，确认亲笔时可以对待。 |
| `missing_date_examples` | 其他条件均满足，分别缺年、缺月、缺日仍进入不满足分支。 |
| `mixed_content_examples` | 同一遗书可并存可以对待、不适用及待核内容；空列表不生成任何核验结果。 |

### 法学复核及未建模边界

第27条未明示亲笔书写条件，而第1134条明确要求亲笔书写。
本模型并列保留两项核验结果及其不一致的反例，不增加第27条
的明示条件，也不推导第1134条亲笔要求被免除。

非亲笔遗书是否能够依据第27条按自书遗嘱对待，以及两条规范
的具体衔接方式，留待法学复核。复核分支是模型的保守处理，
不是现行规范新增的法定程序，亦不预断规范冲突已经成立。

相关复核登记见公开协作看板：
https://github.com/orgs/lean-cn-law/projects/1/views/1?pane=issue&itemId=339641986

仅核验经外部确认属于自然人遗书的具体内容。本人签名、真实
意思、财产归属、相反证据及其适用范围均由外部认定。
年月日仅核验完整性，`none` 表示确定缺项，不表示尚未查阅。

不推断整份遗书当然属于遗嘱，不推断证据举证责任分配，
不核验遗嘱能力、欺诈胁迫、其他遗嘱形式、撤回变更、
必留份或最终遗嘱效力。
