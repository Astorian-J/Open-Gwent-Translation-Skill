# 更新日志（RELEASE_NOTES）

每个版本一节，写给用这个 Skill 的人看：这一版改了什么、更新后要注意什么。GitHub Release 的正文取自这里。
每一处改动的细节、取舍和验证数字在 `references/changelog.md`（按日期写，给维护者看）。版号规则和发版步骤见 `AGENTS.md` 的「Releases」。

下面说的「门禁」指 `finish` 跑的那套检查；「锁」指原文里出现过的术语，译文里必须按词表来写。

## v1.0.8 — 2026-12-28

这一版修中→英建锁的一类毛病：**中文原文里，一个名字只出现在更长的一段名字里面时，不再被当成单独提到了**。以前这样会多锁一张卡或一个关键词，正确的英文译文反而被拦。

**改前会出的问题**

- **卡名里面的窗口被当成另一张卡的错字**：原文「狮鹫学派猎魔人很强。」，除了这张卡，还多锁一张「猫学派猎魔人」。译文写成正确的 `Griffin Witcher is strong.` 会被拦，提示缺 `猫学派猎魔人`。卡库里这样的卡名有 24 个。
- **同一个长名出现两次**：原文「松鼠党很强，松鼠党也贵。」会多锁一条「松鼠」（`Squirrel`）；译文里没有单独的 Squirrel 就被拦。
- **旧卡名**：原文用雷吉斯：血欲化身的旧名「雷吉斯的鸣镝动怒」，会多锁里面的「鸣镝动怒」——那是另一张卡 Patricidal Fury。译文写成正确的 `Regis: Bloodlust is strong.` 会被拦。
- **卡名写错一个字**：原文「尖瞟女海妖很强。」，除了找到这张卡，还多锁里面的「小女海妖」和「女海妖」，正确的译文被拦。7 个字以上的卡名写错一个字根本找不到，只锁它剩下的一截。

**现在**

- 一个名字的每一次出现都落在更长的名字里面，就不单独锁。更长的名字是正式卡名、词表纠正的旧写法，还是模糊匹配找到的错字卡名，都一样；在原文别处还单独出现的照锁。
- 写错一个字的卡名照旧能找到（「梅里泰利」会按 Melitele 锁）；全是汉字的 7 个字以上的卡名现在也找得到（「囧森格林的劝告」按 Isengrim's Council 锁）。
- 带「·」「：」这类分隔符的卡名没有整名匹配到时（比如冒号写成了半角），它里面原样写着的那一段不再被当成另一张卡（以前「海上恶狼」会被当成「海上恶魔」的错字）。
- 建锁快了很多：最长的一篇中文（一万字）建锁从 4 秒左右降到 0.035 秒，17 篇全量从约 34 秒降到 0.33 秒（Python 3.14，5 次取最好）。

**更新后要注意**

- 拿 17 篇真实文章的中文译文当原文、英文原文当译文量过：这 17 篇上门禁只少不多——术语锁的提示从 417 条降到 386 条，少 31 条，没有新增。
- 写错一个字的卡名，逐个位置量了 6055 种：正确译文被拦的从 562 种降到 94 种。剩下被拦的分三类：
  - 写错的窗口和两张以上的卡名都只差一个字（20 种，例如「囧学派猎魔人」可以是熊、猫、毒蛇、狮鹫学派的）：按词表里排在前面的那张锁；
  - 带「·」「：」、引号或空格的卡名，段里写错一个字还找不到（71 种，例如「“恐怖海狼”持斧者」），锁的是它里面的一截；
  - 卡名的首字或尾字写错、去掉它正好是另一张卡名（3 种，例如「囧女海妖」）。
  遇到这几种，把原文里写错的卡名改对，再跑一次门禁。
- 一个拼写正确的卡名后面紧跟两个字、合起来和另一张卡的名字只差一个字时（「松鼠党佣兵」对「松鼠党新兵」），整段会被当成那张卡写错了。原文里用标点或空格隔开就不会。
- 英→中方向没有任何变化（17 篇的判定、锁和提示逐条相同）。
- 17 篇真实文章都是英→中，中→英方向只有自己造的例子和上面这个倒过来的量法。

### English summary

