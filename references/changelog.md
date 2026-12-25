# Changelog

## 2026-12-25 — 门禁：冒号写法的检查补齐三处——汉字后面的半角冒号、英文译文里的全角冒号、一条缺符号的提示语（v1.1.0）

- **背景**：PR #13 的审查顺带发现三处既有缺口，用户 2026-12-25 说「那就修一下吧，重新提一个版本」（原话和裁决见 `term_decisions.md` 同日一行）。规则本身是 `v1.0.2` 定的：留下来的冒号，中文用「：」，英文用 `:`
- **改前的问题**：
  1. 英→中那条（`check_translation.py` 的 `ENGLISH_COLON`，以及清单里的 `encn-09`）正则是 `[一-鿿][A-Za-z]+:`，要求汉字和冒号之间有英文单词：「我的ID: 是小明」报，「这张卡很强: 光靠它就能赢回合」不报；清单里它自己举的例子「杰洛特:Igni」也不匹配
  2. 中→英那条（清单 `cnen-05`）正则是 `[一-鿿]：`，要求全角冒号前面是汉字：它自己举的例子「Geralt：Igni」不匹配，英文译文里「This card is strong： it wins」也不报
  3. `check_translation.py` 的提示语是 `English colon: 「局GG:」→ use Chinese colon `，后面缺了符号
  4. 这两条检查此前没有任何回归用例
- **改动**：
  - `ENGLISH_COLON` 改成 `[一-鿿][A-Za-z]*(?:[*_])*[ \t]*:(?=\s|$|[^!-~]|")`，清单 `encn-09` 用同一个正则：汉字后面（可以隔着英文单词、闭合的 Markdown 标记、空格）的半角冒号，在后面跟着空格、换行、非 ASCII 字符或 ASCII 引号时报。后面直接跟 ASCII 字母或数字的不报，那和笑脸、网址分不开
  - 清单 `cnen-05` 改成 `.{0,8}：`：英文译文里任何全角冒号都报；描述、提示语、例子同步
  - 新函数 `official_ability_sentences()` 和 `blank_official_abilities()`（`check_translation.py`）：官方能力文字里本来带半角冒号的句子（`effect_text.json` 里有 3 条：「遗愿: …」两条、「冷却: 6」一条），逐字照抄时在冒号规则读文本之前抹掉；`phase_c_check.py` 的 `encn-09` 也用它，并且在抹掉官方卡名**之前**做（先抹卡名的话，「遗愿: 在同排生成 2 只“老鼠”」就不再是官方原句了——这个顺序错误是探测时抓到的，有用例钉着）
  - 提示语补成 `… → use Chinese colon 「：」`
  - 翻译包的验收清单两条、`common_pitfalls.md` 的自查清单一条、`style_reference.md` 的 Punctuation 一节（补「官方能力文字里少数几条带半角冒号，照抄时也保留」和门禁现在查什么）同步
- **版号**：`v1.1.0`。按 `AGENTS.md` 的规则，门禁规则变了，并且会让留着半角冒号的译文从通过变成不过，属于次版本号（我一开始跟用户说的是 `v1.0.3`，动手前更正了）
- **验证**：
  - 新用例 `_t_colon_form_rules`（回归 65 → 66 项，完整性检查 116 → 117 项）：两个检查器对 7 种该报的英→中形状都报，对 9 种不该报的都不报（全角、官方卡名、时间比分、笑脸两种、网址、保留的代码和链接、冒号后直接跟英文字母）；照抄的官方效果文字不报、改了一个字的照样报、同一句出现两次都放过；中→英两种该报的报、两种不该报的不报；提示语以「：」结尾并归到 `english_colon`；两个检查器的英→中正则相同；清单里每个带例子的正则都匹配自己的例子；真实入口下写反退出码 1、写对退出码 0（两个方向）。放到改前的代码上报 FAIL（「这张卡很强: 光靠它就能赢回合。」没人报）。变异 11 个，全部被拦住
  - 回归 66 PASS / 0 FAIL、完整性检查 117 PASS，在 3.14.7 和 3.11.15 上各跑一遍
  - 17 组真实译文用新门禁重跑，对 `gate-628e434.json`：16 组逐条相同；`aug/ofir` 由 14 条变成 91 条，多出 77 条、没有减少的——Phase C 的 `encn-09` 74 条（「者:」36、「间:」36、「题:」1、「论:」1，开头表头 3 处、「评论: 35」1 处、35 条评论各自的作者和时间 70 处），`english_colon` 3 条（这条每篇最多报 3 处）。这一组以前就是 BLOCKED


## 2026-12-26 — 门禁：官方卡名里的字不再当成禁用词——照抄「巨人力量腰带」不再被拦（v1.0.3）

- **背景**：仓库主人 2026-12-26 报告（原话见 `term_decisions.md` 同日一行）：翻译卡名「巨人力量腰带」时，「力量」触发了「力量 → 战力」的规则；它其实是全称卡名，和战力无关
- **原因**：`check_translation.py` 第 3 项（禁用词，词表来自 `correction_guide.md` 第 1 节）在译文原文里逐个找禁用词，没有豁免；「力量」在表里，官方卡名「巨人力量腰带」里正好有这两个字。术语锁又要求卡名逐字照抄，所以提到这张卡的译文在完整和精简两种模式下都过不了门禁（实测，退出码都是 1）。PR #9 当时只把第 5 项（过时卡名）和错字那一项改成「单独出现才报」，第 3 项没动
- **同类问题扫过**（只扫了官方卡名）：1364 个官方卡名逐个放进「X是张好卡。」——含禁用词的只有「巨人力量腰带」；汉字数字、被动语态、缩写、括号和冒号这些按字面扫描的检查，对任何官方卡名都不报。词表列的中文写法里含禁用词的另有两处，见下面「相关、没动的两处」
- **改动**：
  - `scripts/check_translation.py`：新函数 `blank_chinese_card_names()`，把译文里的官方卡名换成等长的空格；第 3 项改读这份文本，提示里的上下文仍按原位置从译文取
  - `scripts/phase_c_check.py`：原来自己写的那段抹卡名的循环换成这个函数，行为不变
  - `references/correction_guide.md` 和 `references/translation_workflow.md`：「力量/强度 → 战力」那一行各加一句备注（卡名里的不算），让模型读到的规则和门禁一致；`AGENTS.md` 讲 `check_translation.py` 的那段补一句禁用词的卡名豁免
  - 新用例 `_t_forbidden_term_inside_card_name`（回归 65 → 66 项，完整性检查 116 → 117 项）
- **验证**：
  - 新用例：卡名出现一次、两次都不报；「力量」作为译文自己的用词报 1 条，上下文取自正确位置；和卡名同一句时只报后者；其他禁用词照报；1364 个官方卡名逐个不报；用一份替身卡名表验证机制本身（两个字的卡名也算）；Phase C 的规则照旧（卡名里的「费」放过，行文里的照报）；真实入口完整和精简两种模式下，「Girdle of Giant Strength is a good card.」译「巨人力量腰带是张好卡。」退出码 0。放到改前的代码上报 FAIL。变异 6 个，全部被断言拦住（Phase C 那条，我第一版的写法留下一行空的 if、整套回归起不来，改成 `surface = surface` 之后才是被断言拦住的）
  - 回归 66 PASS / 0 FAIL、完整性检查 117 PASS，在 3.14.7 和 3.11.15 上各跑一遍
  - 17 组真实译文用新门禁重跑，对 `gate-628e434.json`：17 组逐条相同（没有一篇提到这张卡）
- **相关、没动的两处**：词表列的中文写法里含纠正表的禁用词，照着写会被第 3 项拦（它不看原文）。① `cost/fee (SY Tribute)` 在词表里是「费用/献金」，其中「费用」被拦，完整模式下 Phase C 的 `encn-01` 也会报；写「献金」或「人口」能过。② `thin` 在词表里是「滤牌 / 压缩」，其中「滤牌」被拦；写「抽滤」或「压缩」能过。不是死路，但要不要给词表的写法开口子是规则取舍，等仓库主人定
- **一个已知的取舍**：译文自己的禁用词和紧挨着的卡名共用一个字时，抹掉卡名会连这个字一起抹掉，于是不报。「这张卡能保存活力回春。」改前误报「存活」（横跨「保存」和卡名「活力回春」），改后不报，是对的；「畏惧者：破土而出场率很高。」改前报「出场率」，改后不报，这是一处漏报：中间隔着「的」或标点就照报（「畏惧者：破土而出的出场率很高。」照报）。两种形状结构相同，规则上分不开；按「和卡名共用字的禁用词不报」处理，和 Phase C 抹卡名的既有性质一致（审查者发现，建议不改代码、记在这里）
- **审查**（报告 `review-report-card-name-forbidden-term-1226.md`，不入库）：独立子代理审查首轮 Must 0 / Should 4 / Nice 7，都在第二个提交里处理，检查器的代码没再动（用例改了一条断言）。Should：「相关、没动的一处」其实是两处，漏了 `thin → 滤牌`；那段的措辞不准（「费用」不是锁定的写法，检查不看原文，精简模式只有禁用词一项）；PR 正文要写明和 PR #14 的合并顺序；`translation_workflow.md` 里同一条规则没加备注。Nice 里照办的有：英文摘要点明是哪几项检查；已知取舍记在上一条；对 PR #9 的描述改准（它改的是过时卡名和错字两项）；`AGENTS.md` 补一句；波兰语和俄语的版本行各一处措辞；用例里上下文那条改成整段相等。审查者在 1458 段文本上比过：第 3 项只有含这张卡的 47 段变了，都只是少报卡名里那一处；Phase C 0 段不同。范围外的发现：`load_forbidden_terms()` 按斜线拆词的毛病有三行（「强度 (unit)」「低费 (formal)」「消耗 (formal provision context)」永远匹配不上），所以「这张卡消耗 12。」完整、精简都能过。复审 Must 0 / Should 0 / Nice 5（措辞：PR 正文一个标题还写着一处、两处指代、「漏报」没点明、「代码没动」其实改了一条断言），都在第三个提交里处理；复审者补做的六个变异全部被拦住

## 2026-12-25 — 标点：破折号和冒号默认不用，原文在同一处用了、官方文本自带、格式非要不可的可以留（v1.0.2）

- **背景**：仓库主人 2026-12-25 的要求（原话见 `term_decisions.md` 同日一条），版号定为 `v1.0.2`。这两条规则本来就有，而且比这次说的更严：2026-08-26 定了破折号一律不用，2026-10-26 定了冒号一律不用，原文有也要改写，只有官方卡名自带的冒号可以留。这次是给它们加例外
- **改动**（两个方向、三档同步）：
  - `scripts/translate.py` 的 `STYLE_ENC` / `STYLE_CN` 里 Dash、Colon 两行（翻译包的风格表，lite 的翻译包从同一张表取行）；`SKILL.md` 的两张方向表里这两行与翻译包逐字相同。两行各写三种例外、留下来的冒号用哪种写法；冒号那行写明加在官方名字后面的不算
  - `lite/SKILL.md`、`flash/SKILL.md` 的「禁用破折号」「禁用冒号」两条，`lite/AGENTS.md` 的 No dashes / No colons 两条
  - `references/style_reference.md` 的 Punctuation 一节整节重写：三种例外各一段，官方文本那条写明边界（加在官方名字后面的冒号算行文，转述过的效果文字不算照抄），留下来的用目标语言的形式，原文里的 en-dash 也算破折号；格式保留示例里 `- **Geralt**: strong` 那一句原来要求改成逗号，现在写明照留冒号或改逗号都行
  - `references/correction_guide.md` 第 3 节的「Dash allowed for supplementary clauses」是 2026-08 之前的旧话，和后来的禁令矛盾，改成指向 Punctuation 一节
  - 机器检查没动：门禁不拦行文里有没有冒号或破折号，同 2026-08-26、2026-10-26 的决定。它对冒号只查写法：卡名里的形式，以及「汉字 + 拉丁词 + 半角冒号」要写成中文冒号
- **两处是按最窄的理解落的，仓库主人没有确认**（出过弹窗，没收到回答）：一是「在同一个位置」，他的原话是「除非原文就是使用了」，没有这几个字；二是「必须得使用」的范围，落成时间、比分、链接、代码、Markdown 表格对齐，加上照抄的官方文本。后者的依据：官方中文文本里带「：」的很多（`effect_text.json` 里 2732 条中文文本中 1124 条带「：」，如「部署：…」），只给卡名开例外的话，照抄效果文字就和禁令打架
- **验证**：
  - 新用例 `_t_punctuation_rule_exceptions`（回归 64 → 65 项，完整性检查 115 → 116 项）：四种翻译包（英→中、中→英，各完整和 lite）都带着新的 Dash、Colon 两行；`SKILL.md` 的两行与翻译包逐字相同；lite / flash 的文档都写着例外；七份文件里不再有旧的一律禁用的说法。放到改前的代码上报 FAIL，消息是 `pack style table (encn, Dash) lacks 'Keep one only where the source has'`
  - 回归 65 PASS / 0 FAIL、完整性检查 116 PASS，在 3.14.7 和 3.11.15 上各跑一遍
  - 行为实测（一次、一个模型、11 句短句；一个没见过这次改动的子代理按真实翻译包翻译）：原文有冒号或破折号的 9 句都留在了原位（引出和补充用的 5 句，卡名的冒号 2 句，时间和比分 2 句），原文没有的 2 句都没有添。只是抽查，换模型、换长文不保证一样；效果文字、链接、代码、表格没有测到
  - 门禁（真实入口 `translate.py run`，完整和 lite 两种模式退出码相同）：行文里的破折号，留的还是添的，两个方向都不报；英→中「汉字后面直接跟半角冒号」（「这张卡很强: 光靠它就能赢回合」）和中→英译文里的半角、全角冒号都不报，退出码都是 0；英→中「汉字 + 拉丁词 + 半角冒号」（「我的ID: 是小明」）会被要求改成中文冒号，退出码 1，改成「：」后退出码 0；卡名里的冒号形式写反会被拦，退出码 1
- **复审**（同一个审查者）：Must 1 / Should 0 / Nice 4。Must 是我在修正时新写的一句不实的话——说门禁「会报的只有卡名里冒号的形式」，而我实测过的只有三个例子；行文里「汉字 + 拉丁词 + 半角冒号」门禁也会报。`RELEASE_NOTES.md`（中文和英文摘要）、这一节和 PR 正文里五处同一句话都改准，改之前先复量了 12 句（完整和 lite 各一遍）。Nice：`lite/AGENTS.md` 里一处清单还带着 ratios；用例还剩四处小缝（`lite/AGENTS.md` 冒号条结尾的格式清单、写法句的英文一半、风格参考里效果文字那半句、flash 冒号条的 3:1），补了断言；这一节里一处报错消息的写法；英文摘要少了中文版的两点、两处措辞。都在第四个提交里处理。审查者这一轮自己做了 30 个变异
- **审查**（报告 `review-report-punctuation-1225.md`，不入库）：独立子代理审查首轮 Must 0 / Should 6 / Nice 6，都在第三个提交里处理，之后复审。Should：破折号的例外各处数量不一致（规则行写两种、说明文字写三种；官方数据里没有带破折号的文本，行为上没差别，为了说法一致，规则行也补上「照抄的官方文本」）；「照抄的官方文本」没写边界；没写留下来时用哪种写法（两个方向各有一种字形的行文冒号，门禁不查）；新用例有三类测不到（纠正指南、风格参考第 3 条、lite 条目里的格式清单），补了正向断言；版号和「在同一个位置是我加的」要在说明里写明。审查者在 3.14.7 和 3.11.15 上复跑了回归 65、完整性检查 116，把 11 句实测重数了一遍，做了 20 个变异。范围外没动的既有问题：`cnen-05` 的正则匹配不上它自己举的例子（`Geralt：Igni`）；`english_colon` 的提示语缺了最后的符号；英→中「汉字后直接半角冒号」和「杰洛特:伊格尼法印」这条正则抓不到（后者实测被歧义名那一项拦下）
- **发版**：`v1.0.2`，版号是仓库主人指定的（按 `AGENTS.md` 的版号规则，改变规则本该升次版本号，这次照他给的发）

## 2026-12-22 — 兼容性：回归测试在 Python 3.10 / 3.11 上是语法错误；回归测试起不来时完整性检查改为失败

- **背景**：仓库主人的 Agent 更新到 `v1.0.0` 后报告：`scripts/test_rebuild.py` 第 3095 行的 f-string 表达式部分里有反斜杠，Python 3.12 起才允许；README 和 `AGENTS.md` 写的是 3.10+，在 3.10 / 3.11 上整个文件是语法错误。这一行是 2026-12-20 的提交 `30da4d5`（PR #5 的修正）带进来的。开发机上的默认解释器是 3.14，之前的验证没有在更老的版本上跑过
- **改动**：
  1. `test_rebuild.py`：那一句的源文和译文提成局部变量，f-string 的表达式部分里不再有反斜杠
  2. `health_check.py`：`_run_rebuild_behavior_tests` 导入或运行失败时，原来只给一条 WARN，完整性检查照样打印「All checks passed!」并以 0 退出。改成 FAIL
  3. `AGENTS.md` 的 `health_check.py` 一节写明这两点；`RELEASE_NOTES.md` 和四份 README 同步到 `v1.0.1`
- **验证**：
  - 编译仓库的 16 个脚本：改前在 3.10.20 和 3.11.15 上各 1 个语法错误（就是这一处），在 3.13.3 和 3.14.7 上 0 个；改后四个版本都是 0 个
  - 改后完整跑：3.10.20 和 3.11.15 上回归 64 PASS / 0 FAIL、完整性检查 115 PASS；3.14.7 上完整性检查 115 PASS；`translate.py run` 在 3.10 和 3.11 上各跑 3 句（英→中两句、中→英一句）都以 0 退出
  - 第二处：新的 `health_check.py` 配旧的 `test_rebuild.py`，在 3.11.15 上退出码 1、FAIL 1；旧的状态在同一处是退出码 0、PASS 51、WARN 1
  - 3.10 和 3.11 是 uv 管理的解释器（3.10 临时装在 `/tmp` 里，测完删除）
- **发版**：补丁号 `v1.0.1`——没有新的规则，命令和参数不变
- **审查**（报告 `review-report-py310-fstring-1222.md`，不入库）：独立子代理审查一轮，Must 0 / Should 2 / Nice 4，都在第二个提交里处理。两条 Should：四份 README 的版本句和英文摘要把问题写成了「完整性检查跑不起来」，实际是它跑得完、只少跑回归一节并显示通过；这一版漏了「更新后要注意」——3.10 / 3.11 上回归是第一次真正执行，安装本来有缺陷的会第一次报 FAIL。Nice：`AGENTS.md` 的规则补上真跑回归和解释器从哪来，补丁号规则补上脚本缺陷修复，那一处改成只调用一次 `_gate`，README 中文的后缀例子统一。审查者在 3.10 和 3.11 上复跑了回归 64 PASS 和完整性检查 115 PASS。范围外没动的：仓库没有 CI；在 3.10 / 3.11 上缺卡牌数据表的安装，`v1.0.0` 的完整性检查仍显示通过（实测退出码 0；3.14 上同样的安装本来就报 FAIL、退出码 1）；`health_check.py` 开头的用法行漏了 `--json` 和 `--no-color`

## 2026-12-22 — 版本说明：新建 `RELEASE_NOTES.md`，四份 README 加「最近更新」，`AGENTS.md` 写明发版步骤（合并后打标签 `v1.0.0`、发 GitHub Release）

- **背景**：仓库此前没有版本号、没有标签、没有 Release，只有这一份按日期写的 changelog；四份 README 只在文件树里提了它一句，使用者更新完看不到「这一版改了什么」。仓库主人 2026-12-22 要求补上每个版本的更新日志和说明，并选了「打标签 + Release」和「语义化版本号」
- **改动**：
  - 新建 `RELEASE_NOTES.md`：每个版本一节，写给用这个 Skill 的人看，GitHub Release 的正文取自这里。第一节是 `v1.0.0`（2026-12-22），收 PR #1–#10，按「少读、少返工（翻译包）/ 门禁少误拦 / 规则变了的地方 / 词表纠正 / 删掉的东西 / 已知代价」分节，带英文摘要和更新方法，每条后面标着 PR 号
  - 四份 README 各加「What's new / 最近更新 / Co nowego / Что нового」小节，放在更新方法之后：当前版本号和日期、四条要点、到更新日志和 Releases 页面的链接、查已安装版本的办法（`git describe --tags`）；文件树里加上 `RELEASE_NOTES.md`
  - `AGENTS.md` 加英文的「Releases」一节：每个 PR 合并后发一版的六个步骤和版号规则（1–3 步在带来改动的 PR 里做，4–6 步合并后做）
- **验证**：完整性检查 115 PASS；回归 64 PASS（都在补了数据文件的导出副本上跑）；四份 README 和合并前相比各多 1 个小节、1 行文件树、4 条要点，代码块数和表格行数不变。`RELEASE_NOTES.md` 里新写的「通过 / 被拦」说法，用真实门禁（`translate.py run`）跑了 6 句，结果都和说法一致
- **以后**：旧的改动不补标签；从这一版起，每合并一个 PR 发一版
- **审查**（报告 `review-report-release-notes-1222.md`，不入库；记录写于合并之前）：独立子代理审查。首轮 Must 3 / Should 12 / Nice 11，复审 Must 0 / Should 1 / Nice 4，都在第二个、第三个提交里处理。首轮的三条 Must：`SKILL.md` 的行数用了 PR #1 当时的旧数字（244，现在是 253）；「`git describe --tags` 开头是 `v1.0.0` 就是这一版」不成立（比标签多一个提交时输出 `v1.0.0-1-g…`，同样以 `v1.0.0` 开头）；这一节引用了当时还不存在的审查记录。Should 里要紧的几条：小节标题说「提速」而 PR #1 自己写明没有测出端到端提速；缩写的范围写窄了；「带小写词的描述性卡组名」不准（`deck` 不算）；漏了两处误拦修复、#5 的一处代价和 `--json` 的两处变化；README 俄语把「现起的卡组说法」译成了描述性卡组名，意思反了；`AGENTS.md` 的发版步骤把「改文件」写在「合并后」名下，照字面做会循环。第二个提交的标题把 Nice 写成 9，实际 11 条都改了，提交已推送，不改写历史

## 2026-12-22 — 门禁（中→英）：迪迦纠错只在单独出现时生效；带阵营缩写的英文键，缩写前面的部分出现就算过；模糊比对不再把「已知名字 + 一个汉字」当成卡名

- **背景**：三件都是仓库主人 2026-12-21 晚用问答题裁决的（全文见 `term_decisions.md` 同日末尾 3 行）。都只影响中→英方向：
  用户的 17 组译文都是英→中，这个 PR 对它们逐条相同
- **改了什么**（都在 `scripts/_shared.py` 的中→英提取里；词表没动）：
  1. `get_all_for_text_cn` 第 2 步（纠错表）：旧名只在单独出现时生效（用 PR #9 引入的 `stands_alone`，和英→中那两项检查共用：旧名落在任何一个更长的已知名字里，就不算出现）
  2. `_emit_cn_result`：只有一个英文写法的条目，如果英文键以阵营缩写结尾（`FACTION_ABBREVIATIONS`：sy、sk、nr、mo、ng、st），
     锁表条目的 `aliases` 里加上缩写前面的部分（`stem_before_faction`）。门禁和翻译包本来就把 `aliases` 当作可接受的英文写法，
     所以 `knights nr` 也认 `knights`，翻译包的强制术语表的 Aliases 一栏也会列出 `knights`
  3. `get_all_for_text_cn` 第 3 步（模糊比对）：窗口去掉最后一个字正好是已知名字时跳过
- **为什么第 2 条只用于只有一个英文写法的条目**：以阵营缩写结尾的（中文, 英文）对有 42 个（PR #9 给 `siege nr` 多登记了两行，
  所以比再上一节的 40 多 2），其中 39 个中文键只有一个英文写法（里面有两个是带斜杠的整串「攻城北 / 围攻北」「果实 / 蛆妈」，
  真实中文源文里能出现的是 37 个名字），另外 3 个是多候选——互口岛的 `armor sk`、下雨岛的 `rain sk`、
  吸血鬼的 `vampires mo`，都是 2026-12-18 留下的别名，缩写前面是 armor、rain 这类普通关键词。给它们也加的话，「互口岛很强。」
  译成光秃秃的 `Armor is strong.` 就能过；这三个本来就有自然的英文写法（Armor abuse、Rain deck、vampire），不需要放宽
- **验证**（「通过」「被拦」是术语锁这一层的整句结果；改前是 PR #9 的状态；样本脚本不入库）：
  - 30 句样本改前改后各跑一遍，16 句不同，14 句相同。不同的 16 句分两类：
    - 13 句由被拦变成通过：「大奖迪迦很强。」译 `Jackpot SY is a strong deck.` 或 `Jackpot is a strong deck.`；「火誓者迪迦很强。」
      译 `Firesworn is strong.`；「罪行迪迦很强。」译 `Crimes is strong.` 或 `Lined Pockets Crimes is strong.`；「骑士北这个版本很强。」
      译 `Knights is strong this patch.` 或 `Northern Realms Knights is strong this patch.`；「炼金岛这个版本很强。」译
      `Skellige Alchemy is strong this patch.`；「炼金迪迦这个版本很强。」译 `Syndicate Alchemy is strong this patch.`；
      「攻城北这个版本很强。」译 `Siege is strong this patch.`；「吸血鬼是这套卡组的核心。」译
      `Vampires are the core of this deck.`；「吸血鬼很强。」译 `Vampires are strong this patch.`；「鹰身女妖很多。」译
      `There are many Harpies.`
    - 3 句仍然被拦，只是少了一条违规：「迪迦和大奖迪迦都强。」译 `SY and Jackpot are strong.` 改前报 `大奖迪迦 -> jackpot sy` 和
      `迪迦 -> Syndicate`，改后只剩 `迪迦 -> Syndicate`（单独的迪迦还在）；「罪行迪迦很强。」译 `Lined Pockets is strong.` 或
      `Whatever is strong.` 改前还多一条 `迪迦 -> Syndicate`，改后只剩 `罪行迪迦 -> lined pockets crimes / crimes`
  - 相同的 14 句里该拦的照旧拦：单独的「迪迦很强。」译 `SY is strong.` 仍被报 `迪迦 -> Syndicate`；「骑士北这个版本很强。」译
    `Whatever deck is strong.` 仍被报 `骑士北 -> knights nr`；「鬼画天蛾号船工是张好卡。」两句都仍被模糊比对拦；其余是通过的
    对照：单独的「迪迦很强。」译 `Syndicate is strong.`、「骑士北」译 `Knights NR is strong this patch.`、真写卡名「吸血鬼女是张好卡。」
    译 `Alp is a good card.`、这两张卡打错别的位置的「吸血女女」「鹰身妖妖蛋」，以及英→中 5 句
  - 模糊比对的命中：「吸血鬼是这套卡组的核心。」改前命中 `吸血鬼是 → Alp`，改后无；「鹰身女妖很多。」改前命中 `鹰身女妖很 → Harpy Egg`，
    改后无；打错别的位置的「吸血女女是张好卡。」改前改后都命中 `吸血女女 → Alp`，「鹰身妖妖蛋是张好卡。」改前改后都命中
    `鹰身妖妖蛋 → Harpy Egg`；不相关的「鬼画天蛾号船工是张好卡。」改前改后都命中 `鬼画天蛾号 → The Acherontia`
  - 模糊比对多出来的代价（审查量出来的，作者又量了一遍）：卡名打错后，如果打错的写法恰好长得像「某个已知名字 + 一个汉字」，
    也不再被模糊比对认出。这样的写法有 32 种、涉及 24 张卡，如「炼金术士」打成「炼金岛士」、「玛哈坎捍卫者」打成
    「玛哈坎守卫者」、「骑士随从」打成「骑士北从」。改前 32 种都认得出，改后都认不出。这些句子不一定还被拦，分两种：
    译文里没写那个已知名字的英文时，被它自己的锁拦住——「炼金岛士是张好卡。」译 `Whatever card is good.` 改前报
    `炼金岛 -> alchemy sk` 和 `炼金岛士 -> Alchemist`，改后只报 `炼金岛 -> alchemy sk`；译文写了那个已知名字、没写那张卡时，
    那张卡就没有任何检查了，整句通过——「炼金岛士是张好卡。」译 `Alchemy is a good card.`、「骑士北从是张好卡。」译
    `Knights NR is a good card.`、「玛哈坎守卫者是张好卡。」译 `Mahakam Guard is a good card.`、「法师北会是张好卡。」译
    `Mages NR is a good card.`、「攻城北援是张好卡。」译 `Siege NR is a good card.`，改前都被拦，改后都通过。丢了模糊比对之后，
    这才是真正的坏处：是漏放，不是多拦。另试过一种更窄的做法（只在命中的卡正好等于那个已知名字
    加一个字时才跳过）：32 种都能找回，但普通句子会重新被当成卡——「骑士北从此崛起。」被报 `骑士北从 -> Squire`，
    「攻城北援军到了。」被报 `攻城北援 -> Siege Support`，「法师北会赢。」被报 `法师北会 -> Chapter of Wizards`，
    「精灵松知道的人不多。」被报 `精灵松知 -> Elven Seer`；这四句在现在的规则下都通过。所以没采用，规则照裁决的原话
  - 锁表条目「骑士北」：改前英文 `knights nr`、`aliases` 为空；改后 `aliases` 是 `['knights']`
  - 39 个只有一个英文写法的键逐个量过：中文写成「××这个版本很强。」、英文写成「缩写前面的部分 + is strong this patch.」，
    39 个全部通过
  - 17 组用户译文：对 PR #9 的结果 17 组逐条相同；对 `265e5b9` 仍只有 8 月欧菲尔帖少 1 条（PR #9 带来的）
  - 回归 64 项全过（新增一项），完整性检查 115 PASS / 0 FAIL / 1 WARN（缺 gitignore 的 `pending_terms.md`）；四份 README 的
    用例数和检查项数同步成 64 和 115
  - 新用例 `_t_cnen_false_blocks` 放到改前的代码上报 FAIL（cnen: 迪迦 inside deck nicknames is still taken for the faction nickname）
  - 变异 12 个抓住 11 个；存活的是故意做的（删掉注释）。补的三句各抓住一个去掉阵营缩写的变异；把模糊规则换成上面
    那种更窄做法的变异也被抓住（「骑士北从此崛起。」被当成卡）
