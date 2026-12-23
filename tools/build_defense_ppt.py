# -*- coding: utf-8 -*-
"""博弈论主线版答辩 PPT：先讲机制与推导（逐项物理意义），再讲四轮实验与结论。

运行：python tools/build_defense_ppt.py  ->  11-final-defense.pptx
"""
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
TOTAL = 18
MATH = "Cambria Math"


def slide_new(prs, title, kicker, page):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    add_header(s, title, kicker, page, TOTAL)
    return s


def formula(slide, x, y, w, h, text, size=20, color=NAVY, fill=LIGHT2):
    add_card(slide, x, y, w, h, fill=fill)
    add_textbox(slide, x + 0.12, y + 0.06, w - 0.24, h - 0.12, text,
                size=size, color=color, bold=True, font=MATH,
                align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)


def term_row(slide, x, y, w, term, meaning):
    add_textbox(slide, x, y, 1.55, 0.34, term, size=12.5, color=ORANGE, bold=True, font=MATH)
    add_textbox(slide, x + 1.6, y, w - 1.6, 0.34, meaning, size=12, color=DARK)


def cover(prs):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    bg = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, prs.slide_width, prs.slide_height)
    bg.fill.solid(); bg.fill.fore_color.rgb = NAVY; bg.line.fill.background()
    xs = [9.35, 10.35, 11.35, 12.25]
    for k, x in enumerate(xs):
        c = s.shapes.add_shape(MSO_SHAPE.OVAL, Inches(x), Inches(2.55), Inches(0.62), Inches(0.62))
        c.fill.solid(); c.fill.fore_color.rgb = ORANGE if k == 3 else BLUE
        c.line.color.rgb = WHITE; c.line.width = Pt(1.5)
        tf = c.text_frame
        p = tf.paragraphs[0]; p.alignment = PP_ALIGN.CENTER
        r = p.add_run(); r.text = "123n"[k]
        set_run(r, size=15, color=WHITE, bold=True)
        if k < 3:
            add_textbox(s, x + 0.64, 2.63, 0.36, 0.4, "→", size=18, color=WHITE, align=PP_ALIGN.CENTER)
    add_textbox(s, 9.15, 3.5, 3.6, 0.5, "序贯贡献  c1 → c2 → … → cn", size=12,
                color=RGBColor(0xBF, 0xD0, 0xE3))
    add_textbox(s, 9.15, 4.0, 3.4, 0.8, "公共品 C = c_n 决定成败\n后位可少出力 → 搭便车", size=11.5,
                color=RGBColor(0x9F, 0xB5, 0xCE), line_spacing=1.3)
    add_textbox(s, 0.85, 1.15, 8.2, 0.4, "同济大学 · 博弈论及应用 · 期末研究报告",
                size=13, color=ORANGE, bold=True)
    add_textbox(s, 0.82, 1.7, 8.6, 1.6, "用博弈论看多 LLM 协作", size=40, color=WHITE,
                bold=True, line_spacing=1.2)
    add_textbox(s, 0.85, 3.05, 8.4, 0.9, "机制、推导与实验：序贯公共品博弈（MAC-SPGG）", size=20,
                color=RGBColor(0xD9, 0xE4, 0xF2))
    ln = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.88), Inches(3.72), Inches(1.4), Inches(0.05))
    ln.fill.solid(); ln.fill.fore_color.rgb = ORANGE; ln.line.fill.background()
    add_textbox(s, 0.85, 4.15, 8.2, 1.5,
                "① 把协作写成收益函数 → ② 用均衡条件算出阈值 → ③ 用实验检验模型是否照做\n"
                "理论三处补丁 + 四轮实验（pilot / GSM8K / 弱基座 / 云端训练版）",
                size=14, color=RGBColor(0xC8, 0xD6, 0xE8), line_spacing=1.5)
    add_textbox(s, 0.85, 6.55, 6.0, 0.4, "2026-12-23｜汇报人：__________", size=12,
                color=RGBColor(0x9F, 0xB5, 0xCE))


