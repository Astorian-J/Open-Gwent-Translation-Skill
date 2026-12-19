# Changelog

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
    作为整词出现才算出现；名字末尾的复数（Crimes）、连字符粘在名字里的词（Half-Elf Hunter 里的
    elf）仍算在名字里
  - `term_enforcer.py`：中文名按一整串认，两种写法不再把名字拆散——名字里夹的纯英文括号注释
    （`黄金孽鬼像（GN）卡组` 就是 `黄金孽鬼像卡组`；括号里是中文的仍是名字的一部分，如
    `赤诚黑市（带剧情）`），以及间隔号 `·` `‧` `•` `・` 视为同一字符（官方表里 `弗农·罗契` 用
    `·`，`伊瓦‧邪眼` 用 `‧`）。另外卡组俗称不再「吸收」它里面的卡名：俗称是由它带的卡的名字拼成的，
    `黄金孽鬼像` 出现在 `黄金孽鬼像卡组` 里就是提到了这张卡，不是另一张卡。其余的吸收规则不变
    （`冒牌希里` 不算 `希里`）
  - `check_translation.py`：删掉「人口比战力高 5 以上」这条检查。本机卡牌库 1381 张卡里 373 张真是
    这样（杰洛特：伊格尼法印 2 战力 10 人口），照实写会被拦，还被要求核对是不是写反了。
    `common_pitfalls.md` 的 1.3 同步改写：人口远高于战力是正常属性，只有顺序能看出写反
  - 词表：
    - `terminology_map.md`：删掉从未被加载的 Community Slang 表（36 行；表头是 Slang 列，加载器只读
      Chinese / Must Use）
    - `competitive_terms.md`：并入 `armor spam`（互口岛）和三个单词条目 `Compass`（罗盘）、
      `Constructs`（构造体）、`Sesame`（芝麻开门）
    - `slang_map.md`：并入 `poison spam`（毒奶）、`placeholder`（占位牌 / 占位式）
    - 没有并入的：`PTS`（与本表 `ptr / pts` = 测试服撞名）；`full-fledged buff`、`two-step change`
      （中文是泛用短语，而俚语表的中文写法会被加载器同时登记成中→英的锁）；`Toussaint`（指代不明）；
      `alternative`、`highlight`、`support slots`（泛用词）
    - `Cache Scenario → 剧情黑市` 这一行**没有动**，见下方「留给用户」
  - `lite/SKILL.md`、`lite/AGENTS.md`、`flash/SKILL.md` 的速查表：`Arachas Swarm` 由「蟹蜘蛛」改成官方
    卡名「不息虫群」；`Enemy Boost` 由「毒奶」改成「帝国毒奶」（俗称锁定后，原文写 `Enemy Boost` 时
    只写「毒奶」会被拦）。三份文档的速查表共 64 行，逐行过门禁，没有一行会被拦
- **验证**：
  - 官方卡名全量：1366 张卡的官方中文名照抄进译文（26 个歧义基名跳过），合并前 9 张仍被拦
    （Alzur's Double-Cross、Avallac'h: Sage、Call of Harmony、Dandelion: Poet、Half-Elf Hunter、
    Shupe: Mage、Temple of Melitele: Congregation、Terror Crew Axe-wielder、Toussaintois
    Knight-Errant），现在 0 张
  - 用户自己译过的 17 组文章（六月评测的两个译法，7–12 月的平衡帖），同一份译文合并前后各过一遍
    完整门禁：少 21 条，逐条看过都是误拦（卡组名里面的卡名被单独要求、`GN`、`zeal`、`Crow`、间隔号等；
    12-01 的 BC38 榜单由被拦变为通过）；新增 9 条——7 条是短的俗称开始强制，全部落在 7 月样例译文
    `samples/translated.txt` 上（Lippy decks、Enslave 6 Assimilate、Cache Scenario、GN Armor Selfwound、
    Rain Renfri Beasts、PFury decks、Armor Exploit deck 的译法与词表不同），另 2 条是 8 月两篇译文里的
    官方卡名写法（「帕西佛罗拉的一夜」「女巫猎人」，官方是「帕西佛罗拉一夜」「女巫追猎者」），
    这两张卡合并前根本没被锁上
  - 回归 49 → 54 项全过，完整性检查 105 → 110 项全过
- **用例**（新增和改动的 6 项，每一项都在合并前的代码上跑过并报 FAIL）：名字按词表查（函数词、连字符、
  冒号、跨行；短俗称锁、描述性名不锁）；子包含按整词；1340 个官方卡名一次过门禁；中文名的认法；
  人口高于战力不再被拦；黑话表并入
- **留给用户**：
  - `Cache Scenario → 剧情黑市` 这一行没有删。出题时题面说「用户 7 月的译文写的是赤诚黑市（带剧情），
    强制会拦住」，核对后那是 7 月样例译文 `samples/translated.txt` 的写法；用户 6 月自己的译文写的
    正是「剧情黑市」，与词表一致。这一行是短的俗称，照常锁定，删不删等用户看过更正后再定
  - 带小写词的描述性卡组名不锁，意味着模型把它们译得和词表不一样时门禁不报。核对依据：用户 6 月的
    译文里这类名字 13 个有 12 个与词表一致，短俗称全部一致
  - 俚语表（`slang_map.md`）的中文写法在中→英方向会被当成硬锁（原有行为，表头写的「Not a term-lock」
    在这一方向不成立）。这次并入的两行用了够具体的中文写法，没有新增泛用短语的锁；要不要改加载器，
    由用户定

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
