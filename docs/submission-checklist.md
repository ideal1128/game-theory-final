# 课程提交清单（2026-12-22 定稿）

## 必交（按老师要求挑）

| 顺序 | 文件 | 说明 | 规模 |
|---|---|---|---|
| 1 | `10-final-report.pdf` | 主报告（含 §4.8 云端预注册判据） | 23 页，915,794 字节 |
| 2 | `11-final-defense.pdf` | 答辩 PPT（18 页，博弈论主线；无备注，口播补充见下） | 18 页，1,046,016 字节 |
| 3 | `03-theorems.pdf` | 理论附录（修正版 Theorem 1、γ†、罚金反例） | 7 页，388,837 字节 |
| 4 | `12-project-explained.pdf` | 通俗说明（不懂博弈论也能读，含云端 v5/v6/v7） | 21 页 |

可选：`10-final-report.docx`（可编辑）、`11-final-defense.pptx`（可编辑）、`13-mechanism-identifiability.md`（机制边界的技术底稿）。

## 答辩口播

用 `docs/course-story.md`：审计型复现的定位、四件真实成果、15 分钟排页、老师 6 个必答问题、4 句禁语。

## 一句话结论（照这个说，不要改）

> 机制在合成协作任务上有效（0–6% → 81–100%，真实模型）；在 GSM8K 同口径 200 题上以 ±2.6pp 精度测得零差异；云端预注册判据（47616 次调用、0.56 美元）复现同一零结果。结论是**条件性有效**，不是普遍增益；理论侧修正了原文 Theorem 1 在罚金存在时的阈值缺口并给出反例。

## 复算入口（老师若要核查）

```powershell
cd E:\ds_workplace\projects\game-theory-final
python experiments\spgg_train\analyze_v7.py --tag v7   # -> runs/analyze-v7.txt
python tools\plot_forest.py                            # -> figures/fig5_forest_ci.png
python experiments\check_thresholds.py                 # 13 ASSERT PASS
python tools\build_final_report.py                     # 09 -> 10-final-report.docx
```