- **用例**（63 → 64 项）：新增 `_t_cnen_false_blocks`，三条规则各一段，每段都带「该拦的仍然拦」的对照，外加一条「多候选的条目不放宽」
  （「互口岛这个版本很弱。」译 `Armor is weak this patch.` 仍被报 `互口岛 -> Armor abuse / armor sk / armor spam / Armor Exploit deck`）。
  规则 2 那段六个阵营缩写各有一句（间谍帝、和谐松、成长怪是复审意见补的）。规则 3 那段钉住了规则的边界：卡组名后面接普通字的
  四句（「骑士北从此崛起。」等）通过；「炼金岛士是张好卡。」不再被模糊比对当成炼金术士，但被「炼金岛」自己的锁拦住
- **审查**（报告 `review-report-cnen-false-blocks-1222.md`，不入库）：首轮 Must 0 / Should 2 / Nice 6，除 Nice-5、Nice-6
  （被拦时的提示只写键本身；`stands_alone` 少一句预判，约 0.4 毫秒）不改外，都在第二个提交里处理：
  - Should-1：我把模糊比对的代价写窄了——规则跳过的是「前几个字正好是已知名字」的所有窗口，所以别的卡名打错后恰好长得像
    「已知名字 + 一个汉字」的也认不出（24 张卡、32 种写法），而我写的是「这样的卡名只有这 2 个」「打错别的位置照旧认出」。
    代价按实测写全；审查者提的更窄做法试过，会重新带来同类误拦（见上面），没采用
  - Should-2：六个阵营缩写用例只钉住了三个，去掉 mo、ng、st 整套回归不拦——补了三句
  - Nice：规则 2 的代价补上「缩写前面的部分本身是词条、写到那张卡也算过」；39 个里有 2 个是带斜杠的整串写明；
    `term_decisions.md` 里一句连在一起的补上句号；`AGENTS.md` 写明多候选的条目不加
  - 复审 Must 0 / Should 1 / Nice 5：Should 那条和 Nice-3、Nice-5 在第三个提交里处理，Nice-1、Nice-2 是首轮就不改的两条，
    Nice-4 没改（见本条末尾）。Should 那条是我把「这些句子仍会被里面那个已知名字拦住」写成了
    无条件成立——其实译文写了那个已知名字、没写那张卡时整句通过（漏放），已改准并补上五句漏放的例句；审查者在副本上量了
    更窄的做法，看到同样的误拦，撤回了那条备选改法，并明确合并前不需要用户表态。Nice：审查记录里写明首轮的 Nice-5、
    Nice-6（即 Nice-1、Nice-2）没改（Nice-3）；用例注释里 mispelt 改成 misspelt（Nice-5）。没改的 Nice-4：第二个提交的标题写
    「Should 2 / Nice 6」，按条数读多算了没改的两条，提交已推送，不改写历史
- **已知代价**：
  - 规则 2：「炼金岛」「炼金迪迦」都只要求英文里出现 Alchemy，不再区分阵营（裁决时说过的）。缩写前面的部分多半本身是别的词：
    39 个键里有 30 个是词条（按词条类型算：卡名 7 个键、打法词 19 个、关键词 2 个、术语 2 个），另外 9 个不是。所以译文里
    写到那个词也算满足卡组名的锁，写到那张卡也算：卡名那 7 个键的缩写前面是 jackpot、lined pockets、off the books、
    congregate、siege 五个，例如「盆迪迦不行了。」译 `Lined Pockets is a weak leader.` 通过，「头号大奖是张好卡，
    大奖迪迦不行了。」译 `Jackpot is a good card, but that deck is weak now.` 通过，「账外是张好卡，黑市迪迦不行了。」译
    `Off the Books is a good card, but that deck is weak now.` 通过，「围攻是张好卡，攻城北不行了。」译
    `Siege is a good card, but that deck is weak now.` 通过（这四句改前都被拦）
  - 规则 3：「吸血鬼女」「鹰身女妖蛋」最后一个字打错时不再被模糊比对认出（裁决时说过的）；另有上面「模糊比对多出来的代价」
    那一条——别的卡名打错后恰好长得像「某个已知名字 + 一个汉字」的，也认不出（24 张卡、32 种写法）；译文写了那个已知名字、
    没写那张卡时，这张卡就没有检查了（漏放）

## 2026-12-22 — 词表：攻城北 / 围攻北 两个都认，怀柔 = 怀柔兼济，罪行迪迦中→英也认 Crimes；英→中的「过时卡名」「错字」两项检查不再误报卡名里的旧名

- **背景**：PR #8 之后留给仓库主人的几件，仓库主人 2026-12-21 晚用问答题逐条答完（全文见 `term_decisions.md` 同日各条）。
  这一节是词表和英→中检查的部分；中→英方向的三处改动（`迪迦` 纠错、带阵营缩写的英文键、模糊比对）另开一个 PR
- **裁决**（仓库主人 2026-12-21 晚，问答题）：
  - `Siege NR` 的中文**两个都认**。仓库主人此前原话「其实攻城北就是围攻北，都是卡组名称。其他都对」
  - `怀柔`：**改成「怀柔 = 怀柔兼济」**。「怀柔」是怀柔兼济（Double Cross）的简称；那一行自己的备注就这么写
  - `罪行迪迦` 的中→英：**`Crimes` 和 `Lined Pockets Crimes` 都算**。泛指的罪行迪迦英文是 Crimes（仓库主人 7 月 MD 帖原文
    "devotion versions of Firesworn and Crimes"）
  - 不改的三件：`Lined Pockets Crimes` 的英→中保持现状（译文里有「罪行迪迦」就行，带不带「宝箱」都放行）；
    `Pockets Crimes → 军备罪行` 先不动（仓库主人不确定是不是同一个卡组，原话见 `term_decisions.md`）；
    `competitive_terms.md` 缩写列里的类型标注不改
- **改了什么**：
  - `competitive_terms.md`：`siege nr` 那一行写成 `攻城北 / 围攻北`，后面加两行同义写法的行（每个写法一行）；`lined pockets crimes`
    那一行之后加一行 `Crimes | 罪行迪迦`（缩写栏留空；这一行要留在 `crimes → 罪行` 那一行之后，先登记的那一行决定词条的中文）。
    卡组名行数不变（56），术语与黑话多 3 行（194 → 197）
  - `card_overrides.md`：纠错表「怀柔」那一行的修正后一栏由「战术决策」改成「怀柔兼济」
  - `scripts/_shared.py` 新增 `stands_alone`：一个名字在文本里有没有一次出现不被更长的已知名字盖住。`scripts/check_translation.py`
    里读旧名的两项检查，第 5 项（过时卡名）和第 12a 项（错字），都改成只在旧名单独出现时才报。这是 17 组对比带出来的：
    用户 8 月欧菲尔帖里正确的卡名「怀柔兼济」一直被报 `outdated card name: 「怀柔」→ 「战术决策」`。纠错表 8 条、错字表 6 条里，
    旧名会被更长的已知卡名包含的只有「怀柔」（在怀柔兼济里）和「夜宴」（在女巫夜宴里，两张表里都有）两个
  - `scripts/term_enforcer.py` 的吸收表（`_build_cjk_suppress`）不再收带斜杠的整串：词表一格写了几种写法时（攻城北 / 围攻北），
    整串不是名字；收进去的话，译文照抄这一格反而被拦，提示语和译文一字不差。影响的范围见下面「照抄带斜杠的一格」
  - 文档：`term_decisions.md` 加 6 行（并给 PR #8 那条 Siege 裁决里的遗留说明加了指向）；`AGENTS.md`（同义写法才加第二行；
    一行可以给一个中文第二个英文）；`common_pitfalls.md` Trap 2.2 补一句；四份 README 的术语与黑话行数 194 → 197
- **验证**（「通过」「被拦」是术语锁这一层的整句结果；样本脚本不入库）：
  - 28 句术语锁样本改前改后各跑一遍，11 句不同，其余 17 句逐条相同。不同的 11 句：
    - 英→中 `Siege NR is strong this patch.` 译「围攻北这个版本很强。」被拦 → 通过；译「攻城卡组这个版本很强。」改前改后
      都被拦（报的写法从 `Siege NR -> 攻城北` 变成 `Siege NR -> 攻城北 / 围攻北`）；`Siege and Siege NR are both strong.`
      译「围攻和围攻北都很强。」被拦 → 通过
    - 中→英「围攻北这个版本很强。」译 `Whatever deck is strong.` 改前只报 `围攻 -> Siege`，改后报 `围攻北 -> siege nr`
    - 中→英「怀柔很强。」译 `Double Cross is strong.` 被拦 → 通过，译 `Tactical Decision is strong.` 通过 → 被报
      `怀柔 -> Double Cross`；「怀柔兼济是张好卡。」译 `Double Cross is a good card.` 被拦 → 通过
    - 中→英「罪行迪迦很强。」译 `Crimes is strong.` 或 `SY Crimes is strong.`，改前报 `罪行迪迦 -> lined pockets crimes`，
      改后这把锁满足（仍报 `迪迦 -> Syndicate`，那是中→英那个 PR 要处理的）；译 `Crime Syndicate is strong.` 或
      `Whatever is strong.` 改前改后都被这把锁拦
  - 没变的 17 句里有：`Lined Pockets Crimes` 英→中（「罪行迪迦」「宝箱罪行迪迦」都通过）、`Pockets Crimes` 译「军备罪行」通过、
    `Tactical Decision` 译「怀柔」被报 `Tactical Decision -> 战术决策`、`Crimes trigger Intimidate.` 译「罪行触发恐吓。」通过
  - 风格检查两项的整句结果（`check_translation.check_translation`，改前是 `265e5b9`）：
    - 改后一条提示都没有的 3 句：「还是女巫夜宴更好。」「女巫夜宴。」（改前都被报 `outdated card name: 「夜宴」→ 「女巫夜宴」`），
      「不管配奴役蛮夷、牢狱之灾，还是怀柔兼济，都能触发。」（改前被报 `outdated card name: 「怀柔」→ 「战术决策」`）。
      第一句带原文 `Witches' Sabbath is better.` 走 `check_translation.py` 和 `completeness_guard.py`，改后都是 rc=0
    - 单独写的旧名改前改后各报一条 `outdated card name`：「这张夜宴很强。」「女巫夜宴和这张夜宴都行。」「用沙暴解场。」
      「布洛妮很强。」「伊魅柯很强。」「埃斯特·图尔赛赫很强。」「咯咯哒 艾伯伦特很强。」；「这张怀柔很强。」改前改后也各报一条，
      提示由「怀柔 → 战术决策」变成「怀柔 → 怀柔兼济」。谐音表的「户口岛很强。」改前改后都报 `homophone`
    - 另外两句改前改后结果相同，只是「怀柔」那条提示的文字跟着变：「埃斯特‧图尔赛赫很强。」（U+2027 分隔符）都不报，
      「怀柔（DC）兼济很强。」都被报
  - 照抄带斜杠的一格（`265e5b9` → 本分支）：词表里带斜杠的中文格，`265e5b9` 上 10 个，这个 PR 多了攻城北 / 围攻北。
    译文照抄这一格时，英→中有两类锁以前被拦，现在都通过：
    - 这一格自己的锁。会锁到的有 7 个：先后手 / 硬币、天胡 / 上限发挥 / 狗运、废卡 / 死卡、果实 / 蛆妈 在 `265e5b9` 上照抄就被拦
      （如 `coin flip -> 先后手 / 硬币`）；攻城北 / 围攻北 在修这一处之前也被拦（`Siege NR -> 攻城北 / 围攻北`）；
      AOE / 场面清理 放在句首能过，紧跟在汉字后面（「最大的问题是AOE / 场面清理。」）在 `265e5b9` 上被拦；
      R1/R2/R3 or 小局 一直能过
    - 别的词条的中文恰好是这一格里的一种写法。照抄「费用/献金」时 `cost/fee -> 费用`、`tribute -> 献金`、
      `tribute / tributes -> 献金` 三把锁，照抄「组合技 / 康博」时 `combo/synergy -> 康博` 这把锁，在 `265e5b9` 上都被拦
    只写其中一种写法的，改前改后结果一样：「先后手」「硬币」「天胡」「上限发挥」「狗运」「废卡」「死卡」「果实」「蛆妈」「攻城北」
    「围攻北」「场面清理」「R3 or 小局」都通过；「AOE这个版本很强。」「R1这个版本很强。」「R2这个版本很强。」都被拦
    （英文或数字写法紧贴汉字时词边界不成立，和这次改动无关）
  - 17 组用户译文（`265e5b9` → 本分支，同一份译文、`PYTHONHASHSEED=0`、走完整门禁）：16 组逐条相同；8 月欧菲尔帖少 1 条
    （15 → 14），少的正是 `outdated card name: 「怀柔」→ 「战术决策」`
  - 回归 63 项全过，完整性检查 114 PASS / 0 FAIL / 1 WARN（缺 gitignore 的 `pending_terms.md`）
  - 新断言在旧代码上：第三个提交的测试文件放到 `265e5b9` 上，三项用例都报 FAIL（`_t_cjk_absorb`：a slashed list of
    writings is in the absorb set；`_t_cn_extraction`：围攻北 is not a CN->EN key of siege nr…；`_t_official_keyword_data`：
    encn: '围攻北这个版本很强。' is blocked for Siege NR）。第四个提交的测试文件引用了本分支新增的 `stands_alone`，
    放到 `265e5b9` 上导入就失败；放到第三个提交上，`_t_cjk_absorb` 报 FAIL（stands_alone: a slashed cell counts as a
    longer name that covers its writings），另外两项本来就能过——这一轮加的那几句钉的是已经正确的行为，靠变异证明会报
    （M19、M20、M22）。第一个提交的 `check_translation.py`（只改了第 5 项）配第二个提交的断言也报 FAIL
    （encn: a correct card name is reported，报的是 `typo: 「夜宴」→ 「女巫夜宴」`）
  - 变异 23 个抓住 21 个；存活的 2 个是故意做的（删掉备注，备注列不参与匹配）
- **用例**（用例数不变，仍是 63 项）：`_t_cn_extraction` 加 6 条（围攻北是 `siege nr` 的中→英键；罪行迪迦的英文写法、顺序和
  指向的词条；`crimes` 词条的缩写栏没变；查词「怀柔」得到 Double Cross）；`_t_official_keyword_data` 加四段（Siege NR 的两个
  写法两个方向、怀柔三句、罪行迪迦认 Crimes、风格检查两项的整句结果七句：三句一条提示都没有，四句恰好各一条）；`_t_cjk_absorb`
  加四条（吸收表里没有带斜杠的整串，锁表候选里带来的也没有；照抄斜杠那一格能通过；带斜杠的整串盖不住它里面的写法）
- **审查**（报告 `review-report-table-rulings-1221.md`，不入库）：首轮 Must 1 / Should 3 / Nice 6，都在第二个提交里处理：
  - Must-1：我写了「还是女巫夜宴更好。」改后不报，实测仍然被拦——第 5 项不报之后，同一函数里的第 12a 项（错字，也是只看
    有没有这个写法）接着把它报成 `typo`。没发现是因为新断言和我量样本时都只保留了 `outdated card name` 这一类提示。
    第 12a 项改成同一个判断，断言改成断言整句结果
  - Should-1：`Crimes | 罪行迪迦` 那一行挪位置时行为会变，用例抓不住——用例改成把罪行迪迦的英文写法、顺序和指向的词条都钉住
  - Should-2、Should-3：`term_decisions.md` 里两句说法不准（「英→中用不到这张表」；类型标注「一百多行」「第一个登记」），改准
  - Nice：`Crimes` 那一行的 `SY deck` 标签并进了 `crimes` 词条，去掉；照抄斜杠写法被拦（上面吸收表的改动）；
    「单独出现」的判断只留一份，放在 `_shared.stands_alone`，第 5 项和第 12a 项共用它——第 5 项原来借用术语锁的
    计数函数，会按折叠后的文本找旧名，多出两处文档没写的行为变化
  - 复审 Must 0 / Should 1 / Nice 6，都在第四个提交里处理：
    - Should-1：`stands_alone` 对「同一个名字多次出现」的处理没有被断言钉住——实现是对的（每一次出现都查），但把它改成
      只查第一次出现，用例照样全过。补了两句：「女巫夜宴和这张夜宴都行。」恰好报一条，「女巫夜宴，女巫夜宴，还是女巫夜宴。」
      一条提示都没有
    - Nice：吸收表那处改动的说明数得不全——带斜杠的格是 11 个、会锁到的是 7 个、AOE / 场面清理 紧贴汉字时也被拦、
      别的词条的中文恰好是某一格里的一种写法时也会被连累（费用、献金、康博共 4 把锁）——按重新量的结果重写了上面两段；
      `stands_alone` 自己也把带斜杠的整串排除，不靠调用方传过滤后的表；吸收表里锁表候选那条路同样过滤；
      `Crimes` 那一行缩写栏留空加了断言；`term_decisions.md` 里「速查表」的说法改准（围攻北的例子在翻译规则文字里）
    - 另记一条我自己的错：第二个提交重写这一节时只删了旧节的标题，旧节正文 49 行叠在新节后面，还推了上去；
      第三个提交删掉。以后按行号范围整段替换，提交前对比行数、列出每一节的顶层条目
- **顺带发现（没改）**：
  - 写法紧贴汉字时词边界不成立：`wide removal` 译「AOE这个版本很强。」被报 `wide removal -> AOE / 场面清理`，
    `Round 1/2/3` 译「R1这个版本很强。」「R2这个版本很强。」被报 `Round 1/2/3 -> R1/R2/R3 or 小局`。改前改后都这样
  - 第 12b 项（谐音）仍只看有没有这个写法：表里只有「户口岛」一个键，不落在更长的已知名字里
  - 英→中单独写「怀柔」时，第 5 项现在提示改成「怀柔兼济」；原文如果是 Tactical Decision，要靠卡名锁那条
    `Tactical Decision -> 战术决策` 才看得出该改成「战术决策」
  - `_abbrev_to_en` 是后登记的覆盖先登记的，所以查词 `resolve("SK ARCHETYPE")` 给出的是最后一行带这个标签的卡组（互口岛）
- **留给下一个 PR**：中→英的三处——`迪迦` 纠错只在单独出现时生效；带阵营缩写的英文键，缩写前面的部分出现就算过；
  模糊比对不再把「已知名字 + 一个汉字」当成卡名

## 2026-12-21 — 词表：三行「英文重名、中文不同」的纠正——罪行迪迦只留一个名字，Fruits Midrange 只认破烂怪，cultist 删掉写错的火誓者

- **背景**：PR #7 的审查指出，`competitive_terms.md` 里有 5 行英文与已登记的名字重名而中文不同。逐行查下来不是同一类问题
  （裁决全文见 `term_decisions.md` 同日各条）：
  - 机制：同一个名字再登记一行时，词条保留先登记的中文和类型，这一行只把自己的别名和缩写并进词条；但它自己的中文照样成为
    一个已知的中文名字（吸收表的来源），也成为一个中→英的键。所以这一行的中文对英→中不起作用（生效的是先登记的那个），
    它的别名、缩写和它自己的中文在别处起作用
  - `Lined Pockets Crimes`：打法词行 `lined pockets crimes → 罪行迪迦` 先登记、生效；卡组名行 `Lined Pockets Crimes → 宝箱罪行迪迦`
    在英→中不起作用，却把「宝箱罪行迪迦」登记成了一个已知的更长名字。门禁数「罪行迪迦」时，把「宝箱罪行迪迦」里的那一段当成
    「另一个更长名字里的一部分」吸收掉，算作没出现：用户 6 月评测译文写的「宝箱罪行迪迦 (Lined Pockets Crimes)」被报
    `Lined Pockets Crimes -> 罪行迪迦`（不带括号英文注释时报 `term_missing_or_literal`，带注释报 `term_left_untranslated`）
  - `Fruits Midrange`：反向词表的 `破烂怪 → Fruits midrange` 先登记、生效；卡组名行 `Fruits Midrange → 传统破烂岛` 在英→中不认。
    用户 6 月评测译文在卡组名单里写的「传统破烂岛 (Fruits Midrange)」没被拦，只是因为同篇别处还有 2 处单独的「破烂怪」
  - `cultist`：两行都在 `competitive_terms.md` 里。`cultist → 邪教徒` 在前、生效；`cultist → 火誓者 | SK archetype` 在后，
    中文写错了：卡库里 `Firesworn` 才是「火誓…」（火誓书吏、火誓狂热者），`Cultist` 是「邪教徒 / 教徒」（斯瓦勃洛邪教徒、
    梅路辛教徒），词表另有 `firesworn → 火誓者`。后一行并进词条的只有 `SK archetype` 标记，它的中文成了「火誓者」的又一个
    英文：中→英把「火誓者」译成 `Cultists` 能过
- **裁决**（仓库主人 2026-12-21，原话）：
  - 罪行迪迦：「你要知道这两个词的关系，罪行迪迦是一个卡组种类名称，意思为“卡组中使用大量罪行卡为核心的辛迪加阵营卡组”。
    那么之后或者之前加入其他的名词只是为了说明这种卡组有各种具体的变体，比如带宝箱的罪行迪迦就是宝箱罪行迪迦，
    带鬼面天蛾号的罪行迪迦就是罪行迪迦配鬼面天蛾号」
  - 破烂怪：「只认破烂怪。破烂怪专门指带了果实领袖的怪兽卡组，特点是有很多没效果但是点数很大的单位卡，所以被称为破烂怪；
    破烂岛也是一样的意思，指有很多无效果但是点数很大的单位的群岛卡组」
  - cultist：问答题选了「删掉火誓者那行」，只留「邪教徒」，`SK archetype` 标记挪到这一行
  - Siege：「这个要看具体的语义，比如用在卡组名称上面，就作为“围攻”使用，作为单独词条说明使用就用“攻城”」；
    确认边界时把 Siege NR 归到了词条用法，仓库主人更正：「其实攻城北就是围攻北，都是卡组名称。其他都对」
- **改了什么**（代码没改）：
  - 卡组名小节删两行：`Lined Pockets Crimes → 宝箱罪行迪迦`、`Fruits Midrange → 传统破烂岛`
  - 删掉 `cultist → 火誓者` 那行，`SK archetype` 标记挪到 `cultist → 邪教徒`，备注里写明火誓者是 Firesworn
  - 两处备注写明关系，免得以后有人加回来：`lined pockets crimes` 那一行（罪行迪迦 is the deck type, words around it only
    name a variant），反向词表 `破烂怪` 那一行（破烂怪 is the Monsters deck with the Fruits leader; 破烂岛 is the Skellige
    deck of the same kind）。备注列不参与匹配（变异里试过，删掉备注门禁结果不变）
  - `AGENTS.md` 在 `competitive_terms.md` 那一条补了：同名再登记时词条保留先登记的中文和类型，那一行只并入自己的别名和缩写，
    但它自己的中文照样成为已知中文名和中→英的键
  - 顺带修正：`term_decisions.md` 里 Armor abuse 那一行（上一节）在单元格和反引号里写了竖线，Markdown 表格把它拆成了 8 格；
    改成不会拆格子的写法，内容不变
  - 四份 README 的行数同步（各两处）：卡组名 58 → 56，术语与黑话仍是 194。数法是加载器能登记的行（卡组表
    `english_deck_name / community_chinese` 的行数；其余能登记的行算术语与黑话）。按这个数法，`41cc349` 上是 58 / 194，
    和 README 一致；PR #7 加了 `Armor abuse` 那行后是 58 / 195，README 没跟着改；这次删掉两行卡组名和
    `cultist → 火誓者` 一行，是 56 / 194
  - 四份 README 的卡组名示例表里 `Lined Pockets Crimes` 一行由「宝箱罪行迪迦」改成「罪行迪迦」，和词表一致
    （示例表五行逐行对过词表里生效的中文）
- **验证**（下面的「通过」「被拦」都是术语锁这一层的整句结果）：
  - 罪行迪迦，英→中：`Lined Pockets Crimes is strong this patch.` 译「宝箱罪行迪迦这个版本很强。」、译
    「宝箱罪行迪迦 (Lined Pockets Crimes) 这个版本很强。」通过（改前这两种写法都被报 `Lined Pockets Crimes -> 罪行迪迦`）；
    译「带宝箱的那套罪行迪迦这个版本很强。」改前改后都通过；`Lined Pockets Crimes with Acherontia are strong.` 译
    「罪行迪迦配鬼面天蛾号很强。」改前改后都通过；译「盆满钵满罪行这个版本很强。」、译「辛迪加罪行这个版本很强。」改前改后
    都只报 `Lined Pockets Crimes -> 罪行迪迦`
  - 罪行迪迦，中→英：「宝箱罪行迪迦很强。」译 `Lined Pockets Crimes is a strong Syndicate deck.` 改前改后都通过；译
    `The treasure-crime deck is strong.` 改前改后都被拦，报的条目名从「宝箱罪行迪迦」变成它所含的「罪行迪迦」。这个中文源文的
    锁表里 `Syndicate` 是另一把锁要的（见下面「留给用户」第二件）
  - 破烂怪，英→中：`Fruits Midrange is strong this patch.` 译「破烂怪这个版本很强。」改前改后都通过；译「传统破烂岛这个版本
    很强。」改前改后都只报 `Fruits Midrange -> 破烂怪`；带修饰的「破烂怪」（译「传统破烂怪这个版本很强。」）改前改后都通过。
    中→英：「破烂怪这个版本很强。」译 `Fruits Midrange is strong this
    patch.` 改前改后都通过；「传统破烂岛这个版本很强。」译 `The Skellige jank deck is strong this patch.` 改前被报
    `传统破烂岛 -> Fruits midrange`，改后通过——「传统破烂岛」不再是 Fruits Midrange 的中文，不再锁
  - cultist，中→英：「火誓者这个版本很强。」译 `Firesworn are strong this patch.` 改前改后都通过；译 `Cultists are strong
    this patch.` 改前通过，改后被报 `火誓者 -> firesworn`。「邪教徒这个版本很强。」译 `Cultists are strong this patch.`
    改前改后都通过。英→中 `SK cultist is strong.` 译「岛邪教徒很强。」改前改后都通过（标记还在）；`cultist` 是单个词，
    英→中本来就不锁
  - 17 组用户译文（`6449cbd` → 本分支，同一份译文、同为 `PYTHONHASHSEED=0`，走完整门禁）：只有 6 月评测译文少 1 条
    （`Lined Pockets Crimes -> 罪行迪迦`），371 → 370；其余 16 组逐条相同
  - 回归 63 项全过，完整性检查 114 PASS / 0 FAIL / 1 WARN（用例数和检查项数都不变；WARN 是缺 gitignore 的
    `pending_terms.md`，与改动无关）。`_t_official_keyword_data` 加的断言在 `6449cbd` 上报 FAIL（`a variant of 罪行迪迦 is
    registered as a name of its own: ['宝箱罪行迪迦']`）；只做第一个提交（删罪行迪迦那一行）之后仍报 FAIL
    （`传统破烂岛 is registered as a name: it is the Skellige deck, not Fruits Midrange`）
  - 变异（源仓库的 `.scratch/rows-1221/author/r1221b_mutations.py`，不入库）：17 个里抓住 15 个。抓住的：把删掉的三行原样加回来、换一个英文键加回来、
    加回来一个别的变体写法（罪行迪迦、破烂怪各一种；在反向词表里另登记一个键指向含「破烂怪」的名字也算）；把生效的中文换成
    别的写法（罪行迪迦、破烂怪、cultist）或列出两个写法（罪行迪迦、破烂怪）；把生效的中文删掉；去掉 cultist 的
    `SK archetype` 标记。存活的 2 个是故意做的：删掉那两处备注，用例照过，说明备注列不参与匹配
  - 一处中→英的副作用（审查发现）：中文源文里同时出现「宝箱罪行迪迦」和单独的「罪行迪迦」（或「宝箱罪行迪迦」出现两次）时，
    锁表会多一个 `罪行` 的碰撞条目（`crimes` / `crime` 两个候选）；门禁结果实测不变。「罪行迪迦」自己出现两次时本来就会这样，
    删行后多了一种触发的组合
- **用例**（用例数不变，仍是 63 项）：`_t_official_keyword_data` 加了三段——罪行迪迦：词表里不再有含它的更长名字，带修饰的写法
  英→中整句通过，不带它的写法只报这一条，中→英带修饰的写法仍要求 Lined Pockets Crimes；破烂怪：「传统破烂岛」不再是已知名字
  也不是中→英的键，含「破烂怪」的更长已知名字只有词表里原有的四个卡组名（再加一个就会像「宝箱罪行迪迦」那样把它吸收掉；
  词表以后新加一个合法的、含「破烂怪」的卡组名时，要把名字加进这份清单，用例注释里写了），
  带修饰的「破烂怪」英→中通过，英→中只锁「破烂怪」；cultist：词条是「邪教徒」且带 `SK archetype`，「火誓者」的英文里不再有
  cultist，中→英只认 firesworn