def agenda(prs):
    s = slide_new(prs, "一条主线：从「机制」到「可检验的结论」", "AGENDA", 2)
    steps = [
        ("1  机制", "协作被写成一个\n序贯公共品博弈", "收益 = 奖金 − 成本\n− 罚金 + 分红"),
        ("2  理论", "原文定理的三个条件\n哪一条不成立", "I2 漏了 B<1 的因子\n证明里没有影响力 g_i"),
        ("3  补丁", "修正版定理 + 局部阈值\n+ 罚金下界", "γ_need、γ†、P_min\n各自逐项都有物理意义"),
        ("4  实验", "四轮：pilot / GSM8K\n弱基座 / 云端训练", "同一判据：末位正确率\n与配对检验"),
        ("5  结论", "条件性有效\n不是普遍增益", "三个条件不满足时\n机制测不到额外效应"),
    ]
    x = 0.55
    for i, (head, body, note) in enumerate(steps):
        add_card(s, x, 1.85, 2.3, 3.5, fill=LIGHT if i % 2 == 0 else LIGHT2)
        add_textbox(s, x + 0.16, 2.0, 2.0, 0.32, head, size=13, color=ORANGE, bold=True)
        add_textbox(s, x + 0.16, 2.45, 2.0, 1.5, body, size=13.5, color=NAVY, bold=True, line_spacing=1.35)
        add_textbox(s, x + 0.16, 3.55, 2.0, 1.5, note, size=10.5, color=GRAY, line_spacing=1.4)
        if i < 4:
            add_textbox(s, x + 2.31, 3.35, 0.35, 0.4, "→", size=18, color=ORANGE, align=PP_ALIGN.CENTER)
        x += 2.62
    add_textbox(s, 0.6, 5.62, 12.0, 0.8,
                "**讲法约定**：每个公式先给出「各项是什么物理量」，再给「合起来在说什么」；每个实验先给「判据」，再给「数字」，最后给「能/不能宣称什么」。",
                size=12.5, color=DARK, line_spacing=1.4)


def symbols(prs):
    s = slide_new(prs, "先统一符号：每个量都对应一个「力」", "MODEL · 1/2", 3)
    rows = [
        ("符号", "物理意义（它在博弈里代表什么力）"),
        ("c_i ∈ [0,1]", "第 i 棒交出的贡献质量；c_min=偷懒到底，c_max=全力输出"),
        ("B", "及格线：公共品 C ≥ B 才算「组成功」"),
        ("C", "公共品：原文取末位 c_n；全参与版本取 mean(c_i)"),
        ("γ", "个人奖金强度：自己干得好能拿多少（会重标定成本）"),
        ("ρ / ρ_n", "集体分红强度 / 人均份额（ρ_n = ρ/n）"),
        ("P", "失败罚金：整组没过线时每人扣多少"),
        ("l_i(c), κ_i", "个人成本函数 / 其斜率（多干一单位有多累）"),
        ("g_i = ∂C/∂c_i", "影响力：我多干一点，公共品涨多少（0–1）"),
        ("Δ = c_max − c_min", "端点跨度：把「一次罚」折算成「每单位质量的罚」"),
    ]
    add_table(s, rows, 0.6, 1.72, 7.6, 4.3, col_widths=[2.0, 5.6], font_size=11.5, header_size=11.5)
    add_card(s, 8.55, 1.75, 4.15, 2.35, fill=LIGHT2)
    add_textbox(s, 8.7, 1.9, 3.85, 0.5, "一句话记住这张表", size=13, color=ORANGE, bold=True)
    add_textbox(s, 8.7, 2.3, 3.85, 1.65,
                "奖金 γ 奖励「自己好」，分红 ρ_n 奖励「小组好」，罚金 P 惩罚「小组失败」，成本 l 惩罚「出力」——四股力互相拉扯，均衡就是它们打平的点。",
                size=11.5, color=DARK, line_spacing=1.45)
    add_card(s, 8.55, 4.3, 4.15, 1.7, fill=LIGHT)
    add_textbox(s, 8.7, 4.45, 3.85, 1.4,
                "**为什么强调「物理量」**：阈值公式里每一块都能对上一种力，看不懂公式时先问「这一项在奖励谁、惩罚谁」。",
                size=11.5, color=DARK, line_spacing=1.45)


def payoff(prs):
    s = slide_new(prs, "机制：一条奖励函数，四项各有分工", "MODEL · 2/2", 4)
    formula(s, 1.15, 1.72, 10.6, 0.95,
            "R_i = − l_i(c_i)  +  γ·(c_i/B)·c_i  +  (ρ/n)·C  −  P·1(C < B)", size=21)
    items = [
        ("− l_i(c_i)", "成本项：出力要付代价，二次型保证「越接近满分越贵」"),
        ("γ·(c_i/B)·c_i", "个人奖金：平方项，越接近及格线，每多一分质量越值钱"),
        ("(ρ/n)·C", "集体分红：公共品每涨 1，每人只分到 1/n —— 搭便车的根源"),
        ("−P·1(C<B)", "失败罚金：整组没过线才扣，是一道「阶梯」不是「斜坡」"),
    ]
    y = 2.95
    for term, meaning in items:
        add_textbox(s, 1.2, y, 2.35, 0.4, term, size=15, color=ORANGE, bold=True, font=MATH)
        add_textbox(s, 3.6, y, 9.0, 0.55, meaning, size=12.5, color=DARK)
        y += 0.62
    add_card(s, 1.15, 5.35, 11.3, 1.35, fill=LIGHT2)
    add_textbox(s, 1.3, 5.48, 11.0, 1.1,
                "**这就是把「多智能体协作」写成一个博弈**：C 是三人共同产出的公共品，c_i 是个人的贡献，γ/ρ/P 是规则设计者手里的三个旋钮。"
                "原文用 PPO 训练 3 epoch；我们改成「推理期零训练」与「云端只调生成参数」两条路线分别检验。",
                size=12, color=DARK, line_spacing=1.4)


