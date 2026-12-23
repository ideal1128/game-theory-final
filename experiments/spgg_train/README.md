# spgg_train — 受 MAC-SPGG 启发的「训练期」自定义代理重建（补充实验，非终稿）

对应论文 arXiv:2508.02076 的**训练期**思路：三个 LLM 冻结，只训练「状态 → 6 个解码参数」
的元策略，奖励用原文 Def 1 的 SPGG 奖励。这与终稿里「零训练、提示词层」的实现是两件
不同的事，放在单独目录，**不改动 `09-report-draft.md` / 10 / 11 任何文件**。

**叫什么**：本文档与代码里统一叫「受 MAC-SPGG 启发、自定义 GSM8K 代理训练重建」。
不叫「复现原文训练期实验」，因为下面这些与原文不同，且原文没有公开代码：

| 部件 | 原文 | 本实现 |
|---|---|---|
| 状态 | BERT[CLS] 768 + 上下文 64 + 位置 32 = 896 维 | 哈希词袋 272 维（128 题 + 128 上文 + 16 位置编码） |
| 策略 | per-agent actor-critic | 默认参数共享；`--per-agent-policy` 才是每人一套 |
| 任务 | CNN/DailyMail 摘要 | GSM8K 数学题，`c_i ∈ {0,1}` |
| 贡献 c_i | Qwen2.5-7B-Instruct 评测器给连续分 | 答案对不对（二值），无评测器 |
| 训练 | PPO 3 epoch | PPO（epoch/学习率等自定） |

## 本地合成骨干冒烟（零成本，仅验证流水线）

`--backbone synthetic` 用合成任务代替真模型：**答对概率是「努力」的单调函数，这个映射
是脚本自己写死的**（见 `backbones.py` 的 `effort()` 与 `_one()` 里的 sigmoid）。
所以它只能证明 PPO 回路、两臂奖励差异、固定评测集与日志格式在工程上跑得通，
**不能**当作「SPGG 在真实模型上有效」的证据，也不能写成「复现了原论文的贡献分布」。

一次完整冒烟（per-agent 策略，两臂同一初始化/训练种子，固定评测集 100 题，
eval 种子 20261222，同 tag 共用 `runs/eval_qids-<tag>.json`，PO 协议，24 次 update、
每次 64 episode）：

| 最终 OOS（确定性策略，同一批 qid，`eval_qids_sha=0f2e0ad1c811`） | SPGG | SPGG-off | 差 |
|---|---|---|---|
| 任务成功率 | 0.930 | 0.820 | +0.110 |
| 个体平均贡献 c_i | 0.880 | 0.740 | +0.140 |
| 平均输出 token | 307.1 | 192.2 | +114.9 |
| 学到的 max_tokens | 362.6 | 246.0 | +116.6 |
| Agent 1 / 2 / 3 的 c_i | 0.85 / 0.86 / 0.93 | 0.69 / 0.71 / 0.82 | +0.16 / +0.15 / +0.11 |

另外一份参数共享的 20 次 update 冒烟（`runs/synth20-*`）方向一致，但两臂评测题当时
**不是同一批**（见下节"固定评测集"），因此不作为对外数字。

证据：`runs/synth24pa-{spgg,plain}/log.jsonl`（summary）、`.../raw.jsonl`（逐回合逐 Agent
的 qid/动作/预测/金标/token/correct/reward）、`runs/synth24pa-{spgg,plain}/meta.json`、
`runs/figs/synth24pa-trend.png|delta.png|oos.md|oos.csv`。
（这些 `runs/` 指**项目根** `E:\ds_workplace\projects\game-theory-final\runs\`；早期
`synth20`/`probe` 冒烟仍留在包内 `experiments\spgg_train\runs\` 未迁移。）

复现冒烟（PROJECT 根目录执行为准）：

```powershell
cd E:\ds_workplace\projects\game-theory-final
python -m experiments.spgg_train.train --arm spgg  --backbone synthetic --tag synth24pa `
  --updates 24 --episodes-per-update 64 --eval-n 100 --eval-every 4 --per-agent-policy
python -m experiments.spgg_train.train --arm plain --backbone synthetic --tag synth24pa `
  --updates 24 --episodes-per-update 64 --eval-n 100 --eval-every 4 --per-agent-policy