- v1.0.8 fixes the CN→EN lock: a name whose every occurrence lies inside a longer name is no longer locked on its own. The longer name may be a card name the lock matched, an old spelling that the tables correct, or a misspelt name that the fuzzy pass found.
- Before: 「狮鹫学派猎魔人很强。」 also locked the Cat Witcher (the fuzzy pass took 鹫学派猎魔人 for a misspelt 猫学派猎魔人), so the correct "Griffin Witcher is strong." was blocked; 24 card names were affected. A longer name repeated in the text locked its parts at the second occurrence (松鼠党 twice locked 松鼠). The old name of Regis: Bloodlust, 雷吉斯的鸣镝动怒, locked 鸣镝动怒 — Patricidal Fury is another card. A misspelt name locked the names inside it (尖瞟女海妖 locked Little Havfrue and the Siren), and a misspelt name of seven characters or more was not found at all.
- Now each of them locks only the card the source names. A misspelt name is still found (梅里泰利 is Melitele), and a misspelt name of seven Han characters or more is found too (囧森格林的劝告 is Isengrim's Council). Building the lock is much faster: on the longest Chinese article (about ten thousand characters) it goes from about 4 seconds to 0.035, and on all 17 together from about 34 seconds to 0.33 (Python 3.14, best of 5).
- After updating: on the owner's 17 real articles, read the other way round (Chinese translation as the source, English original as the translation), the gate blocks less and never more: term-lock violations go from 417 to 386, with nothing added. Misspelt card names were measured at every position (6055 cases): the correct translation is blocked in 94 of them, down from 562. What remains: a window one character away from two or more card names (the card listed first in the tables is locked, 20 cases), a name with a separator (·, ：, quotes, a space) misspelt inside one of its parts (not found, 71 cases), and a first or last character misspelt where the rest of the name is another card name (3 cases). In these, correct the misspelt name in the source and run the gate again. A correctly spelled card name directly followed by two characters that make it one character away from another card name (松鼠党佣兵 against 松鼠党新兵) is taken for that card misspelt; a punctuation mark or a space in between avoids it. EN→CN is unchanged.
- The 17 real articles are all EN→CN; CN→EN was measured on made-up cases and on that reversed reading only.

### 怎么更新到这一版

更新 pro（`git pull`，或重跑 `install.sh`）即可，lite 和 flash 的文件这一版没改。更新后 `git describe --tags` 输出正好是 `v1.0.8` 就是这一版。

## v1.0.7 — 2026-12-28

这一版做两件事，都是仓库主人 2026-12-27 定的：**`Melitele deck` 和 `Temple deck` 是两套不同的卡组**；**易混卡名在原文里写成小写也认**。

**女神北和神庙北是两套卡组**

- `Melitele deck` 是「女神北」（也叫「女神北方」），以单位「梅里泰莉」为核心的北方卡组。`Temple deck` 是「神庙北」，以神器「梅里泰莉神庙」为核心。
- 上一版的黑话表把它们并成了一行（`Melitele / Temple decks`，都译「神庙北」）。后果是：原文 `Temple decks are still strong.` 什么都不锁；原文 `Melitele decks are still strong.` 被当成单位 `Melitele`，正确译文「女神北还是很强。」反被拦下，要求写「梅里泰莉」；中→英原文「神庙北」也不能写成 `Temple deck is still strong.`。
- 现在两行各锁各的：写对能过，把一套写成另一套会被拦，中→英、英→中都查。lite 和 flash 的速查表里都加了这两行。

**易混卡名写成小写也认**

- 上一版的规则是「卡名写成小写就是普通短语，不当卡名」，对 `melitele`、`nekker`、`sihil` 这类游戏专名是错的：原文 `melitele is so strong.` 什么都不锁，译文写成「梅里泰莉神庙：众祷很强」能直接通过，写成「梅莉泰莉」（字是错的）也能通过。
- 现在 15 个游戏专名小写也锁：`melitele`、`nekker`、`sihil`、`ciri`、`fisstech`、`foglet`、`ard feainn`、`svalblod`、`baccalà`、`melusine`、`dimun pirate` 和熊、猫、狮鹫、毒蛇四个学派的猎魔人。用它们起名的卡和卡组也一样（`masterful sihil`、`nekker warrior`、`melitele deck`）。锁了以后和大写卡名一样：翻译包的锁表里有，官方中文名必须写对，写成名字更像的另一张卡报 `wrong card`。
- 普通英语词的卡名（`scout`、`siege`、`congregation`）不变：小写时就是那个词。
- 贴在用户名、话题标签、链接和标识符里的卡名不算提到卡（`u/melitele_fan`、`#nekker`、`sihil2026`），译文照抄不会被拦。大写卡名也一并照此处理：以前 `u/Melitele_fan` 会要求译文里有「梅里泰莉」。

**更新后要注意**

- 门禁比 `v1.0.6` 多拦两类：把一套卡组写成另一套；小写的易混卡名没写官方中文名，或写成了另一张卡。
- 17 篇真实译文里，判定的通过与否都不变。提示只多 1 条，在 6 月评论帖的一篇译文里：原文写了 `Temple decks`，译文里没有「神庙北」。另一篇把两套卡组并写成了「神庙北 (Melitele / Temple decks)」，按现在的词表这是并错了，提示数没变。
- 两个已知的地方没动：两个卡组名同时出现在原文里时，译文把它们对调着写，门禁查不出来（术语只查有没有，不查位置，所有术语都这样）；`temple deck` 全小写时不锁（`temple` 是普通词），`melitele deck` 小写则锁。
- 中→英原文里缩写挨着汉字写卡名时（如「GN很强」），门禁仍会把正确的译文报成写错卡。这是 `v1.0.6` 就有的，这一版没修；缩写后面是标点的（「GN，孽鬼也强。」）现在不报了。
- 上一版留给仓库主人的三件里，两件由这一版解决（`Melitele` 一律当单位，不以卡组为例外；小写的短名卡）。剩下的一件是 `v1.0.5` 的两处（原文出现 `Sabbath` 或字面的 `cost/fee` 时没有能过的写法），还在。

### English summary

- v1.0.7 does two things, both decided by the repository owner on 2026-12-27: Melitele deck and Temple deck are two different decks, and a look-alike card is recognized when the source writes it in lowercase.
- Melitele deck is 女神北 (also 女神北方), the Northern Realms deck built on the unit 梅里泰莉; Temple deck is 神庙北, the one built on the artifact 梅里泰莉神庙. The slang table had the two as one row (神庙北 for both): Melitele decks were locked as the card Melitele, so the correct 女神北 was blocked, and Temple deck was not known at all. Each deck is locked on its own now, in both directions; the lite and flash quick tables list both.
- A look-alike card whose name is the game's own is locked from a lowercase mention too: 15 names (melitele, nekker, sihil, ciri and eleven more) and every card and deck named with one of them (masterful sihil, nekker warrior, melitele deck). They are locked as the table's spelling of them is: in the lock table of the pack, the official Chinese required, the other card written for it reported as a wrong card. Before, "melitele is so strong." locked nothing, and 梅里泰莉神庙 — or a misspelt 梅莉泰莉 — passed for it. The 29 look-alike cards that are ordinary English words (scout, siege, congregation) keep the old rule: in lowercase they are the words.
- A card name glued into a handle, a tag, a link or an identifier is not a mention of the card (u/melitele_fan, #nekker, sihil2026): a translation that copies it is not blocked. This holds for the table's spelling of a name too: before, u/Melitele_fan made the gate demand 梅里泰莉.
- After updating: the gate blocks two more things — one deck written for the other, and a lowercase look-alike card without its official Chinese or written as the other card. On the owner's 17 real translations the verdicts are unchanged and there is one new report, on a June review translation that leaves Temple decks without their deck name.
- Not changed: with both decks in one source, a translation that swaps the two names passes, as for any two locked terms; temple deck in lowercase locks nothing (temple is an ordinary word), melitele deck does.
- Not fixed, there since v1.0.6: a Chinese source that names a card by its abbreviation (GN很强) still gets a correct translation reported as a wrong card.
- Still waiting for the owner: the two dead ends left by v1.0.5 (Sabbath, a literal cost/fee).

### 怎么更新到这一版

先更新 pro（`git pull`，或重跑 `install.sh`），再把 `lite/` 和 `flash/` 里的 Markdown 文件拷到 lite、flash 的安装目录：lite 的两份文档和 flash 的速查表改了。更新后 `git describe --tags` 输出正好是 `v1.0.7` 就是这一版。

## v1.0.6 — 2026-12-27

这一版把两张容易搞混的卡分开：**`Melitele` 是单位「梅里泰莉」，`Temple of Melitele` 是神器「梅里泰莉神庙」，是两张不同的卡**。同一类的情况也一起处理了：一张卡的名字整段含在另一张卡的英文名里。

**翻译前就告诉译者这是两张卡**

- pro 和 lite 的翻译包多一节「易混卡名」（Look-alike Card Names）。原文写到名字较短的那张卡时，这一节列出它是什么（「梅里泰莉（单位）」），以及名字更长、原文没提的另一张（「Temple of Melitele → 梅里泰莉神庙：众祷 / 梅里泰莉神庙：朝圣（神器）」），并写明别把它单独写成一张卡。
- flash 没有翻译包，速查表里加了同样的一节，列了 `Melitele`、`Knight-Errant`、`Nekker`、`Sihil`、`Ard Feainn` 五张。
- 规则是通用的，从卡库现算：一张官方卡的英文名整词含在另一张官方卡的英文名里，两张就都列出来。现在的卡库里这样的卡名有 44 个、共 77 对。拿仓库主人的 17 篇真实文章量过，12 篇会多出这一节，每篇 1 到 4 行。

**写错了，门禁说得清是哪张卡**

- 门禁多一类提示 `wrong card`（写错卡），中→英、英→中都查，精简模式（`finish --lite`）也查。
- 英→中：原文只有 `Melitele`、译文却写「梅里泰莉神庙」，以前就被拦，但提示是「梅里泰莉神庙有多个版本，选一个全名」，把人往原文没提的卡上引。现在的提示是：「梅里泰莉神庙」→「梅里泰莉」——「梅里泰莉神庙」是 Temple of Melitele（神器），原文没有提；原文的 Melitele 是「梅里泰莉」（单位），另一张卡。
- 中→英：以前拦不住。原文「梅里泰莉神庙」被锁成了单位 `Melitele`，英文译文写 `Melitele is strong.`（写的是另一张卡）能直接通过。现在拦下，并提示两座神庙的英文全名任选其一。
- 卡组名里带着卡名的不算写错卡：原文写 `Nekker` 和 `GN deck`，照锁表译出「黄金孽鬼像卡组」，不会被报。

**更新后要注意**

- 门禁比 `v1.0.5` 多拦一类（写错卡）。17 篇真实译文里多报了 1 条提示（这一篇原本就被拦，判定没变），报的是一处真写错：9 月欧菲尔帖原文两处都写 `Knight-Errant`（游侠骑士，官方效果里有回合结束的被动），译文有一处写成了「陶森特游侠骑士」（另一张卡，只有部署效果）。其余 16 篇的判定和提示逐条相同。
- 中→英多了一条要求：原文只写「梅里泰莉神庙」、不带版本时，英文要写版本的英文全名（`Temple of Melitele: Congregation` 或 `Temple of Melitele: Pilgrimage`）。以前写 `Temple of Melitele` 能通过。这和英→中的规则一样。全库只有「梅里泰莉神庙」和「树人螳螂」两个名字受这条影响。
- 原文光写 `Melitele` 时一律当单位（`v1.0.5` 的锁就是这样）。
- 原文把短名卡写成小写（`melitele is strong`）时，锁里没有这张卡（原有的规则：小写的不当卡名锁），写错卡也就不报。原文把长名卡写成小写（`crow messenger`）则算提到过，不会误报。中→英的英文译文里，长名卡中属于短名卡的那几个词没按词表写的都不报：小写的（`an offering to the sea`、`siege towers` 这样的普通短语，以及 `The Temple of melitele`）、全大写的（`TEMPLE OF MELITELE`）。
- 实测只量到一半：让 17 个没见过这次改动的子代理当译者，翻同一篇 8 句的原文。读旧包和新包的译者都没有把 `Melitele` 写成神庙，所以翻译包这一节对「写错卡」的预防效果没有量出来。flash 速查表量到了：读旧速查表的 3 次都把名字写成了「梅莉泰莉（Melitele）」（字错，还留着英文），`Sihil`、`Ard Feainn` 也写错；读新速查表的 3 次五张卡全对。样本小，只算抽查。

**没解决、等仓库主人定的**：① 社区里光写 `Melitele` 有时指的是神庙卡组（黑话表里 `Melitele / Temple decks` 就译「神庙北」），要不要让卡组的语境例外；② 原文把短名卡写成小写（`melitele is strong`）时锁里没有这张卡，写错卡不报，要不要认小写（牵涉锁的原有规则）；③ `v1.0.5` 留下的两处：原文出现 `Sabbath` 或字面的 `cost/fee` 时没有能过的写法。

### English summary

- v1.0.6 keeps two different cards apart when one card's English name is held by the other's: Melitele is the unit 梅里泰莉 and Temple of Melitele is the artifact 梅里泰莉神庙. The same is done for every such pair of the card table.
- The pack (pro and lite) has a new section, Look-alike Card Names. When the source names the shorter card, the section gives it with its type and the longer-named card the source does not name. The quick reference of flash has a section of its own with five cards.
- A deck name that holds a card's name is the deck's: Nekker and GN deck in the source, 孽鬼 and 黄金孽鬼像卡组 in the translation, is not a wrong card.
- The rule is general and comes from the card table: 44 card names are held by other card names, in 77 pairs. On the owner's 17 real articles, 12 packs gain the section, with 1 to 4 rows each.
- The gate has a new report, wrong card, in both directions and under finish --lite. EN→CN used to report 梅里泰莉神庙 written for Melitele as an ambiguous name and to send the translator to a version of a card the source never mentions; the report now names both cards and their types. CN→EN used to let it pass: 梅里泰莉神庙 was locked as the unit Melitele.
- CN→EN reads the English as a translation writes a name: the words that are the shorter card's own as the table spells them, the rest in any case. A phrase with those words in lowercase (offering to the sea, siege towers) is not the card; neither is a name that does not spell them as the table has them (The Temple of melitele, TEMPLE OF MELITELE).
- After updating: a Chinese source that writes 梅里泰莉神庙 without a version now has to be translated with a full version name in English. On the owner's 17 real translations the verdicts are unchanged and there is one new report, on a real error (Toussaintois Knight-Errant written for Knight-Errant).
- Measured with 17 sub-agents translating the same eight lines: none wrote the Temple for Melitele with the old pack or with the new one, so the section's effect on wrong cards could not be measured. With the old flash tables three of three wrote the name wrong (梅莉泰莉 with the English kept) and got Sihil and Ard Feainn wrong too; with the new tables three of three got all five cards right.
- Not solved, for the owner to decide: the community sometimes writes Melitele for the Temple decks; a source that writes the shorter card in lowercase (melitele) locks nothing, so no wrong card is reported for it; and the two dead ends left by v1.0.5 (Sabbath, a literal cost/fee).

### 怎么更新到这一版

先更新 pro（`git pull`，或重跑 `install.sh`），再把 `lite/` 和 `flash/` 里的 Markdown 文件拷到 lite、flash 的安装目录：lite 的两份文档和 flash 的速查表改了。更新后 `git describe --tags` 输出正好是 `v1.0.6` 就是这一版。

## v1.0.5 — 2026-12-26

这一版有三件事：词表里两个照着写会被门禁拦的写法，改成了能过的；照抄的官方效果文字不再被拦；「抽滤牌组」不再被拦。

**词表的两个写法**

- **`thin`（减少牌组）写「抽滤 / 压缩」**，原来是「滤牌 / 压缩」。「滤牌」在纠正表上（要求写「抽滤」），照着写会被禁用词检查拦。pro 词表和 lite / flash 的速查表一共四处都改了；flash 没有门禁，速查表不再让它写成「滤牌」。
- **`cost/fee (SY Tribute)` 写「献金」**，原来是「费用/献金」。「费用」也在纠正表上——那一条限定的是人口的语境，门禁分不清语境，所以译者自己写「费用」会被拦。官方文字把「费用」和「献金」写成两个并排的关键词（50 张卡的能力文字带「费用」，33 张带「献金」）；按词表原来的那一行，`cost/fee` 对的是「费用」，`tribute` 对「献金」。照抄官方文字时保留「费用」，这一版起不会被拦（见下一节）。自己行文里写辛迪加的费用该用哪个词，仓库主人还可以再定。

**照抄的官方效果文字不再被拦**

- 以前把官方效果文字原样抄进译文，句子里的「费用 N：」「存活」「夜宴」「被打出」「(1)」，以及带基名的衍生物（「叶奈法的幻象」），都会被门禁当成译者自己的用词来报。把全部 2167 句官方效果文字逐句量过：上一版有 81 句会被报，这一版 0 句。
- 只有逐字相同才算，空格和换行也要一样。改了一个字、转述、只引半句，照旧按译者自己写的来查；写成「费用3：」、或者官方句子中途换了行，认不出来，也会照报。

**「抽滤牌组」不再被拦**

- 「抽滤牌组」「抽滤牌库」四个字里有「滤牌」，以前会被拦，提示还让人写「抽滤」。现在不拦了。单独写「滤牌」照旧被拦。

**更新后要注意**：门禁比 `v1.0.4` 少拦上面两类，没有多拦任何东西。拿仓库主人的 17 篇真实译文量过，结果和 `v1.0.4` 逐条相同。译文里自己写的「滤牌」「费用」（不在照抄的官方句子里）照旧会被拦。

**已知还没解决的**（等仓库主人定）：① 原文出现 `Sabbath`（雅妲的衍生物）时，照词表写「夜宴」会被拦，写「女巫夜宴」又被术语锁拦，目前没有能过的写法；② 原文里是字面的 `cost/fee` 时，同样没有能过的写法。

另外，`v1.0.4` 里留给仓库主人定的两处，他定了先保持现状：冒号后面直接跟着 ASCII 字符的不报；精简模式不查中→英的全角冒号。

### English summary

- v1.0.5 changes two wordings of the term tables that the gate blocked, and makes the gate report less in two places; it reports nothing new.
- thin is now 抽滤 / 压缩 (was 滤牌 / 压缩), in the pro table and in the quick tables of lite and flash. 滤牌 is on the correction list (it asks for 抽滤), so a translation that followed the table was blocked.
- cost/fee (SY Tribute) is now 献金 (was 费用/献金), in the pro table only. 费用 is on the correction list as well, and the gate cannot tell the provision sense from another, so 费用 in the translator's own words is still reported. Official card text writes 费用 and 献金 as two keywords side by side (50 cards carry 费用, 33 carry 献金); in the term table as it was, cost/fee went with 费用 and tribute with 献金. Official text copied word for word keeps 费用 and is no longer reported. Which word to use for the Syndicate fee in the translator's own words is left to the owner.
- Official ability text copied word for word is no longer reported. Before, 81 of the 2167 official ability sentences were reported when quoted as they are, for 费用, 存活, 夜宴, passive voice, half-width parentheses or the base name of a quoted token; now none is. Only a word-for-word copy counts, spaces and line breaks included: one character changed, a paraphrase or half a sentence is judged again as the translator's own wording, and so are 费用3： or an official sentence broken across lines, which are not recognised.
- 抽滤牌组 and 抽滤牌库 are no longer reported for holding 滤牌: they already say 抽滤. 滤牌 on its own still is.
- Nothing to change after updating. Measured on the owner's 17 real translations: the gate's results are identical to v1.0.4.
- Known, not solved, for the owner to decide: when the source has Sabbath (Yaga's token), 夜宴 as the table says is reported as an outdated card name and 女巫夜宴 is reported by the term lock, so no translation passes; the same when the source has a literal cost/fee.
- The two choices v1.0.4 left to the owner are settled for now, both kept: a colon followed directly by an ASCII character is not reported, and lite mode does not check the CN→EN full-width colon.

### 怎么更新到这一版

先更新 pro（`git pull`，或重跑 `install.sh`），再把 `lite/` 和 `flash/` 里的 Markdown 文件拷到 lite、flash 的安装目录：lite / flash 的速查表改了一行。更新后 `git describe --tags` 输出正好是 `v1.0.5` 就是这一版。

## v1.0.4 — 2026-12-26

门禁对冒号写法的检查补齐了三处。规则没变（`v1.0.2` 定的是：留下来的冒号，中文用「：」，英文用 `:`），是门禁以前查不全。

- **英→中：汉字后面的半角冒号现在会被报。** 以前只有「汉字 + 英文单词 + 冒号」才报（「我的ID: 是小明」），「这张卡很强: 光靠它就能赢回合」不报。现在冒号后面是空格、换行、中文这类非 ASCII 字符或者 ASCII 双引号 `"` 的都报，提示改成「：」。完整和精简两种模式都查。
- **中→英：英文译文里的全角冒号现在会被报**（只有完整模式查）。以前这条检查只抓「汉字 + 全角冒号」，连它自己举的例子「Geralt：Igni」都抓不到。现在英文译文里出现全角「：」就报，提示改成 `:`。精简模式（`finish --lite`）跳过 Phase C，这一条在精简模式下不查。
- **一条提示语补全了。** 以前是「English colon: 「局GG:」→ use Chinese colon 」，后面缺了符号；现在是「… → use Chinese colon 「：」」。

不会报的：

- 时间和比分里的冒号（12:30、3:1）、网址自己的冒号（`https://…`）、半角笑脸（`:D` 这类）、从原文保留下来的代码和链接。
- 逐字照抄的官方效果文字。带半角冒号的官方效果句子有 5 句，其中 3 句是「汉字 + 半角冒号」的形状（「遗愿: …」两句、「冷却: 6」一句），照抄时不报；转述的不算照抄。这条豁免读的是 `references/effect_text.json`，没有这个文件的安装不豁免。
- 冒号后面直接跟着 ASCII 字符、中间没有空格的，ASCII 双引号 `"` 除外（「标题:"欧菲尔"」会报）。其余都不报：「杰洛特:Igni」「作者:/u/x」「时间:2026-08-26」「标题:'欧菲尔'」。半角笑脸（`:D`）和裸网址也是这个样子，这一版没有把它们区分开，宁可漏报不误拦。清单里原来举的例子「杰洛特:Igni」就是这种，已经换成规则真能报的句子。有一种照样会报：冒号后面紧跟的是网址（「链接:https://…」），因为网址先被当成链接抹掉，冒号后面成了空格。
- 规则还没有覆盖的几处，这次没动：汉字和英文词之间有空格的（「我的 ID: 是小明」）、引号或括号后面的冒号（「「欧菲尔」: 很强」）。

反过来有一处会误报：全角笑脸（「谢谢:）」「谢谢:～」）会被报，写成半角的 `:)`、`:D` 就不报。

**更新后要注意**：中文译文里留着半角冒号的，现在会被门禁拦，改成「：」就能过；表头里冒号后面带空格的「作者: 」「时间: 」也算。拿仓库主人的 17 篇真实译文量过：16 篇不变，只有 2026 年 8 月的欧菲尔帖多出 77 条（开头表头的作者、标题、时间 3 处，「评论: 35」1 处，35 条评论各自的作者和时间 70 处，共 74 处；另一条检查每篇最多报 3 处，又报了 3 条）。这一篇以前就是被拦的，没有原来能过的译文因此变成不过。

**等仓库主人定的两处**，这一版只把范围写明，没有替他决定：① 冒号后面直接跟着 ASCII 字符的不报，放得比较宽。「时间:2026-08-26」「作者:/u/x」这类表头不拦，同一个冒号后面多一个空格就拦。要不要收紧。② 精简模式要不要也查中→英的全角冒号。

**三档的规则文字各补了半句**：三档都说「留下来的冒号用目标语言的形式」，这次补上「照抄的官方效果文字保留它自带的冒号」。官方有几句效果文字本来写着半角冒号，把它改成「：」，效果核查（只提示、不拦截）就会报 "Official effect NOT found"。这是把 `v1.0.2` 的第 2 种例外说全，规则没有变。

版号 `v1.0.4` 是仓库主人指定的。按他 2026-12-26 定的版号规则，门禁补上以前漏报的算补丁号。

### English summary

- v1.0.4 makes the gate check the form of a kept colon, as the v1.0.2 rule asks (「：」 in Chinese, `:` in English). The rule itself is unchanged.
- EN→CN: a half-width colon right after Chinese characters is now reported when a space, the end of the line, non-ASCII text or an ASCII double quote follows it. Before, Latin letters had to stand between the character and the colon. Both the full gate and lite mode check this.
- CN→EN (full gate only): any full-width colon in the English output is now reported. Before, the check needed a Chinese character before the colon and could not catch its own example, "Geralt：Igni". Lite mode (`finish --lite`) skips Phase C and does not check this one.
- One truncated message now names the colon to use.
- Not reported: the colon of a time or score (12:30, 3:1), the colon of a URL (`https://…`), ASCII emoticons (`:D`), code and links kept from the source, and official ability text quoted word for word. Five official ability sentences carry a half-width colon; three of them have the shape the rule reads (two 「遗愿: …」, one 「冷却: 6」). The exemption reads `references/effect_text.json`; an installation without that file gets none.
- Also not reported: a colon followed directly by an ASCII character, an ASCII double quote excepted (「标题:"欧菲尔"」 is reported). 「杰洛特:Igni」, 「作者:/u/x」, 「时间:2026-08-26」 and 「标题:'欧菲尔'」 are left alone. An ASCII emoticon (`:D`) and a bare URL look the same, and this version does not separate them: it would rather miss one than block an emoticon. One such colon is still reported: when what follows is a link or an address (「链接:https://…」), because the link is blanked first and the colon then has a space after it.
- Not covered yet: a colon after a Latin word with a space before it (「我的 ID: 是小明」) or after a closing quote or bracket (「「欧菲尔」: 很强」) is not reported.
- Reported by mistake: a full-width emoticon (「谢谢:）」); the ASCII `:)` is not.
- For the owner to decide; this version only states the scope: whether to tighten the case above, so that a header line such as 「时间:2026-08-26」 is reported, and whether lite mode should check the CN→EN colon too.
- The rule text of all three tiers now says that official text copied word for word keeps the colon it came with. A few official ability sentences are written with a half-width colon, and changing one to 「：」 makes the effect audit (informational only) report the quote as not found. lite and flash have no scripts of their own: the lite gate is pro's scripts in lite mode, and flash runs no scripts. So only the rule text changed for those two tiers.
- Measured on the owner's 17 real translations: 16 unchanged; one (August) gets 77 more reports for half-width colons in its header and comment lines. It was blocked before, so no translation that passed now fails.
- The version number v1.0.4 was specified by the owner. Under his rule of 2026-12-26 a gate check that starts reporting something it missed is a patch.

### 怎么更新到这一版

先更新 pro（`git pull`，或重跑 `install.sh`），再把 `lite/` 和 `flash/` 里的 Markdown 文件拷到 lite、flash 的安装目录。这一版三档的规则文字各补了半句，不拷的话 lite 和 flash 读到的还是旧的那句（这两档的目录里只有规则文字、不带脚本；精简模式的门禁用的是 pro 的脚本，flash 不跑脚本）。更新后 `git describe --tags` 输出正好是 `v1.0.4` 就是这一版。

## v1.0.3 — 2026-12-26

修一处误拦，没有新的规则。

- **照抄官方卡名「巨人力量腰带」不再被拦。** 纠正表里有「力量 → 战力」，门禁的禁用词检查是按字面扫的，卡名里的「力量」也被当成了那个要改的词。卡名又必须逐字照抄，所以提到这张卡的译文怎么写都过不了门禁。现在扫禁用词之前先去掉译文里的官方卡名（Phase C 的规则本来就这么做，这次两处用同一个函数）。「力量」作为译文自己的用牌照旧被报；同一句里卡名和这个用词各出现一次时，只报后者。
- 把 1364 个官方卡名逐个放进句子量过：含禁用词的只有「巨人力量腰带」；汉字数字、被动语态、缩写、括号和冒号这几项按字面扫描的检查，对任何官方卡名都不报。
- **一个已知的取舍**：禁用词和紧挨着的卡名共用一个字时，不报。「这张卡能保存活力回春。」里的「存活」横跨「保存」和卡名「活力回春」，改前被误报，现在不报，这是对的；「畏惧者：破土而出场率很高。」里的「出场率」和卡名共用一个「出」，改前被报，现在不报。这是一处漏报：中间隔着「的」或标点就照报（「畏惧者：破土而出的出场率很高。」照报）。两种形状分不开，所以按「和卡名共用字的禁用词不报」处理，和 Phase C 一致。

**更新后要注意**：没有要改的东西。这一版只改了 pro 的脚本和几行文档备注，更新 pro 即可。

**相关、这次没动、等仓库主人定的两处**：词表里列的中文写法含有纠正表的禁用词，照着写会被禁用词检查拦（这项检查不看原文）。① `cost/fee (SY Tribute)` 在词表里是「费用/献金」，其中「费用」被拦，完整模式下 Phase C 的「正式语境写人口」也会报；写「献金」或「人口」能过。② `thin` 在词表里是「滤牌 / 压缩」，其中「滤牌」被拦；写「抽滤」或「压缩」能过。要不要给词表的写法开口子，是规则取舍。

### English summary

- v1.0.3 fixes a false block. The gate reported 力量 inside the official card name 巨人力量腰带 (Girdle of Giant Strength) as a forbidden term, and the name has to be copied word for word, so a translation that named the card could not pass. The forbidden-term scan now skips official card names; 力量 as the translator's own word is still reported (write 战力).
- All 1364 official card names were checked: no other name trips a forbidden term, and none trips the Chinese-numeral, passive-voice, abbreviation, bracket or colon checks.
- One trade-off: a forbidden term that shares a character with a card name right next to it is not reported. 「这张卡能保存活力回春。」 used to be reported for 存活 (wrong) and is not now; 「畏惧者：破土而出场率很高。」 is no longer reported for 出场率. That one is a miss: with 「的」 or a punctuation mark in between it is still reported. The two shapes cannot be told apart, so a term that shares a character with a card name is left alone, as the Phase C rules do.
- Not changed, for the owner to decide: two entries of the term table list a Chinese wording that contains a word on the correction list, and the forbidden-term check reports it wherever it is written (it does not read the source). ① cost/fee (SY Tribute) is 费用/献金 in the table; 费用 is reported, and in the full gate Phase C asks for 人口 too; write 献金 or 人口. ② thin is 滤牌 / 压缩 in the table; 滤牌 is reported; write 抽滤 or 压缩.

### 怎么更新到这一版

只需要更新 pro（`git pull`，或重跑 `install.sh`）；lite / flash 的文档这一版没变。更新后 `git describe --tags` 输出正好是 `v1.0.3` 就是这一版。

## v1.0.2 — 2026-12-25

破折号和冒号：默认还是不用，但规则多了例外。三个档位（pro / lite / flash）、两个方向都一样。

- **改前**：一律不用。原文有破折号也要改写；冒号只有官方卡名自带的可以留。
- **改后**：只有三种情况可以留。
  1. 原文在同一个位置就用了。"this card is strong: it wins rounds alone" 译成「这张卡很强：能单独赢下整局」可以，改写成逗号也可以。原文里的 em-dash 和 en-dash 都算破折号，连字符不算。
  2. 官方译名和照抄的官方文本里本来就有的：杰洛特：伊格尼法印 / Geralt: Igni，效果文字里的「部署：…」。加在官方名字后面的不算（「杰洛特：伊格尼法印：这张卡很强」的第二个冒号要改掉），转述过的效果文字不算照抄。
  3. 格式非要不可的：时间 12:30、比分 3:1、链接、代码、Markdown 表格对齐。

  原文没有的，译文不添。留下来的用目标语言的形式：中文用「：」和「——」，英文用 `:` 和 —。
- **更新后要注意**：译文里会比以前多看到一些冒号和破折号，都是原文里有的那些。
- **门禁没变**：它不拦行文里的破折号，也不管行文里的冒号该不该有。冒号的写法它只认一种形状：汉字后面跟着拉丁词、再加半角冒号（「我的ID: 是小明」），会要求改成「：」；其余行文里的半角、全角它都不查（「这张卡很强: 光靠它就能赢回合」不报，中→英译文里留全角冒号也不报）。卡名里的冒号形式它也管，英→中要「：」，中→英要 `:`。所以第 2 条的边界、留下来的写法，主要靠模型照规则做。
- **两处是按最窄的理解写的，仓库主人还没有确认**：一是「在同一个位置」，他的原话是「除非原文就是使用了」，没有这几个字；二是第 3 条的范围，他的原话是「必须得使用」。想放宽或收紧，改的是各档规则里的那句话。
- 版号 `v1.0.2` 是仓库主人指定的。按 `AGENTS.md` 的版号规则，改变规则属于次版本号。
- 顺带对齐了一处：`references/correction_guide.md` 里还留着一句「Dash allowed for supplementary clauses」，是 2026 年 8 月禁用破折号之前的旧话，这次改成和规则一致。

### English summary

- v1.0.2 changes the dash and colon rule in all three tiers and both directions. The translation still does not add either by default, but it may keep one (1) where the source has one at the same spot, (2) where official names and official text copied verbatim already contain one, or (3) where the format needs it: times, scores, links, code, Markdown table alignment. A colon added after an official name is prose, and a paraphrased ability is not verbatim text.
- A dash or colon that stays takes the target language's form: 「：」 and 「——」 in Chinese, a colon and an em-dash in English.
- Before: an absolute ban, even when the source used an em-dash; only colons in official card names were kept.
- The gate is unchanged. It does not block prose dashes and does not say whether a prose colon may be there. For the form of a colon it checks one shape only: Latin letters after Chinese characters followed by a half-width colon (「我的ID: 是小明」), the colon in it must become 「：」. Any other half-width or full-width colon in prose is not checked. The colon form inside card names is checked too.
- Two wordings are the narrowest reading and have not been confirmed by the owner: "at the same spot" and the scope of case 3.
- In the source, an em-dash and an en-dash both count as a dash; a hyphen does not.
- The version number v1.0.2 was specified by the owner. Under the version rule in `AGENTS.md` a rule change is a minor version.

### 怎么更新到这一版

和以前一样：先更新 pro，再把 lite / flash 的文件拷过去。**这一版三档的规则文字都变了，lite 和 flash 的文件不拷，这两档就还是旧规则。** 更新后 `git describe --tags` 输出正好是 `v1.0.2` 就是这一版。

## v1.0.1 — 2026-12-22

修一个兼容性问题，没有新的规则。

- **Python 3.10 和 3.11 上回归测试起不来**：`scripts/test_rebuild.py` 里有一行用了 Python 3.12 起才允许的写法（f-string 的表达式部分里带反斜杠），在这两个版本上整个文件是语法错误。它是 2026-12-20 的改动带进来的，`v1.0.0` 里有。现在改掉了：16 个脚本在 3.10、3.11、3.13、3.14 上都能编译，回归 64 项和完整性检查 115 项在 3.10 和 3.11 上全过。
- **回归测试起不来时，完整性检查现在会失败**：以前这种情况只给一条警告（WARN），最后照样打印「All checks passed!」并以 0 退出——`v1.0.0` 在 3.10 / 3.11 上就是这样，51 项通过，64 项回归一项没跑。现在是失败（FAIL），退出码 1。

### English summary

- v1.0.1 fixes a syntax error that stopped the regression suite on Python 3.10 and 3.11; it was present in v1.0.0. The requirement is unchanged: Python 3.10 or later.
- The integrity check (`scripts/health_check.py`) still ran on 3.10 and 3.11 in v1.0.0, but without the regression tests, and reported success. It now fails when the suite cannot run.
- On Python 3.10 and 3.11, run `python3 scripts/health_check.py` after updating: it should report `PASS: 115`. The regression tests run there for the first time, so an installation that was already incomplete now shows up as FAIL.

### 怎么更新到这一版

和 v1.0.0 一样。更新后在 pro 目录里跑 `git describe --tags`，输出正好是 `v1.0.1` 就是这一版。

用 Python 3.10 或 3.11 的，更新后再看一眼完整性检查：`python3 scripts/health_check.py` 应该是 `PASS: 115`。回归测试这一节在 `v1.0.0` 里没有跑过，这是它第一次真正执行；安装本来就有问题的（比如卡牌数据表没建出来）会在这里报 FAIL，按提示修就行。

## v1.0.0 — 2026-12-22

仓库第一次打版本号，所以此前的全部内容都算在这一版里。下面逐条列的是 2026-12-18 到 12-22 的十个 pull request（#1–#10）；12-18 之前的改动这里没有逐条列，见 `references/changelog.md`。

### 少读、少返工（翻译包）

- `prepare` 直接把翻译包打印出来，不用再读文件（#1）。
- 翻译包新增「Context & Expression」一节：先通读再动笔，指代按前文还原，同一事物全文同一个说法（#1）。
- 翻译包把门禁要查的歧义名、待定词、卡名都列全；被拦时列出全部违规，超过 60 条才截断；`finish --lite` 被拦后打印的重跑命令带着 `--lite`（#1）。
- pro 的 `SKILL.md` 从 310 行减到 253 行（#1 合并时是 244 行）：四张速查表换成一句指向，照旧表翻会被拦（#1）。
- 这一批改动没有测出端到端提速，实测耗时有的降、有的升。确定少掉的是一次读文件；门禁的误拦要到后面的 #2–#10 才逐批修掉（#1）。

### 门禁少误拦

英→中：

- 9 张官方卡名照抄官方中文会被拦（`Call of Harmony`、`Half-Elf Hunter`、`Shupe: Mage` 等），现在 0 张（#3）。
- 照抄词表里带斜杠的整格不再被拦：`攻城北 / 围攻北`、`AOE / 场面清理`、`费用/献金`、`组合技 / 康博`（#9）。
- 单字中文目标（rain → 雨、dragon → 龙、Cow → 牛）此前永远匹配不上，现在能过（#2）。
- `in order to` 里的 order、`a gold mine` 里的 gold 不再被当成关键词（#2）。
- 大写词组里的卡牌名能整张认出来（`Because Brokilon Sentinel`、`Inspired Zeal Viraxas`）（#2）。
- 复数句形的官方卡名照抄不再被拦：`I faced two Beggars yesterday.` 这类句形，被拦的卡名 21 张 → 0 张（#5）。
- `no-unit` 当成一个整体，「气宗」「无单位」都能过（#5）。
- 现起的卡组说法（`Zeal with Viraxas`、`Patricidal Fury with Regis`）按卡组名处理，里面的词不单独锁（#5）。
- 卡名里的旧名、旧写法不再被报「过时卡名」「错字」，旧名单独出现才报（#9）。
- 删掉「译文里人口比战力高 5 以上就拦」这条检查（#3）。
- 五条风格规则改准，例如 Markdown 链接里的括号和冒号不算译文的标点、官方卡名里的「费」不拦、「免费」不算「费」（#2）。

中→英：

- 官方英文接受最后一个词的规则变形（`bricks`、`seized`、`spying`）（#1）。
- 互口岛、下雨岛、蛆妈可以直接写 `Armor abuse`、`Rain deck`、`Fruits`（#2）。
- `Armor abuse (SK)` 按互口岛处理（#7）。
- 阵营缩写：单独出现要写全称；缩写紧挨着词表里带阵营缩写标记的卡组名或打法词时（`Devotion Knights (NR)`、`Armor abuse (SK)`），中文可以用对应的简称（赤诚骑士北、互口岛）（#5、#7）。
- 卡组名里的「迪迦」不再要求译文出现 Syndicate；骑士北这类卡组名，译文写 `Knights` 就算，不必带 NR（#10）。
- 「吸血鬼」「鹰身女妖」后面接一个汉字，不再被当成「吸血鬼女」「鹰身女妖蛋」（#10）。

### 规则变了的地方

- 卡牌和阵营的缩写（`GN`、`NR`、`SK` 等）留在译文里会被报。`GN` 写「黄金孽鬼像」；原文的 GN 出现在卡组名里时，可以写「孽鬼 xx」。括号注释里的缩写、链接和网址里的字符不算（#5）。
- 短的卡组俗称强制按词表（`GN deck`、`Eist Warriors`）；`deck` / `decks` 之外还带小写词的不强制（`Traps with Mahakam Horn`）（#3）。
- 英→中正文里小写的 `armor abuse`、`rain deck` 现在也锁成「互口岛」「下雨岛」（#2）。
- `--json` 输出里，术语违规（`term_missing_or_literal`）的 `severity` 从 `warning` 改成 `error`；这条本来就拦，只是标签变了（#4）。
- 门禁报告里条目的先后顺序固定，每次运行相同；锁表条目和翻译包里跟着锁表走的几节，改为按原文里首次出现的顺序（#6）。
- 紧贴汉字的缩写（`两张GN卡组`）这类违规，`--json` 里的 `context` / `offending_quote` 原来是空的，现在有片段（#6）。
- lite / flash 文档里的命令自动找主 skill 的目录，不用再手动改 `$SK`；文档里的命令统一写 `python3`（#4）。
- lite / flash 的速查表有两行改成与词表一致（`Arachas Swarm` → 不息虫群、`Enemy Boost` → 帝国毒奶）；用这两档的要把文件重新拷过去（#3）。

### 词表纠正

- `armor` 的中文是「护甲」，不是「破甲」（#2）。
- 罪行迪迦只对应 `Lined Pockets Crimes`；「宝箱罪行迪迦」这类带修饰的写法不再被拦；中→英译成 `Crimes` 也算（#8、#9）。
- `Fruits Midrange` 只认「破烂怪」（#8）。
- `cultist` 只留「邪教徒」，删掉写错的「火誓者」（#8）。
- `Siege NR`「攻城北」「围攻北」两个都认（#9）。
- 「怀柔」：英→中写「怀柔」会被提示改成「怀柔兼济」；中→英「怀柔」译 `Double Cross`（#9）。
- 原先没被加载的黑话表里有用的五行并入现行词表：`armor spam` → 互口岛、`Compass` → 罗盘、`Constructs` → 构造体、`Sesame` → 芝麻开门、`poison spam`；其余删除（#3、#5）。

### 删掉的东西（旧命令会报错）

- `translate.py prepare`、`run` 和 `auto_pipeline.py pre` 的 `--date`、`--type` 参数删除；带这两个参数的旧命令是参数错误（#6）。
- 删掉不在执行路径上的脚本和子命令：`backtranslate.py`、`diff_review.py`、`format_skeleton.py`、`auto_pipeline.py scan`、`context_lock.py add` / `check`、`check_translation.py` 和 `phase_c_check.py` 的 `--skip-ta`，以及 `agent.json`（#4）。

### 已知代价

- 中→英的模糊比对：卡名打错后恰好长得像「某个已知名字 + 一个汉字」的（24 张卡、32 种写法），不再被认出来；译文写了那个已知名字、没写那张卡时，整句通过（#10）。
- 带阵营缩写的卡组名：炼金岛、炼金迪迦都只要求译文里有 `Alchemy`（#10）。
- 「<关键词> with <一张卡>」形状的普通句子（`Pair Order with Radeyah.`、`You want Devotion with Regis.`）也按卡组名处理，前面的关键词门禁不查（#5）。

### English summary

First tagged release, so everything in the repository up to now is part of it. The Chinese sections above list pull requests #1–#10 (2026-12-18 to 12-22) with PR numbers.

- `prepare` prints the translation pack; the pack has a new "Context & Expression" section. No end-to-end speed-up was measured.
- Gate false blocks fixed in both directions (official card names copied verbatim, plural card names, `no-unit`, deck expressions, faction abbreviations inside deck names, CN→EN deck nicknames).
- New reports: card and faction abbreviations (`GN`, `NR`, `SK` …) left untranslated, and short deck nicknames that differ from the term table.
- Removed: the `--date` / `--type` options, the subcommands `auto_pipeline.py scan` and `context_lock.py add` / `check`, the flag `--skip-ta`, and the scripts `backtranslate.py`, `diff_review.py`, `format_skeleton.py`. Old commands that use them now fail. All commands use `python3`.
- In `--json` output the `severity` of a term violation changed from `warning` to `error`.
- Term fixes: 罪行迪迦, Fruits Midrange, cultist, Siege NR, 怀柔; `armor` is 护甲.
- Known costs are listed in the Chinese section above.

### 怎么更新到这一版

和平时一样：先更新 pro，再拷 lite / flash 的文件（步骤见 README 的「更新」小节，各语种标题不同）。更新后在 pro 目录里跑 `git describe --tags`：输出正好是 `v1.0.0` 就是这一版；后面带着 `-数字-g哈希`（例如 `v1.0.0-3-g1a2b3c4`）说明比这一版又多了几个提交。