def conditions(prs):
    s = slide_new(prs, "原文定理的三个条件，各自在管什么", "THEORY · 1/5", 5)
    rows = [
        ("条件", "原文写法", "管什么（物理意义）"),
        ("I1 成功单调", "C 随质量单调不减", "质量越高，组成功越容易"),
        ("I2 奖金够强", "γ > max_k (l_k'(c_max)B − ρ/n)/(c_min/B)", "个人奖金要压得住成本"),
        ("I3 罚金够大", "P > (max l' + γc_max/B + ρ/n)(c_max−c_min)", "失败罚金要压得住「偷懒省下的钱」"),
    ]
    add_table(s, rows, 0.6, 1.72, 11.6, 2.3, col_widths=[2.1, 4.6, 4.9], font_size=11, header_size=11)
    add_card(s, 0.6, 4.25, 5.55, 2.1, fill=LIGHT2)
    add_textbox(s, 0.75, 4.35, 5.2, 0.35, "我们查出来的问题", size=12.5, color=ORANGE, bold=True)
    add_bullets(s, 0.75, 4.7, 5.25, 1.55, [
        "**I2 在 B<1 时不能单独支撑结论**：原文证明里等效出了一个更强的因子",
        "**证明里没有 g_i**：默认「前面怎么干都不影响公共品」，这是一个未检验的假设",
        "**罚金是阶梯**：端点比较会漏掉 P 的跳变项",
    ], size=10.5, space_after=4, line_spacing=1.3)
    add_card(s, 6.4, 4.25, 5.6, 2.1, fill=LIGHT)
    add_textbox(s, 6.55, 4.35, 5.3, 0.35, "为什么要修而不是照抄", size=12.5, color=ORANGE, bold=True)
    add_textbox(s, 6.55, 4.72, 5.3, 1.5,
                "照抄会让「γ 够大 ⇒ 必然全员满分」这个结论在 B<1 时失去前提；修完之后我们才能说清"
                "「阈值到底可以多小、罚金到底还要不要、换聚合方式会发生什么」。",
                size=10.8, color=DARK, line_spacing=1.4)


def fixes(prs):
    s = slide_new(prs, "理论补丁：三处问题与三个结果", "THEORY · 2/5", 6)
    rows = [
        ("问题", "原文/常见写法", "我们的修正", "结论形态"),
        ("I2 的 B 因子", "γ > (l'B − ρ/n)/(c_min/B)", "γ_need = max{0, (B/c_min)(max l'(c_max) − ρ/n)}", "全局充分条件"),
        ("缺 g_i", "证明里 g_i 不出现", "γ†_i = B(κ_i − ρ_n g_i)/(c_min+c_max)", "局部精确阈值"),
        ("罚金跳变", "端点比较只算两项", "P_min = [l(cmax)−l(cmin)] − γ(cmax²−cmin²)/B − ρ_n(C_成−C_败)", "罚金下界"),
    ]
    add_table(s, rows, 0.55, 1.72, 12.3, 2.6, col_widths=[1.6, 3.5, 5.6, 1.6],
              font_size=10.2, header_size=10.5)
    add_card(s, 0.55, 4.55, 6.0, 1.85, fill=LIGHT2)
    add_textbox(s, 0.7, 4.65, 5.7, 0.35, "还有一个必须承认的反例", size=12.5, color=ORANGE, bold=True)
    add_textbox(s, 0.7, 5.0, 5.7, 1.3,
                "B=.85, c_min=.1, c_max=1, κ=.1, P=3 时，旧公式给出阈值 .0773；取 γ=.5，旧端点差 .4924、"
                "实际 3.4924——**正好漏了 P=3**。取 γ=.05 时旧「iff」直接失效（R(1)=−.0412 > R(.1)=−3.0094）。",
                size=10.5, color=DARK, line_spacing=1.35)
    add_card(s, 6.85, 4.55, 5.25, 1.85, fill=LIGHT)
    add_textbox(s, 7.0, 4.65, 4.95, 0.35, "所以三个结果怎么用", size=12.5, color=ORANGE, bold=True)
    add_bullets(s, 7.0, 5.0, 4.95, 1.3, [
        "**γ_need**：保险带——满足它一定对",
        "**γ†**：真实门槛——但只管局部、且 P=0",
        "**P_min**：罚金只要补「没被补掉的那块」",
    ], size=10.5, space_after=3, line_spacing=1.3)


