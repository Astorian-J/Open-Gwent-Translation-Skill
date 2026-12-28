# 昆特牌翻译 Skill

**[English](README.md)** | **[中文](README.zh-CN.md)** | [Polski](README.pl.md) | [Русский](README.ru.md)

> 面向《昆特牌：巫师之昆特牌》内容的英中双向翻译工具——官方卡牌术语、社区卡组名、玩家黑话，以及地道的 Bilibili 玩家口吻。兼容任何 AI agent 或人工译者。
>
> **非官方粉丝作品——与 CD PROJEKT RED 无隶属、未经其认可。** 卡牌能力文本在构建时从公开 api.gwent.one 拉取，不入库；完整版权/许可边界见 [NOTICE](NOTICE)。

机翻昆特内容会在几个固定地方翻车：官方卡牌名被直译、社区卡组绰号变不知所云、英文黑话（on steroids / sweet spot）翻出来看不懂、整篇生硬。本工具用三层流水线解决：硬层锁定卡牌数据、软层引导修辞、检测层兜底漏译残留。

## 特性

- **双向 + 方向感知** —— EN→CN 用 Bilibili 玩家社区口吻（短句、主动语态）；CN→EN 译成自然英文并保留社区术语，也不会把译文里的英文卡名误判为"未翻译残留"。方向是每条流水线命令的必填参数（`--direction encn` / `cnen`），翻译包、术语锁和门禁都跟着它走；脚本不会从文本猜方向。
- **1381 张卡逐字锁定** —— 每张卡的官方中英文名、类别、属性（稀有度/阵营）、效果文本从 CDPR 官方数据加载并逐字强制，卡牌信息绝不"再翻译"。卡牌数据在安装时拉取（运行 `install.sh` 或 `scripts/build_effect_reference.py --fetch`），不入库——见 NOTICE。
- **57 个社区卡组名 + 197 条比赛术语/黑话** —— 中文玩家真正在用的绰号（大金北、孽鬼跳松、赤诚骑士北、状态帝国……），不是直译。
- **拦住没翻的译文** —— `finish` 拒收还算不上翻译的输出：中→英译文里留着中文、英→中译文仍以英文为主（按占比判断，已知漏洞见 [AGENTS.md](AGENTS.md)）、或与原文一字不差。完整门禁和精简版门禁都查。
- **黑话/行话注入** —— 源文里的英文黑话（op、brick、tutor、mulligan、on steroids、sweet spot……）会被检测并预注入意向译法，不再翻成看不懂的东西。
- **修辞与语气保留** —— 比喻、夸张、反讽按*意图*翻译，而非逐字。"loud design"不会变成"太大声"。翻译包还会提醒译者先通读全文再动笔、把指代理清、按目标语言读者的读感来写。
- **三层防御** —— 硬层逐字强制卡牌数据；软层引导修辞与风格；检测层在最后兜底捕捉残留和漏译。
- **Agent 无关** —— 除三个卡牌数据构建脚本外，每个脚本都带 `--json` 和统一信封 `{success, exit_code, data, errors}`（`translate.py run` 不带；`auto_pipeline.py pre` 只输出信封，没有这个开关）。兼容 Claude Code、OpenClaw、Hermes 或任意 agent。Python 3.10+ 标准库，零依赖。

## 翻译前后对比

| 源文 | 机翻 | 本工具 |
|---|---|---|
| This build's sweet spot is at 8 provisions — loud design, on steroids. | 这个构建在8人口有甜点位置——大声的设计，在类固醇上。 | 这套的**甜点位**就在 8 人口——**存在感太强**，简直**打了鸡血**。 |
| Devotion Knights is the meta pick, but it bricks without a tutor. | 奉献骑士是元选择，但没有家庭教师它会变砖。 | **赤诚骑士北**是版本答案，没**检索**就会**卡手**。 |

## 工作原理

两段式确定性流水线——`translate.py`——把所有自动化步骤包在唯一的 LLM 翻译步骤前后，让预处理和最终门禁都无法跳过：

