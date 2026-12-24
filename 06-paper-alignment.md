# 06 与原文对齐（R0）：待核项关闭、框架不一致、复现口径

> 原文：《Everyone Contributes! Incentivizing Strategic Cooperation in Multi-LLM Systems via Sequential Public Goods Games》，arXiv:2508.02076v1（2025-08-04），AAMAS 2026，DOI 10.65109/sjpo2377。
> 全文（HTML 转文本）已存 `refs/paper.txt`，原页 `refs/paper.html`。
>
> **2026-12-24 补记**：官方代码仓库已在 GitHub 公开——`https://github.com/YunhaoLiang/MAC-SPGG`（第一作者账号，MIT，2026-01-07 创建、2026-01-27 最后推送），含 3.0 MB 推理 checkpoint（Llama3.1-8B / SmolLM2-1.7B / Qwen3-8B 三个策略网络）、GSM8K 的 API 与本地两套评测脚本、评估器训练脚本与附录 PDF。arXiv v1（2025-08）正文与页面**当时没有**该链接；我们 2026-08 与 2026-12 的检索只覆盖 arXiv 页面与全文，未做 GitHub 仓库检索，因此**未使用其代码**，本文件的全部对齐结论仍以 arXiv v1 为准。

## 1. 04 里 8 条待核项，逐条关闭