def result_a(prs):
    s = slide_new(prs, "结论 A：修正版定理（全局充分条件）", "THEORY · 3/5", 7)
    formula(s, 0.9, 1.75, 11.8, 1.0,
            "γ > γ_need = max{0,  (B/c_min)·( max_k l_k'(c_max) − ρ/n )}", size=22)
    rows = [
        ("项", "物理意义"),
        ("B / c_min", "把「最低质量处」的奖金斜率折算成 1：位置越差，奖金边际越小，门槛越高"),
        ("max_k l_k'(c_max)", "全组最陡的成本斜率（最坏情况），保证结论对所有人都成立"),
        ("ρ/n", "即使不发个人奖金，集体分红本身也在奖励努力，所以从缺口里先扣掉"),
        ("max{0, ·}", "如果分红已够激励，γ 取 0 也可以——不要盲目加大奖金"),
    ]
    add_table(s, rows, 0.9, 3.05, 11.8, 2.5, col_widths=[2.9, 8.9], font_size=11.5, header_size=11.5)
    add_textbox(s, 0.9, 5.72, 11.8, 0.9,
                "**一句话**：在最差位置，个人奖金力度必须盖过「最陡的成本 − 分红自带的激励」。满足它，"
                "收益严格递增 ⇒ 低质量被高质量严格碾压 ⇒ 唯一 SPNE 全员满分，**且罚金 P 变成多余条件（P≥0 即可）**。",
                size=12, color=DARK, line_spacing=1.4)
    add_textbox(s, 0.9, 6.62, 11.8, 0.4,
                "这是「充分条件」：满足它一定对，不满足它未必错（所以才需要结论 B 的更精确局部阈值）。",
                size=11, color=GRAY)


def result_b(prs):
    s = slide_new(prs, "结论 B：局部精确阈值 γ†（真门槛，但只局部）", "THEORY · 4/5", 8)
    formula(s, 0.9, 1.75, 11.8, 1.0,
            "γ†_i = B·(κ_i − ρ_n·g_i) / (c_min + c_max)", size=24)
    rows = [
        ("项", "物理意义"),
        ("κ_i − ρ_n·g_i", "个人成本斜率 −（分红 × 影响力）：先扣掉分红带来的激励，剩下的才需奖金补"),
        ("g_i", "我多出力一点，末位成绩能涨多少；g_i 越大（努力越能影响公共品），门槛越低"),
        ("c_min + c_max", "平方奖金在两端点的差 γ(cmax²−cmin²)/B = γ(cmin+cmax)Δ/B，约掉 Δ 后剩下的"),
    ]
    add_table(s, rows, 0.9, 3.05, 11.8, 1.95, col_widths=[2.9, 8.9], font_size=11.5, header_size=11.5)
    add_card(s, 0.9, 5.2, 5.7, 1.55, fill=LIGHT2)
    add_textbox(s, 1.05, 5.3, 5.4, 0.35, "限定条件（必须写清）", size=12, color=ORANGE, bold=True)
    add_textbox(s, 1.05, 5.62, 5.4, 1.05,
                "P = 0、成本线性、历史与其他人的行动固定、只看「c_min vs c_max」两个端点。"
                "超出这个范围，它不能当全博弈的唯一均衡条件。",
                size=10.5, color=DARK, line_spacing=1.35)
    add_card(s, 6.75, 5.2, 5.95, 1.55, fill=LIGHT)
    add_textbox(s, 6.9, 5.3, 5.6, 0.35, "「5.5 倍」是什么", size=12, color=ORANGE, bold=True)
    add_textbox(s, 6.9, 5.62, 5.6, 1.05,
                "γ*/γ† = ((c_min+c_max)/(2c_min))·(L_max/κ_i)。c_min=.1、c_max=1、κ=L_max 时 =5.5："
                "**只是一个具体数值例**，不是普遍规律。数值例 γ*=7.0、γ†=1.2727。",
                size=10.5, color=DARK, line_spacing=1.35)


def result_c(prs):
    s = slide_new(prs, "结论 C：罚金到底还要不要（P_min 与两项修正）", "THEORY · 5/5", 9)
    formula(s, 0.9, 1.72, 11.8, 1.0,
            "P_min = [l_i(c_max) − l_i(c_min)]  −  γ·(c_max² − c_min²)/B  −  ρ_n·(C_成 − C_败)", size=17)
    rows = [
        ("项", "物理意义"),
        ("l_i(c_max) − l_i(c_min)", "从偷懒到全力，总成本多多少（需要被补的缺口）"),
        ("− γ·(c_max²−c_min²)/B", "私人奖金已经补掉的部分"),
        ("− ρ_n·(C_成 − C_败)", "集体分红已经补掉的部分"),
        ("P > L_max·(c_max−c_min)", "仅依赖成本的保守上界：比 P_min 更保守，也更好记"),
    ]
    add_table(s, rows, 0.9, 3.0, 11.8, 2.2, col_widths=[3.3, 8.5], font_size=11.2, header_size=11.2)
    formula(s, 0.9, 5.42, 7.3, 0.95,
            "γ > [ B(κ_i − ρ_n g_i)  −  B·P·1(C(c_min)<B)/Δ ] / (c_min+c_max)", size=12.5)
    add_textbox(s, 0.9, 6.5, 7.3, 0.5,
                "含罚金时：若「偷懒到 c_min」会让全组失败，罚金就把偷懒收益砍掉一截，所需 γ 变小。",
                size=10.5, color=GRAY)
    add_card(s, 8.45, 5.42, 4.25, 1.55, fill=LIGHT)
    add_textbox(s, 8.6, 5.52, 3.95, 0.3, "关键：不能互推", size=12, color=ORANGE, bold=True)
    add_textbox(s, 8.6, 5.85, 3.95, 1.05,
                "γ† 比的是「出力/不出力」（P=0）；P_min 比的是「成功/失败」（含罚金）。"
                "**两对端点不同，任何互相代入都是循环论证**——我们早期写错过，已撤回。",
                size=10.3, color=DARK, line_spacing=1.3)