- **审查**（报告 `review-report-dup-rows-1221.md`，不入库）：
  - 首轮（对第一个提交）Must 1 / Should 2 / Nice 4，都在第二个提交里处理：`AGENTS.md` 里「后一行只往词条里加东西」说反了，
    改准；changelog 的「通过」补上限定并换例句；其余四行的结论登记进裁决记录；siege「没出现过」写准；补上中→英的副作用；
    说明 WARN 是什么
  - 复审（对第二个提交）Must 0 / Should 1 / Nice 2，都在第三个提交里处理：破烂怪那段原来只查「传统破烂岛」这一个串，
    换一个变体写法加回来就挡不住——补上和罪行迪迦对称的断言（含「破烂怪」的更长已知名字只有那四个）和一条带修饰的
    「破烂怪」通过的断言；用例里条件与消息各调一次 `_gate` 的 4 处改成只调一次，PASS 消息续行的缩进改回和 `6449cbd` 一样
    （21 格）；changelog 两处措辞改准（变异清单里原先多算了「破烂怪换成别的写法」，现在补上了；「另一把锁」说成是这个中文
    源文的锁表里的）
  - 终审（对第三个提交和「留给用户」的补充）Must 0 / Should 1 / Nice 3，都在第七个提交里处理：「没报的 3 个」里
    `armor sk`、`rain sk` 其实仍被拦（要的是 Armor abuse / Rain deck），说法改准；指向的裁决条目写明是 2026-12-18 的；
    破烂怪那段的清单式断言在用例注释和这里都写明「新加合法卡组名时同步清单」；PR 正文的标题写明编号
  - 补核（README 同步 + 终审意见的处理）Must 0 / Should 0 / Nice 1，在第八个提交里处理：指向草稿脚本的路径写明在源仓库的
    `.scratch/` 下
  - 复审时审查者遇到过一次、之后没再出现的失败（`the registered alias stopped passing for '互口岛这个版本很弱。'`，当时三个
    任务并行），根因没查到。作者做的一个实验（源仓库的 `.scratch/rows-1221/torn_table.py`，不入库；审查者补核时重跑属实）：
    把 `competitive_terms.md` 截到 `cultist` 那一行之后，用例报的就是这一条——门禁每次建锁都另起子进程从磁盘重读词表，
    词表只写了一半时读到的是半份（自然写法 Armor abuse 来自反向词表、照旧通过，别名 armor sk 来自被截掉的那一行、被拦）。
    这个实验只说明读到半份词表会得到一模一样的失败，不说明那一次确实读到了半份：按审查者的记录，那份副本是他的脚本
    串行准备的（删旧目录、整份拷贝、改写词表、再起子进程），没有别的任务往里写
- **没有改的两行**（仓库主人裁决，现状就是对的）：
  - `siege`：打法词行 `siege → 攻城` 被同名卡牌 `Siege → 围攻` 盖住，英→中不生效。首字母大写的 `Siege decks`、`Siege lists`、
    `Siege archetype` 被当成卡牌锁成「围攻」：译「围攻卡组」（`Siege archetype` 译「围攻体系」）通过，译「攻城卡组」被报
    `Siege -> 围攻`。按裁决，卡组名里的 Siege 指的就是卡牌「围攻」的卡组。其它写法照旧：当词条用的 `Siege engines` 译
    「攻城器械」、`Siege Master` 译「攻城大师」通过；`Siege NR` 也是卡组名，词表里写的是「攻城北」，译「攻城北」通过
    （攻城北就是围攻北）。这三种卡组名写法在用户 17 篇里没出现过
    （`Siege Master` 6 次、小写 `siege engines` 1 次不受影响）
  - `highroll`：后一行 `highroll → 上限发挥` 的中文是前一行（`天胡 / 上限发挥 / 狗运 → highroll`）列出的写法之一。
    `You need to highroll to win.` 译「天胡」「上限发挥」「狗运」改前改后都通过
- **留给用户**：
  - `Siege NR` 现在只认「攻城北」，译「围攻北」被报 `Siege NR -> 攻城北`。仓库主人说「攻城北就是围攻北，都是卡组名称」。
    让门禁两个都认，得让「一个词条列多个中文写法」在中→英和吸收表两处都跟上（现在斜杠写法只在英→中拆开），不是改一行数据
    能办到的，另开改动
  - 中→英方向（审查者顺带发现，既有行为）：`迪迦` 是 `Syndicate` 的社区叫法，纠错层只看中文源文里有没有「迪迦」。中文里出现
    任何一个以「迪迦」结尾的卡组名（词表里有 11 个：大奖迪迦、罪行迪迦、火誓者迪迦等），都会要求英文译文里有 `Syndicate`：
    「罪行迪迦很强。」译 `Lined Pockets Crimes is strong.` 被报 `迪迦 -> Syndicate`，英文里带上 `Syndicate`
    （`Lined Pockets Crimes is a strong Syndicate deck.`）就通过。17 组译文都是英→中，不受影响
  - 中→英方向另一类既有行为（核对上一条的例句时量到）：英文键以阵营缩写结尾的条目有 40 个（按 `sy`、`sk`、`nr`、`mo`、
    `ng`、`st` 六个缩写数，不含阵营名 `Neutral`；如 `jackpot sy`、`firesworn sy`、`siege nr`、`alchemy sk`）。「大奖迪迦很强。」
    译 `Jackpot Yago is a strong Syndicate deck.` 被报 `大奖迪迦 -> jackpot sy`，写成 `Jackpot SY is a strong Syndicate deck.`
    才通过。40 个逐个量过（中文源文写这个词，英文写去掉阵营缩写的样子，如 `Jackpot is a strong deck.`）：37 个被自己这个键
    的锁拦。另外 3 个没被自己这个键报：`armor sk`、`rain sk` 仍然被拦，只是要的是英文列里的 Armor abuse / Rain deck
    （这两个键是 2026-12-18 留下的别名，见 `term_decisions.md` 2026-12-18 的条目）——译 `Armor is a strong deck.` 被报
    `互口岛 -> Armor abuse / armor sk / armor spam / Armor Exploit deck`，译 `Rain is a strong deck.` 被报
    `下雨岛 -> Rain deck / rain sk`；`vampires mo` 不报，「吸血鬼」在中→英索引里另有英文 `vampire`，译文里有 `Vampire`
    就满足（这句译文仍会被下面那条模糊比对拦住）。2026-12-18 只改了互口岛 / 下雨岛 / 蛆妈 三个，其余没动；17 组译文都是
    英→中，不受影响
  - 中→英方向的模糊比对会误拦（既有行为）：提取时把源文里每 4–6 个汉字的窗口和卡名比，编辑距离为 1 就当成那张卡。
    「吸血鬼女」（Alp）和「鹰身女妖蛋」（Harpy Egg）去掉最后一个字都是另一个已知的名字，于是中文里「吸血鬼」「鹰身女妖」
    后面跟一个汉字就会被当成这两张卡（十个不同的汉字都量过，结果一样；以这两个词开头的更长已知名字也只有这两张卡）：
    「吸血鬼很强。」译 `Vampires are strong this patch.` 被报 `吸血鬼很 -> Alp`，
    「鹰身女妖很强。」译 `Harpy is strong.` 被报 `鹰身女妖很 -> Harpy Egg`。这样的卡名在模糊比对的 727 个里只有这 2 个
    （按「去掉最后一个字是已知名字」数）；别的形式的误拦没有量。17 组译文都是英→中，不受影响
  - `competitive_terms.md` 缩写列里有一百多行填的是类型标注（`SY deck`、`SK archetype`、`SY leader` 这类），门禁把它们当缩写
    处理，影响没有实测（审查者顺带发现）。术语锁这一层试了两句，看不出影响：`SK cultist is strong.` 译
    「SK archetype 邪教徒很强。」报的是 `SK -> 史凯利格`，「邪教徒这个版本很强。」译 `It is of the SK archetype.` 被报
    `邪教徒 -> cultist`；缩写在别的路径上（比如认打法词）起什么作用没有量。按「阵营缩写 + deck / archetype / leader /
    strategy / mechanic / resource」数是 111 行；口径略有出入：不算 `SY/ST` 是 110，再算上 `NG/SY`、`Neutral` 是 113

## 2026-12-21 — 门禁：`Armor abuse (SK)` 按互口岛处理；用户确认四条边界保持现状

- **背景**（仓库主人 2026-12-21 用问答题答复，全文见 `term_decisions.md` 同日各条）：
  - `Armor abuse (SK)`：三份速查表（`lite/SKILL.md`、`lite/AGENTS.md`、`flash/SKILL.md`）都写着 `Armor abuse (SK) → 互口岛`，
    门禁却只认词表里的 `armor spam`、`armor sk`。原文写 `Armor abuse (SK) is strong this patch.`、译文照速查表写
    「互口岛很强。」会被拦，要求括号里的 SK 写成「史凯利格」；同一句写成 `Armor spam (SK)` 就能过。用户选了「词表收进
    Armor abuse」，速查表不动
  - 另外四件同时确认保持现状，都不改代码：「北方」「群岛」单独出现不算全称；「<关键词或阵营术语> with <一张卡>」的句子
    继续按现起的卡组名处理；锁表条目保持原文首次出现的顺序（上一节 PR 的延伸）；描述性卡组名不强制
- **改了什么**：
  - `competitive_terms.md`：在 `armor spam` 后加一行 `| Armor abuse | 互口岛 | SK archetype | … |`。`Armor abuse` 这个名字
    原本由 `reverse_terminology_map.md` 先登记成普通术语（2026-12-18 定的中→英写法）；同一个键再登记时只合并别名和缩写，
    类型以先登记的为准（`TermAuthority._register`），所以这一行只是给它并进「SK archetype」这个标记
  - `_shared.py` 的 `_deck_name_spans`：认「某一阵营的打法词」时不再要求词条类型是 competitive，只看缩写列有没有
    「<阵营> archetype」——函数的说明文字本来就是这么写的。不去掉这个判断，上面那一行不生效。按代码能匹配的口径
    （缩写恰好是「某个已登记阵营 + archetype」），带这种标记的词条从 45 个变成 46 个：45 个是 `competitive_terms.md` 的行
    （其中也有 `rain` 这种既是关键词、又是史凯利格打法的词，`SK Rain is strong.` 译「下雨很强。」照旧通过），第 46 个是
    `Armor abuse`——它的词条由
    `reverse_terminology_map.md` 登记，类型仍是 terminology，只是并进了标记。卡名词条不带这种标记（用例里有断言）。`reverse_terminology_map.md` 里
    互口岛那一行的备注补了一句：`competitive_terms.md` 的 `Armor abuse` 行只给这个词条并进标记
  - 三份速查表没动
- **验证**：
  - `Armor abuse (SK) is strong this patch.` 译「互口岛很强。」通过，小写的 `armor abuse (SK)` 同样。SK 另有单独出现时仍只认
    全称（`SK is strong this patch. Armor abuse (SK) is strong too.` 译「互口岛很强。」仍报 SK）；SK 留在译文里照报
    （`SK 的互口岛很强。`）。中→英方向期望的英文仍是 `Armor abuse / armor sk / armor spam / Armor Exploit deck`
  - 17 组用户自己译过的文章（`41cc349` → 本分支，同一份译文、同为 `PYTHONHASHSEED=0`，走完整门禁）：17 组的通过与否、
    违规条目逐条相同（少 0 条、多 0 条）。17 篇原文里都没有 armor abuse
  - 回归 63 项全过，完整性检查 114 PASS / 0 FAIL / 1 WARN（用例数和检查项数都不变）
  - 新断言在 `41cc349` 上：`_t_faction_abbreviation_in_deck_names` 报 FAIL
    （`a faction abbreviation inside a deck name is blocked: 'Armor abuse (SK) is strong.': ['SK -> 史凯利格']`）；
    `_t_official_keyword_data` 在旧代码上也 PASS，它新加的那几条是防回归的
  - 变异（`.scratch/r1221_mutations.py`，不入库）：10 个抓住 9 个。存活的 1 个是把词表那一行的英文改成小写——等价变异，
    同一个名字的写法以先登记的表为准
- **审查**（报告 `review-report-armor-abuse-1221.md`，不入库）：
  - 首轮 Must 0 / Should 5 / Nice 3，第二个提交处理。Should：中→英期望的英文改成逐字比较（原来只查子串，顺序变了也过）；
    补上「缩写在打法词之后单独出现」的句序（`Armor abuse (SK)`、`Armor spam (SK)` 各一条，后者是 main 上就有的缺口）；
    `term_decisions.md` 里「7 月以后的译文都写全称」和「Order（精准指令）」两处说法改准；词表新行的中文列补了断言
    （写成别的中文时中→英会多一把硬锁）。Nice：`AGENTS.md` 的说法改成「打法词前后的缩写都算」，加了一条「卡名和卡组名
    词条不能带 archetype 标记」的断言，`reverse_terminology_map.md` 那一行的备注补了一句同步说明
  - 复审（`8883dd5` → `929f245`）：首轮 8 条全部到位；修正新带进 Should 1 / Nice 2，都是措辞——这一节里「没有卡名或
    关键词带这种标记」不属实（`rain` 就带标记），「全是 `competitive_terms.md` 的打法词行」对 `Armor abuse` 不准，
    `AGENTS.md` 里「换行结束卡组名」对一个既有情形不成立（`NR` 换行后接 `Devotion Knights`，它本身是词表里的卡组名）。
    第三个提交改准这三处
  - 增量核对（`929f245` → `98810e9`）：Should 0 / Nice 1，剩下的是三处措辞——本段对第二个提交的描述、`SK Rain` 的指代、
    数法里 `deck` / `decks` 的例外；第四个提交改准
- **用例**（用例数不变，仍是 63 项）：`_t_faction_abbreviation_in_deck_names` 加了 `Armor abuse (SK)` 与小写写法译互口岛通过、
  写全称也通过、SK 留在译文里报、SK 在打法词之前或之后另有单独出现仍要求全称、卡名和卡组名词条不能带 archetype 标记；`_t_official_keyword_data` 加了中→英期望的英文逐字等于 `Armor abuse / armor sk / armor spam / Armor Exploit deck`，
  以及 `Armor abuse` 只从「互口岛」这一种中文被要求

## 2026-12-20 — 门禁报告的条目顺序固定，删 `--date` / `--type`

- **背景**（仓库主人 2026-12-20 的两条裁决，即 2026-12-19「精简」一节「留给用户」的两项）：
  - 门禁报告里条目的先后顺序每次运行可能不同，改成固定的。规则：能定位到译文位置的条目按在译文里出现的位置排，
    其余按术语名排；在该排序的地方显式排序，不固定 `PYTHONHASHSEED`，不加开关
  - `--date` / `--type` 没有任何逻辑用到，连参数一起删
- **改了什么**：
  - 顺序随哈希种子变化的来源共 7 类（按条目 / 机制计），逐类改成显式排序：
    - `check_translation.py` 四处：`check_english_residue` 的英文候选、译文漏掉的链接、汉字数字、缩写，结果原来放进
      集合再遍历。新增 `_in_text_order`（按在文本里首次出现的位置排，文本里找不到的排在后面、按名字），四处都用它。
      术语检查的条目仍按检查类别分组（类别顺序不变），类别内是各自的原有顺序或译文位置
    - `check_translation.py` 的 `check_chinese_residue`：原来按名字长度降序，也改用 `_in_text_order`。随排序存在的
      `reported` 集合一并删除——键各不相同，那个判断从来不会命中
    - `term_enforcer.py`：违规原来按锁表顺序输出。`enforce_terms` 现在返回前排序：译文里还留着源文形式的
      （`found_in_translation`；没有时看锁定的术语本身，如裸的歧义基础名）按该形式在译文里首次出现的位置排，
      术语缺失的排在后面、按术语名。定位和取上下文片段用同一个匹配（`_first_occurrence`，
      `get_context_snippet` 改为调用它）；留在译文里的缩写带着处数（`GN ×2`），定位时去掉处数。非中文形式用
      ASCII 边界 `(?<![A-Za-z0-9])…(?![A-Za-z0-9])`（原先的 `\b` 把汉字当词字符，紧贴汉字的 `两张GN卡组` 会被
      当成找不到），单字中文形式也按子串定位；这类违规的 `context` / `offending_quote` 以前是空，现在有片段
    - `_shared.py` 的 `get_all_for_text`：候选按（长度降序、小写）排序，只差大小写的两个候选（原文的
      `Lined Pockets Crimes` 和词表记录的小写 `lined pockets crimes`）并列，集合先吐出谁，谁就成为锁表的键。
      排序键加上候选本身，成为全序，原文的拼写胜出（大写字母排在小写前面）
    - `_shared.py` 的 `get_all_for_text_cn`：模糊匹配的窗口原来放进集合再遍历，同一长度的几个错拼命中谁先谁后
      随种子变，命中超过上限（25）时留下哪些也随种子变。改成按在原文里首次出现的顺序
    - `_shared.py`：`get_all_for_text` / `get_all_for_text_cn` 的返回值经 `_text_order` 排序——锁表条目
      （`context_lock.py`）按术语在原文里首次出现的位置排，原文里找不到的排在后面、按术语名。原来沿用抽取的顺序
      （长名在前，再是变体）。`pre` 的术语列表、翻译包里跟着锁表顺序走的几节，随之变成原文顺序
    - `effect_verifier.py`：`_cards_in_source` 的候选原来是集合，`finish --json` 里 `effect_check.not_found_terms`
      的顺序随种子变。改成按在原文里出现的位置排
    - 说明（已知限制）：`_text_position` 按字面（不区分大小写、整词边界）找术语在原文的位置；原文写成复数等
      变形（`Rot Tossers` 对锁表里的 `Rot Tosser`）时找不到字面位置，该锁表条目固定地排在后面、按术语名——仍然
      确定，不影响内容
  - `phase_c_check.py`、`completeness_guard.py` 没有改：前者自己不遍历集合，encn-05 / cnen-03 的残留条目取自
    `check_translation` 的顺序；后者只把各检查的列表拼起来
  - `--date` / `--type`：`translate.py` 的 `prepare`、`run` 和 `auto_pipeline.py` 的 `pre` 两个参数删除；翻译包的
    `- **Date**` / `- **Type**` 两行、`prepare` 和 `pre` 的 JSON 里的 `date` / `type` 字段删除；只为它们存在的
    参数传递和签名（`build_pack`、`pre_translation`、`cmd_prepare`、`cmd_run`）一并删除。带这两个参数的旧命令
    现在是参数错误（退出码 2）
  - 文档：`AGENTS.md` 的 `pre` 一节去掉两个参数，JSON 示例去掉 `date` / `type`；`translation_workflow.md` 的
    Step 0 不再说翻译包带文章日期和类型，对应的两条清单删除，留一句指向 `version_map.md`
- **验证**：
  - 证明脚本 `.scratch/od_prove_order.py`（不入库）：四组输入，各自用 `PYTHONHASHSEED=0..5` 跑
    `completeness_guard.py --json --verbose-terms`、`auto_pipeline.py pre`、`translate.py prepare --json`
    （连翻译包文件和锁快照的 terms）、`translate.py finish --json`，每条 6 次，数不同输出的种数（修改前 → 修改后；
    修改前是 PR #5 合并后的 main `68cff0b`，与 PR #5 分支尖端 `e7aa8da` 同一棵树）：
    - `samples/` 那一对（英→中）：guard 1 → 1，pre 4 → 1，prepare 4 → 1，finish 6 → 1
    - 英文原文（卡名和链接多）+ 留了不少英文的译文（英→中）：guard 6 → 1，pre 2 → 1，prepare 2 → 1，finish 6 → 1
    - 中文原文 + 英文译文（中→英）：guard 2 → 1，pre 4 → 1，prepare 4 → 1，finish 1 → 1
    - PR #5 几条新规则各占几处的一篇（英→中：GN 在卡组名里和单独出现、阵营缩写、现起的卡组说法、误拼和复数的
      卡名，译文里留着 GN / NR / NG / SK 和几处英文）：guard 6 → 1，pre 1 → 1，prepare 1 → 1，finish 6 → 1
    修改前 16 种输出里 12 种有 2 到 6 个版本，修改后 16 种都只有 1 个版本。`pre` 的 `lock_path` 是随机临时文件名、
    锁快照的 `created_at` 是时间戳，比较时前者换成固定值、后者去掉，其余逐字节比较
  - 内容和条数（`.scratch/od_compare_content.py`，不入库；修改前后同为 `PYTHONHASHSEED=0`，条目按内容排序后比）：
    四组输入五项检查的 passed、issue_count、条目内容全部相同（term_authority 条数 23 / 20 / 13 / 15）；
    `finish` 汇总的违规条数和内容（23 / 76 / 22 / 30 条）、`effect_check`（34 / 9 / 0 / 2 条）相同；翻译包的行
    （378 / 240 / 128 / 184 行，不计 Date / Type 两行）相同。唯一的内容差别是锁表键的拼写：同一个名字在原文和词表里
    大小写不同的条目，修改前键随种子在两种拼写之间摆动，修改后固定为原文的拼写。`samples/` 涉及 3 个键
    （`Fruits midrange` 在种子 0、1、2 是小写，3、4、5 是大写；`pro rank` 相反；`Lined Pockets Crimes`
    只有种子 1 是小写），英→中那组涉及 1 个键（`lined pockets crimes` 在种子 0、1、2 是小写，3、4、5 是大写）。
    这个键对应的一条 term_authority 违规，`term` 和 `found_in_translation` 两个字段随之变成原文的拼写
  - 17 组用户自己译过的文章（英→中；同一份译文走 `translate.py prepare` + `finish` 真实入口）：
    - 修改前后同为 `PYTHONHASHSEED=0`：每组通过与否、违规条数、五项检查的条目条数全部相同，翻译包的行相同，
      只是顺序不同。唯一一处条目字段差别在 8 月 MD 帖：那条 `GN`（`GN ×3`）违规的 `context` / `offending_quote`
      从空变成有片段（`…（GN莱里亚强弩手）…`）——紧贴汉字的缩写现在能定位了；仍是同一条违规
    - 各用 `PYTHONHASHSEED=0..5` 跑 6 遍（`.scratch/od2/prove17.py`，不入库）：修改前 17 篇里 16 篇的门禁报告随
      种子变（多数是 6 次运行 6 个版本），4 篇的锁表条目顺序随种子变，1 篇（6 月评测译文）连条目内容也随种子变
      （锁表键的拼写）；修改后 17 篇的报告、锁表条目顺序、条目内容都只有 1 个版本
  - 新断言在合并前的代码上会报：`git archive <合并前的提交>` 导出的隔离副本（拷进两个数据文件）放进新的
    `scripts/test_rebuild.py` 跑。在 PR #5 合并后的 main（`68cff0b`，与分支尖端 `e7aa8da` 同一棵树）之上是
    58 PASS / 5 FAIL。2 项新用例按行为 FAIL（报错原文见「用例」）；
    另外 3 项（`_t_pack_context_and_ambiguity`、`_t_pack_and_gate_agree_on_collisions`、
    `_t_pack_skips_repeated_cards_and_empty_advice`）FAIL 是因为它们按新签名调用 `build_pack`，旧代码上报
    `TypeError: build_pack() missing 2 required positional arguments`，不是行为断言
  - 回归 61 → 63 项全过，完整性检查 112 → 114 PASS / 0 FAIL / 1 WARN（WARN 是工作树没有 `pending_terms.md`；
    基线是 PR #5 合并后的 main `68cff0b`）。整套回归实测 54–57 秒；新增两项在隔离计时里合计约 3.4 秒
    （O1 约 2.7 秒、O2 约 0.66 秒；S2–S4 扩测前约 1.4 秒）
- **用例**（新增 2 项）：
  - `_t_gate_report_order_is_fixed`：同一份译文在 `PYTHONHASHSEED=0..5` 下各跑一次门禁，JSON 逐字节相同；
    term_authority 里能定位的违规按译文位置、缺失的按术语名排，紧贴汉字的 `GN ×1`（`两张GN卡组`）也按位置排
    且有片段；英文残留、汉字数字、缩写按译文位置；中→英门禁的中文残留按译文位置；两个方向的锁表和
    `effect_verifier` 的卡名在 3 个种子下顺序相同，且都是原文顺序；锁表的键用原文的拼写；模糊匹配超过上限（25）
    时留下的命中在 3 个种子下相同。旧代码上报 `the gate's JSON differs between hash seeds (0, 1, 2, 3, 4, 5): 6 distinct reports`
  - `_t_date_and_type_are_retired`：`prepare`、`run`、`pre` 带 `--date` 或 `--type` 时退出码为 2 且不写翻译包；
    `prepare --json` 和 `pre` 的输出里没有 `date` / `type` 字段，翻译包里没有 `Date` / `Type` 两行。
    旧代码上报 `retired translate.py prepare --date is still accepted: exit 0`
  - 改动的两处样本（`_t_direction_required`，新旧代码上都 PASS）：表格式命令样本由 `--type general` 换成
    `--lite`；「参数里的逗号不结束命令」由 `--date 2026-05,2026-06` 换成带引号的文件名 `"patch, notes.md"`

## 2026-12-20 — 门禁：现起的卡组说法、误拼的卡名、复数卡名、no-unit、阵营缩写看语境、GN 一律译出

- **背景**：仓库主人 2026-12-20 用问答题答复的几件事（裁决全文见 `term_decisions.md` 同日各条）：
  - 自己译文里剩下的误拦另开一个改动逐条修，以 17 组真实译文验证
  - `GN` 一律译出；阵营缩写看语境：单独出现写全称，在卡组名里写成卡组名末尾的简称
  - 复数句形下被拦的官方卡名、`no-unit`：修
  - 俚语表只处理这次并入的 `placeholder` 一行
  - 上一节「留给用户」里的 `Cache Scenario → 剧情黑市`：**留着，照常锁定**。那道题的题面说错了，写成「赤诚黑市（带剧情）」的是
    仓库里的 7 月样例译文，用户 6 月自己的译文就是「剧情黑市」。描述性卡组名保持不强制
- **改了什么**（除 `GN` 一条外都在建锁表这一侧，`_shared.py`）：
  - 现起的卡组说法：「<术语> with <卡>」（`greedy Patricidal Fury with Regis`、`but Zeal with Viraxas`）是词表里
    描述性卡组名的形状，文章也会现起。前面的术语不单独锁，后面的卡照旧锁。条件收得很紧：前一段以一张确定的卡、
    关键词或术语结尾（歧义基名不行，`I beat John with Geralt` 不算），后一段恰好是一张卡或一个歧义基名，到换行
    为止（`Pair Order with Zeal`、`Units with Zeal`、`…with Regis` 后面换行接下一句，都不算）。词表里的短俗称
    在前面时不处理（`NR Devotion Knights with Zeal` 里的俗称照旧锁）
  - 误拼的卡名：按词表查名字时，撇号和撇号后的 s 可以不写（`Crow's-eye Rhizome` 也认 `Crows-eye`、`Crow-eye`）。
    原先只认词表的拼法，9 月 L&S 帖把卡名写成 `Crow-eye Rhizome`，落回猜名字的提取器后被拆成三截，锁了三张卡
    （乌鸦、乌鸦眼、乌鸦眼块茎）。查到的写法同时用来定位「更长名字」
  - 复数卡名：名字的末词可以带规则的复数（词尾带连字符的也算），首词带复数也查得到。单词卡名的复数不再配到
    别的卡上（`Beggars` → Beggar，不是乞丐王）：只在原来的匹配会配错时改成单数本身，普通复数词（Rats、Cows、
    Harpies）照旧不锁。单卡名的复数恰好是另一张长名卡的末词时（Volunteer / Mahakam Volunteers、Beggar / King of
    Beggars、Sapper / Vrihedd Sappers），两种官方中文都认
  - `no-unit`：加进普通短语表，扫关键词之前先抹掉，不再单独锁 unit。带空格的 `no unit`（气宗）照旧
  - 阵营缩写：只对阵营缩写生效。缩写每一次出现都紧挨着词表里的卡组名（`Devotion Knights (NR)`、
    `NR Devotion Knights`、`NR's Devotion Knights`）或某一阵营的打法词（`Armor spam (SK)`）时，这把锁接受全称，
    也接受那些卡组名的中文；只要有一处单独出现（空行隔开、中间隔着别的词都算单独），仍只认全称。卡的缩写不这样
    放宽：`GN Eist Warriors` 里的 GN 还是黄金孽鬼像
  - `GN`（`term_enforcer.py`）：卡牌和阵营的缩写留在译文里就报，每个缩写报一条，带处数。不管它挨着汉字
    （`GN卡组`、`两张GN`）、隔着空格，还是写在词表的卡组词条里（`GN decks`、`NR Devotion Knights`），也不管译文
    别处有没有写过官方中文。括号注释里的不算，但只有紧跟在汉字后面的括号才是注释（`黄金孽鬼像（GN）卡组`）；链接、
    网址、标签里的字符也不算残留。译法两种都认：「黄金孽鬼像」，或者原文里有 GN 出现在卡组名里时（在词表的卡组名里，
    或后面跟着大写词、deck、with，不跨行）「孽鬼」开头的写法（`孽鬼赏金`，俗称 `GN deck` 也可写作 `孽鬼卡组`）。
    卡组名写全称（`黄金孽鬼像卡组`）或简称（`孽鬼卡组`）都算给卡组命了名；原文用卡的全名命名卡组
    （`Golden Nekker decks`）与用缩写（`GN decks`）同样看待，也触发「孽鬼 xx」。单独的「孽鬼」、后面是虚词或代词的
    （`孽鬼是`、`孽鬼很强`、`孽鬼的`、`孽鬼这套`）、截短的（`孽鬼像`）都不算卡组名：它们是另一张卡 Nekker 的
    官方中文，也是把黄金孽鬼像写短的痕迹。译文里只要有一处这种痕迹，卡组语境这条兜底（简称 `孽鬼 xx` 与写在卡组名
    里的全称）就不算数，要另写出卡本身的「黄金孽鬼像」——除非原文也提到了 Nekker 这张卡，那时单独的「孽鬼」可能是
    它，整篇照旧由卡组名满足。后面直接跟动词、形容词的（`孽鬼贵`、`孽鬼赢`）分不出是卡组名还是把卡写短，门禁读作
    卡组名；后面是连词或虚词 `和` 的（`雷蒂娅孽鬼或丹德里恩`、`雷蒂娅孽鬼和丹德里恩`）读作卡组并列，既不算卡组名
    也不算写短的痕迹。后面是 `比`、`同`、`如` 这类虚词的（`孽鬼比它强`、`孽鬼同丹德里恩`）算把卡写短；`和谐`、`同化`
    是卡组名的一部分（`孽鬼和谐`、`孽鬼同化`），`和`、`同` 在那里不当虚词。这个判断是整篇的：
    原文里只要有一处 GN 在卡组名里，整篇的 GN 锁都接受「孽鬼 xx」。社区缩写（BC、OP）不按这条报，仍由译文里有
    没有官方中文决定。为此在 `competitive_terms.md` 末尾加了一张只作用于英→中的小表（「Abbreviations Inside Deck
    Names」）。翻译包和 `SKILL.md` 风格规则里那句「缩写（GN、R1）可以保留」改成现在的规则；`flash/SKILL.md`、
    `lite/SKILL.md`、`lite/AGENTS.md` 同步
  - 同一行的空白（`_shared.py`、`term_enforcer.py`）：网页上拷来的文本词间是不换行空格（U+00A0 / U+202F，8 月三篇
    最多的一篇有 3142 个）。现起的卡组说法、阵营缩写紧邻判断、卡组语境判断、括号注释现在都把不换行空格当空格，
    仍然不跨行
  - 算缩写残留之前先去掉链接、网址、话题标签和行内代码（`check_translation._unprotected_text`）：格式规则原样保留
    这些字符，它们不算译文用词（`[x](https://example.com/nr)` 里的 `nr` 不再报）
  - 卡组词条英文名里的缩写不再区分大小写：词表规范名是小写的 `knights nr`、`machine nr` 之类也按整词登记 NR；
    原先只从全大写 token 里取，还会把长单词切成 5 字一段
  - `Golden Nekker decks` 与 `GN decks` 同样对待：卡的全名出现在卡组名语境里（在词表卡组名里，或后面跟着大写词、
    deck、with，不跨行）也算「GN 在卡组名里」，可以写「孽鬼 xx」；原先只认缩写
  - `slang_map.md`：删 `placeholder` 一行。它的中文是泛用短语，留着就是中→英的硬锁（「占位式削弱」译成
    a filler nerf 会被拦）
