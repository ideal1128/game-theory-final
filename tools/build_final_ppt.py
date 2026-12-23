# -*- coding: utf-8 -*-
"""Build the final defense PPTX (16:9) from the verified experiment results."""
import os
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE

from ppt_deck_lib import (NAVY, BLUE, TEAL, ORANGE, DARK, GRAY, LIGHT, LIGHT2,
                          WHITE, FONT, set_run, add_textbox, add_bullets,
                          add_card, add_header, add_picture_fit, add_table, add_notes)

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIG = os.path.join(BASE, "figures")
OUT = os.path.join(BASE, "11-final-defense.pptx")


def new_slide(prs, title, kicker, page, total=13):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_header(slide, title, kicker, page, total)
    return slide


def cover(prs):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    bg = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, prs.slide_width, prs.slide_height)
    bg.fill.solid(); bg.fill.fore_color.rgb = NAVY; bg.line.fill.background()

    # geometric motif: sequential contribution chain
    xs = [9.35, 10.35, 11.35, 12.25]
    labels = ["1", "2", "3", "n"]
    for k, (x, lab) in enumerate(zip(xs, labels)):
        c = slide.shapes.add_shape(MSO_SHAPE.OVAL, Inches(x), Inches(2.55), Inches(0.62), Inches(0.62))
        c.fill.solid(); c.fill.fore_color.rgb = ORANGE if k == 3 else BLUE
        c.line.color.rgb = WHITE; c.line.width = Pt(1.5)
        tf = c.text_frame; tf.margin_left = 0; tf.margin_right = 0; tf.margin_top = 0; tf.margin_bottom = 0
        p = tf.paragraphs[0]; p.alignment = PP_ALIGN.CENTER
        r = p.add_run(); r.text = lab; set_run(r, size=15, color=WHITE, bold=True)
        if k < 3:
            add_textbox(slide, x + 0.64, 2.63, 0.36, 0.4, "→", size=18, color=WHITE, align=PP_ALIGN.CENTER)
    add_textbox(slide, 9.15, 3.45, 3.6, 0.6, "序贯贡献  c₁ → c₂ → … → cₙ", size=12.5, color=RGBColor(0xBF, 0xD0, 0xE3))
    add_textbox(slide, 9.15, 4.0, 3.4, 0.7, "末位 C = cₙ 决定成败\n后位可以少出力 → 搭便车", size=11.5,
                color=RGBColor(0x9F, 0xB5, 0xCE), line_spacing=1.3)

    add_textbox(slide, 0.85, 1.15, 8.0, 0.4, "同济大学 · 博弈论及应用 · 期末研究报告",
                size=13, color=ORANGE, bold=True)
    add_textbox(slide, 0.82, 1.75, 8.4, 1.9,
                "序贯公共品博弈在\n多 LLM 协作中的应用", size=39, color=WHITE, bold=True, line_spacing=1.25)
    add_textbox(slide, 0.85, 3.92, 8.1, 0.6, "MAC-SPGG 的审校、推理期实现与复现",
                size=21, color=RGBColor(0xD9, 0xE4, 0xF2))
    line = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.88), Inches(4.82), Inches(1.6), Inches(0.055))
    line.fill.solid(); line.fill.fore_color.rgb = ORANGE; line.line.fill.background()
    add_textbox(slide, 0.85, 5.12, 8.3, 0.4,
                "主线论文：Everyone Contributes! ... Sequential Public Goods Games（arXiv:2508.02076v1）",
                size=12.5, color=RGBColor(0x9F, 0xB5, 0xCE))
    add_textbox(slide, 0.85, 6.35, 8.0, 0.4, "汇报人：____________　　2026 年 12 月",
                size=13, color=RGBColor(0xD9, 0xE4, 0xF2))
    add_notes(slide, "开场：本次报告围绕一篇把序贯公共品博弈用于多智能体 LLM 协作的论文，做理论审校、零训练推理期实现和复现。核心结论提前说：理论上有可修正之处，但强模型零训练下未观察到统计上显著的机制正增益。")


