# 更新日志（RELEASE_NOTES）

每个版本一节，写给用这个 Skill 的人看：这一版改了什么、更新后要注意什么。GitHub Release 的正文取自这里。
每一处改动的细节、取舍和验证数字在 `references/changelog.md`（按日期写，给维护者看）。版号规则和发版步骤见 `AGENTS.md` 的「发版」。

## v1.0.0 — 2026-12-22

仓库第一次打版本号。这一版收的是 2026-12-18 到 12-22 的十个 pull request（#1–#10）；更早的改动见 `references/changelog.md`。

### 提速与翻译包

- `prepare` 直接把翻译包打印出来，不用再读文件（#1）。
- 翻译包新增「Context & Expression」一节：先通读再动笔，指代按前文还原，同一事物全文同一个说法（#1）。
- 翻译包把门禁要查的歧义名、待定词、卡名都列全；被拦时列出全部违规，超过 60 条才截断；`finish --lite` 被拦后打印的重跑命令带着 `--lite`（#1）。
- pro 的 `SKILL.md` 从 310 行减到 244 行：四张速查表换成一句指向，照旧表翻会被拦（#1）。

### 门禁少误拦

英→中：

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
- 阵营缩写：单独出现要写全称；每一次出现都紧挨着词表里的卡组名时，可以用卡组名末尾的简称（赤诚骑士北）（#5）。
- 卡组名里的「迪迦」不再要求译文出现 Syndicate；骑士北这类卡组名，译文写 `Knights` 就算，不必带 NR（#10）。
- 「吸血鬼」「鹰身女妖」后面接一个汉字，不再被当成「吸血鬼女」「鹰身女妖蛋」（#10）。

### 规则变了的地方

- `GN` 留在译文里不翻会被报：写「黄金孽鬼像」；原文的 GN 出现在卡组名里时，可以写「孽鬼 xx」（#5）。
- 短的卡组俗称强制按词表（`GN deck`、`Eist Warriors`）；带小写词的描述性卡组名不强制（`Traps with Mahakam Horn`）（#3）。
- 英→中正文里小写的 `armor abuse`、`rain deck` 现在也锁成「互口岛」「下雨岛」（#2）。
- `armor` 的中文是「护甲」，不是「破甲」（#2）。
- 门禁报告里条目的先后顺序固定，每次运行相同（#6）。

### 词表纠正

- 罪行迪迦对应 `Lined Pockets Crimes`；中→英译成 `Crimes` 也算（#8、#9）。
- `Fruits Midrange` 只认「破烂怪」（#8）。
- `cultist` 只留「邪教徒」，删掉写错的「火誓者」（#8）。
- `Siege NR`「攻城北」「围攻北」两个都认（#9）。
- 「怀柔」是「怀柔兼济」（Double Cross）的简称（#9）。
- 原先没被加载的黑话表里有用的五行并入现行词表：`armor spam` → 互口岛、`Compass` → 罗盘、`Constructs` → 构造体、`Sesame` → 芝麻开门、`poison spam`；其余删除（#3、#5）。

### 删掉的东西（旧命令会报错）

- `translate.py prepare`、`run` 和 `auto_pipeline.py pre` 的 `--date`、`--type` 参数删除；带这两个参数的旧命令是参数错误（#6）。
- 删掉不在执行路径上的脚本和子命令：`backtranslate.py`、`diff_review.py`、`format_skeleton.py`、`auto_pipeline.py scan`、`context_lock.py add` / `check`、`check_translation.py` 和 `phase_c_check.py` 的 `--skip-ta`，以及 `agent.json`（#4）。
- 文档里的命令统一写 `python3`；lite / flash 文档里的命令自动找主 skill 的目录，不用再手动改 `$SK`（#4）。

### 已知代价

- 中→英的模糊比对：卡名打错后恰好长得像「某个已知名字 + 一个汉字」的（24 张卡、32 种写法），不再被认出来；译文写了那个已知名字、没写那张卡时，整句通过（#10）。
- 带阵营缩写的卡组名：炼金岛、炼金迪迦都只要求译文里有 `Alchemy`（#10）。

### English summary

First tagged release. It covers pull requests #1–#10 (2026-12-18 to 12-22); the Chinese sections above have the details and the PR numbers.

- `prepare` prints the translation pack; the pack has a new "Context & Expression" section.
- Gate false blocks fixed in both directions (plural card names, `no-unit`, deck expressions, faction abbreviations inside deck names, CN→EN deck nicknames).
- New reports: an untranslated `GN` in the translation, and short deck nicknames that differ from the term table.
- Removed: the `--date` / `--type` options and unused scripts (`backtranslate.py`, `diff_review.py`, `format_skeleton.py`); all commands use `python3`.
- Term fixes: 罪行迪迦, Fruits Midrange, cultist, Siege NR, 怀柔; `armor` is 护甲.

### 怎么更新到这一版

和平时一样：先更新 pro，再拷 lite / flash 的文件（步骤见 README 的「更新已安装的副本」）。更新后在 pro 目录里跑 `git describe --tags`，开头是 `v1.0.0` 就是这一版。