| 步骤 | 做什么 | 由谁跑 |
|---|---|---|
| 1. Prepare（备料） | 加载 references、锁定卡牌术语、注入官方效果 + 黑话提示、提取格式骨架 → 生成并打印翻译包 | `translate.py prepare`（确定性） |
| 2. 翻译 | 你（或你的 agent）按翻译包里的锁定术语表翻译 | 唯一的 LLM 步骤 |
| 3. Finish（定稿门禁） | 硬门禁：残留 / 没翻的译文 / 术语权威 / Phase C / 完整性全部复核；BLOCKED = 不可定稿 | `translate.py finish`（确定性） |

`auto_pipeline.py`、`phase_c_check.py`、`term_enforcer.py`、`completeness_guard.py` 现在是 `translate.py` 的**内部步骤**——不要手动单独跑。

**方向靠明说，不靠猜。** 流水线里的每条命令都带 `--direction`：`encn` 是英→中，`cnen` 是中→英。不带就按参数错误退出（退出码 2，没有 JSON 信封）。`finish` 也会拒收为另一个方向备的翻译包，所以两条命令要传同一个值。

卡牌数据是**锁定而非建议**：源文里出现的卡牌名或官方效果，译文必须用官方中文形式。新社区术语需经审核缓冲区（`pending_terms.md`）才能正式采纳。缓冲区是本地用户数据，安装或更新 skill 不会重置它。

## 三个层级：Pro / Lite / Flash

skill 以三个层级发布，由 `install.sh` 一起安装。

对于**短聊天内容**——群消息、Discord / QQ / Kook 评论、单句翻译——完整流水线就太重了。**精简版** skill（`gwent-translation-lite`）用聊天级形态跑同一条流水线：**两条命令夹一次翻译**。

1. **`prepare --lite`** —— 存源文并生成聊天级 pack（术语锁表 + 歧义/俚语引导，文章级章节全部裁掉）。`prepare` 把翻译包（含锁表）直接打印到命令输出里。
2. **翻译** —— 同样的 Bilibili 玩家 / 原生玩家口吻，官方卡牌和术语译法。先读完整个消息，按目标语言读者的读感来写。
3. **`finish --lite`** —— 存译文并跑门禁：只核对术语 / 残留 / 没翻的译文 / 译名权威。术语类违规带官方译法；`untranslated` 违规的意思是：重新翻译。

源文明显没有专有名词（如 "gg wp"）时可跳过 prepare，直接 `finish --lite`。两条命令和完整流水线一样必须带 `--direction`。精简版复用主 skill 的 `scripts/` 和 `references/`（零数据重复），因此在 Claude Code、opencode 等任意 agent 上都能用。

| 内容 | Skill |
|---------|-------|
| 长文章（meta 报告、BC 提案、卡牌分析） | `gwent-translation-pro`（完整流水线） |
| 聊天消息、评论、单句 | `gwent-translation-lite`（聊天级门禁） |
| 直播聊天抢速度，单轮回复含轮内自查，无机器门禁 | `gwent-translation-flash`（方向看你的要求或句子的行文，回复只用目标语言；表优先，命中硬触发必查全库） |

**极速版**没有自己的门禁：模型按规则翻译，并在同一轮里自查草稿。方向以你的要求为准（"翻成英文"）；没说时看句子的行文语言，不看卡名。回复只用目标语言，哪怕你是用中文下的指令。速查表里没有的卡名、卡组名、术语、黑话，先查全库（`lookup.py`）再用：中→英时查（源文里本来就是英文写法的名字照抄），英→中命中硬触发才查。这道自查靠模型自觉，不是机器门禁：译文要紧时用精简版或完整版。

三个层级由 `install.sh` 一起安装。精简版 agent 接口：[`lite/AGENTS.md`](lite/AGENTS.md)。

## 关于 token 消耗

本 skill 会注入锁定术语表、官方卡牌效果、黑话提示来保证准确。一次完整流程（prepare → 翻译 → finish）大约消耗 **3-6 万 tokens**，视文章长度而定——约为裸翻译的 **3 倍**（中等 BC 文章实测约 31K；术语表本身约 6K，大头是文章+参考文档）。因为流水线大部分是机械操作（术语锁定、残留检测、格式检查），用**便宜或免费模型**（Claude Haiku/Sonnet、GPT-4o-mini、DeepSeek 等）或任何带免费额度的 agent 就能跑得很好，不需要最贵的模型。

