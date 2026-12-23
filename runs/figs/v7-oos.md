# 最终 out-of-sample 结果（固定评测集，确定性策略）

- tag: `v7`
- 环境: 真模型 vLLM
- spgg: eval_qids_sha=`c584394239b8`, train_seed=42, eval_seed=20261223, per_agent_policy=True
- plain: eval_qids_sha=`c584394239b8`, train_seed=42, eval_seed=20261223, per_agent_policy=True

| 指标 | SPGG | SPGG-off | 差 |
|---|---|---|---|
| 任务成功率 | 0.3850 | 0.4200 | -0.0350 |
| 个体平均贡献 c_i | 0.3658 | 0.3675 | -0.0017 |
| 平均输出 token | 143.5896 | 143.3487 | +0.2408 |
| max_tokens 参数 | 295.8500 | 289.6583 | +6.1917 |
| Agent 1 的 c_i | 0.3412 | 0.3300 | +0.0112 |
| Agent 2 的 c_i | 0.4387 | 0.4600 | -0.0213 |
| Agent 3 的 c_i | 0.3175 | 0.3125 | +0.0050 |