- **验证**：
  - 卡名全量：单数句形 1366 张照抄官方中文 0 张被拦（不变）；复数句形（`I faced two Beggars yesterday.`，复数按
    规则变化）main 上 21 张 → 0 张。复数的口径是词表里 type=card 的 1363 张卡名，不跳过歧义词条；此前写 19 张
    是因为统计脚本跳过了锁里带歧义词条的卡名，少算了 2 张（审查者按同一口径量到 21 张）
  - 用户自己译过的 17 组文章，同一份译文合并前后各过一遍完整门禁：少 10 条、多 9 条，按卡名算少 7 个名字、
    多 4 个名字，没有一张是漏拦
    - 少的 10 条：6 条是这次要修的误拦（`user-june` 的 `zeal`，`sample-july` 的 `zeal` 和 `unit`，7 月 L&S 帖的
      `Patricidal Fury`，9 月 L&S 帖的 `Crow`、`Crow's Eye`）；2 条是 `Golden Nekker`（`user-june` 那篇现在被
      「孽鬼 xx」满足；`nov/ls` 那篇现在由全称写的卡组名满足，留着的 GN 仍由缩写残留那条报）；2 条是同一条违规
      换了名字（`The Manor's Dark Secret` 的锁表键改用原文拼写，7 月 L&S 帖和 8 月 MD 帖各一条）
    - 多的 9 条：5 条是译文里留下的 `GN`（8 月 L&S 帖 1 处、8 月 MD 帖 3 处、11 月 L&S 帖 6 处、11 月 MD 帖
      2 处、11 月欧菲尔帖 4 处），按新规则报；2 条是复数认出来之后新锁上的卡名（7 月 L&S 帖的
      `Rot Tosser`，译文里留着英文；9 月欧菲尔帖的 `Bear Witcher Mentor`，译文写的是「熊学派猎魔人体系」）；
      2 条是上面说的换名字
    - 两组由通过变成被拦：11 月的 MD 帖和欧菲尔帖，都是因为译文里留着 `GN`
    - 按卡名算：少 7 个名字（`Golden Nekker` ×2、`zeal` ×2、`unit`、`Patricidal Fury`、`Crow`、`Crow's Eye`、
      `The Manor's Dark Secret` ×2），多 4 个名字（`GN` ×5、`Rot Tosser`、`Bear Witcher Mentor`、
      `The Manor's Dark Secret` ×2）
  - 回归 55 → 61 项全过；完整性检查 106 → 112 项全过
  - 变异测试（复审和三审点名的变异都在内）：40 个变异抓住 38 个；存活 2 个是 with 两侧硬换行
    （`Fury\nwith Regis`、`with\nRegis`），是文档写明的已知边界
- **用例**（新增 6 项、改 2 项；新增的 6 项和 `_t_slang_table_merge` 在合并前的代码上都报 FAIL）：现起的卡组说法
  （含条件收紧后的各种反例、后面的卡照旧锁）；误拼的卡名整张锁；12 张卡的复数（含两种官方中文都认、普通复数词
  不锁）；`no-unit`；阵营缩写看语境（含所有格、空行、卡的缩写不放宽）；缩写不留在译文里（含挨着汉字、写在卡组
  词条里、括号注释、单独的「孽鬼」、中→英方向不变）。`_t_single_char_official_cn` 的例句原来是「Rain with
  Fulmar」，它本身就是现起的卡组说法，换成单独提到 rain 的句子，测的仍是单字中文的计数。复审之后用例数不变（仍是
  61 项），补了一批断言：with 前后两个词都断言（`Pair Order with Zeal.` 的 `order`、`I beat John with Geralt.`
  的 `john`）；`Devotion Knights\n\n(NR)`；孽鬼的 5 种写法、卡名截短（孽鬼像）、并列（雷蒂娅孽鬼或丹德里恩）、
  Nekker 例外、全称卡组名、已知卡组名不替 GN 作保、GN 换行后不算卡组语境；不换行空格 6 处；链接 / 网址 / 标签
  3 处；小写规范名的卡组名。新断言在上一版（`30da4d5`）上：`_t_faction_abbreviation_in_deck_names`、
  `_t_abbreviation_never_stays` 报 FAIL；`_t_deck_expressions_cover_their_terms` 在旧代码上也 PASS，它新加的只是
  防变异的断言，行为没变。三审（整分支重审）之后又补了断言（用例数不变，仍是 61 项）：连词「或」「和」作反例时应报
  Golden Nekker、`比/同/如` 算写短、`和谐/同化` 是卡组词、`GN with something` 这类 with 触发卡组语境、
  `Golden␠Nekker␠decks` 与 `Golden␠Nekker␠with␠Musicians` 的不换行空格、`Patricidal␠Fury with Regis` 和
  `Zeal with Golden␠Nekker` 这类词内的不换行空格仍被覆盖、`OTB`/`RSS` 残留；这些断言在上一版 `30d74b7` 上
  `_t_abbreviation_never_stays` 与 `_t_deck_expressions_cover_their_terms` 都报 FAIL（三审补的「和」的取舍见上面
  「改了什么」与下面的已知边界）
- **留给用户**：
  - 译文里留着 `GN` 的五篇现在会被拦：8 月 L&S 帖 1 处、8 月 MD 帖 3 处、11 月 L&S 帖 6 处、11 月 MD 帖 2 处、
    11 月欧菲尔帖 4 处。**11 月的 MD 帖和欧菲尔帖因此从通过变成被拦。** 把 `GN` 改成「黄金孽鬼像」，在卡组名里
    改成「孽鬼 xx」即可
  - 「孽鬼像」不算：要么写全「黄金孽鬼像」，要么在卡组名里写「孽鬼 xx」。8 月欧菲尔帖里写过「孽鬼像、罗契」
    「伦芙芮和孽鬼都会」，那一篇在 main 上本来也拦着同一条
  - 已知边界 1：「孽鬼」后面直接跟动词、形容词（孽鬼贵、孽鬼赢）时，门禁把它读作卡组名，分不出来
  - 已知边界 2：「孽鬼」后面是连词或「和」（雷蒂娅孽鬼或丹德里恩、雷蒂娅孽鬼和丹德里恩）时读作卡组并列：既不算
    卡组名，也不算把卡写短。所以译文里还得有别处的「孽鬼 xx」或全称卡组名，这把锁才过
  - 已知边界 3：原文同时提到 Nekker 这张卡时，单独的「孽鬼」可能是它，不报
  - 已知边界 4：哪一处 GN 指卡、哪一处指卡组分不出来：只要原文有一处 GN 在卡组名里，整篇都接受卡组名的简称写法
  - 已知边界 5：`<关键词或阵营术语> with <一张卡>` 的普通句子（`Pair Order with Radeyah.`、`You want Devotion with
    Regis.`、`NR with Regis is strong.`）也被当成现起的卡组名，前面的词不单独锁。没有收窄：你的文章里这种形状的
    7 个说法全都是卡组名，其中 5 个的前一段是单个词——关键词 `Rain`（`Rain with Fulmar and Rioghan`）、`Zeal`
    （`but Zeal with Viraxas`）、`Assimilate`（`Assimilate with Cadaverine`），阵营 `Scoia'tael`（`Scoia'tael with
    Prism Pendant`），卡组俗称 `Jackpot`（`Cache and Jackpot with Imke`）；另两个是多词卡名开头（`Tactical Decision
    with Nauzicca Brigade`、`greedy Patricidal Fury with Regis`）。代价是这类句子里被漏掉的关键词门禁不查。
    **2026-12-21 用户确认保持现状**
  - 已知边界 6：with 两侧硬换行不覆盖（`Fury\nwith Regis`、`with\nRegis`）；`Devotion Knights` 和 `(NR)` 之间只隔
    一个换行时只认全称；`Fulmar with Rain` 不覆盖（`rain` 先落到词条「雨」）
  - 已知边界 7：GN 在卡组名末尾（`Movement GN`、`Spella'tael GN`）不触发「卡组语境」——你的文章里这些篇另有别处
    的卡组语境，所以没处理
  - `Armor abuse (SK)`：`Armor abuse` 这个写法不在词表里（只有 `armor spam`、`armor sk`）。速查表这一行原文真写出
    括号里的 `(SK)` 时，括号里的 SK 仍会被要求写成「史凯利格」。要么把 `armor abuse` 收进词表，要么改速查表那一行。
    **2026-12-21 已处理**：用户选了把 `Armor abuse` 收进词表，见「2026-12-21」一节
  - 「北方」「群岛」单独出现不算全称。按「单独出现写全称」执行；用户 6 月的译文里写了 7 次和 4 次。
    **2026-12-21 用户确认：不算全称**

## 2026-12-19 — 精简：删掉不在执行路径上的代码和命令清单，命令统一写 python3

- **背景**：同日用户对几项清理事项的裁决，逐条是：不在执行路径上的代码全删（连同文档里教人用它们的段落、
  健康检查里的对应项）；`agent.json` 删掉（健康检查本体保留）；命令模板去掉日期参数（参数本身保留）；
  拦人的违规标成 error；Lite 文档的命令自动找路径；文档里的命令统一写 `python3`。
  这一组改动只做精简，翻译和门禁的结果不变（见「验证」）
- **改了什么**：
  - 删除三个不在任何执行路径上的脚本：`backtranslate.py`（196 行，回译比对）、`diff_review.py`（305 行，
    新旧译文差异报告）、`format_skeleton.py`（336 行，Markdown 骨架还原）。`translate.py` 的流程从来不调用它们
  - 删除 `agent.json`（844 行的命令清单）：仓库里只有健康检查读它。以后改命令不用再手工同步
  - `auto_pipeline.py`：删掉 `scan` 子命令和人读报告。门禁的残留检查本来就取自术语检查的结果，`scan` 只是
    把同一个检查器再跑一遍、筛出一个类目。`pre` 现在只输出 JSON 信封，没有 `--json` 开关
    （原来不带 `--json` 时会在 JSON 后面再打一份人读报告）
  - `context_lock.py`：删掉 `add` / `check` 子命令，只留 `build`。锁表由 `prepare` 生成、由门禁核对。
    12-01 那次要靠 `add` 手动修的问题（全名卡被截断）已在同日的行为改动里从根上修掉：同一篇原文现在自动锁对
  - `check_translation.py`、`phase_c_check.py`：删掉各自重复的术语核对（内联跑 `term_enforcer`，用 `--skip-ta`
    关闭）。术语核对只由门禁 `completeness_guard.py` 的 `term_authority` 跑一次，prepare / finish 流程本来就
    只走这一处。`check_translation.py` 单独运行时不再报术语违规，JSON 里不再有 `term_authority_violation` 类目；
    `phase_c_check.py` 的 encn-10 只作为一条人工提示输出
  - `health_check.py`：随上面删掉 5 项——3 个脚本的存在性检查、格式骨架的空单元格测试、`agent.json` 清单无重复项。
    健康检查本体和其余检查项原样保留
  - `term_enforcer.py`：`term_missing_or_literal`（锁定的术语在译文里找不到）的 severity 由 `warning` 改成 `error`。
    这条违规本来就拦，只是标签写得像可以不修
  - 命令模板：`prepare` 的示例不再写 `--date YYYY-MM --type general`（两个参数保留，照常可用）
  - 文档和脚本打印的命令统一写 `python3`：四份 README、`SKILL.md`、`AGENTS.md`、`translation_workflow.md`、
    `pending_terms.template.md`，以及 `translate.py` 打印的命令和翻译包里印的命令。现在的 macOS 和新版 Linux
    默认只有 `python3`
  - `lite/SKILL.md`、`lite/AGENTS.md`、`flash/SKILL.md`：每条命令里 `SK=` 那一行自动定位主 skill 目录（`GWENT_SKILL_DIR`
    优先，其次 `~/.claude`、`~/.agents`、`~/.kimi`、`~/.zcode`、`~/.codex`、`~/.config/opencode` 下的标准位置），
    不再要求手动替换 `$SK`。定位那一行不用管道，开了 pipefail 的 shell 里也不会让后面的命令静默中断；
    每条命令都用 `&&` 串成一条。装在自定义目录（`install.sh` 的 `INSTALL_DIR`）时设 `GWENT_SKILL_DIR`
    或改那一行，文档里写明了
  - 文档里教人用被删工具的段落一并删除：`translation_workflow.md` 的手动改锁表、格式骨架还原、差异审查脚本、
    回译验证；`AGENTS.md` 的 `scan` 一节和三个脚本的条目；四份 README 文件树里的对应行
  - 顺手删掉两个原来就没用的导入（`learn.py` 的 `Counter`、`lookup.py` 的 `re`）
- **验证**（用户要求的三样）：
  - 完整性检查 0 失败：110 → 106 PASS。账是：健康检查自身少 5 项（见上），它里面跑的回归用例少 1 项、
    多 2 项
  - 回归 54 → 55 项全过
  - 用户自己译过的 17 组文章，同一份译文在精简前后各跑一遍真实的 `translate.py prepare` + `finish`
    （完整模式和 lite 模式各一遍），逐字段比对两边的退出码、JSON、翻译包和打印文字。除两类有意改动外完全相同：
    术语违规的 severity 标签（warning → error）和翻译包里印的命令（`python` → `python3`）
- **用例**（新增 2 项，在精简前的代码上跑都报 FAIL）：退役的脚本、子命令、开关不得回来（都应是参数错误），
  `pre` 只输出 JSON，术语核对只由门禁跑一次；拦人的违规必须标 error。另有 3 项原来测的是被删的那两段包装
  （失效保护、`--fix`、降级信号），改为直接测门禁上的同一行为；测 `diff_review` 和 `scan` 的断言随工具删除。
  独立审查指出两处覆盖变窄，已补：名字恰好以方向脚本结尾的别的脚本不算方向命令；门禁的失效保护
  除了「锁文件损坏」，再测一支「锁文件能解析但形状不对」
- **留给用户**：
  - 门禁报告里条目的先后顺序每次运行可能不同（内容相同）：有几处检查从集合里取结果，Python 每次启动时集合的
    遍历顺序不一样。原有行为，这次没有动（比对时固定了哈希种子才做到逐条、含顺序一致）。要不要改成固定顺序，
    由用户定
  - `--date` / `--type` 两个参数还留着，没有任何逻辑用到它们，只是写进翻译包的「Date / Type」两行。要不要连参数
    一起删，由用户定

## 2026-12-19 — 卡组俗称的强制范围、按词表查卡名、删「人口比战力高 5 就拦」、黑话表并入

- **背景**：2026-12-18 留给用户裁决的事项，用户在 2026-12-19 逐条答复（裁决全文见
  `term_decisions.md` 同日各条）：短的卡组俗称强制按词表，带小写词的描述性卡组名不强制；
  「译文里人口比战力高 5 以上就拦」删掉；从未被加载的 Community Slang 表，有用的并进现行词表、
  其余删
- **改了什么**：
  - `_shared.py`：词表里的多词卡名和卡组名不再靠大写规则从句形里猜，直接到原文里查
    （`TermAuthority.lookup_names`：逐词去试词表里有没有以它开头的名字）。猜的那几个提取器只能照顾到
    句形的一部分——从词组第一个词起贪婪取、连字符算断词、小词后面不能接冒号——所以
    `I like Call of Harmony a lot` 取到 `Call of Harmony a`，`Half-Elf Hunter` 只剩 `Elf Hunter`，
    `Temple of Melitele: Congregation` 只剩 `Melitele: Congregation`：名字本身没锁，名字里的词被锁。
    查询是成员判断，名字出现在哪都认得出，词表里没有的不会被当成名字。它取代了上一版「大写词组
    逐窗口试」的做法；只查卡名和卡组名，关键词和社区短语仍归各自的直接扫描
  - 卡组名的强制范围（用户裁决）：短的俗称——每个词首字母大写，或只带 deck / decks——任何位置
    都锁（`GN deck`、`Eist Warriors`、`Lippy decks`）；带小写词的描述性名字（`Traps with Mahakam
    Horn`、`Blaze of Glory Eist Warriors`）不锁，按语境译。两种情况下卡组名里面的卡名都不单独锁，
    除非这张卡在别处单独出现。此前锁不锁取决于名字在句中的位置：句首锁，句中不锁却锁里面的卡名
  - `_shared.py`：「被更长名字包含的词不单独锁」改成按整词判断。原先把原文的空格和标点全去掉再找
    子串，`Red Haze a lot` 拼起来也含有 `zeal`，`border` 也含有 `order`：文章里只要有一处这种巧合，
    本该放掉的短词就被留下继续锁，而它的锁恰恰过不了（长名的官方中文不算短名的）。现在一个词只有
    作为整词出现才算出现；名字末尾的复数（Crimes）仍算在名字里。连字符在词表的名字里和在原文里都是
    词的边界（`Half-Elf Hunter` 两边折成同样的三个词），所以它不粘词：`Inspired Zeal-heavy` 里的
    `zeal` 是单独一次提及，`Rain Renfri Beasts-style` 仍然整个是那个俗称。第一版把连字符也删掉了，
    前者漏拦、后者误拦，独立审查发现后改掉。歧义基名（`Because Treant Mantis` 里的 `Treant Mantis`）
    和别的名字一样当覆盖名，里面的词不单独锁。描述性卡组名以整个名字的所有格形式出现时
    （`Traps with Mahakam Horn's worst matchup…`），里面的卡也不再被留下单独锁——合并前这条锁带着 `'s`，
    永远落不进覆盖名，译文只写卡组名、不单写卡名（「号角陷阱最怕的对手是士兵」）会被拦
  - `term_enforcer.py`：中文名按一整串认，两种写法不再把名字拆散——名字里夹的纯英文括号注释
    （`黄金孽鬼像（GN）卡组` 就是 `黄金孽鬼像卡组`，注释前后带不带空格都一样；括号里是中文的仍是
    名字的一部分，如 `赤诚黑市（带剧情）`），以及间隔号 `·` `‧` `•` `・` 视为同一字符（官方表里
    `弗农·罗契` 用 `·`，`伊瓦‧邪眼` 用 `‧`）。吸收规则没有动（`冒牌希里` 不算 `希里`，`赤诚骑士北`
    也不算 `赤诚`）：第一版曾把卡组俗称移出吸收表，独立审查实测它只带来误放行——原文单独提了
    `Devotion`，译文写成「忠诚度」，只要别处出现过「赤诚骑士北」就放行；已经还原
  - `check_translation.py`：删掉「人口比战力高 5 以上」这条检查。本机卡牌库 1381 张卡里 373 张真是
    这样（杰洛特：伊格尼法印 2 战力 10 人口），照实写会被拦，还被要求核对是不是写反了。
    `common_pitfalls.md` 的 1.3 同步改写：人口远高于战力是正常属性，只有顺序能看出写反
  - 词表：
    - `terminology_map.md`：删掉从未被加载的 Community Slang 表（36 行；表头是 Slang 列，加载器只读
      Chinese / Must Use）
    - `competitive_terms.md`：并入 `armor spam`（互口岛）和三个单词条目 `Compass`（罗盘）、
      `Constructs`（构造体）、`Sesame`（芝麻开门）。单词条目在英→中方向本来就不成锁（加载器只把
      多词的社区短语拿去扫原文），所以 `Compass`、`Sesame` 两行只在查库和中→英方向生效，
      `Constructs` 的锁来自类别表。写在这里备查，没有另开机制
    - `slang_map.md`：并入 `poison spam`（毒奶）、`placeholder`（占位牌 / 占位式）
    - 没有并入的：`PTS`（与本表 `ptr / pts` = 测试服撞名）；`full-fledged buff`、`two-step change`
      （中文是泛用短语，而俚语表的中文写法会被加载器同时登记成中→英的锁）；`Toussaint`（指代不明）；
      `alternative`、`highlight`、`support slots`（泛用词）
    - `Cache Scenario → 剧情黑市` 这一行**没有动**，见下方「留给用户」
  - `lite/SKILL.md`、`lite/AGENTS.md`、`flash/SKILL.md` 的速查表：`Arachas Swarm` 由「蟹蜘蛛」改成官方
    卡名「不息虫群」；`Enemy Boost` 由「毒奶」改成「帝国毒奶」（俗称锁定后，原文写 `Enemy Boost` 时
    只写「毒奶」会被拦）。三份文档里两列的「英文 | 中文」速查表共 64 个数据行（阵营表和带备注列的
    歧义名表不在其内），把英文一栏当作原文、中文一栏当作译文逐行过门禁，
    英文一栏不带阵营缩写括号的行没有一行会被拦；带括号的 3 行（`Devotion Knights (NR)`、
    `Armor abuse (SK)`、`Enemy Boost (NG)`）见下方「留给用户」
- **验证**：
  - 官方卡名全量：1366 张卡的官方中文名照抄进译文（26 个歧义基名跳过），合并前 9 张仍被拦
    （Alzur's Double-Cross、Avallac'h: Sage、Call of Harmony、Dandelion: Poet、Half-Elf Hunter、
    Shupe: Mage、Temple of Melitele: Congregation、Terror Crew Axe-wielder、Toussaintois
    Knight-Errant），现在 0 张
  - 用户自己译过的 17 组文章（六月评测的两个译法，7–12 月的平衡帖），同一份译文合并前后各过一遍
    完整门禁：少 17 条，逐条看过都是误拦（卡组名里面的卡名和关键词被单独要求、括号注释里的英文、
    `GN`、间隔号、被截断的全名等；12-01 的 BC38 榜单和 7 月的 MD 帖由被拦变为通过）。新增 11 条：
    - 7 条是短的俗称开始强制，全部落在 7 月样例译文 `samples/translated.txt` 上（Lippy decks、
      Enslave 6 Assimilate、Cache Scenario、GN Armor Selfwound、Rain Renfri Beasts、PFury decks、
      Armor Exploit deck 的译法与词表不同）
    - 2 条是 8 月两篇译文里的官方卡名写法（「帕西佛罗拉的一夜」「女巫猎人」，官方是「帕西佛罗拉一夜」
      「女巫追猎者」），这两张卡合并前根本没被锁上
    - 1 条是 6 月译文里的「杰洛特：亚登」（官方全名「杰洛特：亚登法印」）；合并前报的是缩写 `Yrden`
      那一条，现在报全名
    - 1 条是 11 月 L&S 帖里留成英文的 `GN`（「GN 赏金卡组」「GN 自残岛」）。合并前 `GN` 每次出现都
      紧挨着一个大写词，被当成「只在更长的名字里出现」而没有锁；现在按整词算，它是单独提及。
      锁的规则是写成「黄金孽鬼像」；把缩写留下来是译者自己的习惯，见下方「留给用户」
  - 回归 49 → 54 项全过，完整性检查 105 → 110 项全过
- **用例**（新增和改动的 6 项，每一项都在合并前的代码上跑过并报 FAIL）：名字按词表查（函数词、连字符、
  冒号、跨行；短俗称锁、描述性名不锁）；子包含按整词；1340 个官方卡名一次过门禁；中文名的认法；
  人口高于战力不再被拦；黑话表并入。独立审查第二轮之后补上的断言（都在上一版代码上报 FAIL）：
  9 张曾被拦的卡逐张过门禁，且整个锁就是这个名字；连字符不是粘合（`Zeal-driven` 里的 `zeal` 单独算，
  俗称后面的 `-style` 不拆开俗称）；歧义基名当覆盖名；卡组俗称照常吸收它里面的关键词；`GN` 单独出现
  时留成英文应拦；整个名字的所有格不留下里面的卡。另补上变异测试找到的几处空白：换行和不同写法的
  连字符（用只有查表才找得到的 `Alzur’s Double–Cross`，换一种写法会被旧的模糊匹配救回，测不到）、
  带 -s 词尾单独出现、「10人口10战力」仍被报
- **留给用户**：
  - `Cache Scenario → 剧情黑市` 这一行没有删。出题时题面说「用户 7 月的译文写的是赤诚黑市（带剧情），
    强制会拦住」，核对后那是 7 月样例译文 `samples/translated.txt` 的写法；用户 6 月自己的译文写的
    正是「剧情黑市」，与词表一致。这一行是短的俗称，照常锁定，删不删等用户看过更正后再定
  - 带小写词的描述性卡组名不锁，意味着模型把它们译得和词表不一样时门禁不报。核对依据：用户 6 月的
    译文里这类名字 13 个有 12 个与词表一致，短俗称全部一致
  - 俚语表（`slang_map.md`）的中文写法在中→英方向会被当成硬锁（原有行为，表头写的「Not a term-lock」
    在这一方向不成立）。这次并入的两行也成了中→英的锁（`占位牌` 译成 a filler card 会被拦）；
    「占位牌」算不算泛用短语、要不要改加载器，由用户定
  - 吸收表怎么对待卡组俗称（原有规则，这次没有动）：俗称会「吸收」它里面的词，所以一个关键词或卡名
    在原文里单独出现、译文里它的官方中文只出现在某个更长的已知名字里时，会被报缺。用户自己的译文里有
    5 条这样的误拦，合并前后都在：6 月译文里的 `zeal`（译作「灼心狂热」「中速赤诚狂热北」）、7 月样例
    译文里的 `unit` 和 `zeal`、7 月 L&S 帖里的 `Patricidal Fury`、9 月 L&S 帖里的 `Crow`。让俗称不吸收
    能放行其中落在俗称里的几条（如 `Patricidal Fury`），但独立审查实测它会带来误放行（`Devotion matters`
    译成「忠诚度」，因为别处有「赤诚骑士北」而通过）；落在卡名里的（「灼心狂热」是卡名，「乌鸦」落在
    「乌鸦眼」等卡名里）换这个规则也放不了。审查者另试了一个更细的原型（只有原文里一次都没出现过这个
    更长名字的英文时，才让它吸收的那次算数），13 个构造场景里 12 个符合预期，但没有集成、也没有在真实
    译文上跑过。要不要换规则，由用户定
  - `GN` 这类缩写在译文里留着算不算对：翻译包的风格规则写「缩写（GN、R1）可以保留」，锁表却把
    `GN` 锁成「黄金孽鬼像」（译文里至少要出现一次官方中文，其余位置留缩写不报）。两者是矛盾的，
    现在按锁表执行。要不要把缩写算作可接受的写法，由用户定
  - 复数句形下仍有 12 张官方卡名照抄会被拦（`I faced two Beggars yesterday.` 这类写法；合并前逐条相同，
    原有问题，这次没有动）：Alzur's Double-Cross、Beggar、Crow's-eye Rhizome、Half-Elf Hunter、Mutant、
    Sapper、She-Troll of Vergen、Temple of Melitele 两张、Terror Crew Axe-wielder、Toussaintois
    Knight-Errant、Volunteer。原因是按词表查名字时不认词尾的复数，名字落回旧的模糊匹配。要不要另开
    一个改动处理，由用户定
  - 速查表里带阵营缩写括号的 3 行（`Devotion Knights (NR)`、`Armor abuse (SK)`、`Enemy Boost (NG)`）：
    括号是给读者看的注释。原文里真把 `(NR)` 当作单独一个词写出来时，缩写 `NR` 会被单独锁成
    「北方领域」，只照这一行译成「赤诚骑士北」会被拦，合并前后都这样（原有行为，这次没有动）。
    走 prepare 的时候锁表里有 `NR → 北方领域`，模型照锁表补上就能过；拿自己写好的译文直接过门禁才会碰上

## 2026-12-18 — 门禁误拦修复：单字中文目标、大写词组里的卡牌名、普通短语里的关键词、armor 数据、五条风格规则、三个卡组俗称的英文

- **背景**：基线实测里 pro 英→中翻一篇 15.6 KB 的文章用了 45 分钟、70 次工具调用，finish 三轮都被
  BLOCKED、未能定稿，打回的 4 条术语锁告警逐条核对都是门禁自己的误拦。对 Pro 来说少误拦比少一个
  回合重要得多
