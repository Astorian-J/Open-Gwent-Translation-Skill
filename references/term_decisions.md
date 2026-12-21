# Term Decisions (术语裁决记录)

每一条争议术语的定名裁决都记录在此：**改动任何术语表（competitive_terms /
slang_map / terminology_map / keywords_map）里与本记录相关的条目之前，必须先在
本文件追加裁决条目（日期 + 裁决 + 来源 + 理由），否则回退。** 这是防术语表被静默
污染的铁律（借鉴 RimWorld/Minecraft Wiki 译名治理实践）。

来源二分口径：

- **官方**：CDPR 官方简中译名（含官方自带的口语化译名，如 Shupe → 店店）
- **社区**：玩家社区约定俗成（卡组俗称、黑话、论坛用语）
- **官方+社区**：官方译名本身已被社区当黑话使用

---

| 日期 | 术语/问题 | 裁决 | 来源 | 理由/依据 |
|------|-----------|------|------|-----------|
| 2026-05-30 | provision | 人口（正式语境）；「X费」仅口语 | 官方 | 初始定名；费/费用在正式语境禁用 |
| 2026-06-18 | seize | 抓捕 | 官方 | Enslave 领袖牌官方中英文对照 |
| 2026-06-24 | blue coin / red coin | 蓝币=先手 / 红币=后手；不引入 BC/RC 简写 | 社区 | BC 已被 Balance Council 占用，简写会撞名 |
| 2026-07-18 | Common（稀有度） | 普通；不是「铜卡」 | 官方 | color Bronze→铜卡 保留；稀有度与边框色撞名会产出双铜卡标签 |
| 2026-07-25 | Wagon | 进 CARD_VARIANT_COMMON_WORDS 过滤 | - | fuzzy 把 Wagon 误锁成 Dagon；Wagon 非卡名 |
| 2026-07-25 | Axel / Dagon | 不得加入通用词过滤 | 官方 | 两者都是真卡（Axel Three-Eyes / Dagon），过滤会漏锁 |
| 2026-07-29 | GN | 黄金孽鬼像（Golden Nekker，中立特殊卡）；**GN ≠ NG** | 官方 | GN/NG 字形近 + Nilfgaard 知名度高，AI 易把 GN decks 误译成尼弗迦德卡组 |
| 2026-08-20 | 狄拉夫 version_map ID | 202291/202888；132104 是卡兰希尔（复制错） | 官方 | 202888 首发于 2021-03 的 8.3 版本，归 Post-2020 列 |
| 2026-08-22 | Eternal | 进 CARD_VARIANT_COMMON_WORDS 过滤 | - | 无卡叫 Eternal；防 fuzzy 误锁 Ethereal |
| 2026-08-26 | broken → 超模 | 从 slang_map 移除「超模」译法 | 社区 | slang 是软层提示不进强制锁；「超模」曾泄漏进锁表造成歧义误报 |
| （追溯）| Shupe | 店店 | 官方+社区 | 官方简中自己采用口语化译名，社区当黑话沿用——术语表中「官方译名即黑话」的典型案例，与社区自造黑话（蛆妈/破烂怪）区分 |
| （追溯）| Ragh Nar Roog | 终末之战 | 官方 | CN→EN 锁定实测锚点 |
| 2026-08-29 | Saov | 鹿灵（Saov Ainmhi'dh 的聊天缩写），登记进 competitive_terms 缩写列 | 官方 | ImT 术语按整词匹配只登记了全名，缩写 Saov 无注入被音译成「萨夫」（2026-08-29 Steam 群聊实测，本地 Hy-MT2-1.8B 与云端引擎同病）；登记缩写走 glossary 注入修复，同 GN（2026-07-29）先例 |
| 2026-09-01 | Roche 双卡歧义 + ambiguous_names.md 全表重建 | 罗契登记歧义组（Vernon Roche=弗农·罗契 NR 2/9 不忠间谍，GN 北方核心 / Roche: Merciless=罗契：冷酷之心 NR 4/12 直伤+蓝衣铁卫）；全表对 1381 卡库逐字对齐（48→63 组：26 未动/16 同键修复/21 新键/6 旧键退役），清除 34 行幽灵卡名（33 唯一名）；health_check 新增逐字一致+双解析器对账+线索阵营词不变量防再漂移 | 官方 | BC35/VK 案实锤：英文帖把弗农·罗契写成 Roche: Merciless，术语门禁只查一致性不查事实，一致地错；裸 Roche 此前静默漏提取（无锁无歧义提示），模型凭名气先验默认弗农·罗契。歧义登记后：裸名触发消歧（pack 带双卡线索）、译文裸写「罗契」被门禁拦并给出候选全名。遗留诚实边界：源帖自己认错卡仍防不住（以卡牌图为权威源，见 bc_data 铁律） |
| 2026-12-18 | armor | 护甲；不是「破甲」（「破甲」是 Exposed 的官方译法） | 官方 | 官方双语卡库 1381 张卡逐张对照：英文效果含 Armor 的 65 张，中文全部是「护甲」；中文含「破甲」的 9 张，英文都是 Exposed（如 Redanian Elite「破甲：重置自身战力」= Exposed: Reset own power）。keywords_map 的 Protective Status 行此前写成「破甲」，等于把 Armor 锁成 Exposed 的译法，译对的「获得2点护甲」反被门禁拦（2026-12-18 审查实测，2026-12-19 用户复核通过） |
| 2026-12-18 | 互口岛 / 下雨岛 / 蛆妈 的英文 | Armor abuse / Rain deck / Fruits（英文列去掉阵营后缀） | 社区 | 中文一侧和社区俗称不变，只是修正中→英的锁：此前英文列是内部键名（armor abuse SK、rain deck (SK)、Fruits (MO)），门禁要求译文里原样出现键名，"Armor abuse is weak this patch" 被拦。改成三份速查表一直在用的自然写法，阵营留在备注；armor sk / Armor Exploit deck / rain sk 仍作为别名生效（2026-12-18 审查实测，2026-12-19 用户复核通过） |
| 2026-12-19 | 卡组俗称的强制范围 | 短的俗称任何位置都锁（GN deck、Lippy decks、Eist Warriors、Jackpot Yago：每个词首字母大写，或只带 deck / decks）；带小写词的描述性卡组名不锁（Traps with Mahakam Horn、Fruits Thrive with Dandelion Poet、Blaze of Glory Eist Warriors），里面的卡名也不单独锁 | 社区 | 用户裁决。短的俗称是社区的固定叫法，写法只有词表里的一种，此前却看它在句中的位置：句首锁，句中不锁却锁里面的卡名，`GN deck` 译成「黄金孽鬼像卡组」反被报错。带小写词的描述性名字读起来是一句描述，硬锁会拦住按语境写的译文，所以不锁；模型译得和上表不一样时门禁不报。核对依据：用户译过的 lerio2 六月评测里，短俗称全部与词表一致。三份 SKILL.md 速查表里与词表冲突的两行（Arachas Swarm 蟹蜘蛛、enemy boost 毒奶）随本裁决改成词表的写法 |
| 2026-12-19 | terminology_map「Community Slang」表 | 整表删除。其中别处没有的条目并入现行词表：competitive_terms 收 armor spam（互口岛）、Compass（罗盘，Magic Compass）、Constructs（构造体）、Sesame（芝麻开门，Open, Sesame!）；slang_map 收 poison spam（毒奶）、placeholder（占位牌 / 占位式）。PTS、full-fledged buff、two-step change、Toussaint、alternative、highlight、support slots 不保留 | 社区 | 用户裁决「有用的并进去，其余删」。该表从未被加载（表头是 Slang 列，加载器只读 Chinese / Must Use）。逐行核对 36 行：17 行与现行词表重复；5 行与现行词表矛盾（Rot Tosser 写「登舰作战」，官方和样例译文都是「帝国投石机」；Arachas Swarm、Tactical Decision、Hidden Cache、Renfri 同理），以现行词表为准；point slam、nerf sponge 在 slang_map 已有（砸分/裸堆战力、削弱沙包/被反复削），以现行 wording 为准。Toussaint 单独一个词指代不明；alternative / highlight / support slots 是泛用词，硬锁会误伤。PTS 与本表的 `ptr / pts`（测试服）撞名，一个缩写两个意思，登记成卡名缩写会把说测试服的句子拦住。slang_map 的中文写法会被加载器同时登记成中译英的锁，所以新行只收够具体的写法：placeholder 原写「占位符」是软件术语，样例译文里写的是「占位式削弱」；full-fledged buff（全面的增强）、two-step change（两步走的改动）不是非固定不可的叫法，中文又是泛用短语，不收 |
| 2026-12-20 | GN 留在译文里 | 译文里留一个没翻的 GN 就报一处，括号注释里的「（GN）」不算，链接、网址、标签里的字符也不算。译法两种都认：「黄金孽鬼像」，或者原文里有 GN 出现在卡组名里时（在词表的卡组名里，或后面跟着大写词、deck、with，不跨行）「孽鬼」开头的写法（孽鬼赏金、孽鬼卡组）；原文用卡的全名命名卡组（`Golden Nekker decks`）与用缩写同样看待，也触发「孽鬼 xx」。卡组名写全称（黄金孽鬼像卡组）或简称（孽鬼卡组）都算。单独的、后面是虚词或代词的（孽鬼是、孽鬼很强、孽鬼的、孽鬼比它强、孽鬼同丹德里恩）、截短成「孽鬼像」的都不算卡组名：它们是另一张卡 Nekker 的官方中文，也是把卡写短的痕迹；译文里只要有一处这种痕迹，卡组语境这条兜底（简称 `孽鬼 xx` 与写在卡组名里的全称）就不算数，要另写出卡本身的「黄金孽鬼像」——除非原文也提到了 Nekker，那时单独的「孽鬼」可能是它。后面直接跟动词、形容词的（孽鬼贵、孽鬼赢）分不出，读作卡组名；后面是连词或「和」的（雷蒂娅孽鬼或丹德里恩、雷蒂娅孽鬼和丹德里恩）读作卡组并列，两边都不算；「和谐」「同化」是卡组名的一部分（孽鬼和谐、孽鬼同化），那里的「和」「同」不当虚词。原文里 GN 只单独出现时仍要写「黄金孽鬼像」。这个判断是整篇的：原文里只要有一处 GN 在卡组名里，整篇的 GN 锁都接受「孽鬼 xx」。卡牌和阵营的其它缩写（OTB、RSS、NR…）同样不许留在译文里，写在词表的卡组词条里也不行（GN decks、NR Devotion Knights）；词表规范名是小写的卡组名（knights nr）照样算。社区缩写（BC、OP）不按这条报：它们仍按原来的规则，由译文里有没有官方中文决定 | 社区 | 用户裁决，原话：「所有的GN都必须翻译成黄金孽鬼像。但是很多时候中文语境当中会把带了黄金孽鬼像的卡组简称为孽鬼xx，你自己看着办吧」。此前翻译包的风格规则写「缩写（GN、R1）可以保留」，锁表却把 GN 锁成「黄金孽鬼像」：门禁按锁表执行，但只要译文别处出现过官方中文，就放过留下的 GN。「孽鬼」不能写进 Golden Nekker 的中文格：它单独就是卡牌 Nekker 的官方中文，写进去会让中→英方向的「孽鬼」同时指两张卡，所以单独用一张只作用于英→中的小表（competitive_terms「Abbreviations Inside Deck Names」） |
| 2026-12-20 | 阵营缩写看语境 | 单独出现的阵营缩写是全称（NR = 北方领域，「北」「北方」不算）；缩写只出现在卡组名里时（Devotion Knights (NR)、NR Devotion Knights、Armor spam (SK)），卡组名的中文（赤诚骑士北、互口岛）就算满足。缩写本身不许留在译文里 | 社区 | 用户裁决，原话：「这个也要看语境啊，如果是单独的，那么就要翻译成全称，但是如果是作为卡组名称的，那么就要放在最后面，比如"围攻北"、"跳松"、"呓语帝"等等，以缩写来展示」。此前六个缩写都只认全称，照速查表把 Devotion Knights (NR) 写成「赤诚骑士北」会被拦（NR → 北方领域）。「北方」「群岛」单独出现算不算，用户没有答，按「单独出现写全称」执行 |
| 2026-12-20 | 现起的卡组说法 | 「<术语> with <一张卡>」（greedy Patricidal Fury with Regis、Zeal with Viraxas）按描述性卡组名处理：前面的术语不单独锁，后面的卡照旧锁。条件：前一段以一张确定的卡、关键词、术语或社区词结尾（歧义基名不算），后一段恰好是一张卡或一个歧义基名，到换行为止。后一段是关键词或术语的普通句子不算（Pair Order with Zeal）；前一段是关键词或阵营术语、后一段是单卡的普通句子（Pair Order with Radeyah、You want Devotion with Regis、NR with Regis is strong）仍当成现起的卡组名，前面的词不单独锁（已知边界） | 社区 | 2026-12-19「描述性卡组名不锁、里面的卡名也不单独锁」这条裁决延伸到文章现起的说法。用户译文里因此被拦的：7 月 L&S 帖「带雷吉斯的贪爆鸣镝动怒卡组」、6 月评测译文「维拉克萨斯的灼心狂热」。条件收得很紧：前一段以一张确定的卡、关键词、术语或社区词结尾（歧义基名不算，`I beat John with Geralt` 不算），后一段恰好是一张卡或一个歧义基名，到换行为止（`Pair Order with Zeal`、`Units with Zeal`、`…with Regis` 后面换行接下一句，都不算）；词表里的短俗称在前面时不处理（`NR Devotion Knights with Zeal` 里的俗称照旧锁）。「<关键词或阵营术语> with <一张卡>」的普通句子（`Pair Order with Radeyah`、`You want Devotion with Regis`、`NR with Regis is strong`）仍会被当成卡组名，前面的词不单独锁；没有收窄是因为用户文章里这种形状的 7 个说法全是卡组名（其中 5 个前一段是单个词） |
| 2026-12-20 | placeholder | 从 slang_map 删除 | 社区 | 用户裁决「只处理 placeholder 这一行」。2026-12-19 并入俚语表后，它的中文成了中→英的硬锁（「占位式削弱」译成 a filler nerf 被拦）；其余 27 行不动 |
| 2026-12-20 | Cache Scenario | 保留「剧情黑市」，照常锁定 | 社区 | 用户裁决（问答题重答）。2026-12-19 那道题的题面说错了：写成「赤诚黑市（带剧情）」的是仓库里的 7 月样例译文，用户 6 月自己的译文是「剧情黑市 (Cache Scenario)」，与词表一致 |
| 2026-12-21 | Armor abuse (SK) | 词表收进 `Armor abuse`：`competitive_terms.md` 在 `armor spam` 后加一行 `Armor abuse | 互口岛 | SK archetype`；三份速查表（lite/SKILL.md、lite/AGENTS.md、flash/SKILL.md）的 `Armor abuse (SK) | 互口岛` 不动。门禁从此把 `Armor abuse (SK)` 当成互口岛的写法 | 社区 | 用户裁决（问答题，2026-12-21）。此前词表里只有 `armor spam`、`armor sk`（备注写了 Armor abuse，但备注不参与匹配），速查表却写 `Armor abuse (SK)`：原文 `Armor abuse (SK) is strong this patch.` 照速查表译「互口岛很强。」会被拦，要求括号里的 SK 写成「史凯利格」；写成 `Armor spam (SK)` 就能过。另一条路是改三份速查表，用户没选。实现上有两处：`Armor abuse` 这个名字由 `reverse_terminology_map.md` 先登记（2026-12-18 定的中→英写法），同一个键再登记只合并缩写、类型以先登记的为准，所以 `_deck_name_spans` 认打法词时不再要求类型是 competitive，只看缩写列有没有「<阵营> archetype」 |
| 2026-12-21 | 「北方」「群岛」单独出现 | 不算全称，保持只认「北方领域」「史凯利格」 | 社区 | 用户确认（问答题，2026-12-21），补上 2026-12-20 没答的那一处。17 组译文里只有用户 6 月评测译文受影响：单独出现处写了 7 次「北方」、4 次「群岛」，通篇没有「北方领域」，报一条 NR 缺失。7 月以后的译文没有因此被拦：`aug/ofir`、`sep/ls` 各有一处单独写「北方」（「她在北方里」「被北方一堆卡压得」），同篇别处写了「北方领域」，门禁只查全称至少出现一次；其余几处「北方」是卡组名或卡名的一部分（北方猎魔人、北方护盾卡组） |
| 2026-12-21 | 「<关键词或阵营术语> with <一张卡>」的句子 | 保持现状：按现起的卡组名处理，前面的词不单独锁 | 社区 | 用户确认（问答题，2026-12-21）。实测代价：`Pair Order with Radeyah.` 译「配雷蒂娅。」能过，漏掉的 Order（指令）不报；`NR with Regis is strong.` 译「带雷吉斯的北很强。」也能过。不收窄是因为用户文章里这种形状的 7 个说法全是卡组名，其中 5 个以单个词开头（Rain with Fulmar、Zeal with Viraxas、Assimilate with Cadaverine、Scoia'tael with Prism Pendant、Jackpot with Imke） |
| 2026-12-21 | 锁表条目的顺序 | 保持原文首次出现的顺序（PR #6 的延伸），不改回「长名在前」 | 社区 | 用户确认（问答题，2026-12-21）。用户 2026-12-20 只裁决了「门禁报告的条目顺序固定」；锁表条目、翻译包里的术语表和 `pre` 的术语列表改成原文顺序是按同一条规则延伸的。条目内容和条数不变，只换了顺序 |
| 2026-12-21 | 描述性卡组名要不要强制 | 保持不强制 | 社区 | 用户确认（问答题，2026-12-21），补上 2026-12-20 没答的那一题。17 组译文里只有 6 月评测的两篇用到描述性卡组名（各 16 个；数法是词表里带小写词的卡组名——`deck` / `decks` 不算小写词——在原文里能按词表查到的才算）：用户自己那篇 14 个与词表一致、2 个不同（Aristocrats and Soldiers Allgod 写「店店士兵帝」，词表是「状态帝国与士兵全能天神」；No-unit Glustyworp with Frightener Dormant 词表是「气宗怪」），仓库里的 7 月样例译文 16 个里 12 个不同；强制的话按与词表不同的个数算，分别会多 2 条和 12 条违规 |
| 2026-12-21 | Lined Pockets Crimes 的两个中文（罪行迪迦 / 宝箱罪行迪迦） | 「罪行迪迦」是卡组种类名，变体写法不算另一个名字：删掉卡组名行（Lined Pockets Crimes → 宝箱罪行迪迦），英→中只锁「罪行迪迦」，前后的修饰词随意 | 社区 | 用户裁决，原话：「你要知道这两个词的关系，罪行迪迦是一个卡组种类名称，意思为“卡组中使用大量罪行卡为核心的辛迪加阵营卡组”。那么之后或者之前加入其他的名词只是为了说明这种卡组有各种具体的变体，比如带宝箱的罪行迪迦就是宝箱罪行迪迦，带鬼面天蛾号的罪行迪迦就是罪行迪迦配鬼面天蛾号」。此前卡组名那一行在英→中不生效（打法词行 `lined pockets crimes → 罪行迪迦` 先登记），却把「宝箱罪行迪迦」登记成了一个已知的更长名字：门禁数「罪行迪迦」时把「宝箱罪行迪迦」里的那一段吸收掉，用户 6 月评测译文写的「宝箱罪行迪迦 (Lined Pockets Crimes)」被拦。中→英：带修饰的写法照样被锁——改前靠「宝箱罪行迪迦」那个键，改后靠它所含的「罪行迪迦」，都要求译文里有 Lined Pockets Crimes |