def aggregation(prs):
    s = slide_new(prs, "关键洞察：公共品怎么聚合，决定机制有没有抓手", "INSIGHT", 10)
    formula(s, 0.9, 1.72, 5.6, 1.0, "C = c_n\n∂C/∂c_i = 0   (i < n)", size=18)
    formula(s, 6.9, 1.72, 5.8, 1.0, "C = mean(c_i)\n∂C/∂c_i = 1/n > 0", size=18)
    add_textbox(s, 1.0, 2.8, 5.4, 0.5, "**原文模型**：前面的人再努力，C 一分不变", size=11.5, color=DARK)
    add_textbox(s, 7.0, 2.8, 5.6, 0.5, "**全参与版本**：每个人都能影响公共品（v7 采用）", size=11.5, color=DARK)
    add_card(s, 0.9, 3.4, 5.6, 1.85, fill=LIGHT2)
    add_textbox(s, 1.05, 3.5, 5.3, 0.32, "但这是「假设」，不是实测事实", size=11.8, color=ORANGE, bold=True)
    add_textbox(s, 1.05, 3.85, 5.3, 1.3,
                "真实流水线里最后一棒在**前缀上继续写**：c_n = f(前缀, 自己的努力)，"
                "g_i = ∂f/∂c_i。原文把 g_i 设为 0，是未检验的简化。",
                size=10.5, color=DARK, line_spacing=1.35)
    add_card(s, 6.9, 3.4, 5.8, 1.85, fill=LIGHT)
    add_textbox(s, 7.05, 3.5, 5.5, 0.32, "我们真测了一下（v7，200 题 × 4 采样）", size=11.8, color=ORANGE, bold=True)
    add_textbox(s, 7.05, 3.85, 5.5, 1.3,
                "前缀两位**全对** → 末位正确率 0.63（SPGG）/0.56（plain）；**全错** → 0.08/0.09。"
                "但同题内只有 4 题可对照（前缀对错几乎由题目难度决定）→ **g_i 因果大小不可识别**。",
                size=10.5, color=DARK, line_spacing=1.35)
    add_textbox(s, 0.9, 5.45, 11.8, 1.1,
                "**所以我们的写法是**：g_i 保留成参数（γ† 随 g_i 下降），不假设它是 0；把「末位聚合 ⇒ 没有公共品通道」"
                "明确标注为**原文模型的推论**，而不是用来解释零结果的因果结论。这也是 v7 改用 mean 聚合的原因。",
                size=11.5, color=DARK, line_spacing=1.4)


def design(prs):
    s = slide_new(prs, "四轮实验：同一判据，逐层排除", "EXPERIMENTS · 1/4", 11)
    rows = [
        ("轮次", "任务 / 配置", "规模", "要回答的问题"),
        ("① pilot", "合成协作任务，n=3/5、PO/FO、γ 扫描、P=0、含 pro/thinking", "28 格 × 16 episode", "机制在「贡献可影响公共品」时有没有用"),
        ("② GSM8K 零训练", "60 题 × 5 条件；200 题扩样；max_tokens=80 预算受限", "780 / 2600 / 780 次", "真实推理任务、末位二值判分下是否有增益"),
        ("③ 连续质量分 + 弱基座", "k 采样质量分 420 次；Qwen3-8B 780 次", "两类对照", "是否「二值打分」或「模型太强」导致测不到"),
        ("④ 云端训练版", "Qwen2.5-1.5B + vLLM + PPO 只调生成参数（v5/v6/v7）", "v7 两臂 47616 次", "把奖励练进策略后，机制开/关还有差吗"),
    ]
    add_table(s, rows, 0.55, 1.72, 12.3, 2.75, col_widths=[1.7, 5.4, 2.4, 3.2],
              font_size=10.2, header_size=10.5)
    add_card(s, 0.55, 4.7, 12.3, 1.75, fill=LIGHT2)
    add_textbox(s, 0.7, 4.8, 12.0, 0.35, "统一的判据（预注册，不做事后挑选）", size=12, color=ORANGE, bold=True)
    add_textbox(s, 0.7, 5.15, 12.0, 1.25,
                "主判据：**末位正确率**（两臂同 qid、同 train_seed、同 eval_seed、同题评委）；配对 McNemar / Newcombe 95% CI。"
                "补充：mean C、quorum、per-agent 正确率与 token 成本。任何口径切换都提前写死，不用「换指标」掩盖零结果。",
                size=10.5, color=DARK, line_spacing=1.35)


