# 最终 out-of-sample 结果（固定评测集，确定性策略）

- tag: `v5bin`
- 环境: 真模型 vLLM
- spgg: eval_qids_sha=`a42f90c35ed8`, train_seed=11, eval_seed=20261222, per_agent_policy=False
- plain: eval_qids_sha=`a42f90c35ed8`, train_seed=11, eval_seed=20261222, per_agent_policy=False

| 指标 | SPGG | SPGG-off | 差 |
|---|---|---|---|
| 任务成功率 | 0.7250 | 0.6750 | +0.0500 |
| 个体平均贡献 c_i | 0.7083 | 0.6250 | +0.0833 |
| 平均输出 token | 113.8000 | 107.3250 | +6.4750 |
| max_tokens 参数 | 345.8500 | 271.6250 | +74.2250 |
| Agent 1 的 c_i | 0.7000 | 0.5750 | +0.1250 |
| Agent 2 的 c_i | 0.7000 | 0.6250 | +0.0750 |
| Agent 3 的 c_i | 0.7250 | 0.6750 | +0.0500 |
