# 推理期 pilot（零训练复现 MAC-SPGG 机制）

对应报告第 6 章的"最小可运行实验"。目标不是复现论文的 PPO 结果，而是在**不训练**的前提下验证：
把协同对齐奖励写进提示词、按序协作，能否诱导"全员高贡献 + 任务成功"，以及 PO/FO 的差别。

## 火山方舟（Ark）实跑配置

本机用户环境变量 `VOLCANO_API_KEY` 已是 Ark 的 key，模型用 `deepseek-v4-1-flash-economy-261017`。
`curl https://ark.cn-beijing.volces.com/api/v3/models` 可列出可用 id（注意必须带日期后缀）。

```powershell
$env:MACSPGG_API_KEY=[Environment]::GetEnvironmentVariable('VOLCANO_API_KEY','User')
$env:MACSPGG_BASE_URL='https://ark.cn-beijing.volces.com/api/v3'
$env:MACSPGG_MODEL='deepseek-v4-1-flash-economy-261017'
python experiments/pilot/run.py --client openai --mode po --gamma 2.0 --repeat 3
```

该模型是推理型：默认会先输出 `reasoning_content`，短 `max_tokens` 会把额度全吃在思维链上导致
`content` 为空。客户端默认发 `"thinking":{"type":"disabled"}`（实测延迟 1.7s→0.95s、30 tokens 出答案），
若要质量优先可改成 `--thinking auto`（需同步加 CLI 参数）。

## 三个模式

| 模式 | 历史可见 | 提示词里有奖励规则 | 用途 |
|---|---|---|---|
| `base` | 无 | 无 | 对照组：无机制、无协作 |
| `po` | 只看前一位 | 有 | 部分观察 |
| `fo` | 看全部前驱 | 有 | 完全观察 |

## 任务集与已跑结果（2026-12-14）

`--task-set` 三个取值：

| 任务集 | 内容 | 用途 |
|---|---|---|
| `easy` | 8 道单跳算术 | 管线冒烟 |
| `hard` | 16 道多步推理 + 博弈论常识 | 同题对照（结果：base 100%，天花板效应） |
| `dist` | 8 个信息不对称接力任务 | 真实 pilot：最能体现机制作用 |

`dist` 矩阵结果（8 任务×2 重复，详见 `../../05-experiment-pilot.md` 与 `runs/dist_summary.md`）：

| mode | γ=0.5 | γ=2 | γ=8 |
|---|---|---|---|
| base | 0% | 0% | 6% |
| fo | 88% | 88% | 81% |
| po | 100% | 100% | 100% |

```bash
python experiments/pilot/analyze_dist.py   # 汇总 runs/dist_*.csv -> runs/dist_summary.md
```

### 消融（第二轮，2026-12-14）

| 消融 | 关键结果 |
|---|---|
| n=5（`--n 5 --kappa 0.6,1.0,1.4,1.8,2.2`） | PO 94%、FO 50~62%、base 0%：链变长后 FO 的"末位挑历史"负担放大 |
| P=0（`--penalty 0`） | 成功格收益与 P=10 完全相同；失败格（base）从 −8.7 变成 **+1.3**，没有改进动力 |
| pro 模型（`deepseek-v4-pro-ga-260813`，thinking 关） | PO 仅 38~56%，低于 flash：接力算术更容易出错 |
| pro + thinking 开（`--thinking auto --max-tokens 2000`） | PO 回到 100%：推理模式比模型档位更关键 |

```bash
python experiments/pilot/analyze_matrix.py   # runs/exp_*.csv -> runs/matrix_all.md
python experiments/pilot/plot_results.py     # -> ../figures/*.png
```

## 汇总分析

```bash
python experiments/pilot/analyze.py            # 读 runs/*.csv，输出 Markdown 表
```

输出 `runs/matrix_summary.csv`，含每格的 episode 数、成功率、$\bar C$、逐位平均 $c_1,c_2,c_3$、平均收益。

## 文件

| 文件 | 作用 |
|---|---|
| `core.py` | 任务集、verifier 打分、收益函数、提示词构造、mock / OpenAI 兼容客户端 |
| `run.py` | 编排（逐个任务、按序调用、记录 c/C/收益）、CSV 与汇总输出 |
| `analyze.py` / `analyze_dist.py` / `analyze_matrix.py` | 分别汇总首轮、dist 首轮、全部消融矩阵 |
| `plot_results.py` | 画成功率–γ、逐位置质量、收益–γ、n=3/5 对比四张图 |
| `runs/` | 运行结果 CSV（每次运行一个文件） |

## 快速开始（不需要 API）

```bash
cd E:\ds_workplace\projects\game-theory-final
python experiments/pilot/run.py --client mock --compare --gamma 2.0
```

输出每模式的成功率、平均质量分、平均收益，以及逐智能体的 CSV。

## 真实 LLM 运行

环境变量（OpenAI 兼容接口，DeepSeek / Qwen / OpenAI / vLLM 都行）：

```bash
set MACSPGG_BASE_URL=https://api.deepseek.com/v1
set MACSPGG_API_KEY=sk-...
set MACSPGG_MODEL=deepseek-chat
python experiments/pilot/run.py --client openai --compare --gamma 2.0 --limit 8
```

`--kappa` 与 `--n` 要匹配（不足时自动补齐）；`--B` 是任务成功阈值。

## 实验矩阵（建议写进报告）

| 变量 | 取值 | 目的 |
|---|---|---|
| `gamma` | 0.5 / 2.0 / 8.0 | 跨过紧阈值 $\gamma^\dagger=1.2727$，看成功率与平均质量分是否阶跃 |
| `mode` | po / fo | 验证推论 2（透明度比较静态）：PO 的 $g$ 小、阈值高，同等 $\gamma$ 下应更差 |
| `n` | 3 / 5 | 规模效应（$\rho/n$ 稀释） |
| `P` | 0 / 10 | 罚金在 $\gamma>\gamma^\dagger$ 时应无影响（定理 5 的注） |

指标：任务成功率、平均质量分 $\bar c$、平均收益、token 消耗、以及"最低贡献者"的 $c_{\min}$ 分布。

## 诚实边界

- **mock 客户端不检验机制**：它不读提示词里的激励，只按固定概率答对，所以 PO/FO 在 mock 下必然同分布（`--seed` 固定时完全相同）。mock 只证明"提示词—编排—打分—收益—CSV"这条管线正确（已用 `log` 里的手算核对：κ=0.6、c=0.1、C=1、γ=2 时收益 $=-0.06+0.025+1.5=1.465$，与 CSV 一致）。
- 真实 pilot 才有意义；且 LLM 对"收益规则"的响应本身是研究对象（它不一定按博弈论理性行事），这正好是"推理期机制是否成立"的开放问题。
- 打分用确定性 verifier（算术题），避免 reward model 偏差污染结论；论文用的是 reward model，这一点在报告"局限"里要写清。