def pilot(prs):
    s = slide_new(prs, "结果① pilot：机制在合成任务上确实有效", "EXPERIMENTS · 2/4", 12)
    rows = [
        ("条件（flash, n=3, P=10）", "γ=.5", "γ=2", "γ=8"),
        ("base（无机制）", "0%", "0%", "6%"),
        ("FO（全观察）", "88%", "88%", "81%"),
        ("PO（部分观察）", "100%", "100%", "100%"),
    ]
    add_table(s, rows, 0.55, 1.72, 6.3, 2.2, col_widths=[2.6, 1.2, 1.2, 1.2], font_size=11.5, header_size=10.5)
    add_picture_fit(s, os.path.join(FIG, "fig1_success_gamma.png"), 7.15, 1.7, 5.55, 2.25,
                    caption="成功率随 γ 变化（n=3, P=10）")
    add_bullets(s, 0.55, 4.2, 6.35, 2.3, [
        "**P=0 消融**：失败格平均收益从 −8.69 → +1.31，说明罚金不是装饰",
        "**n=5**：PO 94%，FO 50–62%——观察越少，协同越难",
        "**pro + 关 thinking**：PO 掉到 38–56%；开 thinking 回到 100%",
        "**模型会「按奖金做策略」**，但只在 C 真的依赖每个人贡献时",
    ], size=10.6, space_after=6, line_spacing=1.3)
    add_card(s, 7.15, 4.25, 5.55, 2.0, fill=LIGHT)
    add_textbox(s, 7.3, 4.35, 5.25, 0.35, "这一轮能/不能说明什么", size=12, color=ORANGE, bold=True)
    add_textbox(s, 7.3, 4.7, 5.25, 1.45,
                "**能**：收益规则对强模型是可响应的；机制在「贡献汇入公共品」的合成任务上把成功率从个位数拉到 81–100%。\n"
                "**不能**：不能外推到 GSM8K——任务结构不同（g_i 大小不同）。",
                size=10.5, color=DARK, line_spacing=1.35)


def gsm8k(prs):
    s = slide_new(prs, "结果② GSM8K：真实推理任务上的零结果", "EXPERIMENTS · 3/4", 13)
    rows = [
        ("条件（200 题，n=3）", "正确率", "平均 token", "与 cot 比"),
        ("cot 单模型", "98.0%", "193", "—"),
        ("nospg-po（无机制）", "97.0%", "1110", "−1.0pp"),
        ("spgg-po（机制开）", "97.0%", "1093", "−1.0pp"),
        ("nospg-fo", "97.0%", "1097", "−1.0pp"),
        ("spgg-fo", "95.5%", "1054", "−2.5pp"),
    ]
    add_table(s, rows, 0.55, 1.72, 6.5, 2.9, col_widths=[2.9, 1.4, 1.3, 1.2], font_size=11, header_size=10.5)
    add_card(s, 0.55, 4.85, 6.5, 1.35, fill=LIGHT2)
    add_textbox(s, 0.7, 4.95, 6.2, 0.32, "配对检验（同一题、末位）", size=11.5, color=ORANGE, bold=True)
    add_textbox(s, 0.7, 5.28, 6.2, 0.9,
                "PO：McNemar p=1.000，95% CI [−2.63,+2.63]pp；FO：p=0.375，CI [−4.50,+1.02]pp。"
                "token 成本是 cot 的 5.6 倍。",
                size=10.3, color=DARK, line_spacing=1.3)
    add_bullets(s, 7.35, 1.75, 5.4, 4.5, [
        "**60 题**：cot 95.0%、nospg-po 96.7%、spgg-po 93.3%、spgg-fo 93.3%——机制没有增益",
        "**预算受限**（max_tokens=80）：cot 只有 31.7%，四个多智能体条件 50–55%——提升来自「多采样+聚合」，不是奖金规则",
        "**连续质量分**：只选 c=1.0 的占 3.8%（16/420）——模型没有按端点收益优化",
        "**弱基座 Qwen3-8B**：cot 93.3%，四个条件全 91.7%，机制开/关差 **0.0pp**",
    ], size=10.4, space_after=7, line_spacing=1.3)