- **改了什么**：
  - `term_enforcer.py`：单字中文目标（rain → 雨、dragon → 龙、Cow → 牛，全库只有这三个）此前被
    计数器直接跳过，计数永远是 0，锁上就通不过。改为按子串计数
  - `_shared.py`：大写词组提取器从词组第一个词贪婪取 3 个词，`Because Brokilon Sentinel` 只得到
    `Because Brokilon`，`Inspired Zeal Viraxas` 整个不成名字——卡牌名没被锁，它里面的单词
    （inspired）反而被锁。现在对 3 个词以上的大写词组把每个 2–5 词的窗口都试一遍，**只有能解析成
    卡牌名的窗口才进候选**：卡牌的官方译名是确定的，卡组俗称（如 `Cache Scenario → 剧情黑市`）
    是社区叫法，不该因为这次改动开始在大写词组中间被强制。这样的窗口不锁定，但它仍是一个名字：
    `The Rain Renfri Beasts deck` 没有单独提到伦芙芮，里面的 Renfri 不再被单独锁上（否则译文写
    「下雨野兽岛」会因为缺「伦芙芮」被拦）。这是一次成套的放松：凡窗口解析到的非卡牌名字都当
    覆盖名，卡组名里嵌的卡名、关键词、歧义基名在句中这个位置一并不锁（三审复算：24 个能当窗口的
    大写词组名字里，14 个卡组名内嵌官方卡名）。词组可以跨行，硬换行拆开的卡名照样认出。
    建锁耗时不变。试过「扫描词表里所有多词名字」，本地样本的违规从 22 涨到 40，多出来的全是带小写词的
    长描述性卡组名（代码注释里写明这类不该硬锁），所以收窄成了窗口方案；独立审查又指出窗口会把
    23 个卡组俗称的强制范围扩大，于是再收窄到卡牌名
  - `_shared.py` 激进匹配：遍历的是「大写开头词」的集合，顺序随进程的哈希种子变。正文同时有所有格
    和独立提法时（`Cleaver's Muscle` 与 `(Cleaver…)`），谁先被处理决定 `Cleaver` 锁不锁：所有格先到
    就走模糊匹配、占掉去重名额，随后真正的 `Cleaver` 被当成重复跳过，而这个结果的匹配词只出现在
    `Cleaver's Muscle` 里面，又被吸收逻辑整个丢掉。实测 8 个进程里有 1 个漏锁，改动之前就是如此。
    现在按固定顺序遍历，所有格先去掉再匹配（与 `resolve()` 一致）；12 个种子下两篇英文文章的
    提取结果完全一致
  - `_shared.py`：单词术语扫描前先把「普通英语短语」盖掉（`COMMON_WORD_FRAMES`：in order to /
    in order for / in order that、gold mine(s)）。此前 `in order to` 会锁上 `order → 指令`、
    `a gold mine` 会锁上 `gold → 金卡`，正确的译文被拦而且没有正当改法（实测）。关键词本身的
    用法照旧锁（「命令北」被要求改成「指令」，「金色卡」被要求改成「金卡」）。词与词之间允许任意
    空白，硬换行写成的 `in order\nto` 也认。清单以外同类的短语还会误拦，遇到再加
  - `check_translation.py` / `phase_c_check.py` / `phase_c_checklist.md`，英→中五条会拦正确译文的规则：
    - 「一点」只在后面跟属性词（战力 / 伤害 / 增益 / 护甲 / 护盾 / 治疗 / 人口 / 充能）、且前面不是
      多 / 差 / 早 / 晚 / 快 / 慢 / 再 / 更 / 还 / 稍 时才算数字：「有一点强」「多一点增益」「差一点伤害」
      不再拦（按提示改成阿拉伯数字会变意思），「造成一点伤害」「获得一点充能」照拦；「十一点战力」
      报的是「十一点」，不再只报「一点」
    - 英文括号、英文冒号两条只看去掉保留片段（代码、源文里有的链接）之后的文本，Phase C 应用
      禁用正则前也先去掉保留片段。Markdown 链接不再被当成英文括号：链接目标 `](…)` 是语法，无论是
      源文带来的、套在源文地址外面的，还是译者自己加的，都不算译文的括号（此前「改用中文括号」这条
      提示在链接上根本没法照做）。顺序是先按源文去掉源文里有的保留片段、再盖掉剩下的链接目标，
      所以源文代码片段自己带链接目标时照旧放行；链接目标不跨反引号，行内代码里游离的 `](` 不会把
      同一行后面的括号一起盖掉。保留片段按原长度盖掉，提示里一律引用译者实际写的原文
      （`(https://…)`、`([攻略](https://…))`），不是盖掉之后的样子
    - 门禁调 Phase C 时把源文一起传过去。Phase C 此前拿不到源文，把所有代码、链接、邮箱一律盖掉，
      连译者自己写的也算：`` `4费` `` 写进行内代码就能过。现在与 check_translation 一致，只放行
      源文里有的保留片段
    - encn-01 的「费」加「免」例外，「免费」不再拦
    - encn-01 还会拦下官方卡名：官方双语卡库里中文名含「费」的卡有 5 张（希拉德·费兹奥耶斯泰兰、
      邓戈·费特、费边·黑尔、费卡特、费恩·瓦·盖内尔；最后一张原本就被「恩」的例外放行），译文照抄
      官方译名就被判「费」。Phase C 跑禁用正则前先把译文里
      出现的官方中文卡名（两字以上）盖掉——卡名里的字属于名字，不属于译文措辞。卡名之外的「费」
      （4费、费用太高）和写错的卡名照拦；耗时不变（762 → 761 毫秒）。`~/.claude` 副本上那处放行
      「费兹」的本地改动就是为了绕这一条，修好后不再需要
    - 同数字检查拿到源文：原文每写一次 "N for N"，译文就豁免一次「N人口N战力」；encn-02 从
      Phase C 的正则改为交给 check_translation（它读得到源文），同一条规则也不再在一轮门禁里报两遍
  - 词表两处（裁决记录已先补，见 `term_decisions.md` 2026-12-18 两条，待用户复核）：
    - `keywords_map.md`：armor 由「破甲」改为「护甲」。官方双语卡库 1381 张卡逐张对照，英文效果含
      Armor 的 65 张中文全部是「护甲」；中文含「破甲」的 9 张英文都是 Exposed
    - `reverse_terminology_map.md`：互口岛 / 下雨岛 / 蛆妈 的英文由内部键名（armor abuse SK、
      rain deck (SK)、Fruits (MO)）改为 Armor abuse / Rain deck / Fruits；别名照旧生效。
      这张表两个方向都读：英→中正文里小写的 armor abuse、rain deck 现在也会被锁成「互口岛」
      「下雨岛」（此前只锁成单词 armor、rain）。`SKILL.md` 里「词表里没有」的小表随之从四行
      减到两行（disloyal、inspire）
    - `_shared.py`：反向词表里「同时是某个更长卡名首词的单词」不再进英→中的正文扫描。否则
      `蛆妈 → Fruits` 这一行会让英→中把普通名词锁成卡组俗称：「收获你劳动的果实」被拦，
      小写的 `fruits of ysgith` 译成「沼泽果实」也被拦、译成「蛆妈」反而通过（独立审查实测）。
      中→英照旧认 `Fruits`；这张卡仍通过全名锁定
    - `_shared.py` 激进匹配的「反向包含」不再读走自己有含义的词。一个词如果是某张更长卡名的首词、
      且全库只此一张，此前就被锁成那张卡，哪怕词表里它另有所指：句首的 `Fruits`（蛆妈）被锁成
      「沼泽果实」，`Tutor`（检索）被锁成「班·阿德导师」，`Druid` 被锁成「鸦母德鲁伊」。现在词表
      认得的词一律不走这条路。实测受影响的只有 7 个词（fruits、tutor、druid、pass、swarm、revenant、
      john），没有一个的锁定是该保留的；`Dagur → 双刃达葛` 这类真正的反向包含照旧
  - 文档：correction_guide.md 补「一点」与 "N for N" 两个例外
- **测试**：test_rebuild 44 → 49（_t_single_char_official_cn、_t_name_inside_capitalized_run、
  _t_official_keyword_data、_t_extraction_is_seed_independent、_t_style_rules_spare_correct_text），
  每个都在修复前的代码上跑过并报 FAIL。复审后的三处修正（有含义的词不反向包含、卡组名盖住内部
  卡名、代码与链接的界线）补进了其中三个用例，同样在修正前的代码上报 FAIL
- **回归**：health_check 105 PASS FAIL=0 WARN=0。本地样本（EN→CN）的违规 22 → 20：少了 gold、
  inspired、rain、Fruits 四条误拦（Fruits 在这篇文章里只出现在卡组名里），多了 Inspired Zeal →
  灼心狂热（真漏译）和 armor → 护甲（旧样本译文里是按旧数据写的「破甲」）
- **端到端重放**：拿基线实测里被拦了三轮、未能定稿的那份英→中译文，在新门禁下重跑，打回它的
  从 4 条（inspired、armor→破甲、gold、rain）变成 1 条：armor→护甲——旧译文按旧数据写了「破甲」，
  新译文写「护甲」即可通过
- **端到端实测**（三审所审的那版代码上重跑基线那个场景；之后只改了括号规则里链接目标的处理顺序和
  提示文字。同一篇英→中文章、同一提示词，各 1 次）：模型工具调用 70 → 38 次，首次调用到最后
  一次调用 41.3 → 17.7 分钟；门禁从连续三轮 BLOCKED、未能定稿，变成第一次就通过。耗时只跑了一次、
  模型速度本身有波动，可信的是「一次通过」这个差别
- **独立审查**（review-report-gate-false-blocks-1218.md，1M/4S/6N）：11 条全部处理——
  - Must fix：反向词表的 `蛆妈 | Fruits` 让英→中把普通名词 fruits 锁成「蛆妈」。见上面 `_shared.py`
    那一条
  - Should fix：普通短语不认换行（词间改为任意空白）；「多一点增益」「差一点伤害」仍被拦（「一点」
    前面是多 / 差 / 早 / … 时不算数字）；大写词组的窗口跨行会把两个名字拼成一个卡组名、并让
    23 个卡组俗称开始在句中被强制（窗口收窄到卡牌名，两个问题一起消失；跨行拆开的真卡名照样认出）
  - Nice to have：「十一点战力」只报「一点」、「一点充能」不报；"N for N" 的豁免整篇生效（改为按
    次数）；括号提示里只剩 `( )`；`SKILL.md` 说 inspire「词表里没有」说过头（词表里有 inspired）；
    一处半句话的注释；计数函数里一段重复的分支
  - 审查者标注为待用户复核的数据决定：小写的 armor abuse / rain deck 现在锁成「互口岛」「下雨岛」，
    自然译法「下雨卡组」会被拦
- **复审**（同一份报告的「复审」一节）：11 条全部到位，可以合并；另外指出三处——
  - 句首大写的 `Fruits` 又被锁成卡名「沼泽果实」（是上一条修正带出来的）。见上面「反向包含」一条
  - 卡组名前面有大写词时，里面的卡名仍被单独锁上（`This Eist Warriors build…` 被要求写出
    「埃斯特·图尔赛克」）。见上面大写词组那一条
  - 门禁调 Phase C 时没传源文。见上面「门禁调 Phase C」那一条
  - 顺带核出 changelog 把含「费」的卡数写成 4 张，实为 5 张，已改
- **三审**（同一份报告，只审复审修正那一个提交）：结论「可以合并」，没有 Must fix——
  - Should fix：括号规则先盖链接目标、再比对保留片段的身份，源文代码片段只要自己带 `](…)` 就和
    源文对不上、整段失去豁免（源文行内代码 `` `f(x) [a](b)` `` 照抄被拦）。已修：改成先按源文
    去掉源文的保留片段，再盖剩下的链接目标；源文代码与围栏块带链接目标的两例加进了用例
  - Nice to have 4 条也都处理了：changelog 把卡组名覆盖的范围写窄了（已补全，见上）；行内代码里
    游离的 `](` 会盖掉同一行后面的括号（链接目标不再跨反引号）；括号提示里链接目标显示成空格
    （提示一律引用原文）；用例文档字符串里的「4 张」（已改成 5 张）
  - 审查者对「链接目标里留英文不再被括号规则顺带拦下」的判断是可以接受：链接目标是语法；此前
    那条拦截没法照做；链接文本或目标里留英文卡名仍被 encn-05 拦，中→英方向照旧拦中文
  - 审查者留下的遗留（不是这批改动引入的）：56 个卡组俗称里仍有 31 个在「The X deck」位置按
    词表写法写会被拦，见下面「没有改的」
- **没有改的**：清单以外的「关键词 + 普通英语短语」仍可能误拦；「人口高出战力 5 以上」的检查照旧；
  英→中方向夹在中文译文里的零星英文（包括写进译者自加的代码或链接目标里的）照旧不拦，这是
  「未翻译」检查原本的口径
- **卡组俗称只放开了一半，等用户裁决要不要继续**：卡组名在大写词组中间不再锁定，里面的卡名、
  关键词、歧义基名也不单独锁——`The Guerilla Schirru deck is strong.` 译成「这个位移卡组很强」
  能过，这是有意的放松（这些锁此前连词表自己的写法都拦）。但还有三类卡组名不在其内：带小写词的
  （`GN deck`、`Traps with Mahakam Horn`）、被全大写缩写打断的（`GN Movement`、`NR Devotion Knights`）、
  词表译名里带歧义基名而被歧义名检查拦下的（`Imposter Shupe`、`Arachas Mammuna`）。审查者统计，
  56 个卡组俗称放进「The X deck is strong this patch.」并按词表写法翻译，修改前 49 个被拦，现在
  仍有 31 个；范围放宽到全部多词卡组俗称和术语，是 157 个里 32 个。其中一类是门禁自己的错：
  `GN deck` 译成「黄金孽鬼像卡组这个版本很强」被报缺「黄金孽鬼像」，因为计数时的吸收规则拿整张
  词表当「更长的名字」，卡组名里的卡名被当成了别的名字。这几条修改前就在
- lite 是否跳过风格检查、蟹蜘蛛 / 毒奶这类俗称与官方名的取舍、`Cache Scenario → 剧情黑市` 这类
  可疑的卡组译法、terminology_map 里从未被加载的 36 行黑话表，都等用户裁决

## 2026-12-18 — 提速第一批：prepare 打印翻译包、中→英术语锁接受规则变形、翻译包加上下文与表达、被拦输出补全

- **背景**：目标是 pro / lite 翻译更快。实测（干净子代理按规则实翻）脚本一轮不到 2 秒，时间几乎
  全在模型回合上：查证、读写、被打回后的返工。所以这一批只做三件事——少读、少一个回合、少一次
  因误拦而返工；另按用户要求在翻译包里加「上下文与表达」
- **改动**：
  - `prepare`（非 `--json`）在摘要后直接打印翻译包，与写出的文件逐字相同。此前只打印路径，
    Pro 每次多一次读文件；lite 一行命令里的 `&& cat` 删掉
  - 中→英核对官方英文时接受最后一个词的规则变形（bricks / seized / spying）。此前整词匹配，
    自然的英文写法被判「术语缺失」并 BLOCK。只加规则词尾，不猜不规则形式
  - 歧义名一节分方向：英→中不变；中→英写「任选其一，不用再查库」，候选去重、带斜杠的拆开
  - 翻译包新增「Context & Expression」一节（pro / lite 共用）：先通读再动笔；指代按前文还原，
    同一事物全文同一个说法，句间段间承接要译出来；按目标语言的习惯组织表达；[COPY] 节和门禁
    规则是硬的。Markdown 逐行对应补「短句合并只在行内进行」。两个方向的验收清单各加一条通读自查
  - 翻译包顶部的专有名词铁律改准：`prepare` 已查过全篇，锁表 / 歧义名 / 待定词三处有的词不用
    再查；三处都没有的才查，攒成一批查完
  - `finish --lite` 被 BLOCKED 时打印的重跑命令带上 `--lite`（此前丢了，照抄会跑全量门禁和 learn）
  - `finish` 人读输出列全部违规（此前只列前 20 条）；PASS 后不再打印「N official effect(s) not
    verbatim」那句（它数的是源文提到而译文没逐字引用效果的卡，只要提到卡就大于 0）；
    `effect_check` 仍在 `--json` 里
  - `prepare` 调 pre 时带 `--verbose-terms`：翻译包的歧义名 / 待定词 / 卡名快查此前只渲染前 5 条，
    而 finish 按完整锁表判。卡名快查只留锁表和歧义名里没有的卡（否则它成了锁表的复制品：
    150 张卡的样本上，Pro 包 25.2 KB → 20.7 KB，这一节 6.1 KB → 1.4 KB）
  - pro `SKILL.md` 303 → 254 行：Quick Reference 的四张速查表换成一句指向（锁表 + 查库工具），
    另留一张四行的小表（Armor abuse、Rain deck、disloyal、inspire，词表里没有、门禁也不查）。
  速查表是词表的近拷贝且已漂移，照表翻会被拦：seize「操控」（词表与裁决是「抓捕」）、硬币说明
  允许 on blue coin 译「先手」（门禁要「蓝币」）、Arachas Swarm「蟹蜘蛛」（门禁要「不息虫群」）。
  Step 1/2 按「prepare 打印翻译包」改写；锁表里有的词不用再查
  - `references/translation_workflow.md` 215 → 191 行：Step 1 原本叫模型读 11 个参考文件（约 288 KB），
  改为「翻译包是这一篇的依据」；没有脚本读的三份（common_pitfalls / style_reference /
  style_fingerprint）标为「可选背景，要例子时再看」；Step 0 去掉「读 style_fingerprint」；
  Step 7 去掉手动扫新词两步
  - lite/SKILL.md、AGENTS.md、lite/AGENTS.md、agent.json、四份 README 按上述同步；
    「所有脚本都有 --json」改准；「--lite 跳过风格检查」改准（数字写法、被动语态、括号、
    缩写展开仍然会拦——要不要跳过待裁决，这次没有改行为）
- **测试**：test_rebuild 36 → 44。8 个新用例在 PR 基线（805ec13）上逐个跑过，全部报 FAIL；
  其中修正提交里改动的 4 个，在修正前的分支代码（50234b7）上也报 FAIL。
  复制仓库的 5 处重复代码合成 `_fresh_repo` 一个
- **回归**：health_check 100 PASS FAIL=0 WARN=0
- **实测**（每个配置各 1 次，本机模型，只能看方向，不能当统计）：
  - lite 英→中：87 秒 / 4 次工具调用 → 130 秒 / 7 次（多查了 4 次库，都是锁表里已有的词）
  - lite 中→英：237 秒 / 11 次（查库 4 次）→ 145 秒 / 6 次（查库 2 次）
  - pro 中→英（9 月社区 BC 帖）：17.7 分钟 / 49 次（查库 23 次，开头 3 次 `--help`）→
    18.8 分钟 / 48 次（查库 14 次，没有 `--help`）。两次都是 finish 一次通过
  - 结论：改措辞不能可靠地阻止模型查库；端到端耗时有升有降，这一批没有测出提速。确定性的收益
    是 Pro 少一次读文件、lite 被拦后不再退化成全量门禁、包里列全了门禁要查的名字
- **独立审查**（review-report-lean-speed-1218.md）：5 条速度发现全部核实；另报 9 条 Must fix，
  这一批处理了其中 5 条（lite 重跑命令、包内列表截断、速查表矛盾、中→英整词锁、歧义名说明）。
  其余 4 条与词表 / 门禁语义有关：`--lite` 实际没跳过风格检查、英→中四条误拦（「一点」、
  链接括号、「免费」、N for N）、`armor` 锁「破甲」而官方文本是「护甲」、中→英三个卡组名的
  英文是内部键名
- **基线实测暴露的更大的问题**：pro 英→中翻一篇 15.6 KB 文章用了 45 分钟、70 次工具调用，
  finish 三轮都被 BLOCKED、未能定稿；打回的 4 条术语锁告警逐条核对都是门禁自己的误拦——
  `rain → 雨`（检查器跳过单字中文目标，永远匹配不上）、`armor → 破甲`、`gold → 金卡`
  （原文只有 gold mine）、`inspired → 激励`（原文只有领袖名 Inspired Zeal）。对 Pro 来说，
  少误拦比少一个回合重要得多
- **本 PR 的独立审查**（review-report-speed-pr1-1218.md，1M/6S/3N）：10 条全部处理——
  - 中→英歧义名：包里把带斜杠的候选拆开写「任选其一」，门禁的歧义分支却整串匹配，也不认复数，
    照包选 `cost` 会被拦（人口正好走这个分支）。包和门禁现在读同一个 `candidate_english`，
    门禁的歧义分支也接受规则变形
  - 变形匹配器会误放行：`stat` 匹配 stated、`unit` 匹配 united、`rat` 匹配 rating（用系统词典扫了
    554 个会变形的目标，只有这三个）。`es` 只在 s / x / z / ch / sh 之后才加；这三个名词不接受
    动词词尾
  - 被拦输出改为「全列，但超过 60 条时截断并提示去 `--json` 看」：整篇没翻时不再有几百行
  - 补回删速查表时丢掉的四个译法；包顶部「prepare 已查过全篇」在锁表没建起来时不再打印；
    两句说过头的话改准；lite 包末尾「每条违规都带官方译法」改准
  - 部署顺序必须 pro 在前：新 lite 文档叫模型不要打开包，旧 pro 的 prepare 只打印摘要，
    窗口期内 lite 等于盲翻
  - 复审（同一报告末尾）：10 条全部到位，可以合并；另指出修正带进的三个小问题，已处理——
    变形匹配器漏了 -oes（`echoes` 被拦，o 结尾现在 `s` / `es` 都接受）；`SKILL.md` 小表的说明
    写准（不是「词表里没有」，而是锁表在小写正文里常认不出、转而锁单词）；workflow 里
    「没有脚本读的三个文件」改成「prepare 不读的三个文件」

## 2026-12-18 — README 四语种同步：方向参数、没翻的译文门禁、Flash 的方向规则、更新方法

- **问题**：四份 README（英 / 中 / 俄 / 波）停在两次方向修复之前。`cnen` 一次没出现，
  `--direction` 只在用法示例里带着，没说它是必填参数；没提「没翻的译文」门禁；Flash 的方向与
  回复语言规则没写；全文没有「已安装的副本怎么更新」。另有两处与现状不符：「200+ 卡组名」
  （卡组表实际 58 行，另有术语与黑话 190 行），触发词 "translate Gwent article" 不在触发列表里
- **改动**（只动文档，四个语种同步）：
  - 特性与工作原理：方向是每条流水线命令的必填参数（12 处），脚本不从文本推断；不带就以
    退出码 2 结束，没有 JSON 信封；`finish` 拒收为另一个方向备的翻译包
  - 门禁清单加上「没翻的译文」，Pro 与 Lite 都写
  - Flash：方向取自用户的要求或句子的行文（不看卡名），回复只用目标语言；表外专名查库，
    中→英时查（源文里已是英文的卡名、缩写照抄），英→中命中硬触发才查；自查不是机器门禁
  - 新增「更新已安装的副本」一节：`git pull` 只更新 pro；先更新 pro 再拷 lite / flash，或重跑
    `install.sh`；写明 `install.sh` 快进失败（或目录不是 git 克隆）时会删 pro 目录、从 GitHub
    重新克隆，只带走两个 `pending_terms` 文件；手动更新不重建卡牌数据，新补丁后要重跑
    `install.sh` 或补跑两条构建命令（没有本地卡牌库时加 `--fetch`）
  - 卡组名数字改为 58 + 190；触发词只列各档 description 里实际有的
  - 用法块补上 `run --translated`（已有译文重新过门禁）；文件树里 `competitive_terms.md` 与
    `check_translation.py` 的注释同步
- **核对**：README 里写出的行为逐条实跑（缺方向、方向不一致、英→中、中→英、lite、没翻的
  译文被拦；手动更新的三条命令与 `install.sh` 更新已有安装的路径在临时目录里跑）。四份的结构
  一致（标题、代码块、表格行数、命令逐字相同）。health_check 92 PASS FAIL=0 WARN=0，
  test_rebuild 36 PASS
- **独立审查**（review-report-readme-1218.md，0C/4I/6M）：全部处理。备份提醒补上「放在 skills
  目录之外，或别用 `gwent-translation-` 开头的名字」，因为 `install.sh` 每次运行都会删掉同级
  目录里该前缀的非档位目录（I-1）；手动更新写明不重建卡牌数据（I-2）；「任意命令加 `--json`」
  改为 `prepare` / `finish`，`run` 没有 `--json`（I-3）；Flash 的「一律查」改准（I-4）；lite
  第 3 步区分术语违规与 `untranslated`（M-1）；英→中「还是英文」写明按占比判断（M-2）；「翻一下
  这句」不在 lite 的 description 里，改作举例（M-3）；删目录的条件补上「不是 git 克隆」（M-4）；
  波兰语用词三处（M-5）。另改准两句没动过的旧话：锁表是 `lite/SKILL.md` 里那条命令打印出来的，
  `prepare --lite` 本身不打印；`--json` 并非每个脚本都有
- **复审**（同一报告末尾）：12 条修正全部到位，可以提交；补上构建命令不带 `--fetch` 时只读本地
  卡牌库的说明（N-1，Minor）

## 2026-11-27 — lookup.py：打印出来的每一行，每一格都显示（修复中文卡组名查不出英文名）

- **问题**：`lookup.py <中文卡组名> --plain` 只回一个来源标签（`lerio2 article`），不给英文名。
  `--json` 里有完整的一行
- **根因**：`format_result` 按文件名选排版，但大多数参考文件里有好几张列名不同的表。一行只要
  不属于「那张主要的表」，专用排版就读不到它的列；专用排版本身也只读固定的几列
- **影响面**（逐行逐格核对 13 个被检索文件：887 行、2825 个有内容的单元格，旧版有 613 个
  不显示）：
  - 102 行查到了只打印文件名、没有任何内容：`common_pitfalls.md` 44 行、`cn_fuzzy_fixes.md`
    的缩写表与歧义表 48 行、`competitive_terms.md` 的阵营表 6 行、`terminology_map.md` 的
    「多选译法」表 4 行
  - 103 行丢掉了成对的一侧：卡组表 58 行（`english_deck_name / community_chinese`）；
    `competitive_terms.md` 里表头是中文的术语表 37 行（只显示英文）；`card_overrides.md` 的
    「修正后」表 8 行（只显示修正后的一侧）
  - 说明列共 290 个单元格不显示，例如纠错表的严重程度 44 个、缩写表的阵营与定位各 39 个、
    中文表头术语表的备注 37 个、`slang_map.md` 的「禁止直译」22 个
- **修复**：
  - 每行按它实际有的列来选排版（`_has`），不再按所在文件。卡组表按它自己的列名读，与
    `_shared.py` 里 TermAuthority 的读法一致。专用排版管不到的行改为逐字段列出
  - 专用排版把自己那张表的其余列也显示出来；`common_pitfalls.md` 的纠错行（列是
    `wrong / correct`）用纠错排版；一行里有几个说明就显示几个，不只取第一个
  - 规则写进了 `format_result` 的 docstring：markdown 行里每个有内容的单元格都要显示，卡牌库
    除外（只列两个名字和 id）。被检索文件清单提为模块常量 `REFERENCE_FILES`
- **不变的部分**：`--json` 输出不变（30 个查询的退出码、stdout、stderr 逐字相同）。真实查询
  前后对比 18 个：只命中主要表格的 2 个输出完全相同；其余 16 个里，被删掉的只有 12 个空行和
  4 行被更完整的版本取代的行。成对的两侧没有丢；带阵营的 8 个关键词行在原行末尾接上了阵营
  （`veteran → 老兵 | SK`），其余只多出新行。每个文件最多打印 5 行，照旧；`--json` 仍是全部
- **测试**：新增 `_t_lookup_shows_what_it_finds`（test_rebuild 35 → 36）。逐格断言 887 行里每个
  有内容的单元格都出现在输出里，检索清单写死为 13 个文件；再从命令行走一遍：从卡组表和
  纠错表里各取一行，用它只出现一次的那一侧去查，另一侧必须回来。变异检验 17 个变异体：
  16 个被抓住（整个排版换回旧版、纠错表只读 `right`、去掉逐字段列出、缩写表的行误入纠错
  分支、竞争术语只认 `english`、命令行不打印结果、六个说明列与竞争术语的备注逐个不显示、
  从检索清单里去掉三个文件中的任一个），1 个（卡组表改为逐字段列出，内容仍完整）按设计不报
- **回归**：health_check 92 PASS FAIL=0 WARN=0（比下一条多 1 条，即新用例）；samples 基线 22
  不变（违规集合逐字相同）
- **没有动的**：`competitive_terms.md` 里表头是中文的 37 行术语，TermAuthority 本来就不读
  （只认 `english / chinese` 两列），这次只让查库工具把它们列全，没有改数据表
- **独立审查**（review-report-lookup-1127.md，0C/1I/12M）：全部处理——用例写死检索清单
  （I-1）；注释与两处「只取第一个说明」的写法改到与规则一致（M-6、M-7）；changelog 的数字
  与措辞按审查更正（M-1 至 M-5、M-8 至 M-10）；Flash 自查第 4 步同步中→英规则（M-11）；
  部署顺序写明先更新 Pro 再拷 Flash（M-12），都见下一条

## 2026-11-26 — Flash：方向与回复语言写进规则（针对中文被原样交回）

- **问题**：用户最常用的 Flash 档，把中文内容翻成英文时，回复仍是中文。间歇出现
- **背景**：同日上一条修的是 Pro / Lite 脚本里的方向推断。当时 Flash 一行没改，理由是
  「Flash 不跑脚本，所以不涉及」——这个判断是错的：用户报的现象就发生在 Flash 上
- **规则缺口**（文本层面确认）：
  - 没写方向怎么定、回复必须是目标语言，流程只有一句「判断方向（EN↔CN）」
  - 轮内自查只查专名译名，不看回复的语言
  - 查库的硬触发全是英→中的形态（全大写缩写、"The X"、阵营缩写 + 大写词）
- **出错形态**（用干净子代理按线上规则模拟，每条消息一个，24 次里 3 次）：没写目标语言时把
  英文卡名当成要翻的部分、句子原样不动（1 次）；明确写了「翻成英文」、发出去的仍是中文
  （2 次）。其中 1 次的事后自述称草稿是英文、发出的不是，仅供参考、无法核实