python -m experiments.spgg_train.plot --tag synth24pa --runs runs --out runs\figs
```

## 真模型（RunPod 4090）：**2026-12-22 已真跑完成**

三轮真跑（probe / 纯努力 24-upd / 二值 24-upd / 每位置独立 16-upd）已在 4090 上跑完，
Pod 全部销毁并回核 `pod list == []`，结果与配对检验见
[`docs/cloud-1p5b-run.md`](../../docs/cloud-1p5b-run.md)。结论一句话：
**训练期增益被复制（+29/+35pp），但 SPGG 相对无机制消融的增益没被复制**。

充值前的历史记录（保留，说明脚本的默认态度）：当时 `clientBalance ≈ -0.00046`，
建 Pod 返回 `402 Your account balance is too low to rent a pod`。
**是否充值由使用者本人决定**，脚本不会替你花钱：没有 `-ConfirmSpend` 时只打印预算算术
并退出 3，不建 Pod。

预算只给算术、不承诺金额：

```
train generations = updates × eps × 3          (每 episode 3 个 Agent 各一次生成)
eval generations  = (updates/2 + 2) × eval_n × 3
Secure 4090 挂牌价 0.89 USD/h；小时数 = 总调用数 × 实测 sec/call ÷ 并发数
```

`sec/call` 必须在 Pod 上首跑时实测（1.5B + vLLM 的 prefill/decode 速度与题长相关），
所以本仓库不给「10 USD 够不够」的结论；现有余额下无法做任何实测。

充值后（PowerShell 5.1 需 `-ExecutionPolicy Bypass`）：

```powershell
cd E:\ds_workplace\projects\game-theory-final\experiments\spgg_train
powershell -NoProfile -ExecutionPolicy Bypass -File .\spgg_run.ps1 -Phase all -ConfirmSpend
```

`-Phase all` 依次：预算算术 → 余额 → 建/起 Pod（Secure 4090、EU-RO-1、100GB 网络卷）→
scp 代码与脚本 → 远端 `bash -n` 语法检查 → **只读 preflight**（`srv/preflight.sh`：
GPU、venv/vllm、模型权重、端口、盘位、预算算术；任一项 FAIL 就停，不自动 pip、不自动下模型）
→ `nohup` 跑 `srv/spgg_start.sh`（起 vLLM、依次训练 spgg 与 plain、画图、打包）→
拉回 `results-<tag>.tar.gz` 并解到 `runs/` → **核对名字与 id 后销毁 Pod，再 list 回核为 0**。

行为约定（都已写进脚本）：

- 每个本地/远端命令都检查退出码，stderr 落到 `E:\ds_workplace\logs\spgg-run\*.err.txt`，
  不再 `2>$null` 吞错；
- `-Phase all` 若在 `-WatchMinutes` 内没看到 `artifact:`，**不销毁**（可能还在写），
  打印警告与后续命令后退出 2 —— 训练没跑完就销毁等于丢结果；
- `-KeepPod` 显式保留（会继续计费），并打印之后销毁的确切命令；
- `-Phase destroy` 单独可用：打印 `name/id/status` → delete → 每 5 s list 一次、最多 60 s
  回核不存在，否则报错让你去控制台人工确认。
- 销毁目标优先取 `$env:TEMP\spgg_pod.json` 里的 **id**（`pod list --all` 里按 id 匹配），
  其次才回退到名字；这是因为 `-Name` 默认 `spgg-repro`，而 `-Smoke` 建的是 `spgg-smoke`，
  只按名字查会「误判为没有 Pod」，把仍在计费的实例留在云端（已修，见 smoke1 记录）。
- `-Phase all` 的销毁条件写死为「artifact 已取回并通过本地校验」：watch 超时、没看到
  `artifact:`、或 fetch 拿到 MISSING，都以**非零退出**并**保留 Pod**、打印后续命令，
  绝不为了省几分钟静默删掉可能还在写的结果。

余量用途：`-Phase watch` 看远端日志；`-Phase fetch` 只拉结果；`-Phase destroy` 销毁。

## 先冒烟，再谈长跑（2026-12-22 起的规矩）

余额、是否付费都由使用者决定；即使补了余额，也**先只跑最小冒烟**，不许脚本自己扩成长跑：

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\spgg_run.ps1 -Smoke -ConfirmSpend
```

`-Smoke` 强制 `updates=1 / eps=2 / eval_n=3`、tag 固定 `smoke1`、看完即销毁，两臂合计
48 次生成（每臂 6 次训练生成 + 18 次评测生成）。它要回答四个问题：

1. 远端 preflight 是否真的通过（venv、vllm、权重、端口、盘位）；
2. `ANSWER: <数字>` 抽取在 1.5B 上是否可靠（`raw.jsonl` 现在逐条存 `text[:400]`
   与 `finish_reason`，可直接算抽取失败率、看模型是否遵守模板）；
3. 实测 sec/call、tok/s、USD/call，以及两臂全长（4704×2 次生成）的预估费用；
4. 销毁链路是否干净（核对 name/id → delete → list 回核 0）。

冒烟结果只会打印、不会自动把 `updates` 调到 12；要不要长跑由使用者看完数字后决定。

