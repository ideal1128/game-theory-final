# 博弈论期末大作业：多智能体协作中的博弈机制（研究材料）

主论文：*Everyone Contributes! Incentivizing Strategic Cooperation in Multi-LLM Systems via Sequential Public Goods Games*（MAC-SPGG，Yunhao Liang 等，AAMAS 2026；arXiv:2508.02076v1）。
研究路线：把原文的"推理期协议"搬进真实 API 环境，检查机制在**强模型**上是否仍然成立，
并用 GSM8K 60 题 / 200 题（API 上的 flash）与本地 Qwen3-8B（仅 60 题）做与原文同口径的对照。

## 这是什么（开源说明）

这是一个**课程研究项目**（同济大学《博弈论及应用》期末报告），不是同行评审论文。它做三件事：

1. **审校**：对原文收益机制与定理做了三处修正（I2 的 $B$ 因子、缺失的 $g_i$、罚金跳变项），给出修正版充分条件、局部精确阈值与罚金下界；
2. **实现**：把机制搬到真实 API（零训练）与云端 vLLM（PPO 只调生成参数）两条路线；
3. **如实报告**：在 GSM8K + 末位二值判分下**测不到额外正效应**，并给出“条件性有效”的边界，负结果与推导错误都写在报告里。

### 快速开始

```bash
# 1) 13 条数值断言（定理/反例的数值自检，不需要 GPU 或 API）
python experiments/check_thresholds.py

# 2) 云端 v7 预注册实验的末位/mean C/quorum/配对统计（读 runs/v7-*）
python experiments/spgg_train/analyze_v7.py --tag v7
python tools/plot_forest.py
```

**先看哪份文件**：`10-final-report.pdf`（23 页正式报告）→ `12-project-explained.pdf`（21 页通俗版）→ `11-final-defense.pdf`（18 页答辩 PPT）。

### 目录

| 目录 | 内容 |
|---|---|
| `experiments/` | 三类实验：`pilot/`（推理期机制）、`gsm8k_repro.py` 等（真实任务）、`spgg_train/`（云端训练 + 预注册判据） |
| `runs/` | 原始 JSONL、配对统计、逐轮结果（每个数字都能追溯） |
| `docs/` | 云端 v7 判据、提交清单、答辩讲法 |
| `figures/` | 报告与 PPT 用图（含森林图 `fig5_forest_ci.png`） |
| `03-theorems.tex/.pdf` | 7 页纯理论推导（可用项目内 `tools/tectonic` 或官方 tectonic 重编译） |

### 许可与引用

- **代码**：MIT（见 `LICENSE`）；**文档、图表、实验数据**：CC BY 4.0。
- 原论文（Liang 等, AAMAS 2026, arXiv:2508.02076v1）版权归原作者，本仓库**不重发原文全文**（见 `refs/README.md`）。
- 官方代码仓库（2026-01 公开，MIT）：<https://github.com/YunhaoLiang/MAC-SPGG>；本仓库的复现**未使用**其代码（理由见 `06-paper-alignment.md` 顶部补记）。
- 引用本仓库请用 `CITATION.cff`。
- 仓库**不含任何 API key、账号凭据或个人信息**；云端实验共花费约 2.6 USD，pod 均已销毁。
- 免责：课程作业，样本与配置有限（200 题、单卡、单种子），结论只在其配置范围内成立；负结果不应被读作“机制普遍无效”。

## 交付物