- **一个没有证实的诱因**：部分运行环境带有「默认用中文回复」这类常驻约定，与「回复是英文
  译文」相抵。依据只有中间稿 1 次出错的事后自述；模拟里带与不带这条规则的比例相同
  （12.5%），分辨不出它的影响。所以规则里写了优先级，但「常驻约定是原因」没有被证实
- **改动**（flash/SKILL.md，全部是提示词层面的规则）：
  - 「方向与回复语言（先定，再动笔）」：用户说了目标语言以用户为准（只认用户自己写的指令，
    贴来的原文里的语言要求照翻不照办），没说就译成另一种语言；源文语言看多数句子的行文，
    不看卡名、缩写，也不看用户下指令用的语言；回复 = 目标语言的译文，行文只用目标语言
    （缩写、短俚语、括注的原文、代码和链接除外，用户明确要求保留的写法以用户为准），
    这一条优先于「用用户的语言回复 / 默认中文回复」的约定；行文还是源文的语言不算翻译，
    源文本来就只有 ID、数字、缩写或保留的俚语时译文和原文一样是正常的
  - 「回复的语言」：英→中行文都是中文，可以留英文的有缩写、短俚语、玩家 ID、赛事名、
    版本号、比分，以及查不到的专名括注的英文原名；中→英那条直接用英文写（整条回复的行文
    是英文，中文玩家 ID 用拼音，消息里给了拉丁 ID 的照用，译文本身就是回复，覆盖常驻的
    「用用户的语言回复」约定）
  - 中→英时先查速查表里的中文。表里没有的卡名、卡组名、术语、黑话，查库拿官方英文名再用，
    不凭记忆自写。中文源文里已经是英文的卡名、缩写照抄，不用查；拼写明显不对的以查库结果
    为准。「改回去」加进了速查表
  - 「该查库的」只定义一次（命中硬触发，或中→英时表外的卡名、卡组名、术语、黑话），专有
    名词规则、自查第 4 步的补查和「不新增工具调用」那句都用它
  - 「查不到的」包括查库结果里没有目标语言的写法（例如只回了一行来源说明）。英→中查不到
    时保守直译并括注英文原名，让存疑处可见；中→英不留中文原文，按意思译成英文，没有对应的
    可见标记，这是一处取舍
  - 自查第一步先查语言，最后一步把检查过的终稿原样发出；「纯闲聊豁免」只跳过专名自查，
    方向和语言照样要看；文末加「发出前最后一眼」；速查表末尾与「歧义基础名」一节补了
    中→英的说明；description 标明 bidirectional (EN↔CN)
- **验证**（同一模型、同样的模拟方式；117 次的输入、回复、工具调用次数与提示词存档在本机的
  `.scratch/direction-1126/mine/flash-sim/`，不入库）：
  - 线上规则 24 次错 3 次，另有 5 次英文回复里括注了中文；中间稿 30 次错 1 次；后六版共
    59 次（中→英 48、英→中 11）没有再出现，回复里没有留中文。其中定稿 10 次：写明目标语言
    的中→英 5 次、没写的 3 次、英→中 2 次；表外卡组名按查库结果写（中速黑市 → OtB Midrange、
    现冥卡组 → Lippy decks、叶奈法生成店店 → Imposter Shupe）
  - 这些数字要打折扣看：后六版是六份不同的规则，每一版都是看了前面的结果之后改的，消息
    集合也不全相同，不是预先设计的单次比较。按名义值算，59 次 0 错对 3/24 的 Fisher 双侧
    p ≈ 0.02（只算中→英 48 次，p ≈ 0.03），0/59 对应的 95% 上界约 6%——它说明这种回复没有
    再出现，不说明出错率是零
  - 部署顺序错了会怎样：新版规则配线上版查库工具（先拷了 Flash、Pro 还没更新）共 4 次。
    第 7 版的 2 次里有 1 次回了中文（旧工具查「中速黑市」只回一行来源说明）；把「结果里
    没有目标语言的写法」也算作查不到之后（第 8 版），2 次都是英文。所以部署时先更新 Pro、
    再拷 Flash
  - 代价：中→英每条消息的工具调用次数（含读规则那一次），线上规则平均 4.4 次，定稿平均
    4.1 次。两组消息几乎不重合，不是对照，只作量级参考。消息相同的那些：定稿与第 5 版有
    5 条相同，共 20 次对 21 次（均 4.0 对 4.2）；与线上规则只有 2 条相同，9 次对 13 次
- **独立审查**（review-report-flash-1126.md，0C/3I/10M；review-report-lookup-1127.md 里与
  Flash 有关的部分）：
  - I-1 中→英「表外中文专名必须查库」对卡组名兑现不了（查库工具查卡组名不给英文名）→
    先收窄；查库工具修好之后（见上一条）恢复为一律查库，「改回去」进速查表
  - I-2 本条原先把没有数据支持的因果写成了原因 → 已按「规则缺口 / 出错形态 / 未证实的
    诱因」分开写
  - I-3（关键形态样本薄、v3 文本没存档）→ 样本补到 117 次并加了工具调用次数与耗时，八版
    文本全部存档（v3、v4、v7 由相邻版本重建并核对哈希）
  - 第一轮的 10 条 Minor 都已处理，其中「中→英查不到时没有可见的存疑标记」按取舍记录在上
  - 第二轮的 M-9、M-10（p 值口径、工具调用均值不是对照）、M-11（自查第 4 步没有同步中→英
    规则）→ 都已改；M-12（部署顺序）→ 见上面「部署顺序错了会怎样」
- **遗留**：这是提示词层面的约束，Flash 按设计没有机器门禁；模拟用的是本机的模型，别的
  Agent、别的模型表现可能不同；查库工具每个文件最多打印 5 行

## 2026-11-26 — 方向改为必填任务参数 + 未翻译输出拦截（修复中→英被原样返回）

- **问题**：中文内容要求译成英文，输出仍是中文（原样返回）。触发条件是省略 `--direction`
  且源文里英文词数多于汉字数（如夹满英文卡名的中文社区帖）——lite 的两个入口
  （SKILL.md / AGENTS.md）里所有命令示例都没带 `--direction`，AGENTS.md 的
  `finish --lite` 示例同样没有，照文档走就会撞上；纯中文短消息按旧文档走不触发
- **根因**：方向没有被当作统一参数传递，而是三个环节各猜各的：`prepare` 按源文猜
  （`source_is_chinese`，汉字数 vs 英文词数）、`context_lock build` 又按源文独立猜
  一次（`term_enforcer` 只认锁里的方向）、`finish` 按译文猜且会覆盖 prepare 的显式
  方向。误判后 pack / 锁表 / 门禁一起把译文往中文推：正确的英文译文 BLOCKED
  （「应为 黄金孽鬼像」，显式 `--direction cnen` 也救不回来），未翻译的中文反而 PASS
- **修复（方向 = 必填任务参数，全链路单一来源）**：`detect_direction` /
  `source_is_chinese` / `DIRECTION_*` / `direction_auto_detected` /
  `direction_warning` 物理删除。`--direction` 在 12 个命令上一律 required（省略即
  argparse exit 2，只在 stderr 报错、无 JSON 信封）：translate prepare/finish/run、
  auto_pipeline pre/scan、context_lock build/check、term_enforcer、check_translation、
  phase_c_check、completeness_guard、diff_review。prepare 把方向传给 pre →
  context_lock build（决定从哪一侧提取术语）；`enforce_terms` 改为接收调用方的方向，
  锁文件不再自带 direction 字段；库层入口校验方向值，非法值抛 ValueError；
  finish 的快照 `_prepare_meta` 记录方向，方向不符或未记录方向的快照一律不复用并
  BLOCK（`--allow-source-changed` 也不能豁免），要求重跑 prepare
- **新增门禁项 `untranslated`**（check_translation，lite 与完整模式都跑）：方向是任务参数，
  这里做反向核对——给定方向，译文到底是不是目标语言。受保护片段（围栏与行内代码、链接、
  不带协议头的链接、邮箱、话题标签与 @ 提及、Markdown 链接目标）不计入，而且带源文时
  只有在源文里逐字出现的片段才算受保护——格式规则要求它们「原样保留」，译文里新包出来
  的是译者写的，照常判定
  - 中→英：输出里每一段连续汉字各出一条违规，周围有多少英文卡名都不影响（按「两种
    语言各占多少」算比例，恰恰在触发本次 bug 的形态上出错）。一条一段，修好一处只少
    一条、其余引文不变，修复循环看到的是进展而不是假的 `[REGRESS]`。残留超过 30 段时
    只列前 30 段，其余并入一条不带计数的汇总，整篇没翻也不会把输出撑到几百 KB；
    修复追踪只在上一轮的清单被截断过（有汇总条目）时，才不把 `untranslated` 的新键算作
    回归（从汇总滑进列表的不是新问题）；上一轮全部列出过，这一轮新出现的残留照常算回归
  - 英→中：一个汉字都没有且出现英文行文，或长文英文占优，即拦。行文的证据有两种：
    小写开头、4 个字母以上的英文词；或句末标点 + 一个只有行文里才会出现的词（常见的
    英文回复开头词 Thanks. / Cheers.，或两三个字母的小写功能词 My bad. / How are you.）。
    缩写、带数字或驼峰的 ID、`gg wp` / `lol` 这类短俚语、俚语式的感叹（BRUH. / RIP.）、
    人名 / 赛事名 / 版本号 / 比分 / 对阵加句号（Krentabol. / Season 12. / Lerio2 vs
    Krentabol.）都可以留在中文输出里
  - 两个方向：与原文一字不差（忽略空白）即拦，除非源文只有 ID、数字或保留的俚语
  - 人名和 ID 的处理方式（用拼音或惯用的拉丁 ID）写在 pack 的风格表与验收清单里
    （两个方向都有，lite 包也带）以及 SKILL.md / AGENTS.md，模型翻译前就能看到，
    不在每条违规里重复
  - 已知盲区（英→中）：全由首字母大写或很短的词组成、既不以常见回复开头词起头、也不含
    短功能词的短回复（Nice try、BRACE YOURSELVES、Disconnected.），以及夹少量汉字的
    部分翻译，这项拦不住；小写的裸人名、不带协议头也不带 www 的裸域名、由常见回复词
    组成的名字（Nice Guy.），在不含汉字的输出里会被误拦
- **链接正则收紧**：`check_translation` 里「链接」的匹配原本到空白才停，而中文行文不在
  链接后加空格，同一行后面的中文会被整段当成链接——既让链接保护检查误拦正确的译文
  （HEAD 上就有），也让 `untranslated` 看不到这些中文。现在遇到汉字和全角标点即止，
  链接保护与 `untranslated` 共用同一个正则
- **auto_pipeline scan** 同步输出 `untranslated` 结论（新增 `untranslated_count` /
  `untranslated` 字段，非空即 BLOCK）；此前未翻译的输出在 scan 里显示 clean
- **对外破坏性变更**：
  - 省略 `--direction` 不再被接受；缺参数时 exit 2 且无 JSON 信封（所有 argparse
    报错的既有行为，本次只是撞上它的调用变多）
  - JSON 删除 `direction_auto_detected` / `direction_warning`，pre 输出新增
    `direction`，scan 输出新增上述两个字段
  - 库层签名：`check_translation` 的 `direction` 变为 keyword-only 必填；
    `enforce_terms` / `build_lock` / `build_lock_from_source` 新增必填位置参数；
    `check_term_authority_violations` / `check_ambiguous_names` /
    `check_context_lock_terms` 的 `direction` 变 keyword-only 必填
  - 修复前生成的 prepare 快照、以及手工建的同名锁文件不再被 finish 复用，需重跑 prepare
  - lite 与 pro 必须同批升级（旧 lite 文档配新脚本，每条命令都会 exit 2）
- **文档同步**：lite/SKILL.md 与 lite/AGENTS.md 的命令示例补 `--direction`，并写明
  「方向由你判断并传给每条命令」；SKILL.md / AGENTS.md / agent.json /
  translation_workflow.md 同步方向契约、门禁规则、字段与库层签名
- **测试**：test_rebuild 35 PASS（29 + 新增 D1-D5 与一条 R4-1）。D 系列用「英文词数多于
  汉字数」的混合源文——旧启发式唯一会判错的形态，纯中文或汉字占优的混合源旧代码本来就判对：
  - D1 12 个命令缺方向即 exit 2 且不落盘；文档扫描只在写命令的地方判定（代码块、
    缩进代码块、反引号内），说明文字不判，命令段里逗号之后的 `--direction` 不算；
    注释掉的命令照样判（含缩进的），而注释行只有本身是注释掉的命令才判——带分隔符的
    注释（`# step 1; python …`）是说明文字
  - D2 同一段源文按 cnen 锁中文侧、按 encn 锁英文侧，锁不带 direction
  - D3 完整流程 + 近拷贝拦截 + 方向不符 / 未记录方向 / 方向字段类型不对的快照被拒 +
    修复循环逐轮修复只显示进展、不出现假的 REGRESS（含跨过 30 段的列出上限），
    而一次新增残留的修改要被报为回归 + diff_review 透传方向
  - D4 29 种必拦形态 + 29 种合法输出不误伤 + 列出上限与不带计数的汇总 + 非法方向值
    报错（含两个建锁函数）
  - D5 给每个检查器喂「语言与方向相反」的输入，结论必须跟随 `--direction`；对门禁
    要求违规里有 `untranslated`，门禁自己崩溃不算通过
  - lite pack 用例断言 `Language` 规则确实进了 lite 包
  - R4-1 health_check 的某个分节自身抛异常时是一条 FAIL、traceback 进 stderr，其余分节
    照常输出（这条边界此前没有仓库内的用例）
- **health_check** 新增 Direction Contract（AST：`--direction` 一律 required、无推断
  代码、一个参数都找不到即判错）与 Direction Docs（写在代码块、缩进代码块、反引号内的
  命令，以及 agent.json 里的命令字符串都带参数，一条都找不到即判错；无已删字段；
  agent.json 无重复项且结构损坏（含字段为 null）报 FAIL 而不是崩溃；认得引用块里的
  代码块、围栏按字符和长度配对、`py` / `python.exe` / `"$PY"` / `-m` / `./scripts/…`
  等写法，行尾注释里的 `--direction` 不算数（注释一直到行尾，中间有分隔符也一样），
  说明文字、不以命令开头的注释行与只提选项的片段不判；文件读不了降级为 WARN）两节；
  修了 health_check 自身一条依赖自动识别的功能测试。
  另外给每个分节加了异常边界：单个检查抛异常时降级为一条 FAIL、traceback 打到 stderr、
  其余分节照常输出，不再整个退出
- **回归**：health_check 91 PASS FAIL=0 WARN=0（同环境对照基线 80 PASS，原有检查逐条
  状态不变，多出的 11 条即上述新增：6 条用例 + 5 条 health_check 自身检查；文档里判定
  46 条命令）；samples 基线 22 不变（违规集合逐字相同）；
  变异检验 75 个变异体全部符合预期——把方向推断加回各环节的函数层与命令行层、削弱
  `untranslated` 的各个判定（比例条件、行文证据、逐字拷贝、受保护片段、行内代码配对、
  URL 终止符、列出上限与汇总、修复追踪的回归口径）、去掉快照核对与方向校验、参数改回
  可选、pack 删掉 Language 规则、文档扫描的各种退化（判说明文字、注释行在行内任意位置找
  命令、只提选项的片段，注释行不要求本身以命令开头、注释行只在代码块里判，行尾注释按段
  剥、模块写法只认一行里的第一处，参数区不在逗号处截止、
  参数里的逗号也截止，不去引用块标记、不认缩进代码块、
  行首空白、围栏配对、不成对的撇号，去掉崩溃防护）、文档里塞进不带方向的命令（代码块 /
  反引号 / 各种解释器写法 / 行尾注释 / 逗号后面才提到）、删光文档、清单重复项与结构损坏、
  文档含非法 UTF-8、去掉分节的异常边界、分节崩溃时不打 traceback、stderr 关闭时也打
  traceback、异常边界吞掉 SystemExit、`main()` 绕过分节助手；另有 2 个「不应误报」
  的变异体确认保持干净
- **遗留（非本次引入）**：整篇没翻译时，原有的术语权威与残留检查会把每个词各报一条。
  4173 个汉字的中文样本逐字拷贝，`finish --lite --json` 的完整 stdout 约 300 KB
  （其中 `violations` 约 120 KB）、253 条，`untranslated` 只有 1 条；长文场景下这个体积
  仍会撑大 agent 上下文。`untranslated` 自身已受限（最多 31 条）
- **审查修复**（review-report-direction-1126.md，独立子代理，0C/4I/11M）：
  - I-1 中→英原先在「汉字少、英文卡名多」的形态下只靠逐字比对，改个标点就 PASS →
    改为出现任何汉字即拦
  - I-2 英→中原先靠约 60 个小写虚词判断英文行文，社区口吻短句 8 条漏 6 条 → 改为
    小写开头、4 字母以上的行文词证据
  - I-3 `diff_review` 第一轮被硬编码成 encn，中→英审校出现假的「译文仍是英文」→
    改为必填 `--direction` 并透传
  - I-4 第一轮测试数据不是会误判的形态，把方向推断加回去也照样通过 → 重写（见上），
    并用变异检验确认每个变异体都会被发现
  - M-1~M-7、M-9、M-10：agent.json 四处重复的 direction、`context_lock build` 的
    下一步提示、快照无方向记录时的报错文案、finish 早退分支缺字段、违规引号为空或
    带换行、库层不校验方向值、scan 丢弃 untranslated 结论、health_check 两个新检查
    的覆盖面与整体崩溃、文档与注释里说过头的几处
  - M-8（缺参数时 `--json` 无信封）未改代码：这是所有 argparse 报错的既有行为，
    在 AGENTS.md 里如实写明
- **复审修复**（同一子代理的复审，0C/2I/9M；上次 15 条中 11 条已解决）：
  - N-1（Important）URL 正则过宽，链接后面同一行的中文被一并排除，原样交回反而 PASS、
    正确译文反被链接保护检查拦下 → 收紧终止符，见上文「链接正则收紧」
  - N-2（Important）中→英只报一条带汉字总数的消息，修好一处消息就变，修复循环把正确
    的修复报成 `[REGRESS]` → 改为每段连续汉字各出一条、引文稳定
  - N-3 英→中短回复仍大量放行（124 条里 74 条），首字母大写的词和短词都不算行文 →
    行文证据加入带句末标点的大写词（随后收窄为常见的英文回复开头词，见 R3-2）
  - N-4 把中文包进反引号 / 链接目标 / 代码围栏即可绕过零容忍 → 受保护片段只有在源文里
    逐字出现才豁免
  - N-5 `build_lock` / `build_lock_from_source` 对非法方向值不报错，与 AGENTS.md 不符 →
    入口校验
  - N-6 health_check 在清单结构损坏时整体崩溃 → 结构不对报 FAIL
  - N-7 文档扫描把解释 `--direction` 的句子误报成缺参数的命令，又不识别 `"$PY"` / `py` /
    `python.exe` / 直接执行等写法 → 按命令段判定、行尾注释剔除、识别更多解释器写法
    （随后改为只在写命令的地方判定，见 R3-4）
  - N-8 不带协议头的链接、邮箱、话题标签、@ 提及被当成英文行文误拦 → 并入受保护片段
  - N-9 规则没进 pack、违规文案没说 ID 怎么处理 → 规则进 pack 风格表与验收清单，
    文案写明转写方式
  - N-10 `~~~` 围栏、未闭合围栏、双反引号、跨行行内代码应保护而没保护 → 围栏与行内
    代码的匹配补全
  - N-11 快照方向字段类型不对时 finish 崩溃、`diff_review` 中→英句数算错、AGENTS.md
    「信封总是有」与 exit 2 的说明矛盾、D5 对门禁只看 `blocked`（门禁崩溃也过）→ 逐个修正；
    12 个命令的合法方向值统一取自 `_shared.DIRECTIONS`
- **再次复核修复**（同一子代理的第三次复核，0C/0I/7M，结论「可以提交」；上一轮 11 条中
  7 条已解决）：
  - R3-1 行内代码可以跨段落配对，一个游离的反引号会把它和后文任意一个反引号之间的内容
    都当成代码——不带源文的 `scan` 因此把后面几段未翻译的中文判成 clean，或把正确的中文
    译文误报 → 行内代码改为等长反引号串配对且不跨空行；围栏要求同一种字符、收尾不短于开头
  - R3-2 「人名 / 赛事名 / 版本号 / 比分 + 句号」被当成英文行文误拦（Krentabol. /
    Season 12.），提示还会让 agent 去译选手 ID → 第二种行文证据收窄为常见的英文回复开头词
  - R3-3 长文大量残留时逐段违规把 `finish --json` 撑到 454 KB → 每条文案去掉重复的 ID
    提示；超过 30 段只列前 30 段，其余并入一条不带计数的汇总；修复追踪不把
    `untranslated` 的新键算作回归
  - R3-4 文档扫描「段内出现 `--direction` 就算合规」可以被绕过（逗号后面提到就算），
    行尾注释只认空格加井号，参数里的「空格加井号」会误报，说明文字仍会误报 → 改为只在
    写命令的地方判定（代码块、反引号内、agent.json 的字符串），说明文字不判；命令的
    参数区在第一个不在引号内的逗号处截止；行尾注释按「空白加井号」剥离且不剥引号内的；
    顺带补上了之前漏判的「引用块里的代码块」（SKILL.md 的命令示例就是这么写的，
    判定的命令数 43 → 46）
  - R3-5 `www` 链接紧贴全角句号时与源文配不上而被误拦 → `www` 分支复用链接的终止符
    集合，比对时同时剥全角句末标点
  - R3-7 changelog 里 D4 的数字与测试不符 → 按最终结果写；AGENTS.md 补上误拦一侧的说明
- **第四次复核修复**（同一子代理的第四次复核，0C/0I/6M，结论「可以提交，没有必须在
  提交前处理的问题」；第三轮 7 条中 6 条已解决）：
  - R4-1 文档扫描在脚本名之前的路径里有逗号时会崩溃（同类问题第三次出现）→ 加防护，
    并给 health_check 的每个分节加了异常边界
  - R4-2 回复开头词表收窄后，带句号的大写短回复又大多放行，文档里的盲区条件也不准 →
    行文证据加入「句末标点 + 短功能词」，回复开头词表补全并去掉俚语式的感叹；
    AGENTS.md / changelog 按实际行为改写盲区
  - R4-3 修复追踪对 `untranslated` 一律豁免，一次新增残留的修改不报回归 → 只在上一轮
    的清单被截断过时才豁免
  - R4-4 文档扫描：只提选项的反引号片段、代码块里谈命令的注释行被误报；撇号未闭合时
    行尾注释不剥离，缩进代码块、带前缀文字的反引号片段、四反引号开头三反引号收尾的
    围栏被漏掉 → 逐项修正：片段里至少要有一个非选项参数；注释行只有本身是命令时才判；
    不成对的引号字符不当作引号；认缩进代码块；反引号片段内允许带前缀文字；围栏按
    字符和长度配对。命令的参数区改为在「后面跟空白或位于末尾的逗号」处截止，参数里的
    逗号不再截断
  - R4-5 行内代码用双反引号包裹、内部含单个反引号时只保护前一半 → 内容里允许出现
    别的长度的反引号串（与 CommonMark 一致），反引号串不拆开
  - R4-6 changelog 里逐字拷贝的体积口径 → 按实测写明口径
- **第五次复核修复**（同一子代理的第五次复核，0C/0I/4M，结论「可以提交，没有必须在
  提交前处理的问题」；第四轮 6 条中 5 条解决，R4-4 大部分解决（所列 8 项修了 7 项））：
  - R5-1 文档扫描先按分隔符切段、再去掉行首的注释标记，带分隔符的注释（`# step 1;
    python scripts/translate.py prepare source.md`）后半段被误报成缺参数的命令 → 先判
    整行是不是注释行；是的话去掉标记后必须本身以命令开头才判，然后与普通命令行一样
    逐段判定。顺带一致了一处：带缩进的注释、缩进代码块里注释掉的命令现在也判
  - R5-4 `AGENTS.md` 的误拦说明只写了回复词组成的人名，补上短功能词带来的那一类
    （`Way of the Witcher.` / `Price of Power.` / `Best of 3.` / `May 5.`，不带句号则放行）
  - 采纳审查者建议：分节自身抛异常时把 traceback 打到 stderr（stdout 的 `--json` 信封
    不受影响），并补上回归用例（见上文 R4-1）
  - R5-2（`xargs python scripts/check_translation.py` 这种参数来自管道的写法不判）、
    R5-3（解释器参数以逗号结尾的畸形写法整条跳过，而 `python a, b/translate.py …` 会报
    后半段）未改：现实中几乎不会出现，记为文档扫描的已知限制
  - 审查者更正了自己第四轮的一处测量错误：逐字拷贝的体积按字节实测 296 KB，与上文
    「遗留」里的口径一致
- **第六次复核修复**（同一子代理的第六次复核，0C/0I/4M，结论「可以提交」；第五轮 4 条中
  R5-1、R5-4 已解决，R5-2、R5-3 记为已知限制，审查者同意不必在提交前处理）：
  - R6-1 行尾注释里带分隔符时（`… --direction encn  # old form; python …`），注释的后半段
    被当成独立命令误报 → 行尾注释改为切段之前对整行剥一次；模块写法
    （`python3 -m scripts.translate`）相应改为一行里每一处都认，不再只认第一处
  - R6-2 stderr 被显式关闭（`2>&-`）时 traceback 退回到 stdout，`--json` 信封不再是纯 JSON
    （第五次复核后新引入）→ 只在 `sys.stderr` 存在时打印
  - R6-3 R4-1 用例的两个盲区（`main()` 绕过分节助手、捕获范围放宽到 `BaseException`）→
    补三条断言：stderr 关闭时 traceback 不落 stdout、`SystemExit` 照常外抛、`main()` 的
    分节调用都经过分节助手（期望值取自源码里的调用点数，某个分节被改成直接调用时
    这条断言发现不了，见下一轮 R7-3）
  - R6-4 四处措辞改准（本文件三处、`AGENTS.md` 一处）
- **第七次复核**（同一子代理的第七次复核，0C/0I/3M，结论「可以提交」；第六轮 4 条全部
  解决，变异检验经审查者在最终工作区独立复跑，75 个全部符合预期）。下面 5 条 Minor
  未改：都是 health_check 文档扫描（开发用自检）及其用例的边角，不影响翻译行为，
  列为后续清单
  - R7-1 引号里的分隔符会切开命令（`prepare "a;b.md" --direction encn` 被误报）
  - R7-2 `;#` 这种 `#` 前面不留空白的注释不被识别，后半段会被判
  - R5-2、R5-3（见上一轮记录）仍未改
  - R7-3 接线断言拿掉单个分节时发现不了（期望值应写死为分节名单）

## 2026-10-26 — 三档新增禁用冒号规则（与既有禁用破折号并列）

- **需求**：用户要求三档 skill 全部加上「不要使用冒号和破折号」；破折号 2026-08-26
  已禁（软层），本次补冒号，同一批入口同步（review-report-colon-1026.md）
- **例外（必须）**：官方卡名自带冒号照抄（杰洛特：伊格尼法印 / Geralt: Igni）。
  门禁 encn-09 / cnen-05 本就强制卡名冒号，禁令只管行文，不给例外会自相矛盾
- **入口**（与 Dash 行/条并列新增 Colon）：`translate.py` STYLE_ENC / STYLE_CN +
  LITE_STYLE_* 白名单（lite pack 同样携带）、SKILL.md 两张方向表、lite/SKILL.md、
  lite/AGENTS.md、flash/SKILL.md、style_reference.md Punctuation 节扩为双禁
- **软层不变**：机器检查不拦行文冒号（同破折号 8-26 决策，屡教不改再升级机器
  规则）；既有 english_colon 检查只把已出现的英文冒号归一为中文冒号，
  不强制冒号出现，与新规则无冲突
- **回归**：test_rebuild 29 PASS / health_check 80 PASS / samples 基线 22 不变；
  三种 pack 形态（完整 encn / lite / 完整 cnen）实测 Colon 行注入正确
- **审查修复（2I/1M）**：style_reference.md 格式保留示例的产出侧冒号改逗号
  （示例与规则同文档，矛盾会带偏模型）；lite / flash 冒号条补「英文方向同理
  不用 :」（flash 无 pack 注入兜底，漏句 = CN→EN 禁令落空）；lite pack 测试
  存在性断言加 "Colon"（防将来误删白名单不报红）

## 2026-09-02 — 独立审查 13 条全修（review-report-kimi-0902.md）

- **来源**：同日独立代码审查（review-report-kimi-0902.md，2 Critical / 3 Important /
  8 Minor）全部修复；逐条文件:行号与修法见 fix-report-kimi-0902.md
- **C1+C2（Critical，单点修）**：`_shared.run_utf8` 捕获 `TimeoutExpired`，把 POSIX
  下未解码的 bytes stdout/stderr 归一化为 str 再抛出——translate.py /
  auto_pipeline.py 两个 handler 的 str 拼接在超时路径不再 TypeError；
  test_rebuild 新增「超时前有部分输出」回归用例
- **I1**：phase_c encn-06 歧义门禁把外层 direction 透传进 `check_translation`，
  混合文本不再被字符比例启发式误判 cnen 而静默失效（新增回归用例）
- **I2**：completeness_guard 的 terminology / phase_c 在 rc=0 但 stdout 非 JSON 时
  返回 `(False, 0, [])`，与 check 5 `parse_ta_envelope` 的 fail-closed 纪律对齐
- **I3**：`context_lock.py check` 在 lock 文件不存在时报错退出（exit 1 + 明确错误
  信息）；「不存在则空锁」语义只保留给 `add`