为什么选 Qwen2.5-1.5B-Instruct：GSM8K 上有 40–50pp 的提升空间，解码参数才有可学的东西。

### 冒烟实测（2026-12-22，`runs/smoke1-summary.md`）

- Pod `oanv1dh6mm26wk`（4090/EU-RO-1）跑 `srv/run_arms.sh smoke1 1 2 3 24`，两臂 48 次生成，
  `finish_reason=stop` 48/48、抽取失败 0/48；Pod 存活 25.5 分钟、花 0.362 USD，已销毁并 `pod list --all` 回核为 `[]`。
- 实测单次生成墙钟约 0.12 s、墙钟吞吐约 210 tok/s、约 0.00003 USD/次；两臂全长约 13,008 次生成，
  估 40–60 分钟、0.6–1.0 USD（生成本身约 0.4 USD，其余是 vLLM 加载）。
- 同一轮修掉三个运维坑：vLLM 等待 180 s→480 s、销毁优先按 state 文件 id、`watch` 容忍 `tail` 非 0 且异常带 stdout。

### 真实耗时与费用（实测，不是承诺）

| 环节 | 实测 | 备注 |
|---|---|---|
| 建 Pod → 可 ssh | 约 40 s | `pod create --wait-timeout 10m` |
| 容器内装 vLLM 0.35.0 + 依赖 | 首次装过（本次冒烟未重测，`/workspace/.venv-vllm` 已在卷上） | 新 Pod 复用卷即跳过；换卷要重装，时间未核实 |
| 下载 1.5B 权重（2.9 GB） | 约 1 min | 存在 `/workspace/models/llm/qwen25-15b-instruct`，之后不再下 |
| **vLLM 起服务** | **约 5.5 min** | torch.compile + CUDA graph capture；等待窗口已改 480 s |
| 单次生成（1.5B，24 并发） | 约 0.12 s 墙钟；约 210 tok/s | prompt 平均约 156 tokens |
| 单次生成成本 | 约 0.00003 USD | 4090 按 0.89 USD/h |
| 冒烟整体（48 次生成） | Pod 存活 25.5 min，花 0.362 USD | 大头是 vLLM 启动，不是生成 |
| 两臂全长约 13,008 次生成 | 生成本身约 30 min / 0.4 USD；**整体估 40–60 min、0.6–1.0 USD** | 不含重试与失败重跑 |

**不要把这当成「10 USD 一定够」的保证**：上面是单次成功路径的实测；如果模型加载失败、
preflight 需要重装依赖、或中途要重跑，费用会叠加。判断依据只能是 Pod 实际存活时长的账单
（`runpodctl user -o json` 的 `clientBalance` 变化 + `pod list` 的 `createdAt`）。
（此前这里写「Qwen3-8B 在我们 200 题上基线已 98%」，**口径错了**：98% 是 flash 模型的
200 题 cot 结果；本地 Qwen3-8B 只跑过 60 题，cot 93.3%。另外，上次「机制开/关差 0.0pp」
究竟是天花板效应还是数据太少，我们无法从现有数据里做因果分离，只能说「差异落在噪声内」，
不能写成已验证的因果解释。）

## 两臂与奖励（明文写清，便于审读）

```
SPGG:  R_i = -l_i(c_i) + γ·(c_i/B)·c_i + (ρ/n)·C - P·1(C<B)     C = c_n
off :  R_i = -l_i(c_i) + (ρ/n)·C                                （原文未定义，由我们补写）
l_i(c_i) = λ·(tokens/512)²   （凸成本；两臂λ相同，不构成额外混淆）
γ=1.5, ρ=1.8, B=1.0, P=1.5, λ=0.30     # 二值口径：c=1(答对)，B=1
```

`B=0.85` 那一版属于 API 复现脚本的质量阈值，不是这里的训练口径；训练里公共品是
「末位答对」，所以 `B=1` 且 `γ(c/B)c` 恰好等于 `γ`。纯努力口径（`c=tokens/512`）已被
实测否决：`v4full` 里它被「堆长度」刷到 `succ=0.000 / c=0.542`，见文档 4.1 节。

**对照口径**：off 是「整条机制的开关」——同时去掉 γ 项与 P 项，不是只去掉 γ。
原文从未定义 SPGG-off 的奖励式，这一形式是我们补的；因此两臂差异只能解释为
「机制 vs 无机制」，不能当成 γ-only 的因果识别，也不能反推「γ 单独贡献了多少」。

协议：PO（每个 Agent 只看上一位输出）× 冻结模型 × PPO 只更新元策略（hash 词袋 272 维
状态 → 2×128 Tanh → 6 维高斯动作，sigmoid squash + Jacobian 修正）。