| 文件 | 内容 | 状态 |
|---|---|---|
| `01-literature-survey.md` | 20 篇高影响力论文清单（含引用数、DOI、入选理由） | 完成 |
| `02-topic-proposals.md` | 两个选题方案 A（机制设计）/B（学习动力学），选定并深化 A | 完成 |
| `03-theorems.tex` / `03-theorems.pdf` | 定理推导：SPNE 充分条件、$P=0$ 局部端点阈值 $\gt_i$、罚金冗余充分条件、端点比较罚金下界、局部比较静态 | 完成（已用项目内 `tools/tectonic` 编译） |
| `04-reading-notes.md` | 精读笔记：五问 + R0 核验清单 | 完成 |
| `05-experiment-pilot.md` | 推理期机制 pilot：γ 扫描、PO/FO、n=3/5、P=0、flash/pro、thinking 开关 | 完成 |
| `06-paper-alignment.md` | 与原文的逐条对齐、三处内部不一致（I1–I3）、两条收紧命题 | 完成 |
| `07-gsm8k-repro.md` | GSM8K 复现（60/200 题、预算受限、本地 Qwen3-8B）+ 200 题配对统计 | 完成 |
| `08-gap-vs-paper.md` | 与原文实现差距清单（要素对照表） | 完成 |
| `09-report-draft.md` | 课程报告 Markdown 草稿（正文 ≥4000 字，含 pilot 4 图、GSM8K 与预算受限两表） | 完成 |
| `10-final-report.docx` / `10-final-report.pdf` | 课程最终研究报告：封面、摘要、正文六章、**10 表、5 图**、7 条参考文献、附录 A（**23 页**；含 §4.8 云端预注册判据） | 完成（2026-12-22 重建） |
| `11-final-defense.pptx` / `11-final-defense.pdf` | 答辩 PPT（**18 页** 16:9，2026-12-23 重做为**博弈论主线**：符号表→四项收益→I1–I3→三处补丁→γ_need/γ†/P_min→聚合洞察→四轮实验→条件性有效结论；无演讲备注，口播见 `docs/course-story.md`） | 完成（2026-12-23 重做） |
| `12-project-explained-full.md` / `12-project-explained.docx` / `.pdf` | 通俗说明文件（21 页）：不用博弈论基础也能读懂的全流程讲解（概念→原文模型→我们的工作→八组实验含云端 v5/v6/v7→条件性有效结论→答辩问答） | 完成 |
| `13-mechanism-identifiability.md` | 机制可识别性（**代理模型练习，非真实管线等价**）：在共享常数点上说明末位聚合 + 均匀成本的饱和边界，并给出换聚合/连续质量分等新设计建议；含两张代理相图与复算命令。不主张代理数值可预测真实增益 | 完成 |
| `tools/build_explainer.py` | 由 `12-project-explained-full.md` 生成说明 DOCX 的脚本（可重跑） | 完成 |
| `tools/build_final_report.py` / `tools/md_docx_lib.py` | 由 `09-report-draft.md` 生成 DOCX 的脚本（可重跑） | 完成 |
| `tools/build_defense_ppt.py` / `tools/ppt_deck_lib.py` | 由已验证数值生成 18 页博弈论主线答辩 PPT 的脚本（可重跑；旧的 13 页脚本 `tools/build_final_ppt.py` 保留作历史版本） | 完成 |
| `figures/` | 图 1–5（成功率–γ、逐位置贡献、平均收益、n=3/5、**配对效应森林图 `fig5_forest_ci.png`**）+ `mech-identifiability.png`、`mech-effort-shift.png`（机制相图） | 完成 |
| `docs/course-story.md` | 答辩讲法（审计型复现定位、四件真实成果、15 分钟排页、6 个必答问题、4 句禁语） | 完成 |
| `experiments/mech_design/` | 代理博弈与机制相图（`game.py` 阻尼迭代求最佳反应、`run_phase.py` 扫描作图、`selftest.py` 八条断言、`phase_results.json`）；只共享 `lam/rho_n/gamma/P/n/B` 与 `C=c_last`，`c(e)`/成功/成本映射为代理假设 | 完成 |

## 核心结论（写报告时直接用）