def cloud(prs):
    s = slide_new(prs, "结果④ 云端训练版：把奖励练进策略后仍无差", "EXPERIMENTS · 4/4", 14)
    rows = [
        ("轮次（两臂唯一差别=机制开关）", "SPGG", "plain", "配对差"),
        ("v5（末位聚合、二值、1 采样）", "54.0%", "60.0%", "−6.0pp"),
        ("v6（同 v5，提示词/配置收紧）", "31.0%", "35.5%", "−4.5pp"),
        ("v7（mean 聚合、k=4、预注册）", "38.5%", "42.0%", "−3.5pp（p=.40）"),
    ]
    add_table(s, rows, 0.55, 1.72, 7.4, 2.1, col_widths=[3.5, 1.3, 1.3, 1.5], font_size=10.8, header_size=10.3)
    add_picture_fit(s, os.path.join(FIG, "fig5_forest_ci.png"), 8.2, 1.6, 4.5, 3.6,
                    caption="三组配对照 + 95% CI（全部跨 0）")
    add_card(s, 0.55, 4.0, 7.4, 2.1, fill=LIGHT2)
    add_textbox(s, 0.7, 4.1, 7.1, 0.32, "v7 预注册细节（可复算）", size=11.5, color=ORANGE, bold=True)
    add_textbox(s, 0.7, 4.45, 7.1, 1.55,
                "Qwen2.5-1.5B-Instruct、200 题、k=4 采样（c_i∈{0,.25,.5,.75,1}）、C=mean、B=.6、κ≡1、γ=1.5、P=1.5；"
                "12 updates×32 episodes；两臂 **47616 次调用、49 分钟、0.56 USD**，跑完即删 pod（currentSpendPerHr=0）。\n"
                "mean C：.3658 vs .3675（自举 CI 跨 0）；quorum：.335 vs .380（p=.19）。",
                size=10.2, color=DARK, line_spacing=1.3)
    add_textbox(s, 0.55, 6.3, 7.4, 0.8,
                "**读法**：训练确实提升了能力（v5 高于 v2/v1），但机制开/关的差别始终为负且不显著。",
                size=10.5, color=GRAY, line_spacing=1.3)


def conclusion(prs):
    s = slide_new(prs, "结论：机制是「条件性有效」，不是普遍增益", "CONCLUSION", 15)
    rows = [
        ("条件", "含义", "我们的证据"),
        ("① 贡献可影响公共品", "g_i 不能太小", "pilot 0–6% → 81–100%；GSM8K 末位判分测不到"),
        ("② 阈值落在可达区间", "γ 不能过饱和也不能太弱", "pilot 扫 γ=.5/2/8 有响应；连续质量分只 3.8% 选满分"),
        ("③ 策略仍有 headroom", "别让预算顶到天花板", "压到 max_tokens=80 仍无增益 → 天花板不是唯一原因"),
    ]
    add_table(s, rows, 0.55, 1.72, 12.2, 2.2, col_widths=[2.7, 4.0, 5.5], font_size=10.8, header_size=10.5)
    add_card(s, 0.55, 4.2, 6.0, 2.2, fill=LIGHT2)
    add_textbox(s, 0.7, 4.3, 5.7, 0.35, "能宣称的", size=12, color=TEAL, bold=True)
    add_bullets(s, 0.7, 4.68, 5.7, 1.6, [
        "原文断言在其自身配置下成立；我们复现了协议层，没复现训练层增益",
        "机制的作用取决于任务结构与聚合方式，而非「开/关」本身",
        "四个轮次一致：训练能提升能力，但机制没有额外效应",
    ], size=10.2, space_after=5, line_spacing=1.3)
    add_card(s, 6.7, 4.2, 6.05, 2.2, fill=LIGHT)
    add_textbox(s, 6.85, 4.3, 5.7, 0.35, "不能宣称的", size=12, color=ORANGE, bold=True)
    add_bullets(s, 6.85, 4.68, 5.7, 1.6, [
        "「机制无效」——只在 GSM8K + 末位判分 + 这些配置下测不到",
        "「效果依赖训练」——训练版仍是单配置、未改权重",
        "「5.5 倍是普遍规律」——它只是 g=0、κ=L_max 的数值例",
    ], size=10.2, space_after=5, line_spacing=1.3)