*token 数值基于真实 BC 文章的 pre 阶段注入实测；实际消耗随文章长度变化。*

## 快速安装

```bash
curl -fsSL https://raw.githubusercontent.com/Astorian-J/Open-Gwent-Translation-Skill/main/install.sh | bash
```

或手动克隆——**之后必须跑 `install.sh`**。卡牌数据库（`card_names_4lang.json`、`effect_text.json`）是 CDPR 版权数据、**不入库**，要由 `install.sh` 在本地构建。不跑的话 skill 无法锁定卡牌名：

```bash
git clone --depth 1 https://github.com/Astorian-J/Open-Gwent-Translation-Skill.git
cd Open-Gwent-Translation-Skill
bash install.sh
```

需要 Python 3.10+。无第三方依赖。

## 更新已安装的副本

只 `git pull` 不够：它只更新**完整版（pro）**。精简版和极速版是 `lite/*.md`、`flash/*.md` 的实体拷贝，而极速版的规则依赖当前的 `lookup.py`，所以必须先更新 pro。

最省事的做法是重跑 `install.sh`（和上面同一条命令）：它会快进已有的 pro 克隆、重建卡牌数据、刷新 lite / flash 拷贝。你的 `pending_terms.md` 审核缓冲区会保留。重跑前先看下面关于备份的说明。

手动更新：

```bash
cd ~/.claude/skills/gwent-translation-pro     # 或你当时用的 INSTALL_DIR
git pull --ff-only                            # 1. 先更新 pro：脚本、文档、lookup.py
mkdir -p ../gwent-translation-lite ../gwent-translation-flash
cp lite/*.md ../gwent-translation-lite/       # 2. 再更新 lite
cp flash/*.md ../gwent-translation-flash/     # 3. 最后更新 flash
```

这几步不重建卡牌数据。游戏出新补丁加了卡之后，重跑 `install.sh`，或者跑 `python3 scripts/build_card_names_reference.py` 和 `python3 scripts/build_effect_reference.py`（它们读本地卡牌库；要改从 api.gwent.one 下载就加 `--fetch`）。

快进失败时（或者目录不是 git 克隆时），`install.sh` 会删掉 pro 目录、从 GitHub 重新克隆，只带走 `pending_terms.md` 和 `pending_terms.auto.md`；有其他本地改动的话先备份。备份放在 skills 目录之外，或者至少别用 `gwent-translation-` 开头的名字：每次运行 `install.sh` 都会删掉同级目录里以它开头、又不属于这三个档位的目录。

## 最近更新

当前版本：**v1.0.8**（2026-12-28）。相比 v1.0.7：中→英建锁时，一个名字只出现在更长的名字里面，不再被当成单独提到——「狮鹫学派猎魔人」不再多锁一张「猫学派猎魔人」，旧卡名「雷吉斯的鸣镝动怒」不再多锁「鸣镝动怒」（那是另一张卡），写错一个字的卡名（「尖瞟女海妖」）不再多锁它里面的「小女海妖」和「女海妖」，正确的英文译文不会再因为缺它而被拦。全是汉字的 7 个字以上的卡名写错一个字现在也找得到。v1.0.7 让 `Melitele deck` 和 `Temple deck` 成了两套不同的卡组。`Melitele deck` 是「女神北」（也叫「女神北方」），以单位「梅里泰莉」为核心；`Temple deck` 是「神庙北」，以神器「梅里泰莉神庙」为核心。黑话表原来把它们并成一行（都译「神庙北」），门禁因此把 `Melitele deck` 的正确译名「女神北」拦下，`Temple deck` 则根本不认识。易混卡名在原文里写成小写也认了（`melitele is so strong`）：和大写卡名一样锁，官方中文名必须写对，写成另一张卡报 `wrong card`（以前这两种都能通过）。只对 15 个游戏专名和用它们起名的卡、卡组生效；普通词的小写（`scout`、`siege`）照旧当普通词。更新 pro 之后要把 lite 和 flash 的文件也拷过去。v1.0.6 把名字互相包含的两张卡分开：`Melitele` 是单位「梅里泰莉」，`Temple of Melitele` 是神器「梅里泰莉神庙」，是两张不同的卡。pro 和 lite 的翻译包多一节「易混卡名」，flash 的速查表也加了同样的一节。门禁多一类提示 `wrong card`（写错卡），中→英、英→中都查。更新后多一条要求：中→英原文只写「梅里泰莉神庙」不带版本时，英文要写版本的英文全名。v1.0.5 把词表里两个会被门禁拦的写法改成能过的（`thin` 写「抽滤 / 压缩」，`cost/fee (SY Tribute)` 写「献金」），门禁少报了照抄的官方效果文字和「抽滤牌组」。v1.0.4 让门禁开始检查留下来的冒号的写法（汉字后面的半角冒号；英文译文里的全角冒号只有完整模式查）；v1.0.3 修了一处误拦：门禁不再把官方卡名「巨人力量腰带」里的「力量」当成禁用词；v1.0.2 给破折号和冒号的规则加了例外；v1.0.1 修了一处让回归测试在 Python 3.10 和 3.11 上跑不起来的语法错误。v1.0.0（第一个打版本号的版本）的要点：