1. **理论上**：在修正后的全局严格递增充分条件 $\gamma>\gamma_{\mathrm{need}}:=\max\{0,\ \frac{B}{\cmin}(\max\ell'(\cmax)-\rho/n)\}$（附录 B 线性形式）下，低区无需罚金即被严格支配，此时罚金条件冗余（`03-theorems.tex` 修正版 Theorem 1）。$\hat P$ 只是"成功满贡献 vs 失败不贡献"的端点比较下界，不是一般全博弈充要条件；原文印出的 $\gamma$ 界比证明所需**弱一个 $B$ 因子**，$B=0.85$ 时不足单独推出唯一 SPNE，这是 I2 不一致（`06-paper-alignment.md` §2）。
2. **阈值上**：线性成本、$P=0$、固定历史与固定续局下的局部端点阈值为
   $\gt_i=B(\kappa_i-\frac{\rho}{n}g_i)/(\cmin+\cmax)$，**不是含罚金全博弈唯一 SPNE 充要条件**；
   在 $g_i=0$、$\kappa_i=\bar L$ 特例下比单调性充分阈值小 $(\cmin+\cmax)/(2\cmin)$ 倍（例如 5.5 倍）。
   PO/FO 标签不能自动决定 $g_i$ 的大小和排序。含罚金时端点差还要加 $+P\mathbf 1(C(\cmin)<B)$，
   详见 `03-theorems.tex` 注 `rem:penalty-gap` 与 `experiments/check_thresholds.py`（13 条断言，exit=0）。
3. **实测上**：flash 上 γ 扫描与 PO/FO 消融都看不到阈值效应（天花板），但 **n=5 时 FO 崩塌**、
   **pro 模型关掉 thinking 后协作反而有害**（算术链出错）；这是"效应依赖弱基座/长链"的解释假说，
   本工作未做训练版与因果识别。
4. **复现上**：GSM8K 60 题，机制开/关 = 93.3% vs 96.7%（PO）、93.3% vs 95.0%（FO），差异都在
   ±5.5pp 边际置信区间内；扩到 **200 题**后 PO 97.0%↔97.0%（0.0pp）、FO 97.0%↔95.5%（−1.5pp），
   边际分辨率 ±2.4pp（不是配对差值 CI）。同 qid 配对（末位 i=3）：PO b01=2/b10=2，精确 McNemar p=1.000，
   Newcombe 配对 95% CI [−2.63,+2.63]pp；FO b01=1/b10=4，p=0.375，CI [−4.50,+1.02]pp；区间均跨 0，
   未观察到统计上显著的正增益。多智能体 token 成本是单智能体的 5.6 倍。原文 Table 3 的 SPGG 增益分列为
   异构 PO 79%→93%（+14pp）、FO 77%→96%（+19pp），同质 Qwen×3 PO 77%→94%（+17pp）、FO 74%→95%（+21pp），
   本模型未观察到正增益。详见 `experiments/paired_stats_200.py` 与 `runs/paired_stats_200.txt`（exit=0）。
5. **预算受限对照（max_tokens 80，非天花板）**：单智能体 CoT 31.7%，不带机制的协作 55.0%（PO）/51.7%（FO）
   ——正收益来自"多采样+聚合"；机制开/关 = 50.0% vs 55.0%（PO，−5.0pp）、53.3% vs 51.7%（FO，+1.7pp），
   仍未观察到统计上显著的正增益。可能解释（天花板、零训练、强模型不响应激励语句）是假说而非因果结论；
   预算对照排除了"天花板是唯一原因"，但不能证明机制失效的具体原因。
6. **连续质量分实验**（直接选 $c_i\in[0.5,1]$，420 次调用）：理论预测端点最优（末位因 $P=10$ 必选 1），
   实测端点 1.0 占比逐格/逐位置 0–30%（整体 16/420=3.8%；位置 2 为 0/140；位置 3 每格 0–6/20）、
   $c=0.5$ 端点整体 39.3%、均值集中在 0.55–0.87，γ 与 PO/FO 均无一致方向——本模型/本提示词/
   temperature=0.7 下未按端点收益优化；不泛化为对完整 $c^2$ 机制的验证或否定。420 行 fallback 总数 0。
7. **弱基座对照（本地 Qwen3-8B，4-bit）**：单智能体 93.3%，四个多智能体条件全部 91.7%，
   机制开/关 0.0pp；四条件与 nospg-po 逐题对比 174/180 个预测相同——零训练提示词层机制在本地
   Qwen3-8B 上基本未改变输出。注意本地配置为 Q4/Ollama/think 关闭/无 PPO/无原评估器/60 题抽样，
   不是原文 8B 基线的严格复现；原文 Table 3 的关基线 74–79% 与 Table 1 同质 Qwen3-8B 单智能体
   CoT 92% 属不同配置，不能把 93.3% vs 79% 直接归因，只作同模型家族、零训练提示词层证据。

## 重跑

```powershell
cd E:\ds_workplace\projects\game-theory-final
# 1) 阈值数值校验
python experiments\check_thresholds.py
# 2) pilot 矩阵（约 3.6 分钟/格）
python experiments\pilot\run.py --mode compare --task-set dist --gammas 0.5 2 8 --repeat 2 --out runs/exp
python experiments\pilot\analyze_matrix.py
python experiments\pilot\plot_results.py
# 3) GSM8K 同口径复现（约 20 分钟）
python experiments\gsm8k_repro.py --limit 60 --out runs/repro
# 3b) 预算受限对照（max_tokens 80，约 20 分钟）
python experiments\gsm8k_repro.py --limit 60 --max-tokens 80 --out runs/repro_budget80
# 3c) 200 题扩样（约 82 分钟）
python experiments\gsm8k_repro.py --limit 200 --seed 42 --out runs/repro200
# 3d) 弱基座 Qwen3-8B（本地 Ollama，约 3 小时；先 ollama serve + pull qwen3:8b）
python experiments\gsm8k_ollama.py --model qwen3:8b --limit 60 --seed 42 --out runs/repro_weak_qwen3_8b
# 4) 连续质量分实验（约 6 分钟）
python experiments\continuous_c.py --rounds 20 --modes base,po,fo --gammas 0.2,1,2 --out runs/contc
# 统计
python experiments\analyze_repro.py repro_
python experiments\analyze_repro.py repro200_
python experiments\analyze_repro.py repro_weak_
python experiments\paired_stats_200.py
```

API 凭证走环境变量：`VOLCANO_API_KEY`（User 级），脚本内 `MACSPGG_API_KEY` / `MACSPGG_BASE` /
`MACSPGG_MODEL` 覆盖；模型为 `deepseek-v4-1-flash-economy-261017`（thinking 默认关闭）、
`deepseek-v4-pro-ga-260813`（推理模型，须 `{"thinking":{"type":"disabled"}}`，否则 `content` 为空）。

## 已知未完成

- `03-theorems.tex` 编译：已用项目内 `tools/tectonic` 便携版编译出 `03-theorems.pdf`。
  2026-12-15 复核命令：`$env:TECTONIC_CACHE_DIR='E:\ds_workplace\projects\game-theory-final\tools\tectonic\cache'; .\tools\tectonic\tectonic.exe -X compile 03-theorems.tex`
  → 真实 EXIT=0，`03-theorems.pdf` 388,837 字节（379.7 KiB）、7 页；日志 `logs/tectonic_compile.log`
  （仍有 2 处 overfull hbox warning，分别约 2.7pt/35.6pt；本机无 xelatex，使用便携 tectonic）。
- 原文 Table 1 的 HumanEval / MMLU / SummEval 未复现，只做了 GSM8K。
- PPO 训练路线显式放弃，报告中必须写明（`06-paper-alignment.md` §5）。
  2026-12-22 起在**终稿之外**另开 `experiments/spgg_train/` 做训练期趋势复现（见文末），
  终稿口径不变：`09`/`10`/`11` 仍是零训练提示词层实现。
- ~~200 题扩样、连续质量分实验、弱基座 Qwen3-8B 对照~~：已完成（`07` §9–§10、`05` §8、`09` §4.5–4.7）。
  仍未做：1.7B 级更弱基座、HumanEval/MMLU/SummEval 基准、PPO 训练。

```powershell
# 编译 03（第一次会下载宏包到项目内缓存；无全局安装）
$env:TECTONIC_CACHE_DIR = 'E:\ds_workplace\projects\game-theory-final\tools\tectonic\cache'
.\tools\tectonic\tectonic.exe -X compile 03-theorems.tex
```

## 补充实验：训练期趋势复现（`experiments/spgg_train/`）

2026-12-22 22:00 起，按用户明确指示把 v7 的预注册判据并入终稿：`09-report-draft.md` 新增 §4.8，
并重建 `10-final-report.docx`（145 段/10 表/9 图）与 `10-final-report.pdf`（23 页）；
`11-final-defense.pptx/.pdf` 2026-12-23 已按用户要求重做为 18 页博弈论主线版（`tools/build_defense_ppt.py`），口播仍用 `docs/course-story.md`。

- 目标：复现原文真正的**训练期**机制——冻结基础 LLM，只用 PPO 训练「状态 → 6 个解码参数」
  的元策略，奖励用原文 Def 1 的 SPGG 奖励，看 SPGG 开/关是否出现方向性差异。
- 已完成（2026-12-22，零成本）：本地合成骨干冒烟（per-agent 策略，两臂同一初始化/训练种子，
  **固定评测集 100 题、同 tag 共用 qid 清单，`eval_qids_sha=0f2e0ad1c811`**，24 次 update）。
  最终 OOS：SPGG 成功率 0.930 / c 0.880 / tokens 307.1 / max_tokens 362.6；对照臂 0.820 /
  0.740 / 192.2 / 246.0；逐 Agent 贡献 SPGG 0.85/0.86/0.93 vs 对照 0.69/0.71/0.82。
  证据：`experiments/spgg_train/runs/synth24pa-{spgg,plain}/{log.jsonl,raw.jsonl,meta.json}`、
  `runs/figs/synth24pa-{trend,delta}.png|oos.md|oos.csv`。
  **合成骨干的「努力→答对」是脚本写死的映射**，只证明流水线（PPO/两臂奖励/固定评测/日志）正确，
  不是「SPGG 有效」的证据，也不写成「复现贡献分布」。
- 真模型（RunPod 4090 + vLLM 上的 Qwen2.5-1.5B-Instruct）**已跑完**（2026-12-22）：
  先冒烟（48 次生成，0.362 USD，抽取失败 0/48），再跑三轮真配置——
  `v4full`（纯努力 c=tokens/512）被「堆长度」刷分（succ 0.31→0.00、c 0.25→0.54，中止）、
  `v5bin`（二值 c=1(答对)、共享策略、24 upd × 32 eps）、`v6pa`（同上但每位置独立策略、16 upd）×
  spgg/plain 两臂。共享 200 题（seed 777，三臂同一 qid 清单 `sha 17e248b951eb`）的结果：

  | 条件 | 成功率 | 平均 token |
  |---|---|---|
  | 未训练基线 | 50/200 = 0.250 | 154.2 |
  | v5bin-spgg | 108/200 = 0.540 | 106.7 |
  | v5bin-plain | 120/200 = 0.600 | 100.7 |
  | v6pa-spgg | 62/200 = 0.310 | 141.5 |
  | v6pa-plain | 71/200 = 0.355 | 141.4 |

  配对检验（McNemar 精确 + 题级 bootstrap），按策略结构分开写：
  ① 共享结构 v5：基线→spgg **+29.0pp** CI[+21.0,+37.0] p<0.001；基线→plain **+35.0pp** CI[+27.5,+42.5] p<0.001。
  ② 每位置独立 v6：基线→spgg **+6.0pp** CI[−2.0,+14.0] p=0.169（跨 0）；基线→plain **+10.5pp** CI[+3.5,+17.5] p=0.006。
  ③ SPGG 相对无机制消融：v5 **−6.0pp** CI[−0.5,+12.5] p=0.111；v6 **−4.5pp** CI[−3.0,+12.5] p=0.321。
  **结论：训练增益在共享结构下显著、per-agent 结构下 SPGG 不显著；两组都未观察到统计上显著的 SPGG 额外增益
  —— 这既不能证明机制无效，也不能证明它有害（点估计方向为负，区间覆盖 0 附近的小幅效应）。**
  训练确实学出「变短且更准」（154→101 token，max_tokens 参数 345 vs 271）。
- 证据：`docs/cloud-1p5b-run.md`（三轮细账、两处被实测推翻的实现、复算命令）、
  `runs/results-final.tar.gz`（全部 run + `v5eval/v6eval` 的 json 与逐题 raw）、
  `runs/paired_v5v6.txt`、`runs/spgg_runs/figs-v5bin/`（趋势图与 Δ 图）。
- 成本与收尾：余额 9.9995 → 7.3377 USD（全程 ≈2.66 USD，本会话 ≈1.56 USD）。
  Pod 已删（`pod list == []`），100 GB 网络卷 `3hdobtkkrd` 亦已删除，
  `currentSpendPerHr = 0` —— **所有 RunPod 计费已停止**。卷删掉只丢 vLLM venv 与 2.9 GB 权重缓存，
  下次跑用 `spgg_run.ps1` 会重新装/下（约 10 分钟）。
- 细节、两臂奖励定义、已知限制见 `experiments/spgg_train/README.md`；
  历史说明：真跑前曾卡在余额（`402 Your account balance is too low`），
  脚本仍需显式 `-ConfirmSpend` 才会花钱。

## v7 机制实验（2026-12-22，预注册：`docs/cloud-v7-mechanism-trend.md`）

- 设计：全参与 `C=mean(c_i)`、`k=4` 连续贡献、`B=0.6`、`kappa=1`，**唯一自变量是 γ/P 开关**（plain = 完整机制消融），200 题、`eval_seed=20261223`、`train_seed=42`。
- 真实执行：RTX A6000（EU-SE-1，0.69 USD/h），12 updates、`eval_every=4`、两臂共 **47616 次**后端调用，49 分钟，**≈0.56 USD**；pod 已删（`pod list == []`，`currentSpendPerHr=0`）。
- 结果：末位正确率 0.385 vs 0.420（−3.5pp，p=0.40）；mean C 0.3658 vs 0.3675（CI [−0.039,+0.037]）；quorum 0.335 vs 0.380（p=0.19）。**无显著额外效应**。
- 机制侧观察（**解释性，非因果结论**；指挥员 2026-12-22 要求改口径）：对已实现奖励求偏导，SPGG 对自身正确性的系数 5.0，plain 0.6（8.33 倍重标定）；`C<B` 叠加逐题常数 −3.0；18.5% 题 quorum 判定不同但行为未分化。"1.5B 已到 40% 天花板、无 headroom"只是与数据相容的解释，不能由代理模型推出必然性；实测 −3.5pp/−0.0017/−4.5pp 不显著但**不等于零**，撤回"必然测不到/恒为零/数据完全对上"的表述。
- 产物：`runs/v7-spgg|v7-plain`、`runs/eval_qids-v7.json`、`runs/figs/v7-trend.png`、`v7-delta.png`、`v7-oos.md`、`figures/fig5_forest_ci.png`（配图 5）；分析与复算见 `docs/cloud-v7-mechanism-trend.md` §8、`13-mechanism-identifiability.md` §8、`runs/analyze-v7.txt`。
- 余额：7.3377 → **6.0932 USD**（本轮 smoke 0.34 + v7 0.56）。

## 计费核查（2026-12-22 22:03，API 实测）

```text
runpodctl pod list               -> []                      # 无 pod
runpodctl network-volume list    -> []                       # 无网络卷（含旧卷 3hdobtkkrd）
runpodctl user                   -> clientBalance 6.0931637272
                                    currentSpendPerHr 0     # 当前每小时计费为 0
                                    spendLimit 80
```

结论：**云端已完全停止计费**（无 pod、无卷、当前消耗速率为 0）；余额 6.0932 USD。
`spgg_run.ps1` 无 `-ConfirmSpend` 不会创建任何资源，创建后 `-Phase destroy` 会按 pod id 删除并校验。