def contribution(prs):
    s = slide_new(prs, "贡献与局限：一页说清我们做了什么、没做什么", "SUMMARY", 16)
    add_card(s, 0.55, 1.7, 6.0, 4.7, fill=LIGHT2)
    add_textbox(s, 0.72, 1.82, 5.6, 0.35, "贡献", size=13, color=TEAL, bold=True)
    add_bullets(s, 0.72, 2.2, 5.65, 4.1, [
        "**理论审校**：指出 I2 的 B<1 因子、证明缺 g_i、罚金跳变漏项，给出修正版定理、局部阈值 γ†、罚金下界 P_min",
        "**推理期实现**：零训练 pilot（n=3/5、PO/FO、γ 扫描、P=0、thinking 开关）",
        "**真实任务**：GSM8K 60/200 题、预算受限、连续质量分、弱基座 Qwen3-8B",
        "**云端训练判据**：Qwen2.5-1.5B + vLLM，v5/v6/v7，v7 预注册（47616 次、0.56 USD）",
        "**可复算**：全部脚本、原始 jsonl、配对统计、代理相图随包交付",
    ], size=10.3, space_after=6, line_spacing=1.32)
    add_card(s, 6.7, 1.7, 6.05, 4.7, fill=LIGHT)
    add_textbox(s, 6.87, 1.82, 5.7, 0.35, "局限", size=13, color=ORANGE, bold=True)
    add_bullets(s, 6.87, 2.2, 5.7, 4.1, [
        "**单配置、单种子**：v7 只跑了一个配置与 200 题，CI 宽（±13pp），只能排除较大正效应",
        "**未改权重**：只调生成参数（temperature/max_tokens），不是完整 PPO",
        "**未做 κ 异质**：成本异质是下一轮因素，本轮 κ≡1",
        "**任务单一**：只做 GSM8K，未复现 HumanEval/MMLU/SummEval",
        "**g_i 不可识别**：条件关联强但与题目难度共线，因果大小未定",
    ], size=10.3, space_after=6, line_spacing=1.32)


def files(prs):
    s = slide_new(prs, "交付与复算：每个数字都能追到文件", "APPENDIX", 17)
    rows = [
        ("文件", "内容", "规模"),
        ("10-final-report.pdf", "正式报告：模型、理论、四轮实验、讨论与局限", "23 页 10 表 5 图"),
        ("03-theorems.pdf", "理论附录：I1–I3、修正版定理、γ†、P_min、反例", "7 页"),
        ("12-project-explained.pdf", "通俗说明：符号表、逐项读法、八组结果、Q&A", "21 页"),
        ("13-mechanism-identifiability.md", "机制可识别性：三条件 + 代理相图（标注为示例）", "—"),
        ("runs/ + experiments/", "原始 jsonl、配对统计、复算脚本", "v7 两臂 9.4MB"),
    ]
    add_table(s, rows, 0.55, 1.72, 12.2, 2.65, col_widths=[3.3, 6.6, 2.3], font_size=10.5, header_size=10.5)
    add_card(s, 0.55, 4.55, 12.2, 1.85, fill=LIGHT2)
    add_textbox(s, 0.7, 4.62, 11.9, 0.32, "三条复算命令", size=11.5, color=ORANGE, bold=True)
    add_textbox(s, 0.7, 4.95, 11.9, 1.35,
                "python experiments/check_thresholds.py   （13 条数值断言）\n"
                "python experiments/spgg_train/analyze_v7.py --tag v7   （末位 / mean C / quorum / 配对）\n"
                "python tools/plot_forest.py  +  python tools/run_phase.py   （相图仅供理解，不作为真实增益）",
                size=10.4, color=DARK, line_spacing=1.45, font="Consolas")


def closing(prs):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    bg = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, prs.slide_width, prs.slide_height)
    bg.fill.solid(); bg.fill.fore_color.rgb = NAVY; bg.line.fill.background()
    add_textbox(s, 0.9, 1.05, 11.5, 0.4, "TAKEAWAYS", size=13, color=ORANGE, bold=True)
    add_textbox(s, 0.88, 1.5, 11.4, 0.8, "三句话带走", size=34, color=WHITE, bold=True)
    items = [
        ("①", "协作可以写成博弈", "收益函数四项 = 奖金 / 分红 / 罚金 / 成本"),
        ("②", "阈值是可以算出来的", "γ_need（保险带）、γ†（真门槛）、P_min（罚金够不够）"),
        ("③", "机制不是万能开关", "只有「贡献影响公共品 + 阈值可达 + 有 headroom」才有效"),
    ]
    y = 2.8
    for num, head, body in items:
        add_textbox(s, 0.95, y, 0.6, 0.6, num, size=24, color=ORANGE, bold=True)
        add_textbox(s, 1.7, y + 0.02, 4.4, 0.5, head, size=18, color=WHITE, bold=True)
        add_textbox(s, 4.6, y + 0.02, 8.3, 0.5, body, size=13.5, color=RGBColor(0xC8, 0xD6, 0xE8))
        y += 1.05
    add_textbox(s, 0.9, 6.55, 7.0, 0.4, "谢谢，欢迎提问｜同济大学《博弈论及应用》", size=13,
                color=RGBColor(0x9F, 0xB5, 0xCE))


def main():
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    cover(prs)
    agenda(prs)
    symbols(prs)
    payoff(prs)
    conditions(prs)
    fixes(prs)
    result_a(prs)
    result_b(prs)
    result_c(prs)
    aggregation(prs)
    design(prs)
    pilot(prs)
    gsm8k(prs)
    cloud(prs)
    conclusion(prs)
    contribution(prs)
    files(prs)
    closing(prs)
    prs.save(OUT)
    print("saved", OUT, "slides", len(prs.slides))


if __name__ == "__main__":
    main()
