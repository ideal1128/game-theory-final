# smoke1 冒烟实测记录（2026-12-22）

目的：在真机（RunPod RTX 4090）上验证 `spgg_train` 的**闭环能不能跑通**，并量出速率与单位成本，
而不是看趋势（1 个 update、3 道评测题本来也看不出趋势）。

## 跑的是什么

- 远端：`srv/run_arms.sh`（与 `srv/spgg_start.sh` 第 [3/4] 步同参），vLLM 0.35.0 已就绪后手动启动
- 模型：`Qwen/Qwen2.5-1.5B-Instruct`（2.9 GB，`/workspace/models/llm/qwen25-15b-instruct`）
- 两臂：`--arm spgg` 与 `--arm plain`，`--protocol PO`、`--per-agent-policy`
- 规模：`--updates 1 --episodes-per-update 2 --eval-n 3 --eval-every 2`，评测集 `eval_qids-smoke1.json`
  （`eval_qids_sha=cfd1f7de496b`，两臂一致）
- 生成总数：每臂 6 次训练生成 + 18 次评测生成（baseline 9 + final_oos 9）= 24，两臂 **48 次**

## 结果（`runs/smoke1-{spgg,plain}/`）

| 指标 | spgg | plain |
|---|---|---|
| train update 记录 | `backend_calls=15`，`tokens=386`，`prompt_tokens=2347`，`latency_sum=2.98 s`，`elapsed=1.84 s` | `calls=15`，`tokens=127`，`prompt=2086`，`latency_sum=1.03 s`，`elapsed=0.66 s` |
| train 成功率 / mean_c | 0.000 / 0.000 | 0.000 / 0.000 |
| baseline OOS | succ 0.333，c 0.444 | succ 0.333，c 0.333 |
| final_oos（1 update 后） | succ 0.333，c 0.444 | succ 0.333，c 0.444 |
| 均值 token | train 52.5 / eval 8.4 | train 8.3 / eval 7.8 |

输出质量（48 条 raw 全查）：

- `finish_reason=stop` **48/48**；
- `ANSWER: <数字>` 抽取 **unparsed=0/48**，没有一条需要 fallback；
- 评测文本形如 `ANSWER: 80`（6–8 tokens）——1.5B 选择了极短作答，正是低 `c` 的表现；
- 训练文本平均 52.5 tokens（spgg 臂被推去尝试更长生成，plain 臂基本是 8 tokens 的短答）。

## 速率与成本（实测，不是估算）

- 单次生成墙钟：`1.84 s / 15 calls ≈ 0.12 s`（24 并发、prompt 平均约 156 tokens）
- 解码吞吐：`386 tokens / 1.84 s ≈ 210 tok/s`（墙钟）；`386 / 2.98 ≈ 130 tok/s`（单请求延迟口径）
- 单次生成 GPU 成本：`0.12 s × 0.89 USD/h ≈ 0.00003 USD`
- 两臂全长（12 updates × 64 eps × 3 agents + 14 次评测 × 100 题 × 3 agents ≈ 13,008 次生成）
  纯生成时间约 **30 分钟**、纯生成成本约 **0.4 USD**；加上容器启动与 vLLM 加载（约 5.5 分钟）
  与评测排队，按 **40–60 分钟、0.6–1.0 USD** 报预算
- 本次冒烟实际：Pod 存活 25.5 分钟（06:50:54Z 建 → 07:16Z 删），余额 `9.9995 → 9.6375`，
  实际花费 **0.362 USD**（大头是启动那 5.5 分钟，不是生成）

## 这次踩到并修掉的运维问题

1. **vLLM 启动窗口太短**：`spgg_start.sh` 原来只等 180 s，实测需要约 5.5 分钟
  （torch.compile + CUDA graph capture 到 07:05:13 才完成），180 s 到点误报 `vllm failed to start`
  并 exit 1，而进程其实还活着。已改为等 480 s，并加
  `VLLM_USE_FLASHINFER_SAMPLER=0`、`TORCHINDUCTOR_CACHE_DIR=/workspace/cache/inductor`（编译缓存留在卷上）。