def build():
    prs = Presentation()
    prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
    cover(prs)

    # 2. background & questions
    s = new_slide(prs, "多 LLM 协作的两个固有缺陷，与 SPGG 的切入点", "01 / 研究问题", 2)
    cards = [
        ("搭便车", "后位智能体可以少出力，却仍共享集体收益；低质量输出成为成本共担的负外部性。", ORANGE),
        ("验证困难", "文本贡献难以逐条核验，机制容易退化为“多数投票”式的无激励聚合，或依赖额外监督。", TEAL),
        ("SPGG 机制", "评估器把文本动作打分 c_i；参数 (ρ, γ, P) 把个人激励与集体目标对齐。", BLUE),
    ]
    for k, (h, body, col) in enumerate(cards):
        x = 0.55 + k * 4.17
        add_card(s, x, 1.72, 3.92, 3.05, LIGHT)
        top = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x + 0.25), Inches(1.98), Inches(0.55), Inches(0.07))
        top.fill.solid(); top.fill.fore_color.rgb = col; top.line.fill.background()
        add_textbox(s, x + 0.25, 2.18, 3.4, 0.55, h, size=21, color=NAVY, bold=True)
        add_textbox(s, x + 0.25, 2.82, 3.4, 1.7, body, size=15, color=DARK, line_spacing=1.35)
    add_card(s, 0.55, 5.18, 12.2, 1.42, LIGHT2)
    bar = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.55), Inches(5.18), Inches(0.11), Inches(1.42))
    bar.fill.solid(); bar.fill.fore_color.rgb = ORANGE; bar.line.fill.background()
    add_textbox(s, 0.92, 5.36, 11.6, 0.4, "本文要回答的两个问题", size=14, color=ORANGE, bold=True)
    add_textbox(s, 0.92, 5.76, 11.5, 0.7,
                "① 原文 Theorem 1 的证明是否站得住？　② 没有 PPO 训练时，机制能否仅靠提示词在推理期复现？",
                size=17, color=NAVY, bold=True)
    add_notes(s, "问题拆成两层：理论是否可靠，以及去掉训练后机制是否还在。这也是我们后面所有实验的主线。")

    # 3. paper
    s = new_slide(prs, "主线论文：MAC-SPGG 的设定与主张", "02 / 论文设定", 3)
    add_card(s, 0.55, 1.68, 6.15, 4.95, LIGHT)
    add_textbox(s, 0.86, 1.88, 5.55, 0.72,
                "Everyone Contributes! Incentivizing Strategic Cooperation in Multi-LLM Systems via Sequential Public Goods Games",
                size=12.5, color=NAVY, bold=True, line_spacing=1.1)
    add_textbox(s, 0.86, 2.64, 5.5, 0.32, "arXiv:2508.02076v1 · 序贯公共品博弈 + 多智能体 LLM",
                size=11, color=GRAY)
    add_bullets(s, 0.86, 2.82, 5.55, 2.55, [
        "**结构**：n 个 LLM 智能体串行协作；PO 只看上一位，FO 看全部前驱",
        "**动作**：第 i 位输出文本 τ_i；评估器打分 c_i ∈ [c_min, c_max]",
        "**成功条件**：末位成绩 C = c_n ≥ B(q) 为任务成功",
        "**训练**：PPO 依据个体收益 R_i 更新策略（原文的核心）",
    ], size=14.5, space_after=7)
    # mini evaluation chain inside the left card
    flow = ["文本 τᵢ", "评估器", "分数 cᵢ", "收益 Rᵢ"]
    for k, lab in enumerate(flow):
        fx = 0.86 + k * 1.4
        ch = add_card(s, fx, 5.45, 1.12, 0.5, WHITE, line=LIGHT2)
        add_textbox(s, fx + 0.03, 5.55, 1.06, 0.32, lab, size=10.5, color=NAVY,
                    bold=True, align=PP_ALIGN.CENTER)
        if k < 3:
            add_textbox(s, fx + 1.12, 5.52, 0.28, 0.32, "→", size=12, color=ORANGE,
                        bold=True, align=PP_ALIGN.CENTER)
    add_textbox(s, 0.86, 6.08, 5.5, 0.28, "评估器把文本动作归约为可比较的数值动作",
                size=9.5, color=GRAY, align=PP_ALIGN.CENTER)
    add_card(s, 6.95, 1.68, 5.8, 1.55, LIGHT2)
    add_textbox(s, 7.2, 1.84, 5.3, 0.3, "原文个体收益（Def 1）", size=11, color=GRAY, bold=True)
    add_textbox(s, 7.18, 2.18, 5.4, 0.8,
                "R_i = −ℓ_i + γ·(c_i/B)·c_i + (ρ/n)C − P·1(C<B)",
                size=15.5, color=NAVY, bold=True)
    add_bullets(s, 6.98, 3.52, 5.75, 2.9, [
        "**理论主张**：合适的 (ρ, γ, P) 下，“全员满贡献”是唯一 SPNE",
        "**实验主张**：GSM8K / MMLU / HumanEval / SummEval 上协作优于单智能体",
        "**原文 Table 3**：机制增益 +14 ~ +21pp（异构/同质、PO/FO）",
    ], size=14.5, bullet_color=BLUE, space_after=10)
    add_textbox(s, 0.55, 6.78, 12.2, 0.3,
                "本文的边界：不做 PPO，只做“推理期提示词层”的零训练版本 —— 与原文训练版严格区分。",
                size=11.5, color=ORANGE, bold=True, align=PP_ALIGN.CENTER)
    add_notes(s, "先讲清原文的机制和两个主张；并强调我们不是复现训练版，而是把训练去掉后检验提示词层的机制。")

    # 4. inconsistencies
    s = new_slide(prs, "理论审校：Def 1 与附录 B 的三处内部不一致", "03 / 理论审校", 4)
    items = [
        ("I1", "两套奖励函数", "Def 1 中 c_i 是二次项；附录 B 的证明却用线性形式，且分红项用 S_n = Σ c_j，对 c_i 的边际为 +ρ/n。两套函数凸性不同，不可能同时成立。"),
        ("I2", "γ 界被弱化", "主文印出的界比证明所需的少一个 B 因子：B = 0.85 时取 γ = 3.0，仍有 f′(c) ≥ −0.147 < 0，单调性不成立。"),
        ("I3", "ρ 与 ρ_n 混用", "定义写 ρ/n · C；附录 B 出现 ρ_n S_n 与导数 +ρ_n，并写条件 ρ_n > n max ℓ_i′。若 ρ_n = ρ/n，条件应为 ρ/n > max ℓ_i′。"),
    ]
    for k, (tag, head, body) in enumerate(items):
        y = 1.68 + k * 1.62
        add_card(s, 0.55, y, 12.2, 1.42, LIGHT if k % 2 == 0 else WHITE, line=LIGHT2)
        add_textbox(s, 0.82, y + 0.22, 1.05, 0.7, tag, size=25, color=ORANGE, bold=True)
        add_textbox(s, 1.95, y + 0.16, 10.4, 0.38, head, size=15.5, color=NAVY, bold=True)
        add_textbox(s, 1.95, y + 0.56, 10.45, 0.8, body, size=12.5, color=DARK, line_spacing=1.25)
    add_textbox(s, 0.55, 6.78, 12.2, 0.3,
                "结论：定理能否成立，取决于采用哪一套定义；原文的证明链需要先补丁、再谈结论。",
                size=11.5, color=ORANGE, bold=True, align=PP_ALIGN.CENTER)
    add_notes(s, "这三处是逐行核对得到的，不是文字瑕疵：I1 是两套目标函数，I2 是参数条件，I3 是记号混用。")

    # 5. corrected theorem and exact threshold
    s = new_slide(prs, "修正版 Theorem 1 与局部端点阈值", "04 / 理论结果", 5)
    add_card(s, 0.55, 1.68, 6.3, 5.15, LIGHT)
    add_textbox(s, 0.86, 1.9, 5.7, 0.35, "修正版 Theorem 1", size=17, color=ORANGE, bold=True)
    add_textbox(s, 0.86, 2.32, 5.7, 0.68,
                "(C1)  ρ > n · max_i ℓ_i′(c_max)", size=13.5, color=NAVY, bold=True)
    add_textbox(s, 0.86, 2.80, 5.75, 0.9,
                "(C2)  γ > γ_need := max{0,\n(B/c_min)·(max_k ℓ_k′(c_max) − ρ/n)}",
                size=12.5, color=NAVY, bold=True, line_spacing=1.25)
    add_textbox(s, 0.86, 3.68, 5.7, 1.1,
                "⇒ 对任意 P ≥ 0，\n唯一 SPNE：c* = (c_max, …, c_max)", size=18, color=NAVY, bold=True,
                line_spacing=1.3)
    add_textbox(s, 0.86, 5.0, 5.65, 1.3,
                "证明思路：逆向归纳。条件保证 R_i 在 [c_min, c_max] 上严格递增，\n低区 {c<B} 被严格支配。",
                size=12.5, color=DARK, line_spacing=1.35)
    add_card(s, 7.1, 1.68, 5.65, 2.05, LIGHT2)
    add_textbox(s, 7.35, 1.84, 5.1, 0.3, "罚金冗余性", size=15, color=ORANGE, bold=True)
    add_textbox(s, 7.35, 2.2, 5.1, 1.3,
                "γ > γ_need 时，低区已被严格支配；唯一 SPNE 与 P ≥ 0 无关。\n原文的 P 下界是多余的。",
                size=21/1.6, color=DARK, line_spacing=1.35)
    add_card(s, 7.1, 3.96, 5.65, 2.87, LIGHT)
    add_textbox(s, 7.35, 4.12, 5.1, 0.3, "局部端点阈值（P=0，固定历史）", size=15, color=ORANGE, bold=True)
    add_textbox(s, 7.35, 4.5, 5.15, 0.75,
                "γ†_i = B·(κ_i − (ρ/n)g_i) / (c_min + c_max)", size=15, color=NAVY, bold=True)
    add_textbox(s, 7.35, 5.35, 5.1, 1.25,
                "• 仅在 P=0、固定历史/续局的端点比较下成立\n• g=0、κ=L̄ 特例下比单调性充分阈值低 5.5×；g 是端点斜率，不是全博弈排序",
                size=11.5, color=DARK, line_spacing=1.3)
    add_notes(s, "修正版的要点是条件 C2 更强、罚金条件变得多余。右下的 γ† 是 P=0、固定历史与续局下的局部端点阈值，不是含罚金全博弈充要条件；5.5× 只是 g=0、κ=L̄ 的特例，PO/FO 标签也不能自动决定 g 的大小。")

    # 6. experiment overview
    s = new_slide(prs, "实验设计：四层验证，从探针到压力测试", "05 / 实验设计", 6)
    blocks = [
        ("Pilot 探针", "dist 信息不对称接力任务\nn=3/5；γ=0.5/2/8；P=10/0\n28 格 × 16 episode", 0.55),
        ("GSM8K 同口径复现", "60 题 + 200 题扩样（seed=42）\n5 条件：cot / noSPGG / SPGG × PO/FO\n60题 780 次 + 200题 2600 次调用", 4.72),
        ("压力与边界测试", "max_tokens 80：预算受限（再 780 次）\n连续质量分 c_i ∈ [0.5,1.0]（420 次）\n本地 Qwen3-8B 弱基座（780 次）", 8.89),
    ]
    for head, body, x in blocks:
        add_card(s, x, 1.68, 3.92, 2.45, LIGHT)
        add_textbox(s, x + 0.25, 1.86, 3.4, 0.4, head, size=16.5, color=NAVY, bold=True)
        add_textbox(s, x + 0.25, 2.34, 3.45, 1.55, body, size=11.5, color=DARK, line_spacing=1.35)
    add_card(s, 0.55, 4.42, 12.2, 2.15, LIGHT2)
    add_textbox(s, 0.86, 4.6, 11.4, 0.35, "统一口径：零训练、规则打分、同题集配对", size=14, color=ORANGE, bold=True)
    chips = [
        "零训练：只用提示词把奖励规则讲给模型",
        "规则打分：GSM8K 对/错 → {0.1, 1.0}",
        "同 seed=42、同题集；200 题做同 qid 配对",
        "原始输出与统计在 runs/*.csv 可追溯",
    ]
    for k, t in enumerate(chips):
        add_textbox(s, 0.88 + (k % 2) * 6.0, 5.06 + (k // 2) * 0.62, 5.75, 0.42,
                    "• " + t, size=12.5, color=DARK)
    add_notes(s, "四层实验分别回答：信息结构是否起作用、同口径能否复现原文增益、天花板和边界在哪里、弱模型上是否不同。")

    # 7. pilot
    s = new_slide(prs, "Pilot：信息结构决定成败，γ 几乎不改变结果", "06 / Pilot 结果", 7)
    add_picture_fit(s, os.path.join(FIG, "fig1_success_gamma.png"), 0.5, 1.66, 8.0, 2.45,
                    caption="图 1  成功率–γ 曲线：flash / pro / pro+thinking")
    add_bullets(s, 8.78, 1.7, 4.1, 4.7, [
        "**信息结构决定成败**：flash、n=3 时 PO 100%，FO 88→81%，base 0–6%",
        "**γ 不改变结论**：0.5–8 跨三个量级，成功率几乎不动",
        "**thinking 比模型档位更关键**：pro 关 thinking 时 PO 仅 38–56%；开 thinking 回到 100%",
        "**n=5 链变长**：PO 94%，FO 50–62%；末位质量 1.0→0.80–0.83",
    ], size=13.5, space_after=10)
    stats = [("100%", "PO · flash, n=3"), ("81–88%", "FO · flash, n=3"),
             ("0–6%", "base · 无前驱"), ("38–56%", "pro 关 thinking（PO）")]
    for k, (big, small) in enumerate(stats):
        sx = 0.55 + k * 2.02
        add_card(s, sx, 4.62, 1.9, 1.1, LIGHT2)
        add_textbox(s, sx + 0.1, 4.7, 1.7, 0.45, big, size=19, color=ORANGE,
                    bold=True, align=PP_ALIGN.CENTER)
        add_textbox(s, sx + 0.08, 5.19, 1.74, 0.35, small, size=8.8, color=GRAY,
                    align=PP_ALIGN.CENTER)
    add_textbox(s, 0.55, 5.95, 12.2, 0.65,
                "设计：B=0.8，ρ/n=1.5，P=10；PO=只看上一位，FO=看全部前驱，base=无前驱。\n每个格 8 个任务 × 2 次重复；任务成败取决于能否把前驱的局部数值正确累加。",
                size=10.5, color=GRAY, align=PP_ALIGN.CENTER, line_spacing=1.3)
    add_notes(s, "pilot 最重要的发现是：机制参数 γ 扫了 16 倍，成功率基本不变；真正决定成败的是信息结构和 reasoning 开关。")

    # 8. ablation
    s = new_slide(prs, "消融与诊断：n=5 的退化与上下文检索负担一致", "07 / 消融实验", 8)
    add_picture_fit(s, os.path.join(FIG, "fig2_positions_n5.png"), 0.55, 1.72, 5.9, 3.35,
                    caption="图 2  n=5、γ=2 时逐位置贡献质量")
    add_picture_fit(s, os.path.join(FIG, "fig3_reward_gamma.png"), 6.85, 1.72, 5.9, 3.35,
                    caption="图 3  平均收益随 γ 变化")
    add_bullets(s, 0.58, 5.45, 12.1, 1.5, [
        "**n=5**：PO 仍 94%，FO 掉到 50–62%；位置 3–5 的贡献质量随链长下降 → 与上下文检索负担一致（解释假说）",
        "**P=0**：失败格 mean R 从 −8.69 → +1.31；成功 PO 的收益与 P=10 完全重合 → 与罚金冗余性一致",
        "**n=3 的 100% 是天花板**：需要更难任务、弱模型或预算约束，才能分辨机制效应",
    ], size=11.5, space_after=3, line_spacing=1.1, bullet_size=7)
    add_notes(s, "图 2 显示 FO 从位置 3 开始质量下降；P=0 的收益曲线与罚金冗余性一致；同时提醒 n=3 的 100% 存在天花板效应。退化原因只是解释假说，本实验未做因果识别。")

    # 9. GSM8K
    s = new_slide(prs, "GSM8K 同口径复现：200 题配对区间均跨 0", "08 / GSM8K 复现", 9)
    data = [["条件", "60 题", "200 题"],
            ["cot（单智能体）", "95.0%", "98.0%"],
            ["noSPGG-PO", "96.7%", "97.0%"],
            ["SPGG-PO", "93.3%", "97.0%"],
            ["noSPGG-FO", "95.0%", "97.0%"],
            ["SPGG-FO", "93.3%", "95.5%"]]
    add_table(s, data, 0.55, 1.82, 5.9, 3.4, col_widths=[2.5, 1.6, 1.6],
              font_size=12.5, header_size=12.5, row_height=0.5)
    add_textbox(s, 0.55, 5.32, 5.9, 0.3, "最终准确率；n=3，seed=42，5 条件",
                size=10.5, color=GRAY, align=PP_ALIGN.CENTER)
    add_bullets(s, 6.9, 1.75, 5.85, 4.9, [
        "**机制开关差异**：60 题 PO −3.3pp / FO −1.7pp；200 题 PO 0.0pp / FO −1.5pp",
        "**200 题配对检验**：PO b01=b10=2（p=1.000）；FO b01=1, b10=4（p=0.375）；Newcombe 95% CI 均跨 0",
        "**对比原文 Table 3**：+14 / +17 / +19 / +21pp → 本模型未观察到统计上显著正增益",
        "**成本**：多智能体 token 是单智能体的 5.5–5.7 倍",
    ], size=13, space_after=9)
    add_textbox(s, 0.55, 5.95, 12.2, 0.65,
                "口径：GSM8K test 同题集；答案由正则抽取最后一个数；参数 ρ=1.8、γ=1.5、B=0.85、P=1.5。\n诚实说明：c_i ∈ {0.1, 1.0} 时 c² 与线性项在端点同序，本实验测的是“激励语句 + 信息结构”。",
                size=9.8, color=GRAY, align=PP_ALIGN.CENTER, line_spacing=1.3)
    add_notes(s, "GSM8K 上扩到 200 题，机制开/关在 PO 上完全相同，FO 略负；配对检验的置信区间跨 0，只能表述为未观察到统计上显著的正增益，既不能据此证明效应为零，也不能说已证明正效应。")

    # 10. budget + continuous
    s = new_slide(prs, "为什么未复现：天花板、零训练、强模型不响应（可能解释）", "09 / 机制诊断", 10)
    add_card(s, 0.55, 1.68, 5.95, 2.55, LIGHT)
    add_textbox(s, 0.85, 1.84, 5.3, 0.35, "预算受限：max_tokens 80", size=15.5, color=ORANGE, bold=True)
    add_textbox(s, 0.85, 2.24, 2.0, 0.8, "31.7%", size=32, color=NAVY, bold=True)
    add_textbox(s, 2.6, 2.34, 3.5, 0.6, "单智能体 cot\n（原为 95.0%）", size=11, color=GRAY)
    add_textbox(s, 0.85, 3.1, 5.35, 0.95,
                "多智能体已达 55.0%（noSPGG-PO）\nSPGG-PO 50.0%；SPGG-FO 53.3% → PO −5.0pp，FO +1.7pp",
                size=11.5, color=DARK, line_spacing=1.35)
    add_card(s, 6.85, 1.68, 5.9, 2.55, LIGHT2)
    add_textbox(s, 7.15, 1.84, 5.3, 0.35, "连续质量分：直接选择 c_i", size=15.5, color=ORANGE, bold=True)
    add_textbox(s, 7.15, 2.24, 2.0, 0.8, "3.8%", size=32, color=NAVY, bold=True)
    add_textbox(s, 8.4, 2.34, 4.15, 0.6, "整体选到 c=1.0\n（16/420；逐格 0–30%）", size=11, color=GRAY)
    add_textbox(s, 7.15, 3.1, 5.3, 0.95,
                "理论预测端点最优、末位必选 1.0；\n实测 c=0.5 占 39.3%，取值集中在 0.55–0.87",
                size=11.5, color=DARK, line_spacing=1.35)
    add_card(s, 0.55, 4.5, 12.2, 2.05, WHITE, line=LIGHT2)
    add_textbox(s, 0.85, 4.66, 11.4, 0.35, "三条可能解释（假说，非因果识别）", size=14, color=ORANGE, bold=True)
    cols = [
        ("① 天花板", "单智能体已 95–98%；多余错误以多步算术为主，再采样救不回来"),
        ("② 没有 PPO 训练", "原文在训练中固化“分步、可检验”的推理格式；提示词层无法替代"),
        ("③ 强模型不响应激励", "本提示/采样下未观察到按端点收益的策略性优化；与协议差异未分离"),
    ]
    for k, (h, b) in enumerate(cols):
        x = 0.85 + k * 3.95
        add_textbox(s, x, 5.08, 3.6, 0.35, h, size=13, color=NAVY, bold=True)
        add_textbox(s, x, 5.46, 3.55, 0.9, b, size=10.5, color=DARK, line_spacing=1.3)
    add_notes(s, "预算受限把单智能体压到 31.7%，机制仍未观察到统计上显著正增益；连续分实验里模型也未观察到按端点收益选 1.0。三条原因是待检验假说，不是已识别的因果。")

    # 11. weak base
    s = new_slide(prs, "弱基座对照与边界：Qwen3-8B 上机制文本几乎不改输出", "10 / 弱基座与局限", 11)
    data2 = [["条件", "最终准确率"],
             ["cot（单智能体）", "93.3%"],
             ["noSPGG-PO", "91.7%"],
             ["SPGG-PO", "91.7%"],
             ["noSPGG-FO", "91.7%"],
             ["SPGG-FO", "91.7%"]]
    add_table(s, data2, 0.55, 1.8, 4.6, 3.0, col_widths=[2.7, 1.8],
              font_size=12.5, header_size=12.5, row_height=0.48)
    add_bullets(s, 5.55, 1.72, 7.2, 4.2, [
        "**本地 Qwen3-8B**（Ollama，4-bit；780 次调用约 3 小时）：其余 prompt/题集与 4.3 完全一致",
        "**机制开/关 = 0.0pp（PO 与 FO）**；四个多智能体条件的准确率、逐位置、一致率逐项相同",
        "**174/180 个 (qid, i) 预测与 noSPGG-PO 相同**（noSPGG-FO 180/180）",
        "**不是原文 8B 基线的严格复现**：Q4 量化、Ollama 模板、think 关闭、无 PPO、无原评估器、60 题",
    ], size=13, space_after=8)
    add_card(s, 0.55, 5.22, 12.2, 1.35, LIGHT2)
    add_textbox(s, 0.85, 5.38, 11.6, 0.95,
                "未完成 / 明确边界：1.7B 级更弱基座、MMLU/HumanEval/SummEval、真正的 PPO 训练版。\n不能把 93.3% vs 79% 归因于量化或模型能力差异——两者配置不同；该实验只作同模型家族、零训练提示词层的证据。",
                size=11, color=DARK, line_spacing=1.3)
    add_notes(s, "本地 8B 上四个多智能体条件几乎逐题相同，说明零训练提示词层的机制文本基本没有改变模型输出；但这不是原文 8B 基线的严格复现。")

    # 12. conclusion
    s = new_slide(prs, "结论：理论有发现，强模型推理期未观察到显著正增益", "11 / 结论", 12)
    quad = [
        ("01  理论审校", "I1–I3 三处不一致；修正版 Theorem 1；罚金冗余；局部端点阈值（P=0）"),
        ("02  推理期复现", "GSM8K 60 题与 200 题均未观察到统计上显著正增益；200 题配对 CI 跨 0"),
        ("03  生效条件（假说）", "可能依赖训练 + 弱基座；已观察到的正收益来自多采样 + 聚合"),
        ("04  方法学", "先数值与口径核验，再下结论；同题集、同种子、单变量；负结果如实报告"),
    ]
    for k, (h, b) in enumerate(quad):
        x = 0.55 + (k % 2) * 6.2
        y = 1.7 + (k // 2) * 2.18
        add_card(s, x, y, 5.95, 1.95, LIGHT if k % 2 == 0 else LIGHT2)
        add_textbox(s, x + 0.25, y + 0.18, 5.4, 0.36, h, size=15, color=ORANGE, bold=True)
        add_textbox(s, x + 0.25, y + 0.62, 5.45, 1.2, b, size=11.8, color=DARK, line_spacing=1.35)
    banner = add_card(s, 0.55, 6.02, 12.2, 0.78, NAVY)
    add_textbox(s, 0.8, 6.19, 11.7, 0.45,
                "机制要起作用：要么把激励内化（PPO 训练），要么让奖励成为可验证的中间产物。",
                size=12.5, color=WHITE, bold=True, align=PP_ALIGN.CENTER)
    add_notes(s, "用四句话收束：理论、复现、条件、方法；最后一句是机制设计的启示。")

    # 13. thanks
    s = prs.slides.add_slide(prs.slide_layouts[6])
    bg = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, prs.slide_width, prs.slide_height)
    bg.fill.solid(); bg.fill.fore_color.rgb = NAVY; bg.line.fill.background()
    line = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(5.95), Inches(2.25), Inches(1.4), Inches(0.06))
    line.fill.solid(); line.fill.fore_color.rgb = ORANGE; line.line.fill.background()
    add_textbox(s, 1.5, 2.55, 10.3, 1.1, "谢谢聆听", size=46, color=WHITE, bold=True, align=PP_ALIGN.CENTER)
    add_textbox(s, 1.5, 3.72, 10.3, 0.55, "欢迎批评指正", size=22, color=RGBColor(0xD9, 0xE4, 0xF2), align=PP_ALIGN.CENTER)
    add_textbox(s, 1.5, 4.72, 10.3, 0.4, "Q & A", size=15, color=ORANGE, bold=True, align=PP_ALIGN.CENTER)
    add_textbox(s, 1.5, 6.45, 10.3, 0.35, "全部数值可追溯到 experiments/ 与 runs/；理论源码见 03-theorems.tex",
                size=10.5, color=RGBColor(0x9F, 0xB5, 0xCE), align=PP_ALIGN.CENTER)

    prs.save(OUT)
    # verify
    p2 = Presentation(OUT)
    print("saved", OUT, "slides", len(p2.slides), "size", p2.slide_width, p2.slide_height)
    for i, sl in enumerate(p2.slides, 1):
        texts = []
        for sh in sl.shapes:
            if sh.has_text_frame and sh.text_frame.text.strip():
                texts.append(sh.text_frame.text.strip().replace("\n", " / ")[:60])
            if sh.has_table:
                texts.append("[TABLE] " + str(len(sh.table.rows)) + "x" + str(len(sh.table.columns)))
            if sh.shape_type == 13:
                texts.append("[PICTURE]")
        print(i, "|", "; ".join(texts[:4]))


if __name__ == "__main__":
    build()
