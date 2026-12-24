# 08 距离原文实现还差多少：逐项对照

> 一句话：**协议层已复现；训练层在 2026-12-22 于云端补做了单配置（Qwen2.5-1.5B，PPO 只调生成参数，v5/v6/v7，见 `09` §4.8），但仍不是原文的"1.7B–8B + 连续评估器 + 四基准"全配置。** 下表各行的"我们目前"是 **2026-12-15 快照**，训练那一行另有更新备注。
> 主论文：arXiv:2508.02076v1（MAC-SPGG）。下面每一项都标注证据文件，避免口说无凭。

## 1. 逐项差距表

| 要素 | 原文实现 | 我们目前 | 复现度 | 证据 |
|---|---|---|---|---|
| 博弈协议（n 智能体串行、PO/FO 信息结构、$c_i$ 打分、SPGG 奖励） | n=3，串行，PO/FO | n=3（另 n=5 消融），串行，PO/FO，同参数 $\rho=1.8,\gamma=1.5,B=0.85,P=1.5$ | **协议 ~80%**：提示词层等价，但奖励只是"讲给 LLM 听"的语句，不是训练信号 | `07-gsm8k-repro.md` §1 |
| 任务基准 | 4 个：GSM8K / MMLU / HumanEval / SummEval | 只做 GSM8K（60 题）+ 两个自造任务集（easy/hard/dist） | **1/4 基准，60/1319 题** | `07` §1、`05` §1 |
| 基座模型 | Qwen3-8B、SmolLM2-1.7B、LLaMA3.1-8B（8-bit） | deepseek-v4-1-flash（+ pro 对比） | **0/3 个**；且我们的模型比原文强得多，形成天花板 | `05` §1、`07` §2 |
| 评估器（$c_i$ 的来源） | Qwen2.5-7B-Instruct 微调（QLoRA）输出连续分 | 规则二值打分（对=1.0，错=0.1） | **连续分 → 二值**，$c^2/B$ 的凸性设计退化 | `07` §6 |
| 训练（PPO，3 epoch） | 有：策略梯度直接优化 $R_i$ | 12-15 快照：**无**，零样本协议；**12-22 更新**：云端单配置已做（vLLM + PPO 仅调生成参数，模型权重不动，v5/v6/v7） | 由 0% → **单配置补做**（非原文全配置、未改权重） | `09` §4.8、`docs/cloud-v7-mechanism-trend.md` |
| 评估方式 | 与 gold 比 / 人工评测 | GSM8K 正则抽数比 gold；pilot 二值 | 同向，但只覆盖准确率型任务 | `07` §3 |
| 规模 | 多模型 × 4 任务 × 多基线（多数投票/辩论/CAMEL/ECON） | GSM8K 780 次调用 + pilot 28 格 × 16 episode | 小一个数量级，且基线只做了 CoT | `07` §2、`05` §4 |
| 理论（原文 Thm 1/2 + 附录 B） | 定理证明 | 复核对齐（I1–I3）、给出修正版 Theorem 1、罚金冗余充分条件、端点比较罚金下界、$P=0$ 局部端点阈值 $\gt_i$ | **超出原文**：找出三处内部不一致并修补（阈值只局部，不外推全博弈） | `03` §1、`06` §2–3 |

## 2. 已经做到的（交付物现状）

| # | 文件 | 内容 | 状态 |
|---|---|---|---|
| 01 | `01-literature-survey.md` | 20 篇文献筛选 | 完成 |
| 02 | `02-topic-proposals.md` | 方案 A/B，选定 A（MAC-SPGG 主线） | 完成 |
| 03 | `03-theorems.tex` / `03-theorems.pdf` | 定理、修正版 Thm 1、罚金讨论、局部端点阈值与比较静态 | 完成（已用项目内 portable tectonic 编译；EXIT=0，388,837 字节，7 页） |
| 04 | `04-reading-notes.md` | 五问精读 + R0 核对清单（全部关闭） | 完成 |
| 05 | `05-experiment-pilot.md` | 推理期机制 pilot：γ 扫描、PO/FO、n=3/5、P=0、flash/pro/thinking 开关 | 完成 |
| 06 | `06-paper-alignment.md` | 原文对齐、I1–I3、命题 A/A'/B | 完成 |
| 07 | `07-gsm8k-repro.md` | GSM8K 同口径 5 条件 × 60 题 | 完成 |
| — | `figures/fig1–4` | 成功率–γ、逐位置贡献、平均收益、n=3/5、pro/thinking | 完成 |
| — | `experiments/` | `pilot/`（run/analyze/plot）、`check_thresholds.py`、`gsm8k_repro.py`、`analyze_repro.py` | 可重跑 |
| — | 原始数据 | `runs/repro_*.csv`（5 个）、`experiments/pilot/runs/`（全部格） | 已入库 |

## 3. 还差什么才能叫"复现了原文"

按可做的先后排：