2. **销毁只按名字匹配**：`Destroy-Pod` 用 `-Name`（默认 `spgg-repro`）查 Pod，冒烟用 `-Tag smoke1`
   创建的是 `spgg-smoke`，于是 `-Phase destroy` 报了「没有叫 spgg-repro 的 Pod → 无需销毁」，
   Pod 仍在计费。已改为**优先按状态文件里的 id 删除**，再回退到名字匹配；本次已手工
   `runpodctl pod delete oanv1dh6mm26wk` 并 `pod list --all` 回核为 `[]`。
3. **watch 一非 0 就 throw**：远程 `tail` 在日志文件还没出现时退出 1，`Invoke-Remote` 直接抛异常中断，
   而错误信息只拼 stderr（真正的诊断在 stdout）。已给 `Invoke-Remote` 加 `-AllowNonZero`，
   watch 用 `-AllowNonZero`，异常信息改为带 stdout 尾部；watch 命令改成 `[ -f $f ] && tail ... || true`。
4. venv 里没有 matplotlib，远端 `plot` 步失败（不影响训练与打包）；绘图改为拿回本地用项目 Python 画。

## 结论

- 真机闭环打通：vLLM → 环境/动作采样 → 奖励 → PPO 更新 → 固定评测集 → tar 回传 → 本地解包，
  每一步都有真实数字与退出码，不是 mock。
- 1 个 update 后两臂 OOS 都在 1/3（3 题），**没有趋势可读**，符合预期；趋势要看全长里
  `train_success` / `eval_success` 随 update 的变化。
- 抽取出错率为 0，说明 `ANSWER:` 模板在 1.5B 上可用；但评测只用 6–8 tokens，说明 `c` 很低，
  这正是 SPGG 想推高的量，留给长跑观察。

## 口径与限制（别越过这几条）

- 两臂评测同题：`eval_qids-smoke1.json` 共用、`eval_qids_sha=cfd1f7de496b` 两臂一致；
  `python tools\check_eval_pairs.py --runs runs --tag smoke1` 逐 qid 复核过：baseline 与
  final_oos 各 3 题完全相同，配对计数 `b01=0, b10=0, both=1, neither=2`（`runs/eval_pairs-smoke1.md`）。
  3 题只能证明「同题」，不能证明趋势——趋势要 100 题 × 多 update。
- `plain` 臂不是「只去掉 γ」的消融：它把 `γ·(c_i/B)·c_i` 与 `P·1(C<B)` **两项一起去掉**，
  原文并未定义 SPGG-off，这个形式是我们补的；两臂差异只能读作「机制 vs 无机制」。
- 默认走 `--per-agent-policy`（每人一套策略，接近原文 per-agent PPO）；参数共享模式
  （不加该 flag）与原文差别更大，不能混着拿来对比。
- 这不是完整训练复现：任务只做 GSM8K，状态/贡献度量/提示词模板都与原文不同，原文也没有公开代码。

## 真实耗时与费用（实测，非承诺）

| 环节 | 实测 |
|---|---|
| 建 Pod → 可 ssh | 约 40 s |
| vLLM 起服务（1.5B，compile + cudagraph） | 约 5.5 min（07:05:13 完成 graph capture） |
| 下载 1.5B 权重 | 约 1 min（2.9 GB，卷上已有则跳过） |
| 单次生成 | 约 0.12 s 墙钟 / 约 210 tok/s / 约 0.00003 USD |
| 48 次生成冒烟 | Pod 25.5 min，0.362 USD |
| 两臂全长 13,008 次生成 | 生成约 30 min / 0.4 USD；整体估 40–60 min、0.6–1.0 USD |

「10 USD 一定够」不是保证：这是单次成功路径的实测；重装依赖、模型加载失败、中途重跑都会叠加费用。
唯一可信的账是 `runpodctl user -o json` 的余额变化 + `pod list` 的 `createdAt`。