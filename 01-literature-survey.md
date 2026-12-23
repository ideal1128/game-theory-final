# 博弈论 × 智能体：文献调研（v0.1）

> 课程：博弈论及应用 · 期末大作业
> 主题假设：博弈论在智能体设计 / 多智能体团队协作中的应用
> 检索日期：2026-12-14 ｜ 数据源：arXiv API、OpenAlex、Science、Nature、NeurIPS/ICML/AAAI/WWW/NAACL 官网
> 引用量为 OpenAlex 统计值（2026-12-14 查询），仅对逐条核验过的条目给出数字

---

## 0. 先给结论

1. **这个方向成立，而且是当前最活跃的交叉方向之一。** 2023 年之后，NeurIPS / ICML / ICLR / AAAI / WWW / NAACL 每年都有稳定产出，Science / Nature / Science Advances 也有里程碑系统论文。
2. **但只做"LLM 会不会玩博弈"的评测不够。** 课程参考要求（PPT 第 3 页）写的是"围绕（连续域）博弈的纳什均衡或广义纳什均衡的**计算**为主题"，评分里 **研究部分占 60%**，明确要求"数学描述、均衡定义、算法设计与理论分析（以定理和证明的形式）、数值算例和仿真结果曲线"。纯 benchmark 类工作很难撑起这 60%。
3. **最优解是"两条腿"：LLM 智能体 + 一个可以严格分析的博弈模型。** 最好这个模型是**连续行动**的（对齐参考要求），并且能证明一个**存在性/唯一性**定理。
4. **最贴合本课程的一篇模板论文**：[MAC-SPGG](https://arxiv.org/abs/2508.02076)（2025）。它把多 LLM 协作建模成**序贯公共品博弈**，重设计奖励使"努力贡献"成为**唯一子博弈完美纳什均衡（SPNE）**，给出存在唯一性证明，再做推理/数学/代码实验。理论 + 实验 + 代码三件套齐全，几乎是为这门课写的。

**推荐主攻方向：机制设计驱动的多 LLM 协作（连续行动公共品博弈的均衡分析与激励实验）。** 详见 `02-topic-proposals.md`。

---

## 1. 检索方法与筛选口径

**检索式（在 arXiv API 与 OpenAlex 上分别执行）**

- `game theory` × (`large language model` | `LLM agent` | `strategic reasoning` | `mechanism design`)
- `multi-agent reinforcement learning` × (`equilibrium` | `Nash` | `cooperation` | `social dilemma`)
- `public goods game` / `common-pool resource` × `LLM agent`
- `policy space response oracle` / `mean field game` / `Stackelberg security game`

**筛选标准（四条，按权重）**

| 标准 | 说明 |
|---|---|
| 发表处 | 顶会顶刊优先（NeurIPS/ICML/ICLR/AAAI/WWW/NAACL/AAMAS；Science/Nature/Sci. Adv.） |
| 影响力 | 引用量 + 是否被后续工作当基线 + 是否有官方代码 |
| 可分析性 | 是否给出形式化模型与定理（这条对你最重要） |
| 可复现性 | 是否开源环境/提示词/评测脚本 |

**一个必须说明的口径问题**：LLM × 博弈论 2023 年才爆发，2024–2025 的论文引用量普遍只有几十到几百，**不能拿引用量跟 QMIX 这种 2018 年的 2800+ 引用硬比**。所以下表的"影响力"我按"奠基性 / 当前主流基线 / 新兴热点"三档标注，引用量只作参考。

---

## 2. 领域地图：四条主线

这四条线不是并列的，而是一条**演进链**：

```
(A) 怎么"解"一个博弈            → 均衡计算：CFR / PSRO / 平均场
        ↓ 对手变成"会学习的智能体"
(B) 怎么"学"到均衡              → MARL：QMIX / MADDPG / league training
        ↓ 对手变成"会说话、会推理"的 LLM
(C) 怎么"用语言"博弈            → 策略推理、谈判、欺骗、结盟
        ↓ 发现 LLM 根本不理性
(D) 怎么"设计规则"让非理性主体合作 → 机制设计 / 激励 / 市场设计
```

- **主线 A｜均衡计算（算法底座）。** 从 CFR 到 PSRO 到平均场博弈，解决"策略空间巨大、均衡算不出来"。**这是你报告里"算法设计 + 理论分析"最容易取材的一段**，因为有成熟的收敛性与近似保证。
- **主线 B｜多智能体强化学习。** QMIX / MADDPG 解决"协作信用分配"和"非平稳性"；AlphaStar 的 league 训练把"种群博弈"工程化。**这一段提供"智能体设计"的工程语境。**
- **主线 C｜LLM 的策略推理。** GTBench 系统评测、K-R 做认知层级、Cicero 做真实谈判。**这一段是"前沿感"的来源，也是你选题的落点。**
- **主线 D｜机制设计与落地。** 从 Stackelberg 安全博弈（已在美国机场/海岸警卫队实际部署）到 LLM token 拍卖（WWW 2024 最佳论文），再到"智能体经济"（DeepMind 2025）。**这一段是你报告"工程应用背景（25%）"的最佳素材，也是创新点最密集的地方。**

---

## 3. 核心论文清单

### 3.1 T0 必读（7 篇，决定你的框架）

**① Human-level play in the game of Diplomacy by combining language models with strategic reasoning**
Meta FAIR（Bakhtin 等）｜*Science* 2022｜被引 903｜[链接](https://www.science.org/doi/10.1126/science.ade9097)
做了什么：Cicero = 语言模型（从对话推断意图、生成谈判话术）+ 规划 + 强化学习。在 40 场匿名线上 Diplomacy 联赛中进入前 10%（限参加过 1 局以上的玩家），72 小时发出 5277 条消息。
为什么重要：第一次证明"**语言沟通 + 博弈规划**"可以拼到人类水平。它把"cheap talk（空谈）"这个博弈论概念变成了可工程化的模块。
怎么用：调研部分"工程应用背景"的旗舰案例；也是你论证"沟通本身是博弈的一部分"的最好引子。

**② Grandmaster level in StarCraft II using multi-agent reinforcement learning**
DeepMind（Vinyals 等）｜*Nature* 2019｜被引 5891｜[链接](https://doi.org/10.1038/s41586-019-1724-z)
做了什么：league（联赛）式自博弈 + 优先虚构自博弈（PFSP），三个种族全部达到 Grandmaster，排名超过 99.8% 的活跃玩家。
为什么重要：把"**种群 / 联盟 / 最佳响应**"这套博弈论思想做成了工业级训练系统。它和 PSRO 是同一思想的两个刻度（一个在抽象博弈上，一个在 10^26 量级策略空间上）。
怎么用：说明"为什么不能用单智能体 RL 打多智能体"——非平稳性；引出 league / PSRO 这条线。

**③ A Unified Game-Theoretic Approach to Multiagent Reinforcement Learning（PSRO）**
Lanctot 等｜*NeurIPS* 2017
做了什么：把 MARL 统一成**元博弈（meta-game）**：维护一个策略池，每轮算一个最佳响应加进去，再在元博弈上求均衡。Double Oracle、Fictitious Play、CFR 都是它的特例。
为什么重要：现代"种群式博弈求解"的标准框架。近年的综述见 [PSRO: A Survey](https://doi.org/10.24963/ijcai.2024/880)（IJCAI 2024，被引 47）。
怎么用：如果你选方案 C，这就是算法骨架；如果选方案 A，它是"为什么要考虑对手策略分布"的理论来源。

**④ Mean Field Multi-Agent Reinforcement Learning**
Yang 等｜*ICML* 2018｜被引 983｜[arXiv](https://arxiv.org/abs/1802.05438)
做了什么：N 个智能体的两两交互是指数复杂度，用**平均场近似**把"个体 vs 每个对手"降成"个体 vs 群体平均"，复杂度降到线性；给出 MF-Q / MF-AC 的收敛性分析。
为什么重要：**这是通往"连续域"最自然的一座桥。** 平均场博弈（MFG）本身就是连续域博弈，N→∞ 时用分布代替离散对手集合。你的参考要求点名"连续域"，这条线能直接对上。
怎么用：报告里"大规模同质智能体的均衡近似"一节；也可以作为"离散 → 连续"的方法论过渡。

**⑤ GTBench: Uncovering the Strategic Reasoning Limitations of LLMs via Game-Theoretic Evaluations**
Duan 等｜*NeurIPS* 2024｜被引 264｜[arXiv](https://arxiv.org/abs/2402.12348)
做了什么：10 个博弈任务，按"完全/不完全信息 × 静态/动态 × 确定/概率"分类；做 LLM-vs-LLM 竞赛；刻画重复博弈中的均衡与 Pareto 效率。
关键结论（写报告可直接引用）：LLM 在**完全信息确定性**博弈上表现差，在**概率型**博弈上反而有竞争力；代码预训练明显有帮助；**CoT / ToT 并不总是有效**。
怎么用：研究现状的骨架；方案 B 的实验底座。

**⑥ Mechanism Design for Large Language Models**
Duetting 等｜*WWW* 2024 **最佳论文**｜被引 157｜[arXiv](https://arxiv.org/abs/2310.10826)
做了什么：把"广告创意生成"建模成 LLM 生成内容上的**逐 token 拍卖**，投标是一维的；证明两条激励性质（激励相容 + 个体理性）**等价于输出聚合函数的单调性条件**，于是在没有显式估值函数时也能设计出二价规则。
为什么重要：这是"LLM 输出可以成为机制设计对象"的开山之作，而且定理极其干净——单调性 ↔ 激励相容，是博弈论课上的经典技巧在 LLM 上的重现。
怎么用：**方案 A 的理论模板**。你的报告里"定理与证明"部分可以照这个套路写。

**⑦ Cooperate or Collapse: Emergence of Sustainable Cooperation in a Society of LLM Agents（GovSim）**
Piatti 等｜*NeurIPS* 2024｜被引 264｜[arXiv](https://arxiv.org/abs/2404.16698)
做了什么：公共资源治理仿真平台。一群 LLM 智能体要共同决定"取用多少资源"，取多了资源崩溃。
关键结论：除最强模型外都达不到可持续均衡，**最高存活率低于 54%**；**智能体之间的通信是达成合作的关键**；失败主因是"无法对行动的长期均衡影响提出并检验假设"；用"普遍化（Universalization）"道德推理能显著提升可持续性。
怎么用：方案 A 的实验环境（开源，含提示词和网页界面）；也是"LLM 不等于理性玩家"的最强证据。

### 3.2 T1 重要（8 篇，撑起细节与对比实验）

| # | 论文 | 出处 | 被引 | 一句话 | 用途 |
|---|---|---|---|---|---|
| 1 | [Everyone Contributes! Incentivizing Strategic Cooperation in Multi-LLM Systems via Sequential Public Goods Games](https://arxiv.org/abs/2508.02076) | arXiv 2025-08 | — | 重设计公共品奖励，使"努力贡献"成为**唯一 SPNE**；证明存在唯一性；多 LLM 实验媲美大模型 | **方案 A 核心**，直接照它的模型改 |
| 2 | [Welfare Diplomacy: Benchmarking Language Model Cooperation](https://arxiv.org/abs/2310.08901) | arXiv 2023 | 81 | 把零和 Diplomacy 改成"军事 vs 民生"的一般和博弈；SOTA 模型社会福利高但**可被利用** | 引出 exploitability 指标；"高福利 ≠ 稳健" |
| 3 | [Exploring Large Language Models for Communication Games: An Empirical Study on Werewolf](https://arxiv.org/abs/2309.04658) | EMNLP 2023 | 371 | 狼人杀：不完全信息 + 欺骗 + 结盟的通信博弈测试台 | 研究现状；通信博弈的代表 |
| 4 | [LLM as a Mastermind: A Survey of Strategic Reasoning with LLMs](https://arxiv.org/abs/2404.01230) | arXiv 2024 | 247 | 策略推理综述：范围、方法、评测指标 | 综述分类框架直接借用 |
| 5 | [Can Large Language Models Serve as Rational Players in Game Theory? A Systematic Analysis](https://doi.org/10.1609/aaai.v38i16.29751) | AAAI 2024 | 201 | 系统检验 LLM 是否满足博弈论的理性公理，结论是**普遍不满足** | 论证"为什么需要机制设计而不是假设理性" |
| 6 | [Strategic Reasoning with Language Models](https://arxiv.org/abs/2305.19165) | arXiv 2023 | 126 | few-shot CoT 让 LLM 做状态/价值/信念推理，可泛化到新博弈结构与隐藏信息 | 方法对比基线 |
| 7 | [K-Level Reasoning: Establishing Higher Order Beliefs in LLMs for Strategic Reasoning](https://arxiv.org/abs/2402.01521) | NAACL 2025 | 50 | 递归 level-k，形成"关于他人信念的信念"（高阶信念） | 把课程里的 level-k 模型接到 LLM 上 |
| 8 | [Code-Space Response Oracles: Generating Interpretable Multi-Agent Policies with LLMs](https://arxiv.org/abs/2603.10098) | AAMAS 2026 (ext.) | 5 | 用 LLM 替换 PSRO 里的 RL oracle，直接生成**可读代码策略**；zero-shot / 迭代改进 / AlphaEvolve 三种 oracle | **方案 C 核心**，最新且最"聪明"的桥 |

### 3.3 T2 经典与延伸（一行一条，写综述时的引用弹药）

- **Markov games**：Littman, *ICML* 1994 —— 把 MDP 推广到多智能体，是"随机博弈"的标准形式化起点。
- **Nash-Q**：Hu & Wellman, *JAIR* 2003 —— 第一个严格证明收敛到 Nash 均衡的多智能体 Q-learning；也是"收敛条件太强"的经典反面教材。
- **CFR**：Zinkevich 等, *NeurIPS* 2007 —— 反事实遗憾最小化，不完全信息博弈求解的地基。
- **Libratus / Pluribus**：Brown & Sandholm, *Science* 2018 / 2019 —— 单人无限注德州扑克击败职业选手；"抽象 + 子博弈再求解"的工程范式。
- **QMIX**：Rashid 等, *ICML* 2018，[arXiv](https://arxiv.org/abs/1803.11485)，被引 2838 —— 单调值分解，协作 MARL 至今的标准基线。
- **MADDPG**：Lowe 等, *NeurIPS* 2017 —— 集中训练/分散执行（CTDE），混合合作-竞争场景的基线。
- **Sequential Social Dilemmas**：Leibo 等, *AAMAS* 2017 —— 把"社会困境"变成可学习的序贯环境（Cleanup/Harvest），合作涌现研究的起点。
- **Inequity aversion**：Hughes 等, *NeurIPS* 2018 —— 给智能体加"不公平厌恶"内在奖励，显著提升长期合作存活率。
- **Overcooked（人-AI 协作）**：Carroll 等, *NeurIPS* 2019 —— "要不要学人类"的经典实验：纯自博弈的 AI 与人类配合很差。
- **KLR for zero-shot coordination**：Cui 等, *NeurIPS* 2021 —— level-k 推理解决 Hanabi 零样本协作，是"均衡选择"问题的漂亮解法。
- **Emergent social conventions and collective bias in LLM populations**：Ashery 等, *Science Advances* 2025｜[链接](https://www.science.org/doi/10.1126/sciadv.adu9368) —— LLM 群体通过纯交互自发形成命名约定，并出现**临界点（tipping point）**；推翻约定所需少数派比例从 2% 到 67% 不等，取决于模型。**这是"多智能体团队协作 + 均衡选择"最高影响力的实证论文，强烈建议读。**
- **Virtual Agent Economies**：Tomasev 等（DeepMind）, arXiv 2025｜[arXiv](https://arxiv.org/abs/2509.10147) —— "沙盒经济"框架：涌现 vs 设计、可渗透 vs 不可渗透；拍卖机制做资源分配、任务经济做集体目标。
- **Game Theory Meets LLMs: A Systematic Survey**：*IJCAI* 2025｜[arXiv](https://arxiv.org/abs/2502.09053) —— 四象限分类（用博弈论改进 LLM / 用 LLM 解博弈 / 建模 LLM 竞争格局 / 社会影响），可作为你报告的综述骨架。

---

## 4. 我的四个判断（可以直接写进报告的"选题依据"）

1. **"评测类"论文撑不起 60% 的研究分。** GTBench 这类工作的贡献是"发现能力缺陷"，数学上只有均衡与可利用度的定义，没有算法设计和定理。要拿高分必须往"建模 + 定理 + 仿真"走。
2. **连续域是课程偏好，不是障碍。** 平均场博弈（MFG）、连续行动公共品博弈、连续域 Stackelberg 都能直接满足"连续域纳什均衡"的表述，而且比离散矩阵博弈更有内容可写。
3. **机制设计是最容易做出"定理 + 实验"闭环的切口。** 因为机制设计天然带"激励相容 / 个体理性 / 均衡唯一性"这类可证命题，而 LLM 又天然是"非理性玩家"，两边一撞就是创新点。
4. **代码和复现是 15% 附录分的白送分。** GovSim、GTBench、Welfare Diplomacy 都开源；把环境跑通、改一个机制、画三条曲线，工作量分和创新分同时拿到。

---

## 5. 覆盖盲区（诚实说明，建议下一步补）

- **经济学一侧的经典机制设计**（Myerson 最优拍卖、VCG、显示原理）本次没有系统检索，但写"定理与证明"时几乎必然要用，需要补 2–3 篇教材级文献（如 Myerson 1981、Mas-Colell 教材相关章节）。
- **安全博弈（Stackelberg Security Games）** 只有二手综述，Tambe 团队的部署细节（LAX 机场、海岸警卫队）需要补原始论文。
- **中文文献（CNKI）** 未检索：国内做"多智能体博弈 + 大模型"的组不少，答辩时老师可能会问，建议补 2–3 篇《自动化学报》/《计算机学报》综述。
- **连续域部分**只覆盖了平均场，Lasry–Lions 的 MFG 原始文献与"连续时间"版本还没进清单。

---

*下一步：见 `02-topic-proposals.md`（三个可执行选题 + 六周计划 + 报告结构）。*