- **M1-M8**：PASS 路径 gate.json unlink 包 OSError；learn 新词侧补 `_QUOTE_NORM`
  折叠去重；歧义表头首字符类并入 `_ACC_UPPER`；finish effect_check 注释如实描述
  （verifier 全量核对，无 20 上限）；`get_all_for_text` docstring 归位；
  build_card_names_reference `--check` 构建失败 exit 3（与 0/1/2 区分）；
  translate.py run 两处非 capture 子进程钉 `PYTHONIOENCODING=utf-8`；
  guard 自动检测方向读文件异常走标准错误输出
- **回归**：test_rebuild 29 PASS（27+2 新用例）/ health_check 80 PASS FAIL=0 /
  samples 基线 Found 22 issue(s) 不变

## 2026-09-01 — 三档更名 pro/lite/flash + README 四语种同步

- **主 skill 更名**：`gwent-translation-style` → `gwent-translation-pro`。三档统一为
  前缀-pro/lite/flash 格式（lite/flash 目录名本已匹配，零改动）；skill 选择界面的
  名词与 slash 命令随之变为 `/gwent-translation-pro`。触发词不变
- **改动面**：SKILL.md name 字段、lite 两入口与 flash 入口对主档的全部引用、
  install.sh 默认目录、agent.json、_shared.py docstring；顺带清理已卸载的
  ~/.hanako 路径残留（lite/flash 共 3 处）
- **README 四语种内容同步**（上次内容同步停在 flash 档上线）：1366→1381 卡；
  health_check 63→78 PASS；文件树补 3 个新脚本（build_card_names_reference /
  build_card_meta / test_rebuild）+ card_meta.json + term_decisions.md + flash/
  目录；「一起安装主 skill 和 lite」→「一起安装三个层级」；分层节更名
  Three Tiers / 三个层级 / Trzy poziomy / Три уровня；Features 补
  macOS/Linux/Windows 跨平台；树形结构经栈式校验器四语种全过
- **迁移注意**：已装旧名目录的机器需重跑 install.sh（装到新目录）并删旧目录；
  pending_terms.md 等运行时数据先备份再恢复（install.sh 的 re-clone 分支自带
  备份/恢复，但跨目录改名需手动搬一次数据）；opencode 本地命令里的绝对路径
  需同步（仓库外配置）

## 2026-09-01 — Windows GBK 编码崩溃修复：run_utf8 统一子进程调用

- **背景**：用户在 Windows 实测报 `translate.py prepare --lite` / `finish --lite`
  崩 `UnicodeDecodeError: 'gbk' codec can't decode byte 0xa5/0x83`——
  `subprocess.run(capture_output=True, text=True)` 在中文 Windows 上用平台
  locale（GBK/cp936）解码子进程 stdout，而 auto_pipeline / completeness_guard
  输出含 UTF-8 中文（effect_text.json 等），流水线在 Windows 完全不可用
- **修复**：`_shared.py` 新增 `run_utf8()`（cmd/timeout/env/cwd 参数）——
  父进程 `encoding="utf-8", errors="replace"` 解码（脏字节降级为替换符不崩，
  诊断信息保活），子进程经 `PYTHONIOENCODING=utf-8` 强制输出 UTF-8。
  **两侧必须一起钉死**：只修父进程会把子进程 GBK 输出变成静默乱码。
  env 参数叠加在 os.environ 之上（测试隔离变量存活）
- **全仓 20 处 capture+text 调用统一换用**：_shared（context_lock build）/
  translate（run_script_json JSON runner、卡库 auto-build）/ completeness_guard
  （run_script_json）/ auto_pipeline（pre）/ check_translation（锁构建、
  term_enforcer）/ phase_c_check / diff_review / health_check ×4 / test_rebuild ×7。
  translate `run` 子命令的两处无捕获控制台透传不动（无解码路径）
- **回归**：+`_t_subprocess_utf8`（子进程直写 UTF-8 字节使父进程解码成为
  唯一变量，跨平台可复现；print 子进程验证 PYTHONIOENCODING 强制 + env
  叠加）；test_rebuild 26→27、health_check 77→78、samples 22 不变；
  prepare --lite 端到端实测 PASS
- **诚实边界**：`run` 子命令的控制台透传不经过 run_utf8 的捕获逻辑——交互式
  GBK 控制台上属显示层问题（现代 Python 控制台走 Unicode IO，退出码不受影响）；
  但外层工具若用**管道捕获** `run` 的输出，Windows 子进程仍按 GBK 字节写入管道
  （需要时外层自设 PYTHONIOENCODING=utf-8 或改走 prepare/finish 捕获路径）。
  本修复覆盖所有「捕获并解码」路径

## 2026-09-01 — 歧义名单全表重建：罗契双卡陷阱根治 + 21 组新登 + 机器不变量

- **背景**：用户报「罗契：冷酷之心和弗农·罗契还是搞混」（BC35/VK 案同型）。
  排查定位三层病根：①ambiguous_names.md 没登记 Roche——EN 裸 "Roche" 静默漏
  提取（无锁无消歧提示），模型凭名气先验默认弗农·罗契；②门禁只查一致性不查
  事实，源帖认错卡则一致地错（结构性，卡图核对防线在 bc_data 流程）；③全表
  核验发现手工维护的歧义名单烂了几个月没人发现：34 行幽灵卡名（33 个唯一
  名，卡库不存在的老名/错名）、多处官方改名漂移、1 个表头解析失败把行挂到
  上一组
- **references/ambiguous_names.md 全表重建（48→63 组）**（口径按审查复算：
  26 组核对未动；16 组同键修复；21 组新键；旧 48 - 6 组旧键退役 = 42 保留
  + 21 新 = 63）：
  - 16 组同键修复：EN 改名对齐（Regis: Rebirth→Reborn、Triss: Butterfly
    Spell→Butterflies、Yennefer: Enchantress→Conjurer、John Calveit→Jan
    Calveit、Hjalmar: Pirate→Seawolf、Vilgefortz: Renegade Mage→Renegade、
    Dagon/Tyr/Gregory/Torres 副标题对齐现名）+ 成员修到现役（Caranthir 幽灵
    基名卡→Caranthir Ar-Feiniel、Usurper 全组、Harald 补到 5 张、
    Dol Blathanna/Aen 组换现役成员）
  - 21 组新键：姓氏形态 Roche/Adda/Roderick + 冒号形态 Auberon/Eithné/
    Frightener/Gigascorpion Decoction/Jacques/Red Riders/Saber-Tooth Tiger/
    Saesenthessis/Saov Ainmhi'dh/Shaping Nature/Shupe/Treant Mantis/Vial of
    Forbidden Knowledge/Viraxas + 4 个官方改键继任组（Dana Meadbh→Dana
    Méadbh、Kitsune→Aguara、Lake Guard→Lake Guardian、Melitele's Temple→
    Temple of Melitele）
  - 6 组旧键退役 = 上述 4 个继任键 + 2 组全幽灵删除（Seer、Clan Dimun
    Pirate，卡库零命中）
  - 清除 34 行幽灵卡名（33 个唯一名）
  - 所有 CN 名逐字取自 card_names_4lang.json；线索列卡面数值与阵营词经
    gwent-card-db 核实，且阵营词校验已并入 health_check 机器守护（需
    gwent-card-db 在场）
- **scripts/_shared.py 提取器重音支持**：CARD_NAME_PATTERN /
  extract_card_names_no_colon / extract_capitalized_phrases 三个词模式补
  À-ÿ 区间（同 _VARIANT_TOKEN_RE 先例）；修复 "Dana Méadbh: Caretaker"
  全名隐形且子串 Caretaker 误锁看门人的存量缺口；歧义表头解析正则放开
  重音字母（Dana Méadbh / Eithné 组此前会解析失败挂到上一组）
- **health_check 新增 check_ambiguous_names**：歧义表与卡库逐字对照（幽灵/
  CN 漂移/表头计数）——这份文件此前无任何机器守护，漂移数月无人知；缺库时
  降级 INFO（同 effect_text 惯例）
- **端到端实测**：裸 "Roche" → 歧义提取 + pack 双卡线索（NR 2/9 不忠间谍 vs
  NR 4/12 直伤蓝衣铁卫）；译文写弗农·罗契 PASS；裸写「罗契」BLOCK 且违规信息
  内联两个候选全名
- **回归**：samples 基线 22 不变（零新增误报）；test_rebuild 25→26
  （+_t_ambiguous_rebuild，含 Éibhear 重音首字母断言）；health_check 75→77
  （+1 歧义不变量 +1 行为测试计入；75→77 的构成经 HEAD 快照对账属实）
- **诚实边界**：源帖自己认错卡（写成另一张的真名）任何术语门都拦不住，只能靠
  bc_data 的卡图核对铁律。含裸基础变体的组（自然法则/萨琪亚/红骑士/鹿灵/
  狐妖/达娜梅碧/巨蝎煎药/刃齿虎/老矛头/卡兰希尔/禁识之瓶/萨琪亚萨司 12 组）
  的中文裸名门禁结构性不触发——基名出现即满足 has_full，这是「裸名=基础版」
  设计的既定行为，不是漏洞；真正的新误报面是 CJK 子串：译文含「商店店员」
  会命中「店店」组的裸名检查（同「约翰」组先例，昆特语料概率低，接受并记录）

## 2026-09-01 — flash 提示词层加固（自查回路 + 硬触发 + 扩表 + 降级写法）

- **背景**：flash 纯提示词层分析定位
  四个根因——无校验回路、查库触发靠元认知、速查表覆盖率 25/1738≈1.4%、
  未知名静默造词；两起实测事故（The Great Oak→大橡树、GN/NR→尼弗迦德）均有
  仓库内记录（changelog 2026-08-27 条目与 2026-07 补记 a80d56a）
- **flash/SKILL.md**：①流程第 3 步「拿不准才查库」改枚举式硬触发（表外全大写
  缩写 / "The X" / 奇幻音直译词 / 阵营缩写+大写词组合 + 疑似即查兜底，命中即查
  不问自信度）；②专有名词规则加单轮自查回路（起草→回扫草稿专名对表→确认/改写
  →终稿，轮内完成不加轮数）、未知名降级写法（保守直译+括号留英文原名）与纯闲聊
  豁免；③社区黑话表 +7 行 GN 系词条（逐字抄自 competitive_terms.md:44/234-265，
  全行标点转全角，含「别和 NG 搞混」警告）；新增歧义基础名（裸名未确认版本禁止直翻）与 "The X"
  示例两节；description 与两处「不跑任何校验」表述同步为「无机器校验/门禁」口径
- **代价诚实**：自查回路 = 草稿+终稿两遍生成，输出 token 接近翻倍——这是 flash
  为准确性新付的速度代价（轮数不变，生成变长）；纯闲聊豁免兜底最常见的抢速度
  场景。flash 仍无机器门禁，自查是模型自律不是机器保证，要保底仍路由 lite
- **同步**：README 四语种 flash 行；lite 两入口指向 flash 的描述限定口径；
  install.sh 两处 flash 定位语；opencode /gwent-flash 命令（仓库外本地配置）
- 不动任何脚本与权威词表；lite/style 机制不变

## 2026-08-29 — 开源调研落地的七项增强（四批）

背景：三路开源调研（翻译 skill 生态/术语强制工作流/游戏社区翻译工具，全文见
auto-memory gwent-translation-open-source-survey）确认我们的核心机制无同类，
但散落着可借鉴设计；用户拍板七条全做。学习类写入全部走 gitignored 本地缓冲
（pending_terms.auto.md），更新永不覆盖学习记录（8-27 已建立的机制）。

**批A 门禁增强（translate.py + check_translation.py）**
- finish 修复回归追踪（strict-subset 借鉴）：BLOCKED 时把违规指纹基线落盘
  `<source>.gate.json`（源文件哈希绑定；挂在源文件而非译文文件——换文件名重存
  不断链），下一轮对比出 [REGRESS]（新引入的违规）与 [FIXED]（已解决数）；
  PASS 清基线；--fresh 逃生口（整篇重写后用）。violations JSON 加 repair_tracking。
  同源必同锁，无需锁指纹（实测推演后简化）
- 校验清单对表（Weblate/zotero 经验）：新四查——protected token（链接/行内代码
  原样保留）、粗体 ** 全丢、completeness（≥4 行非空且译文不足一半=疑似整段漏译）、
  empty（空译文）；ISSUE_CATEGORIES 加 format/protected_token/empty_translation/
  completeness，注释对齐 MQM 类目口径
**批B 学习整合（learn.py）**
- --from-lock：把锁表里 status=pending 的机器提取未知词（prepare 精挑的候选）
  并入同一 gitignored 自动缓冲，人审从「想词」变「勾词」；finish PASS 后带
  --from-lock 调 learn；JSON 加 from_lock_candidates
**批C 数据治理**
- 新建 references/term_decisions.md 术语裁决记录：改动术语表前必须先补裁决
  （日期+裁决+来源+理由），回填 12 条历史争议（GN≠NG、seize→抓捕、Common→普通、
  店店=官方简中自带口语译名等）；slang_map/competitive_terms 头部挂裁决记录指针
  与来源口径（官方/社区/官方+社区 二分）
**批D 卡库管道（build_card_names_reference.py）**
- --check 只对比不写库：构建新表 diff 现有库（新增/移除/改名，exit 1=有差异），
  游戏补丁以显式 diff 呈现而非静默覆盖（HearthstoneJSON 模式借鉴）
- 测试：test_rebuild 加 _t_repair_tracking + _t_new_format_checks（25 用例）

## 2026-08-28（三）— lookup 接上 1381 卡全库 + flash 条件查库 + 专名判断引导

- **存量缺口**：lookup.py 只搜 12 张术语/黑话 markdown 表，不含卡牌全名（全名在
  gitignored 的 card_names_4lang.json，仅 TermAuthority 加载）——lite 铁律
  「疑似卡名先 lookup 查证」实际查不到普通卡名
- **lookup.py**：新增 search_card_db（精确>子串>fuzzy，仅 en/cn 字段；子串 1.0 与
  md 表对齐），结果与 markdown 表命中合并按分数排序，format_result 加卡牌分支
  （en → cn [card_id]）；**slang_map.md 补进搜索范围**（此前宣传查黑话实际查不到，
  审查 I-2）；库缺失/损坏 stderr 分开 WARN + 构建指引含本地镜像；空查询拒绝
  （原会子串命中全表+1381 卡）
- **flash/SKILL.md**：「零脚本」改「表优先、查不到才查库」——表内有/无专名 1 轮
  直翻不变，表外疑似专名先 lookup（每词 1 轮）再翻；新增主 skill 目录定位节；
  description 同步；opencode /gwent-flash 同步
- **专名判断引导（用户提出）**：三处同步加两句话——「结合上下文判断哪些词算昆特
  专名（对局/卡组/机制/平衡讨论里的词都算，日常词在该语境也算）」+「不要盲信记忆，
  拿不准就按专名处理先查库」。落点：flash 专有名词规则、lite 铁律、lite/AGENTS.md
  term rule、translate.py pack 术语铁律（两种 pack 共用）
- **收益外溢**：lite 铁律的 lookup 查证与 flash 兜底从此都是真全库
- test_rebuild 加 _t_lookup_card_db（23 用例，含 md+卡库合并断言与缺库守卫）；
  pragmatic 审查 0C/2I/5M：I-1 部署未做（本轮部署解决）、I-2 slang_map 缺失（已修）、
  M-1/M-3/M-4/M-5 已修，M-2 fuzzy 微调接受不改（目标卡在 top-5 内）；deploy 4 副本

## 2026-08-28（二）— flash 极速版（三层体系补齐）

- **背景**（用户实测反馈）：用千问 app 翻译几秒出结果，走 skill 要 1 分钟到几分钟
  （agent 每轮模型思考 5-20s 乘以轮数），直播聊天场景跟不上对话节奏。脚本本身仅
  0.34s，瓶颈在 agent 轮次；用户拍板新增完全不跑脚本的第三档
- **flash/SKILL.md**：新 skill `gwent-translation-flash`——单轮直翻（读消息→翻→回，
  不存文件不跑脚本不核对），凭记忆+速查表翻；规则含方向风格/禁破折号/修辞译意图/
  黑话保留 + 软版专名铁律（凭最通行官方译名、NG≠NR 别搞反）；三张速查表与 lite 一致
- **定位**：style（文章全量门禁）→ lite（聊天+机器核对，2-3 轮）→ flash（直播聊天
  抢速度，1 轮无核对）；flash description 明确"不确定卡名/要保底用 lite"防误路由；
  lite 两入口反向指向 flash
- **部署**：install.sh 加 flash 目录部署（镜像 lite 模式）；README 四语种加 flash 档
- **诚实标注**：flash 无任何校验，卡名靠模型记忆——这正是它换速度的代价，用户知情选择

## 2026-08-28 — lite 提速：聊天级 pack + 3 轮往返流程 + 无专名快车道

- **背景**（用户反馈 lite 不够轻、流程慢）：实测脚本本身仅 0.34s（prepare 0.17s +
  finish --lite 0.17s），瓶颈在 agent 工具调用往返（每轮 5-20s，标准流程约 7 轮）
  与 pack 内容——聊天一句也生成 5.5KB pack，其中平衡方向/Markdown 格式/Phase C
  清单全是文章级 padding（且 finish --lite 不跑 Phase C，清单纯误导）
- **prepare --lite（translate.py）**：新增 lite pack 模式——砍掉 PACK_BALANCE_GUIDE /
  PACK_FORMAT_GUIDE / 官方效果注入 / Phase C 验收清单（finish --lite 不 gate 的
  全部裁掉），风格表按行标签过滤（LITE_STYLE_ENC/CN），头部与 NEXT STEP 精简
  （finish 命令带 --lite）；实测 pack 5476→2671 字节（-51%），完整版 pack 不变；
  `run --lite` 同时透传 prepare 与 finish
- **lite 入口流程重写（lite/SKILL.md + lite/AGENTS.md）**：标准流程 7 轮往返 → 3 轮
  （①存源+prepare --lite+cat pack 一条命令 ②翻译不跑工具 ③存译文+finish 一条
  命令）；新增快车道——源文明显无专有名词（"gg wp" 类）跳过 prepare，存两文件 +
  finish --lite 一条命令（finish 从源文现算锁兜底），固定 `-fast-` 文件名避免撞
  标准路径残留 sidecar；目录定位改兄弟目录单一规则（删 hermes 死默认路径）
- **文档同步**：README 四语种 Lite 段重写（原描述还停留在更早的"脑内自检"版）；
  agent.json prepare/run 补 --lite 参数 + json_output 对齐实际字段
  （修 skeleton_extracted 等陈年幽灵字段）
- 安全门不变：术语 / 残留 / 译名权威三道门在 lite 下全保留，精度不降

## 2026-08-27 — pending_terms 模板/数据分离（学习记录更新不重置）

- **背景**（用户实测 NR/GN→尼弗迦德误译排查后提出）：pending_terms.md（learn.py
  人审收件箱）原被 git 跟踪，与 skill 其他文件同命运——远端更新该文件时 pull 会被
  本地学习记录挡住，部署排障时的 `git checkout -- .` 会把学到的词全部洗掉
- **改动**：仓库只跟踪模板 `pending_terms.template.md`（原文件 git mv 改名）；
  `pending_terms.md` 加入 .gitignore 成为纯本地运行时数据，pull/重装/checkout
  物理上碰不到它；install.sh 新装时从模板初始化（有备份恢复优先）；
  health_check 加模板存在性检查；learn.py / translation_workflow.md 的
  "tracked inbox" 措辞同步；README 四语种目录树 + 缓冲区"更新不重置"说明
- **迁移注意**：tracked→untracked 切换的这一次更新，副本需走 install.sh
  （备份→拉取→恢复），本地文件有学习记录时裸 pull 会被 git 直接拒绝
  （local changes would be overwritten）；hanako 非 git archive 部署
  天然不受影响（archive 里不再含 pending_terms.md）
- 回归：test_rebuild 21 / health_check 71→72（+模板检查）/ samples 22 不变

## 2026-08-26（三）— 禁用破折号规则进全部提示词入口

- 用户要求：翻译不用破折号表达文字（「——」引出/补充是典型 AI 味）
- 五处同步：translate.py STYLE_ENC/STYLE_CN（pack 风格表，双向各加 Dash 行）、
  SKILL.md 两张方向表、lite/SKILL.md 与 lite/AGENTS.md 第 2 步、
  style_reference.md 新增 Punctuation: No Dashes 节（含改写示例）
- 规则口径：EN→CN 全文无「——」，原文 em-dash 也改写成逗号/句号/括号；
  CN→EN 英文输出不用 —
- 回归：test_rebuild 21 / health_check 71 / samples 22 不变

## 2026-08-26（二）— 小写 competitive 短语锁定 + 弯撇号卡名提取（blue coin 类聊天术语漏锁根治）

- **根因**（部署实测发现）：散文/聊天里小写 "blue coin" 完全不进锁——锁表只认大写
  提取器抓到的词，大写"Blue Coin"被强制、小写漏网纯属运气差异；"蓝色的硬币"这类
  字面乱翻（用户 lite 问题的典型形态）门禁抓不到
- **修复 1**：`competitive` 多词短语（blue coin / dry pass / tall punish…）进
  `_game_terms` 小写扫描（词边界精确短语匹配）；**单词暂不进**——warrior/dragon/
  move 这类极易撞卡组缩写（PF Warriors）和卡名子串，实测全为假阳性，等撇号提取
  与卡组缩写数据补齐再开；deck_name 维持排除（宽松卡组词汇，防过度锁定意译）
- **修复 2**：弯撇号卡名提取根治——`get_all_for_text` 入口 `_QUOTE_NORM` 归一化
  （位置保持 1:1）+ 三个卡名提取器词模式允许撇号组（`Dragon's`）+ `resolve()`
  所有格回退（`Schirru's`→`Schirru`）。此前 "Dragon’s Dream/Necromancer’s
  Tome/Cleaver’s Muscle" 这类真卡名整体漏提取，只有子串被锁
- **验证**：blue coin 小写锁定✓、Dragon’s Dream→龙之梦✓、Schirru's→希鲁✓、
  warrior/dragon/move 假阳性清零✓
- **samples 基线 18→22**：+4 全部逐条核实为真违规（tall punish 缺大怪惩罚；
  Necromancer’s Tome 译文写自创名「死灵术之书」实为邪灵法典；Cleaver’s Muscle
  译文插引号改写官方名；Nature’s Gift Midrange 缺破烂小叶子卡组）——老样本的
  陈年错误因提取覆盖扩大而现形，非误报
- test_rebuild 21 / health_check 71 不变

## 2026-08-26 — dsh 3 条可用性反馈 + 用户实测两问题：歧义消歧链修复 + lite 强制门禁

- **歧义卡名消歧链修复**（用户实测问题①，核心修复）：`resolve()` 里精确匹配
  排在歧义检查前，同名基础卡（Regis/Dandelion/Ciri/Avallac'h 这类"基础版本身
  是张卡"的）永远锁死基础版译文，按语境线索选副标题版本反被 finish 拦——
  歧义检查提到精确匹配之前（全名匹配不受影响）；配套 `_drop_subsumed` 补堵
  歧义条目（无 cn）不走覆盖弃锁的洞（源文只出现全名时译文写基础版仍被拦）
- **歧义名线索 + 违规带候选**：`ambiguous_names.md` 第 3 列语境线索（如
  "Shield/protection context"）现在注入 pack 歧义名节（`_load_ambiguous_names`
  带 clue 字段流到 variants）；check_translation 歧义违规消息内联全部候选中文
  全名，修错不用翻参考文件
- **lite 强制名词核对**（用户实测问题②）：finish 新增 `--lite`（guard `--lite`
  跳过 Phase C 风格检查；finish 侧再跳过 learn + effect 审计；术语/残留/译名
  权威三道门保留）；lite SKILL.md/AGENTS.md 流程重写为 prepare → 翻译 →
  finish --lite 修到 PASS，废除"脑内自检"；新增专有名词铁律（疑似昆特名词
  禁止凭记忆自创译名）——治 lite 随便给译名
- **pack 分节标记**（dsh#1）：所有节打 `[COPY 照抄]`/`[JUDGE 判断]` 标签 +
  顶部图例；pack 顶部加专有名词铁律（含 lookup 查证命令）
- **finish 违规全量透传**（dsh#2）：finish 调 guard 恒传 `--verbose-terms`
  （机器对机器不要 top-5 采样），JSON violations 恒全量；控制台展示上限 5→20；
  finish 自己的 `--verbose-terms` 参数删除（已无行为差异）
- **run 子命令**（dsh#3）：`translate.py run source [--translated out]`——
  无 --translated=prepare+打印路径预解析的确切 finish 命令；带 --translated=
  prepare+finish 一键；finish 在 `--source` 无对应 lock sidecar 且同目录存在
  其他 sidecar 时打 WARN 列出已 prepare 过的文件名（路径传错一眼可见）
- **residue 误报修复**：guard 里 `terminology_ok=False`（查出问题）被误当
  "crashed"，术语一有问题 residue 就跳过且误报"Residue not checked (crashed)"
  ——拆分 crashed 标志，residue 恒从 check2 结构化 issues 派生
- 回归：test_rebuild 20→21（+歧义基名优先级测试）、health_check 70→71、samples encn 基线 18 不变

## 2026-08-22（四）— 批3：守卫链去重 + prepare/finish 锁绑定 + effect 接入（交流式方案收官 3 项）

- **守卫链去重**（kimi#1）：guard 内 term_enforcer ×3→×1（check5 唯一实跑）；
  check_translation/phase_c 新增 --skip-ta（guard 传；phase_c encn-10 skip 时降
  manual note）；residue 检查改为从 check2 结构化 issues 按类别派生（物理删除
  auto_pipeline scan 子进程）；**parse_ta_envelope 单点解析**（判值不判键/降级计
  违规），三份解析拷贝（guard/phase_c/check_translation）全部收敛；顺删两处
  rc==0 早退（会吞 rc=0 时的降级警告）
- **prepare/finish 锁绑定**（dsh#4+kimi#5 撞车）：prepare 落 `<source>.lock.json`
  sidecar（带 source_sha256）；finish 优先复用（lock_reused），源变更→BLOCK，
  --allow-source-changed=按当前源重建（**审查抓出初版 Critical：逃生口误传过期锁**，
  已修+测试钉死）；guard --lock（缺失 fail-closed 不回落；不删调用者的锁）；
  NEXT STEP/提示改绝对路径
- **effect_verifier 接入 finish**（kimi#7）：effect_check 信息性输出（绝不影响
  退出码），无主脚本归位
- 新增 _t_parse_ta_envelope + _t_pipeline 绑定两段；test_rebuild 19→20、
  health_check 69→70
- pragmatic 审查批3 1C/4I/8M：Critical+4I+可修 Minor 全修，residue 双计数等
  3 条既有项带理由缓议；报告 .scratch/comm-dev-0822/review-report-batch3.md
- 至此 2026-08-22 交流式开发 12 项方案全部落地（3 批 3 提交，来源 dsh+kimi 双
  agent 评审，全部过 pragmatic 子 agent 审查）

## 2026-08-22（三）— 批2：skeleton 摘除 + learn 噪音根治与缓冲落盘 + 编排级测试（交流式方案第二批 3 项）

- **skeleton 摘除**（kimi/dsh/Claude 三方终裁）：auto_pipeline pre 物理删除 skeleton
  步骤（tempfile/Step/报告键/人类输出/陈旧清理 pattern，步骤 6→5 重编号）；translate
  ready 公式与输出同步；文档全面对齐（README 工作表/workflow Step3 改"照 pack 的
  格式保留节做"/lite 两文件标 standalone）
- **learn 噪音根治**（BC34 五条噪音 → 0）+ 根因修复：_QUOTE_NORM 提升到 _shared，
  _add_term 弯引号折叠（原 ASCII 守卫把 "Manor’s" 类卡名整张丢弃→已知词表缺口）；
  Pattern 3/4 常用词门（NOTE 类表格标记，SKIP_WORDS_FULL +Note/Rank/Name/Type/Date/Total/Top）；
  typo 门 _is_typo_of_known（整键+词级两档距离≤1，最短长度护栏 5 防 Kiri↔ciri 误杀）
- **learn 落盘改造**：--auto 写 gitignored 缓冲 pending_terms.auto.md（装机副本不再
  dirty，ff-only pull 不再挂）；新增 --commit 合并入 tracked 审核收件箱后删缓冲
  （missing_ok 防并发）；Discovered 日期在合并时保真；SKILL/AGENTS/workflow 文档同步
- **编排级测试 _t_pipeline**（dsh#5）：tmp 副本隔离跑 prepare→good/bad finish→
  4lang 缺失 fail-closed 四段断言（GWENT_CARD_DB 空目录保证离线）。**首跑即抓到真
  bug**：prepare 的 [AUTO]/[INFO] 诊断打 stdout 污染 --json 信封 → 已全部改 stderr
- test_rebuild 18→19、health_check 68→69；samples 基线 18 不变
- pragmatic 审查批2 0C/4I/5M 全修（typo 门短词误杀实证/skeleton 与 learn 两片文档
  失同步/commit 并发 unlink/pending 折叠不变量/日期保真/裸 clone 前置指引）；
  报告 .scratch/comm-dev-0822/review-report-batch2.md

## 2026-08-22（二）— 批1：BLOCKED 明细透传 + lite 修复 + 锁表过滤（交流式开发 12 项方案之首批 6 项）

- **finish/guard 违规明细透传**（dsh+kimi 双撞车项）：三个子检查 + term_authority
  全部改为内部 --json 解析（物理删除全部人类文本抠数字分支）；明细进
  checks[].issues（terms_summary 截断）；guard BLOCKED 与 finish BLOCKED 逐条打印
  （format_issue 共用渲染，含 rule_id）；finish 顶层 violations 聚合全部失败检查
  （带 check 标签）+ violations_total（真值=各检查 issue_count 之和）
- **lite 修复**：删两处 check_translation --plain 假命令（该 flag 史上不存在，
  lookup 的 flag 张冠李戴）；路径解析加"兄弟目录上溯"指引（自定义 INSTALL_DIR
  布局命中）