1. **任务覆盖**：补 MMLU（知识问答，可用 API 做）与一个生成型质量任务（摘要/长代码，对应 SummEval），才能测 $c_i$ 的连续取值；
2. **连续打分器**：把二值规则分换成 LLM judge 的 0–1 连续分，才能真正检验 $c_i^2/B$ 与凸成本；
3. **非天花板基座**：用更弱模型（或 token 预算受限 setting）重现"SPGG 关时 77–79%"，再看机制能否拉回——这是唯一能直接对照原文 +14~19pp 的路线；
4. **样本量**：GSM8K 从 60 题扩到 200 题，缩小 ±5.5pp 置信区间；
5. **PPO 训练**：~~需要本地 7B 模型与 GPU，当前环境做不到~~ → **12-22 已补**：云端单卡 vLLM + PPO 仅调生成参数（Qwen2.5-1.5B，v5/v6/v7）。仍缺：原文 1.7B–8B 权重、多种子、异构/同质全组合、真正的策略梯度改权重；
6. **03 编译**：装 TeX Live 或 Overleaf 编一次。

## 4. 一句话定位

- 对**课程报告**：已完成 7 份文档 + 4 张图 + 全部可重跑代码，足以支撑"理论审校（找出原文 3 处不一致并修正）+ 推理期机制实证 + GSM8K 同口径复现"三块贡献；
- 对**"复现原文"**：协议层 ~80%、评估层约 40%、训练层由 0% 升到"单配置补做"（2026-12-22），总体约 **30–35%**；仍不能声称"完成了复现"，只能说"复现了协议与机制方向、补做了单配置训练，但未覆盖原文全配置与收益规模，且找到了机制在末位聚合下测不出额外效应的结构原因（§4.8、`13-mechanism-identifiability.md`）"。

## 5. 官方仓库核对（2026-12-24，只读）

- 仓库：`github.com/YunhaoLiang/MAC-SPGG`（MIT，2026-01-07 创建、2026-01-27 最后推送）。目录只有 `evaluation/`（API + 本地）、`training/evaluators/`（Qwen2.5-7B LoRA 评估器）、`checkpoints/checkpoint.pt`、`utils/`。
- **没有 meta-policy 训练循环，也没有机制奖励函数**：全仓库检索 `gamma / reward / penalty / rho` 只命中参数名与 `performance_metrics.py` 的"综合分"工具；`training/` 下只有评估器训练脚本。即官方公开的是"推理 + 评测 + 评估器训练 + 一个 checkpoint"。
- checkpoint（3,167,797 B）内容 = `config`（SPGGConfig）+ `agents`（`Agent_Llama / Agent_Qwen / Agent_SMOLLM2` 各一份 `policy_net` 权重，896→256→128→6 sigmoid；无 value net、无 optimizer state）。
- 从 checkpoint 读出的训练超参：`num_agents=3`、`num_epochs=200`、`num_episodes=50`、`batch_size=32`、`learning_rate=5e-4`、`ppo_epochs=4`、`mini_batch_size=16`、`target_kl=0.015`、`clip_ratio=0.2`、`entropy_coef=0.02`；机制参数 `contribution_threshold=0.85`、`cooperation_bonus=1.5`、`public_good_multiplier=1.8`、`free_rider_penalty=1.5`、**`competition_penalty=0.8`（正文公式里没有这一项）**、`cooperation_decay=0.99`、`enable_sequential_cooperation=True`、`adaptive_learning=True`、`position_embedding_dim=32`。
- 解码参数训练区间：temp 0.3–1.2、top_p 0.6–0.95、top_k 20–80、**max_tokens 100–400**、rep 1.0–1.3、presence 0.0–0.6。仓库 `config.py` 的默认区间是 256–1012（本地版 700–2048），与实际训练配置不一致；推理时 `load_checkpoint_params` 用的是 checkpoint 自带配置。
- **权重检验（关键证据）**：三份 policy_net 的全部权重 `absmax` 恰好等于均匀初始化上界（`1/√fan_in` = 0.03341 / 0.06250 / 0.08839），均值≈0——与"未训练的初始化"不可区分。用仓库自带 `MathStateEncoder` + 真实 GSM8K 题，三个模型 × 三个位置 × 每题 3 次重复，输出恒为 `max_tokens=286, temperature=0.86`（唯一波动来自 `_get_agent_context_features` 里 `np.random.normal(0,0.1,58)` 的噪声特征，只让 max_tokens 动 ±1）。→ 官方 checkpoint 的"动态参数元策略"实测是**静态配置**，表 3 的增益不可能来自该 checkpoint 的参数学习。
- 对我们三条瓶颈的启示：
  1. 我们的 null 不是"复现失败"，而是"原文机制在末位聚合 + 二值贡献下 $g_i=0$，与训练无关"；官方产物同样显示参数元策略没学到东西。
  2. 他们真正的差异变量更可能是**观测口径**（partial 只看前一位、full 看全部）与**评估器**（7B LoRA 连续 0–1 分、CNN/DailyMail/SummEval），这两样我们都没做（只有二值 verifier + 单一 GSM8K）。
  3. "预算太小导致 null"的假设被削弱：他们训练区间上限 400 < 我们的 512；null 更可能来自 $c$ 二值与末位聚合。
  4. 若要再补实验，优先"连续质量分（judge）+ mean 聚合 + 多题"，而不是多训 epoch（v7 mean 版已有：38.5% vs 42.0%，p=.40，仍 null）。
  5. 我们比原文多做的两件事（理论修正 + 零训练机制落地）反而更稳：checkpoint 未训练意味着原文的训练证据链本身不可核验。

证据脚本（本地只读）：`scratch/ck_inspect4.py`（超参 dump）、`scratch/ck_weights2.py`（权重/输出变化）、`scratch/ck_realstate.py`（真实题上的参数复算）。