**策略结构口径**：默认参数共享（一个 actor-critic 同时控制 3 个 Agent），只有
`--per-agent-policy` 才是每人一套、接近原文的「per-agent PPO」。本轮先跑了共享版
（`v5bin`，两臂都涨、但不分离），再跑 per-agent 版（`v6pa`，提升缩到 +6/+10.5pp、
仍不分离）；两种结构的状态表示、任务、贡献 c_i 度量都与原文不同（见上表），
所以本目录只能叫「受原文启发的 GSM8K 训练期重建」，**不是完整训练复现**：没做
HumanEval / MMLU / SummEval，没做原文规模的 PPO 3 epoch，也没做 1.7B 底座。

## 固定评测集（这是上一版的硬伤）

上一版每次评测都 `random.sample` 新题，两臂的 `first_eval` 分别是 0.7125 / 0.7375，
题不同就没法比较。现在：

- 评测 qid 清单由 `--eval-seed`（默认 20261222，与训练种子无关）生成一次，写在
  `runs/eval_qids-<tag>.json`；同一 tag 的第二臂**复用**该文件（`pool_index` 直接取题）；
- `log.jsonl` / `meta.json` 记录 `eval_qids_sha`：合成 24-update 冒烟两臂均为
  `0f2e0ad1c811`，真机 `smoke1` 两臂均为 `cfd1f7de496b`；
- 别只看 sha：`python tools\check_eval_pairs.py --runs runs --tag <tag>` 会逐 qid 比对两臂
  的 baseline / final_oos 题目集合是否完全一致，并输出 `b01/b10/both/neither` 配对计数
  （`runs/eval_pairs-<tag>.md`），把「同题对照」变成可复核的事实而不是声明；
- `final_oos` 用同一批题、确定性策略、训练结束后再评一次，与 `baseline`/`eval@k` 同源可比；
- 训练池与评测池互不重叠（GSM8K 前 1019 / 后 300；合成分 1600 / 800）。

## 目录

| 文件 | 作用 |
|---|---|
| `config.py` | 博弈/训练/骨干配置、6 维动作空间 |
| `reward.py` | Def 1 奖励、SPGG-off 消融（整机制关闭）、答案抽取与判分 |
| `policy.py` | 状态编码（哈希词袋）+ Actor-Critic + 动作反解 |
| `backbones.py` | vLLM 客户端（OpenAI 兼容）+ 合成骨干（映射写死，仅冒烟） |
| `rollout.py` | 3 Agent 顺序出场、调用 LLM、打分、给奖励、记 qid |
| `train.py` | PPO 主循环、固定评测集、`log.jsonl` + `raw.jsonl` |
| `plot.py` | 趋势图、Δ 图、最终 OOS 对照表（md/csv） |
| `spgg_run.ps1` | 本地编排（建/传/跑/看/拉/销毁，严格退出码与销毁核验） |
| `srv/preflight.sh` | Pod 内只读检查 + 预算算术（不装包、不下模型） |
| `srv/spgg_start.sh` | Pod 内：起 vLLM → 跑两臂 → 画图打包；缺 venv/模型即 FATAL |

## 已知限制（写进去，别夸大）

1. 合成骨干结果只能证明流水线正确，不能当作「SPGG 有效」的证据；
2. **真模型上「机制开/关差异很小」已经发生了**（v5: plain 0.600 vs spgg 0.540，差 −6pp，
   不显著；v6: 0.355 vs 0.310，差 −4.5pp，不显著）：换更弱模型或更难题目是下一步，
   不是改判分口径；也不要把「两臂都涨」说成「机制有效」；
3. 不知道原文的提示词模板、`R_threshold`/`C_target`、6 个参数的取值范围，
   这几处是自定的，已在 `config.py` 与 `backbones.py` 显式标注；
4. 1.5B 已确认能稳定遵守 `ANSWER: <数字>`（v5/v6 五次 200 题评测、1000 条 raw 记录里
   抽取失败 0；`finish_reason` 全为 `stop`），但解码**不是确定性的**：元策略输出的是 6 个
   生成参数的分布，评测时取均值后交给 vLLM 采样，同一 checkpoint 的两次读数会差 ±4pp，
   其中含生成与服务波动；单次运行的数字不能当精确值；
5. 本机无 GPU、无可用 bash（沙箱下 Git bash 起不来），所以 shell 脚本的语法只在
   远端用 `bash -n` 校验，本地只能做关键字平衡检查 —— 真跑时靠 preflight 输出兜底；
6. 远端启动必须写成 `(setsid nohup bash srv/spgg_start.sh … &)`：本地 `job_kill` 杀掉
   `ssh` 会给远端进程组发 SIGHUP，vLLM 因 `nohup` 活下来、训练却不会开始（已踩过）。
