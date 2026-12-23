# RunPod 收尾回执（2026-12-22）

目的：把「Pod 已删、卷已删、计费归零」三件事留成可复核的原始命令输出，并记下本次扩跑与删卷的
授权来源。**本文不含任何新操作**，只是把 18:11–18:25 之间实际执行过的命令与输出抄回本地。

环境：`runpodctl.exe` 位于 `E:\ds_workplace\scratch\bin\runpodctl.exe`；API key 从
`E:\ds_workplace\scratch\runpod_key.txt` 读入 `RUNPOD_API_KEY`（不入库、不打印）。

## 1. 18:11 删除唯一在跑的 Pod

```
> runpodctl pod delete ovo601g7adwzwk
{"deleted": true, "id": "ovo601g7adwzwk"}
```

（此前 `pod list` 中只有这一个 Pod：`ovo601g7adwzwk`，RTX 4090，EU-RO-1，0.909 USD/h。）

## 2. 18:17 复核：无 Pod、余额、卷清单

```
> runpodctl pod list
[]
> runpodctl pod list --all
[]
> runpodctl user -o json
{
  "clientBalance": 7.3377385615,
  "currentSpendPerHr": 0.013,
  ...
}
> runpodctl network-volume list
[
  {
    "dataCenterId": "EU-RO-1",
    "id": "3hdobtkkrd",
    "name": "dual-persist-euro",
    "size": 100
  }
]
```

`currentSpendPerHr = 0.013` 对应 100 GB 卷的存储费（约 0.32 USD/天），不是 GPU 计费。

## 3. 18:25 用户确认后删除卷

授权：`ask_user_question` 提问「GPU Pod 已全部销毁…但还留着一个 100 GB 网络卷…是否删除」，
用户回答 `{"answers":[{"id":"volume","selected":["删除卷，彻底停止计费"]}]}`。

```
> runpodctl network-volume delete 3hdobtkkrd
{"deleted": true, "id": "3hdobtkkrd"}
> runpodctl network-volume list
[]
> runpodctl user -o json
{
  "clientBalance": 7.3377385615,
  "currentSpendPerHr": 0,
  ...
}
```

## 4. 扩跑的授权出处（会话内用户消息，非外部可核文件）

1. 用户确认充值，并要求「注意成本控制，在测试之后如果确定不需要继续用了，就请及时关闭相应云端
   算力内容结束计费」（2026-12-22 12:0x）。
2. 用户明确批准全长实验：「先做 1，估计不需要 10 美元，注意成本控制，做完就关掉云算力停止计费。
   实时监控实验进程，严防卡死或者大量无意义计费过程。尽到一切最大努力让原论文趋势体现出来」
   （2026-12-22 13:2x）。

**「不到 10 USD」是用户对成本的估计，不是系统对扩跑的自动追认**；本轮花费
（9.9995 → 7.3377 USD，全程 ≈2.66 USD）是**实际支出记录**，不构成任何授权。

## 5. 边界声明

- 卷 `dual-persist-euro` 不是为 SPGG 专门命名的卷；本次可见内容只检查到
  `/workspace/.venv-vllm` 与 `/workspace/models/llm/qwen25-15b-instruct`（2.9 GB）；
  **无法证明它不含其他项目数据**，删除已发生且不可复原，不要求恢复、不再付费验证。
- 本会话删除的是自己使用的卷；**不得对他人卷复用同类删除脚本**（AGENTS.md 红线）。
- 卷删除后重建成本：装 vLLM + 下 2.9 GB 权重约 10 分钟，脚本 `experiments/spgg_train/spgg_run.ps1` 可自动完成。