| # | 待核问题 | 答案（原文位置） |
|---|---|---|
| 1 | Thm 1 的 $\gamma$ 下界分母是 $c_{\min}/B$ 还是 $2c_{\min}/B$？ | **$c_{\min}/B(q)$**。Thm 1 与附录 B 都写作 $\gamma>\max_k\frac{\ell_k'(c_{\max})B(q)-\rho/n}{c_{\min}/B(q)}$。没有因子 2 |
| 2 | 附录 B 是否假定 $g_i$ 正下界？ | **没有 $g_i$**。附录 B 的证明根本不含"转移弹性"：它把每个智能体的奖励写成 $\gamma\cdot\frac{c_{i-1}}{B}c_i$，直接对**自己**的 $c_i$ 求导，$\partial C/\partial c_i$ 从来不出现 |
| 3 | $c_i^*$ 是否就是 $(c_{\max},\dots,c_{\max})$？ | **是**。唯一性证明用倒推归纳得 $\mathbf c^*=(c_{\max},\dots,c_{\max})$，每个 $c_i^*>0$ |
| 4 | Theorem 2 是什么？ | **比较静态**：总福利随 $\gamma$、$\rho$ 递增，随阈值 $B$ 递减（"只要均衡中所有智能体非负贡献"） |
| 5 | Assumption 1 是否要求 $c_{\max}\ge B(q)$？ | **要求**。Assumption 1 写明 $c_{\max}$ 可超过阈值，"$c_{\max}\ge B(q)$" |
| 6 | $P$ 下界是否真的含 $\gamma,\rho$？ | **是**，且是充分而非必要条件：$P>(\max_i\ell_i'(c_{\max})+\gamma\frac{c_{\max}}{B}+\frac{\rho}{n})(c_{\max}-c_{\min})$。这是中值定理给出的保守界（见第 3 节） |
| 7 | 附录 C 参数采样与 Pareto 邻近性怎么做？ | 附录 C 做数值 SPNE 轨迹实验，扫 $\gamma,\rho,B$ 三组参数并做 Pareto 邻近度评估，用于验证 Thm 2 的单调性，不做 LLM 实验 |
| 8 | 附录 D.3 里 PO/FO 在提示词层怎么实现？ | **没有提示词层实现**。原文的 PO/FO 是"可见历史集合"的不同（$h_i^{PO}=\{\tau_{i-1}\}$ vs $h_i^{FO}=\{\tau_1..\tau_{i-1}\}$），策略由 PPO 学的 meta-policy 选配置参数，**不是**把奖励规则写进 prompt。这一点决定了我们的"零训练"必然偏离原文 |

## 2. 三处框架不一致（必须在报告里点明）

### I1 定义 1 与附录 B 的奖励不是同一个函数

- **定义 1**：$R_i=-\ell_i(\tau_i)+\gamma\cdot\frac{c_i}{B(q)}\cdot c_i+\frac{\rho}{n}C(\vec\tau)-P\mathbf 1(C<B)$，其中 $C=c_n$（式 2）。
- **附录 B 证明**：$R_n=-\ell_n(c_n)+\gamma\cdot\frac{c_{n-1}}{B(q)}c_n+\frac{\rho}{n}(S_{n-1}+c_n)-P\mathbf 1(c_n<B)$，
  即协同项是"**前一位的质量 × 自己的贡献**"，集体项是"**全体贡献之和 $S_n$ 的 $1/n$**"。

两者不等价，后果是实质性的：

1. 定义 1 里 $C=c_n$，对 $i<n$ 有 $\partial C/\partial c_i=0$——**非末位智能体从集体项拿不到任何边际激励**；附录 B 的 $S_n$ 形式每人都有 $+\rho/n$ 的边际。
2. 定义 1 的协同项对 $c_i$ 是二次的（凸）；附录 B 是线性的（凹，因为 $-\ell$ 严格凹）。所以"$c_i^2$ 让收益凸、把最优解顶到端点"这套叙事**并不是证明里用的机制**；证明靠的是"$R_i$ 在 $[c_{\min},c_{\max}]$ 上严格递增 + 罚金排除低区"。
3. 在定义 1 下，非末位智能体的最优反应由 $\gamma\cdot 2c_i/B$ 单独对抗 $\ell_i'(c_i)$，不需要 $\rho/n$ 参与；此时 $\gamma$ 的阈值应近似 $\gamma>\frac{B\,\ell_i'(c_{\max})}{2c_{\min}}$，与原文给出的 $\frac{(\ell'B-\rho/n)B}{c_{\min}}$ 不是同一个量。

**处理方式**：报告里我们的模型明确采用"定义 1 的写法（$c_i^2/B$、$C=c_n$）+ 显式转移弹性 $g_i$"，并把附录 B 的证明作为**另一套（线性协同项、$S_n$ 分红）**单独陈述。两套不能混写，否则一算就自相矛盾。

### I2 $\gamma$ 界：印出的条件比证明需要的弱，$B<1$ 时不足

Thm 1 印的是 $\gamma>\frac{\ell_k'(\cmax)B-\rho/n}{\cmin/B}=\frac{B}{\cmin}(\ell_k'(\cmax)B-\frac{\rho}{n})$；
而附录 B 第 2 步需要的是 $\gamma\frac{\cmin}{B}>\ell_k'(\cmax)-\frac{\rho}{n}$，即
$\gamma>\frac{B}{\cmin}(\ell_k'(\cmax)-\frac{\rho}{n})$。两者差一个 $B$ 因子：$B<1$ 时 Thm 1 的界**更小**，
恰好不足以推出它要用的严格递增；$B>1$ 时更保守。原文实验取 $B=0.85$，落在"更弱"一侧。
数值反例：$\ell'(c)=c$（故 $\ell'(\cmax)=1$）、$\rho/n=0.5$、$B=0.85$、$\cmin=0.1$。
Thm 1 界为 $(0.85-0.5)/(0.1/0.85)\approx2.975$；取 $\gamma=3.0$ 满足它，
但 $f'(c)\ge-1+3.0\cdot0.1/0.85+0.5\approx-0.147<0$，$f$ 不单调。
真正需要的界是 $4.25$（附录 B 的形式）。修正后的完整陈述与证明（含结论：任意 $P\ge0$ 下唯一 SPNE 为满贡献）见 `03-theorems.tex` §1.1 的"修正版 Theorem 1"。

### I3 $\rho$ 与 $\rho_n$ 混用

正文写 $\rho/n\cdot C$，附录 B 又出现 $\rho_n S_n$、导数 $+\rho_n$，第 3 步写"$\rho_n>n\max_i\ell_i'(c_{\max})$"。若 $\rho_n\equiv\rho/n$，则该条件应为 $\rho_n>\max_i\ell'$（即 $\rho>n\max\ell'$，与 Thm 1 一致）；原文第 3 步多了一个 $n$。按 Thm 1 的写法理解即可。

## 3. 在原文框架内可以严格收紧的两条（我们的增量）

设历史给定，$c_{i-1}\ge c_{\min}$ 与 $c_i$ 无关，且 $\ell_i'$ 在 $[c_{\min},c_{\max}]$ 上递增。对附录 B 的 $f(c)=R_i^{+}(c)$ 有

$$f'(c)=-\ell_i'(c)+\gamma\frac{c_{i-1}}{B}+\frac{\rho}{n}\ \ge\ -\ell_i'(c_{\max})+\gamma\frac{c_{\min}}{B}+\frac{\rho}{n}.$$

正确的 $\gamma$ 条件是
$$\gamma>\gamma_{\rm need}:=\frac{B}{\cmin}\Big(\max_i\ell_i'(\cmax)-\frac{\rho}{n}\Big),$$
它正是让右端 $>0$ 的条件（见 I2：Thm 1 印出的界比它弱一个 $B$ 因子，$B=0.85$ 时不足）。在此条件下 **$f$ 在整个 $[c_{\min},c_{\max}]$ 上严格递增**，不只是在他们划分的 $\mathcal A^{+}$ 上。既然是全局递增：

$$\max_{c<B}f(c)<f(c_{\max})=\max_{c\ge B}f(c)\ \Longrightarrow\ \text{低区无需罚金也已被严格支配}.$$

所以：

- **命题 A（罚金冗余性）**：在 $\gamma>\gamma_{\rm need}$ 下，唯一 SPNE $\mathbf c^*=(c_{\max},\dots,c_{\max})$ 与 $P$ 无关；Thm 1 的 $P$ 下界是多余的。
- **命题 A'（补上 I2 的缺口）**：若只沿用 Thm 1 印出的较弱条件，当 $B<1$ 时不足以单独推出唯一 SPNE，需要 $P$ 或更强的 $\gamma$ 补足；原文把两者并列给出，实际起作用的是 $P$ 下界 + 局部递增的组合，不是"$\gamma$ 条件单独致胜"。
- **命题 B（固定历史/续局的端点比较罚金下界）**：若只要求"低区被严格支配"这一区域端点比较（固定历史与续局），所需罚金下界是
  $$\hat P=\max\Big\{0,\ \max_{c\in[c_{\min},B)}f(c)-\max_{c\in[B,c_{\max}]}f(c)\Big\},$$
  在 $f$ 递增时 $\hat P=0$；只有当 $\gamma$ 落在"局部递增但非全局"的区域，$\hat P>0$ 才真正起作用。它不能单独推出一般 $P>0$ 全博弈唯一 SPNE，需要另给充分条件。

这两条只用到原文自己的 Assumptions 1–2 与修正后的 $\gamma$ 条件，不引入新假设；命题 B 是固定历史/续局的端点比较下界，不是全博弈充要。

## 4. 原文实验口径（复现要对照的靶子）

| 项 | 原文设置 |
|---|---|
| 模型 | Qwen3-8B、SmolLM2-1.7B、LLaMA3.1-8B，8-bit；评估器 Qwen2.5-7B-Instruct（QLoRA 微调，冻结） |
| $n$ | 3，串行 |
| 任务 | HumanEval（单测）、MMLU（准确率）、GSM8K（准确率）、SummEval（评估器打分 0–1） |
| 超参 | $\rho=1.8,\ \gamma=1.5,\ B=0.85,\ P=1.5$（附录 D.3，CNN/DailyMail 训练） |
| 基线 | zero-shot CoT、few-shot CoT、多数投票、多智能体辩论、CAMEL、ECON |
| 主结果 | Table 1：MAC-SPGG（PO/FO）在四任务上优于多数基线；小模型组合接近大模型 |
| 顺序效应 | Table 2：PO 下 LLaMA→Smol→Qwen 的 MMLU 最高 78%；Smol→LLaMA→Qwen 的 GSM8K 最高 95% |
| 机制消融 | Table 3：GSM8K 上 SPGG 开/关 = 93/79（PO）、96/77（FO）；MMLU 78/72、72/71 |
| 效率 | 图 3：PO 的 token 消耗最低 |

**复现分级**：主结果依赖 PPO 训练的 meta-policy（每个 agent 一个 actor-critic，512 经验缓冲），课程环境不可复现。可复现的是**推理期 + 提示词层**的"机制开/关"对照（Table 3 的 SPGG 行），以及顺序效应、效率结论。

## 5. R2 的执行口径

在 GSM8K 上做"机制开/关 + PO/FO"对照，模型用 `deepseek-v4-1-flash-economy`×3（对应原文 Qwen×3 消融），超参照抄 $\gamma=1.5,\rho=1.8,B=0.85,P=1.5$，$c_i\in\{0.1,1.0\}$（准确率型任务的必然二值化，原文对 MMLU/GSM8K 同样如此），比对：

1. `spgg-po` / `spgg-fo`：提示词含奖励规则 + 对应可见历史；
2. `nospg-po` / `nospg-fo`：同协议、同可见历史，**但不给奖励规则**（Table 3 的 SPGG=✗）；
3. `cot`：单智能体零样本 CoT；
4. 指标：最终答案准确率、每题 token、逐位正确率。

**已知局限**（先写在前面，避免事后找补）：flash 在 GSM8K 上可能接近天花板，机制效应会被压缩；原文用 1.7B–8B 弱模型正是为了留出提升空间。若出现天花板，结论只能是"方向一致但不显著"，不能宣称复现了 Table 3 的 14 个百分点。