- **pack 锁表过滤**：_load_lock_terms 只收 confirmed/auto_locked（对齐
  context_lock:158 口径），MANDATORY 表不再出现空中文行；顺删恒不触发的
  setdefault 死代码
- **注释/文档对齐 6 处**：translate.py cnen 旧注释/--direction help；guard
  not_applicable 死分支物理删除+docstring 收窄；check_translation TA 注释改真话；
  AGENTS.md 两处矛盾（:206 单双向、:291 保留值）
- **install.sh**：effect_text 本地镜像优先（对齐 card_names 两段式）；尾部加
  health_check 自检（信息性）
- **微优化**：_card_db_status 模块级缓存（构建成功显式失效）；_parse_json_envelope
  物理删除扫描兜底（污染源已迁 stderr，fail-closed 由调用方保证）
- **新增 4 项测试**（_t_format_issue_shapes/_t_lock_terms_filter/
  _t_violations_aggregation/_t_card_db_cache），test_rebuild 14→18、health_check
  64→68
- pragmatic 审查批1 0C/3I/5M 全修（NameError 兜底崩溃/guard 人类模式 TA 明细
  双缺口/新逻辑零覆盖 + 5 Minor）；报告 .scratch/comm-dev-0822/review-report-batch1.md

## 2026-08-22 — 子串卡名弃锁 _drop_subsumed + eternal 屏蔽（BC34 假违规修复）

- **来源**：dsh（DeepSeek Harness）翻译 BC34 排名表实测发现并提交补丁，
  Claude 独立复现+复核+审查后合入。
- **bug**：只出现在更长卡名里的子串卡名被单独加锁（如源文只有
  "Avallac'h: Sage" 却同时锁裸 "Avallac'h"），CJK 吸收规则使短名锁
  永远不可通过 → finish 对正确译文报假 term_missing。
- **修复**：`get_all_for_text` 末尾 `_drop_subsumed`——术语在源文的所有
  出现都被更长已锁卡名 span 包含时，丢弃该独立锁（长名锁已验证官方译名，
  零拦截损失）。独立出现不受影响（保留短锁）。
- **顺带**：samples 基线 25→18，消失 7 条（Brewess/Griffin/Guerilla/
  Imposter/Pockets/Schirru/Yago）逐一核实全为同类陈年假阳性。
- **CARD_VARIANT_COMMON_WORDS + eternal**：Eternal 模糊误配 Ethereal
  （编辑距离 2）的复发防线；无卡正好叫 Eternal，同 wagon→Dagon 先例。
- **test_rebuild 新增 `_t_subsume_guard`**（弃锁/独立出现保留/无 Ethereal
  误锁三断言），13→14；health_check 63→64 PASS。
- **回归基线变化**：encn samples `check_translation` 基线由 25 改为 18
  （假阳性修复所致，非漏检；bc34 案例锁表 41→38）。

## 2026-08-20 — 批B：文档对齐 + 数据维护 + 目录卫生（M2/M3/M13/M14/M16/M17/L2/L10）

- **M2** SKILL.md 关于 `finish` "edits no file" 的说法改为真话（不碰译文文件；
  PASS 后 learn.py --auto 追加 pending_terms.md）。
- **M3** AGENTS.md 三处过时：pre 的 JSON 示例 locked_terms 条目修为实际形状
  （仅 canonical_en/chinese）；文档化默认 top-5 截断与 `--verbose-terms`；
  term_authority status 文档改为 ran/skipped/error（not_applicable 已废弃，
  CN→EN 也强制执行）。
- **M16** translation_workflow.md：auto_pipeline pre/post 表述统一为
  translate.py prepare/finish 入口；步骤断号 0-3/5/6/8/9 重排为 0-7；
  Step 6 补"翻译工作文件放 skill 目录外"指引；pending_terms 格式指引改指文件头模板。
- **M17** lite/AGENTS.md 两处断链修复（`../AGENTS.md` 改运行时定位、删悬空
  `../SIMPLE-MCP-PLAN.md` 引用）；lite/SKILL.md 流程表述已在批A对齐。
- **M13** 补记 2026-07-24 ~ 07-30 共 20 个提交的 changelog（见下方补记节）。
- **M14** version_map.md 狄拉夫行 ID 修正：132104 是卡兰希尔的 ID（复制错），
  改为真实的 202291/202888；全文件 ID 已对照 card_names_4lang.json 审计，
  其余零错误。
- **L2** .gitignore 补 source.md / source.pack.md / translated.txt 防翻译残留
  再落仓库根；部署目录的三个残留文件已清理。
- **L10** 删除过时两个月的旧打包 ~/.claude/skills/gwent-translation-style.zip。

## 2026-08-20 — 批A：代码行为类修复（13 组，A1-A13）

第二轮审查（/tmp/gwent-review-round1.md）的代码行为类问题一次性修复，详见
`fix-report-batch-a.md`：

- **A1/M1 删 `auto_pipeline post` 僵尸路径**：post 子命令全代码库无调用方，物理删除
  （函数本体 + argparse 注册 + main 分支）；docstring 与 pre/scan/guard 的出口文案
  统一指向 `translate.py finish`；AGENTS.md / README 四语种 / agent.json /
  SIMPLE-MCP-PLAN.md / translation_workflow.md / lite 两文件同步清零 post 引用。
- **A2/L1 死代码物理删除**：`scripts/agent_utils.py` 整文件（纯 re-export 垫片）；
  `_shared.TermAuthority.get_canonical/get_cn`；`context_lock.extract_terms_from_source`；
  `diff_review` 未用的 SequenceMatcher import 与死计算；`lookup.py` 双分支相同去重；
  `learn.py` 未使用的 `translated` 参数。
- **A3/M7 解析器收敛（按 2026-07-01 先例逐个实证判断）**：`lookup.py` 的
  `parse_markdown_table` 收敛到 `_shared` 版（处理反引号内 `\|` 转义）；
  `check_translation.py` 4 个手写解析器经实证对比**全部保留**（key 形态/消费方/
  门禁语义均有真实差异，收敛会改校验语义，先例禁止）。
- **A4/M8 `context_lock check` 委托 `term_enforcer.enforce_terms`**：删裸子串匹配
  重复实现，继承 cjk_suppress/词边界/方向感知，"希里 inside 冒牌希里"假阳性在此
  路径修复；M5 降级 warnings 也计 violation。
- **A5/M10 `diff_review` full-checker 恒空修复**：改走 check_translation `--json`
  envelope 解析（不再按行首 `-` 解析人类输出），崩溃/脚本缺失 fail-closed。
- **A6/H4 `format_skeleton restore` 回退报警**：chunk 耗尽/表格列数不符时统计回退
  次数，>0 则 stderr 警告 + JSON `fallback_count` + 非零退出，不再静默填未翻译原文。
- **A7/M4 4lang 解析失败补 stderr WARN**：与 `_load_effect_text` 对齐，卡名锁定
  静默失效（hollow lock）不再无提示。
- **A8/M6 prepare 方向自动检测**：`translate.py prepare` 省略 `--direction` 时用
  `source_is_chinese` 从源文判断（旧硬默认 encn 会把中文源的 pack 做成 EN→CN）；
  JSON/人类输出标注 auto-detected。pre 方向无关（context_lock build 用同一启发式），
  无参数可传。
- **A9/M12 CN 提取去正则化**：`get_all_for_text_cn` 的 `re.finditer(re.escape(...))`
  改 `str.find` 循环（语义逐位等价）。基准（54,942 字符中文文本，median of 3）：
  修前 1.149s → 修后 1.146s——性能中性，前提"re 512 编译缓存颠簸"在 Python 3.14
  上不复现（重编译仅 ~30ms，耗时在 step3 编辑距离模糊匹配）；改动价值是去不必要正则。
- **A10/M11 方向自动检测可见化**：check_translation / phase_c_check /
  completeness_guard / term_enforcer / auto_pipeline scan 的 JSON 输出统一加
  `direction_auto_detected` 布尔字段（term_enforcer 无 --direction 旗标，lock 缺
  direction 字段时为 true）；AGENTS.md/agent.json schema 文档同轮同步。
- **A11/M15 `card_meta.json` 构建脚本入库**：新增 `scripts/build_card_meta.py`
  （`--src` 本地 gwent-card-db 离线 + `--fetch` card-api 双模式、原子写、shape
  校验）；两模式产物均与已提交 card_meta.json 字节级一致。
- **A12 终审残留 3 项**：姊妹脚本缺失 fail-open → fail-closed（check_translation /
  phase_c_check 产 `[checker error]`，completeness_guard 产 status=error）；
  test_rebuild 补 phase_c H1 守卫用例与 M5 消费端传播用例（11→13）。
- **A13 杂项 L3-L8**：test_rebuild `tempfile.mktemp` 清零（TemporaryDirectory +
  try/finally）；health_check 死检查 "### Phase" 改为校验 SKILL.md 现存 Step 1/2/3
  标题、文案脆弱断言改 JSON envelope 断言；diff_review 退出码统一（有 issue 即非零）；
  `--output` 默认值锚定脚本目录（内部调用方经查证全部显式传参）；term_enforcer
  `--source` 临时锁文件 finally 清理、_shared/auto_pipeline NamedTemporaryFile 句柄
  关闭；learn.py 行内 `__import__('datetime')` 提顶部、check_translation 函数内重复
  import 提模块级、auto_pipeline "[1/3]…[3/3]" 改为 [1/6]…[6/6]。

验证：health_check 63 PASS / 0 FAIL；test_rebuild 13/13；上轮修复行为
（H1/H2/M5/M9）回归用例全过。

批A终审返工（2 Important + 4 Minor，kimi 完成 I-1/I-2/M-1 主体后撞 API
配额中断，剩余由 Claude 接手）：`completeness_guard` 非 JSON 模式补姊妹脚本
缺失守卫（residue scan 不再假 PASS）；agent.json 补 prepare 的
`direction_auto_detected` 与 restore 的 `fallback_count`；learn 的
`translated` 参数删到 CLI 层（translate.py 调用/agent.json/文档同步）；
`_t_m5_consumer_propagation` 改临时目录副本（不再瞬时污染 tracked 文件）；
build_card_meta 离线解析失败改友好错误；README 四语种 56→63 PASS。

## 2026-08-20 — 触发词收窄 + 检查器 fail-closed（H1/H2/M5/M9）

审查报告 6 项修复，核心是消除"假 PASS"与 skill 触发劫持：

- **H3 触发词收窄**：主版 `SKILL.md` frontmatter 的「英文翻译」改为「昆特牌英文翻译」；
  lite 版 7 个无限定触发词（聊天翻译 / 群消息翻译 / 短句翻译 / chat translation /
  quick translate / 翻一下这句 / 这段说什么）逐个加昆特限定或删除，普通翻译请求
  不再被劫持成昆特翻译。已安装副本（~/.claude/skills/gwent-translation-lite）同步。
- **H1 term_enforcer 崩溃 fail-closed**：`check_translation.py` 与 `phase_c_check.py`
  中 term_enforcer 非零退出且 stdout 无合法 JSON envelope（或缺 `data` 键）时，不再
  静默返回空违规列表，改为产出 `[checker error] term_enforcer crashed (exit N)` issue，
  进入报告并影响退出码。
- **H2 `--fix` 保留 TA 违规**：`check_translation.py --fix` 重跑后整体重赋值 issues 导致
  term authority 违规丢失；现 TA 违规单独收集、重跑后并回，修复后仍在输出与退出码中。
- **M5 CJK suppress 裸吞异常**：`term_enforcer.py` 的 `_build_cjk_suppress` 加载
  TermAuthority 失败时向 stderr 打 WARN（suppress 不完整、可能假阳性），不再静默 pass；
  `ta._cn_entries` 私有访问改为 `_shared.py` 新增的公开 `cn_entries` property。
- **M9 guard lock 构建失败 fail-closed**：`completeness_guard.py` 提供了 `--source` 但
  lock 构建失败时，term_authority 检查判不通过（status=error），整体 BLOCKED；未提供
  source 的 `skipped` 语义不变。lock 构建失败的 `[WARN]` 诊断改打 stderr，保持 stdout
  纯 JSON。

### 返工（终审 ⚠️ Needs fixes：2 条 Important + 回归测试）

- **R1 守卫判值不判键**：`json_output` 的错误 envelope 恒含 `"data": null`（键存在、值
  为 null），旧守卫 `"data" not in parsed` 放行后在 `None.get` 上 AttributeError。
  `check_translation.py` 与 `phase_c_check.py` 两处守卫改为
  `not isinstance(parsed, dict) or not isinstance(parsed.get("data"), dict)`，
  消息优先拼 envelope `errors` 字段（比 stderr 尾巴可读），否则取 stderr 末尾。
- **R2 M5 降级信号进数据面**：stderr WARN 在管线里被 `capture_output=True` 丢弃，损坏
  references 会把 BLOCKED 翻成假 PASS。现 `_build_cjk_suppress` 返回
  `(suppress, degraded)`，`enforce_terms` 结果带 `warnings` 进 JSON envelope；
  降级计入 term_enforcer 自身退出码与 plain 输出 `Issues:` 总数；三个调用方
  （check_translation / phase_c_check / completeness_guard）读到 `data.warnings`
  一律转成 `[checker warning] term_enforcer degraded: ...` 计issue、卡退出码。
  端到端语义：references 损坏时管线必 FAIL/带降级 issue，不得干净 PASS。
- **R3 回归用例**：`test_rebuild.py` 新增 4 条（H1 守卫含 null-envelope 分支 / H2
  `--fix` 保留 TA / M9 lock 构建失败 / M5 降级传播），总数 7→11，health_check 自动纳入。

## 2026-07-24 ~ 2026-07-30 — 补记（changelog 滞后追录）

> 7-23 之后有 20 个提交未记 changelog（审查 M13），按主题补记：

- **rebuild 系列共 8 个提交（07-24）**：19c72ae 四语种卡表 + 库拆分 + 激进英文
  提取；9b38479 中文源提取 + 方向感知 build_lock；4725c7f 双向 presence 校验 +
  CJK 假阳性修复；85a2cbb 精确违规报告 + agent 重译循环文档；7ffd995 游戏术语
  校验 + `--verbose-terms` 输出控制；4d9865f committed 合成行为测试接入
  health_check；395cfb4 收紧激进 matcher 消常见词误锁；9b9f5c6 card_names.md
  引用改指 card_overrides.md / card_names_4lang.json。
- **8db3faa** 入口任务声明：SKILL.md/AGENTS.md/lite 两文件顶部加「你现在的任务」
  块；AGENTS.md 流程从 auto_pipeline 五阶段同步到 translate.py 三步（另配 opencode
  本地斜杠命令 /gwent-translate，在 ~/.config/opencode/commands/，属仓库外配置）。
- **9a3ad9f** pack 展示完整锁表（build_pack 改读 lock 文件，卡名全量进 pack）；
  cnen 锁质量修复（口语词误锁/slang 泄漏进强制锁/中文提取改位置消费）。
- **009b319 / bf01948** README 四语种同步 translate.py 三步；clone 说明补
  install.sh 必跑（卡牌库不入库）。
- **6079319 / 501f11b** prepare 检测 4lang 卡牌库就绪（缺失 STOP 警告）→ 缺失时
  自动构建（本地 card-db 秒级，否则联网），开箱即用。
- **0ca79ce** 采纳另一台电脑实测反馈修 3 处（提取假阳性过滤、官方中文名引号
  归一化匹配、费正则排除 浪/恩）。
- **2ebb1f6 + e1255ee** sync from app：平衡调整方向判断引导（增强/削弱规则）、
  Markdown 格式保留、卡牌类型标注注入、card_meta.json 入库、37 个新领袖术语、
  The 开头卡名首词 skip 漏锁修复。
- **a80d56a** GN=黄金孽鬼像（Golden Nekker）缩写登记，避免误判 GN=Nilfgaard。
- **649a759** --- 分割线数量门禁（双向，译文少于原文则 block）。
- **3480c90** 术语变体识别引导（标点/typo/重音/简称/别称按 Term Lock Table 规范译名）。

## 2026-07-23 — CDPR 版权文本清理（effect_text.json 改 fetch-at-build + NOTICE）

公开仓库原 git 跟踪 references/effect_text.json（1366 张卡的 CDPR 官方能力文本），
属第三方版权内容分发。本轮清理（经 4 路 workflow 对抗验证：版权严格派 vs 务实派 /
影响面 / 技术方案）：

- effect_text.json 移出 git 跟踪（.gitignore + git rm --cached），改为**构建期产物**。
- scripts/build_effect_reference.py 新增 `--fetch` 在线模式（urllib stdlib，零依赖）：
  从 api.gwent.one 拉 en+cn 单语言端点，按 card_id join；保留 `--src` 本地离线模式。
  原子写（tempfile + os.replace）防崩溃半写损坏。install.sh 安装时自动跑 `--fetch`
  （失败降级，翻译不受影响）。
- health_check：effect_text.json 缺失从 FAIL 改为 INFO（构建期产物缺失非仓库损坏，
  附 build 提示）；保留文件存在时的 parse/count 检查。
- 新增 NOTICE：CDPR 归属 + GPL 边界切分（只覆盖原创代码，不覆盖 CDPR 数据）+
  unofficial 标注 + 非商业 + 数据源溯源 + 撤回风险。
- card_names.md / keywords_map.md **保留**（事实信息 + 核心运行时依赖，缺失会让
  skill 停摆），NOTICE 已声明其 CDPR 衍生属性不在 GPL 内。
- 四语种 README 目录树 effect_text.json 注释改 build-time + 加 unofficial 标注。

## 2026-06-30 — Slang 预防 + 检测（黑话"看不懂"修复）

用户痛点：英文黑话（slang/jargon）翻出来"看不懂"。预防为主、检测兜底，两者都做。
黑话词典刻意不进术语强制锁（保留硬层卡牌信息 / 软层修辞分层）。

### 预防层（pre 注入，主力）
- 新增 `references/slang_map.md`（30 条：评价俚语 / 习语比喻 / 动作机制），3 列对齐 category_map。
- `_shared.py`：`_load_slang_map` + `get_slang_for_text`（小写扫描源文黑话，多词短语 re.escape），**不调 _register**（不进强制锁）。
- `auto_pipeline.py pre`：扫源文黑话，注入 `slang_hints`（封顶 `SLANG_HINTS_CAP=15`，复用 official_effects 模式）。
- `SKILL.md` Phase A：提示 `slang_hints` 为意向译参考（hint 非硬锁）。

### 检测层（check_translation warn，兜底）
- `check_translation` 加 `source_text` 参数，返回 `(issues, warnings)`。
- 反向扫描：源文黑话（gameplay 上下文）+ 译文缺意向译 → warn（不 block）。
- `_slang_in_context` 误报控制（±20 字符窗口需含 card/deck/meta 等语境词）。
- warnings 不进 exit code（exit 只看 issues）；JSON 加 `warnings`/`warning_count`。
- 调用方适配：`phase_c_check.py:110` 解包；subprocess 调用方零改。

## 2026-06-24 — Card-info Enforcement (categories / attributes / effects)

用户原则：**所有卡牌信息（名称/词条/效果/阵营/边框/稀有度/类别）必须强制用既定译法**；
修辞/语气走引导。审计发现硬层有漏，本轮补齐。

### Phase 1 — 类别（category_map 之前是孤儿，relict→遗物 的根因）
- `scripts/_shared.py`：新增 `_load_category_map()`，按现有 loader 约定解析三张表，
  `—`/空 CN 跳过、通用词黑名单 SKIP_CATEGORY 跳过，注册 Gwent 专属类别
  （relict/insectoid/construct/...）。
- 新增 **小写类别词扫描**（仿已有的歧义名扫描）：类别词在散文里通常小写
  （"GN relicts"），大写短语提取器抓不到；扫描后 relict 等才会被锁定+强制
  （译文写"遗物"触发 term_missing_or_literal → completeness_guard 拦截）。

### Phase 2 — 卡牌属性（稀有度 + 阵营缺口）
- 新增 `references/card_attributes_map.md`：稀有度（common/rare/epic/legendary↔普通/稀有/史诗/传奇）、
  阵营全名+缩写（补 Neutral/中立、缩写 NR/MO/SK/ST/NE，原先只有 NG/SY 偶然漏入）。
- `scripts/_shared.py`：新增 `_load_card_attributes_map()`；阵营缩写经 _add_abbrev 注册后
  被 extract_abbreviations 锁定强制；非通用阵营全名（Nilfgaard/Skellige/...）加小写扫描，
  通用 Monsters/Neutral 走缩写 MO/NE 避免误伤。
- 边框颜色 gold/bronze 已在 keywords_map 强制（文件里注明），silver 随版本移除。

### Phase 3 — 官方效果文本（注入 + 自检；term-lock 不适合长句）
- 新增 `scripts/build_effect_reference.py`：从 `~/gwent-card-db/tables/cards_{en,cn}.json`
  生成 `references/effect_text.json`（1366 卡，EN+CN 官方 ability，0 NULL）。
- `scripts/_shared.py`：新增 `_load_effect_text()` + `get_official_ability(en)`。
- `scripts/auto_pipeline.py` pre：新增 OFFICIAL EFFECT TEXT 表 + JSON 字段 official_effects，
  把源文出现的卡的官方 CN 效果注入给 agent 逐字照抄（长句强制的实际手段）。
- 新增 `scripts/effect_verifier.py`：**信息性**自检（官方效果是否在译文逐字出现），
  不进 block 门（效果缺席可能只是没引用）。
- `references/phase_c_checklist.md`：加 manual 自检 encn-12 / cnen-10（引用效果与官方一致）。

### 验证
health_check 通过；encn 回归 issue_count=7 不变；relict→遗物 端到端被拦、残物通过；
阵营缩写/全名强制生效；pre 注入官方效果；effect_verifier 信息性输出。

## 2026-06-24 — Figurative Language & Tone Judgment

### Added
- `references/style_reference.md`: new section 《修辞与语气判断》 — rules + a
  real-example table for metaphor / hyperbole / sarcasm / mockery
  (译意图不译字面，保留"咬人味"). Grounded in an actual BC33 Reddit translation
  (on steroids / loud design / sweet spot / guess what / sink / toxic /
  dismissive tone).
- `SKILL.md` Phase B: added a "Rhetoric" row to both the EN→CN and CN→EN tables.
- `references/phase_c_checklist.md`: added manual checks encn-11 / cnen-09
  (figurative intent preserved, irony not flattened).

### Why
Translation notes from real BC content showed figurative / sarcastic lines were
handled inconsistently — some kept the bite (沉底 / 你猜怎么着), others got flattened
(sweet spot → 该去的位置) or translated too literally (loud design → 太大声). The
skill steered the overall tone but never told the agent to judge rhetoric on a
per-sentence basis.

## 2026-06-03 — Server Verification & Restructure

### Structural Changes
- Reorganized from flat files to `references/` subdirectory
- Eliminated redundancy between SKILL.md and reference files
- Added `keywords_map.md` (game keyword translations from server data)
- Added `card_names.md` with server-verified mappings
- Added `changelog.md` (this file)

### Corrections (from server card_data.json verification)
- `沙暴` → `沙尘暴` [202205]
- `伊魅柯` → `伊魅珂` [202370]
- `埃斯特·图尔赛赫` → `埃斯特·图尔赛克` [202883]
- `咯咯哒 艾伯伦特` → `"咯咯哒"艾伯伦特` (quote format)
- `布洛妮` → `布蕾恩` [142209]
- `雷吉斯的鸣镝动怒` → `雷吉斯：血欲化身` [202195] (原映射错误: 鸣镝动怒是领袖名)
- `怀柔` → `战术决策` [200164] (原映射错误: 怀柔是怀柔兼济的简称)
- `夜宴` → `女巫夜宴` [203054]

### Fixes to Incorrect Mappings
- `Tactical Decision` was incorrectly mapped to `怀柔`; corrected to `战术决策`
- `Regis: Bloodlust` was incorrectly mapped to `雷吉斯的鸣镝动怒`; corrected to `雷吉斯：血欲化身`
- Added note: "蟹蜘蛛" is community slang for deck/leader, not a single card

### Added
- 42 verified leader names
- 50+ game keywords with frequencies from server data
- Faction full names (English + Chinese)
- Self-check checklist in SKILL.md workflow

## 2026-06-03 — Supplemental References & Auto-Detection

### New Reference Files
- `ambiguous_names.md` — 40+ cards with multiple versions (e.g., 杰洛特 x6, 雷吉斯 x4, 特莉丝 x4)
- `competitive_terms.md` — 150+ competitive/community terms, including blog glossary data (16 terms from https://cngwentbd.top/glossary/)
- `common_pitfalls.md` — 7 categories of systematic errors with severity levels
- `category_map.md` — 60+ card category translations (人类, 猎魔人, 吸血鬼, 构造体, etc.)

### Script Enhancements (check_translation.py)
- Auto-detects ambiguous card names (flags "杰洛特" without subtitle)
- Auto-detects abbreviations (BC, OP, CA, etc.) and suggests expansion
- Auto-detects English parentheses and English colons
- Auto-detects Chinese numerals
- Rules loaded dynamically from references/ (no hardcoded duplication)
- Fixed word-boundary regex for CJK+Latin mixed text

## 2026-06-03 — Self-Evolution (Learn Mode)

### New: Learning System
- `scripts/learn.py` — Scans source+translated text to discover unknown terms
  - Detects card names with colons, capitalized phrases, all-caps abbreviations
  - Compares against all reference files to find gaps
  - Outputs preview or auto-writes to pending_terms.md
- `references/pending_terms.md` — Buffer for unverified terms
  - Human-reviewed before moving to confirmed references
  - Prevents pollution of verified data with uncertain translations
- SKILL.md Step 7: Learn — Post-translation self-evolution workflow
  - Scan → Compare → Record → Suggest
  - Never writes directly to confirmed files without human verification

### Self-Evolution Design
```
Translation ──► Detect Unknown Terms ──► pending_terms.md
                                            │
                         Human Review ◄─────┘
                                            │
                         Confirmed ──► terminology_map.md / card_names.md
```

## 2026-06-03 — Advanced Features (6 New Capabilities)

### 1. Version-Aware Translation (版本感知)
- `references/version_map.md` — Expansion timeline with card ID prefixes
- Date-based lookup rules for pre-2020 / 2020-2021 / post-2021 articles
- Resolves ambiguous card names by article date (e.g., Regis base vs. Regis: Rebirth)

### 2. Context Lock (上下文一致性锁)
- `scripts/context_lock.py` — Per-document terminology lock table
- Build lock from source → Lock translations → Enforce consistency across article
- Prevents "蟹蜘蛛" in paragraph 3 and "蛛群" in paragraph 15

### 3. Format Skeleton Preservation (格式骨架保留)
- `scripts/format_skeleton.py` — Extract/restore Markdown structure
- Preserves headings, lists, blockquotes, tables while translating content only
- Separates format from content for clean translation workflow

### 4. Diff Review Mode (审校差异模式)
- `scripts/diff_review.py` — Structured comparison of source vs. user translation
- Detects: terminology errors, numeric mismatches, omissions, additions
- Output grouped by severity (high/medium/low) with specific fix suggestions
- Does NOT retranslate—only analyzes and reports issues

### 5. Back-Translation Validation (回译验证)
- `scripts/backtranslate.py` — Framework for semantic drift detection
- Compares original English with back-translated English from Chinese output
- Flags: missing key information, wrong numbers, reversed causality
- Requires LLM for actual back-translation step

### 6. Style Fingerprint (个性化风格指纹)
- `references/style_fingerprint.md` — User's personal translation preferences
- Records term choice distribution (e.g., nerf → 削弱 80% / 来一刀 20%)
- Tracks preferred oral verbs, sentence split ratio, formatting choices
- Updated after each user correction session

### SKILL.md Workflow Restructure
- Added Step 0: Context Setup (date, type, style fingerprint)
- Added Step 2: Context Lock (for long articles)
- Added Step 3: Format Skeleton (for formatted articles)
- Renumbered subsequent steps
- Added "Special Modes" section for Diff Review and Back-Translation

## 2026-06-03 — Workflow Tools (3 New Scripts)

### 1. lookup.py — Terminology Quick Search
- One-command search across all 13 reference files
- Exact match + fuzzy matching support
- Groups results by source file with formatted output
- Usage: `python scripts/lookup.py "部署"`

### 2. translate.py — Workflow Orchestrator
- Chains all 6 workflow steps into a single command
- Auto-detects article context (date → version range)
- Outputs step-by-step translation guide with next actions
- Supports `--check-only` mode for post-translation verification
- Usage: `python scripts/translate.py article.md --date 2026-05`

### 3. health_check.py — Skill Health Check
- Verifies all 13 reference files and 7 scripts are present
- Checks SKILL.md structure and required sections
- Tests script syntax and basic functionality
- Data integrity checks (card count, pending terms, version history)
- Outputs color-coded PASS/FAIL/WARN/INFO summary
- Usage: `python scripts/health_check.py`

## 2026-06-03 — Bidirectional Translation Support

### CN → EN Translation
- `references/reverse_terminology_map.md` — Reverse term lookup (中文 → 英文)
- Covers: core terms, number formulas, slang reverse mappings, oral verbs
- Style notes for preserving Bilibili tone in natural English

### Updated Components
- SKILL.md: Split workflow into EN→CN and CN→EN variants
- Added direction-specific reference loading instructions
- Added CN→EN self-check checklist
- lookup.py: Searches both terminology_map.md and reverse_terminology_map.md
- health_check.py: Verifies reverse_terminology_map.md exists

## 2026-05-30 — Initial Release

### Based On
- 4 rounds of manual correction by 进
- Triangulation: program translation vs manual correction vs source
- Shinmiri-Lerio three-way comparison

### Key Rules Established
- provision → 人口 (formal), "5P"/"4费" (casual)
- "X for Y" → "Y人口X战力" format
- Active voice mandate
- Community slang standardization (气宗, 孽鬼店店, 互口岛, etc.)
