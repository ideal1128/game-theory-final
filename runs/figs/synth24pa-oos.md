# 最终 out-of-sample 结果（固定评测集，确定性策略）

- tag: `synth24pa`
- 环境: 合成环境（人为设定的努力→答对映射，非实验结果）
- spgg: eval_qids_sha=`0f2e0ad1c811`, train_seed=42, eval_seed=20261222, per_agent_policy=True
- plain: eval_qids_sha=`0f2e0ad1c811`, train_seed=42, eval_seed=20261222, per_agent_policy=True

| 指标 | SPGG | SPGG-off | 差 |
|---|---|---|---|
| 任务成功率 | 0.9300 | 0.8200 | +0.1100 |
| 个体平均贡献 c_i | 0.8800 | 0.7400 | +0.1400 |
| 平均输出 token | 307.0633 | 192.2033 | +114.8600 |
| max_tokens 参数 | 362.6433 | 246.0167 | +116.6267 |
| Agent 1 的 c_i | 0.8500 | 0.6900 | +0.1600 |
| Agent 2 的 c_i | 0.8600 | 0.7100 | +0.1500 |
| Agent 3 的 c_i | 0.9300 | 0.8200 | +0.1100 |