- `prepare` 直接打印翻译包；翻译包新增「Context & Expression」一节：先通读全文，同一事物全文用同一个说法。
- 门禁的两个方向都少了一批误拦（复数卡名、`no-unit`、现起的卡组说法、卡组名里的阵营缩写、中→英的迪迦类卡组名）。
- 新会报的两类：译文里没翻的卡牌和阵营缩写（`GN`、`NR`、`SK` 等），和与词表不一致的短卡组俗称。
- 删了 `--date` / `--type` 两个参数和几个用不到的脚本——带它们的旧命令会报错；命令统一写 `python3`。

每个版本的更新说明见 [RELEASE_NOTES.md](RELEASE_NOTES.md) 和 [GitHub Releases](https://github.com/Astorian-J/Open-Gwent-Translation-Skill/releases)；每处改动的细节在 [references/changelog.md](references/changelog.md)。
想知道装的是哪个版本：在 pro 目录里跑 `git describe --tags`。输出正好是 `v1.0.8` 就是这一版；后面带着 `-数字-g哈希`（例如 `v1.0.8-3-g1a2b3c4`）说明比这一版又多了几个提交。

## 用法

```bash
# 方向是必填参数：encn = 英→中，cnen = 中→英
# 1. Prepare — 生成翻译包（锁定术语、官方效果、风格规则）
python3 scripts/translate.py prepare source.md --direction encn

# 2. 按生成的 source.pack.md 翻译（唯一的 LLM 步骤），存成 translated.txt

# 3. Finish — 硬门禁；不 PASS 就不算定稿
python3 scripts/translate.py finish translated.txt --source source.md --direction encn

# 已有译文重新过门禁：prepare + finish 一次跑完
python3 scripts/translate.py run source.md --translated translated.txt --direction encn
```

中→英时两条命令都传 `--direction cnen`。不带 `--direction` 的命令以退出码 2 结束，不输出 JSON 信封。`prepare` 或 `finish` 加 `--json` 获取机器可读输出（`run` 没有 `--json`）。完整 agent 接口见 [AGENTS.md](AGENTS.md)。

## 文件结构

```
gwent-translation-pro/
├── SKILL.md                 # Claude Code 工作流 + 约束
├── AGENTS.md                # Agent 无关接口（命令/JSON/退出码）
├── install.sh               # 一行安装器
├── RELEASE_NOTES.md         # 每个版本改了什么（写给使用者看）
├── references/              # 24 个 reference / 数据文件
│   ├── card_overrides.md       # 卡牌别名/修正（人工维护，committed）
│   ├── card_names_4lang.json   # 卡牌名 EN<->CN（构建期生成，gitignored）
│   ├── card_meta.json          # 卡牌类型/领袖元数据（committed）
│   ├── terminology_map.md       # EN->CN 术语
│   ├── reverse_terminology_map.md  # CN->EN 术语
│   ├── keywords_map.md          # 关键词翻译
│   ├── category_map.md          # 卡牌类别（遗物、构造体……）
│   ├── card_attributes_map.md   # 稀有度 + 阵营名/缩写
│   ├── competitive_terms.md     # 57 个卡组名 + 197 条比赛术语/黑话
│   ├── slang_map.md             # 黑话/行话提示（op、brick、tutor……）
│   ├── effect_text.json         # 官方效果文本（构建期生成，由 build_effect_reference.py 拉取；见 NOTICE）
│   ├── cn_fuzzy_fixes.md        # 中文错字/缩写修正
│   ├── correction_guide.md      # 翻译规则
│   ├── common_pitfalls.md       # 常见错误
│   ├── style_reference.md       # 风格 + 修辞指南
│   ├── style_fingerprint.md     # 作者风格标记
│   ├── ambiguous_names.md       # 歧义消解（63 组，机器对卡库逐字核验）
│   ├── version_map.md           # 版本特定术语
│   ├── phase_c_checklist.md     # 自检规则
│   ├── translation_workflow.md  # 流程详解（可选背景）
│   ├── term_decisions.md        # 术语裁决记录（改词表先补裁决）
│   ├── pending_terms.md         # 待审核术语（运行时数据，不入库）
│   ├── pending_terms.template.md # 模板（入库）；安装时由它初始化缓冲区
│   └── changelog.md             # 更新历史
├── scripts/                 # 15 个脚本 + 共享核心
│   ├── translate.py             # 主入口：prepare→翻译→finish 流水线
│   ├── auto_pipeline.py         # 译前处理（translate.py 的内部步骤）
│   ├── check_translation.py     # 残留 + 没翻的译文 + 黑话 + 结构检查
│   ├── completeness_guard.py    # 最终门禁
│   ├── phase_c_check.py         # 自检
│   ├── term_enforcer.py         # 卡牌数据校验
│   ├── context_lock.py          # 上下文/缩写锁定
│   ├── effect_verifier.py       # 官方效果文本检查
│   ├── build_effect_reference.py      # 构建 effect_text.json（fetch-at-build：在线/离线）
│   ├── build_card_names_reference.py  # 构建 card_names_4lang.json（--check：补丁 diff 模式）
│   ├── build_card_meta.py       # 构建 card_meta.json（可复现，字节级一致）
│   ├── lookup.py                # 术语/卡牌查询（词表 + 1381 卡全库）
│   ├── learn.py                 # 学习新术语
│   ├── health_check.py          # 完整性检查（129 PASS）
│   ├── test_rebuild.py          # 行为回归套件（77 用例）
│   └── _shared.py               # 共享逻辑（TermAuthority、run_utf8）
├── lite/                    # 精简版 skill（聊天翻译）
│   ├── SKILL.md                 # 精简版 skill 工作流（聊天翻译）
│   └── AGENTS.md                # Agent 无关接口
└── flash/                   # 极速版 skill（直播聊天，单轮直翻 + 轮内自查）
    └── SKILL.md                 # 极速版 skill 工作流
```

## 术语示例

小部分样例——完整数据在 `references/`。

**卡组名**（社区公认）：

| 英文 | 中文 |
|---|---|
| Devotion Knights | 赤诚骑士北 |
| GN Movement | 孽鬼跳松 |
| Aristocrats | 状态帝国 |
| Lined Pockets Crimes | 罪行迪迦 |
| Blaze of Glory Eist Warriors | 荣耀圣焰征战 |

**阵营别名**：Northern Realms→北、Skellige→岛、Monsters→怪、Nilfgaard→帝、Scoia'tael→松、Syndicate→迪迦。

## Claude Code 用户

安装到 `~/.claude/skills/gwent-translation-pro/` 并重启 Claude Code。触发方式：`/gwent-translation-pro`、"昆特牌翻译"、"Gwent translation"、"meta report translation"、"平衡委员会"。已安装的副本怎么更新，见[更新已安装的副本](#更新已安装的副本)。

`install.sh` 会**一起安装三个层级**：主 skill（`gwent-translation-pro`）、`gwent-translation-lite` 和 `gwent-translation-flash`。精简版在聊天/短内容翻译时触发——比如"昆特聊天翻译"、"Gwent chat translation"（"翻一下这句"这类说法）；极速版在直播聊天抢速度时触发——比如"昆特秒翻"、"gwent flash translate"。

## 贡献

1. Fork 仓库
2. 在 `references/` 增改术语
3. 新社区术语必须先经 `pending_terms.md`
4. 提交前跑 `python3 scripts/health_check.py`
5. 发起 pull request

## 许可证

见 [LICENSE](LICENSE)。
