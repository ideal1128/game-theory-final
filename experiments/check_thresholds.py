#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""MAC-SPGG 约化模型数值校验 v3（纯标准库，2026-12-15）。

对应 03-theorems.tex v3：
  定理1（充分）   : gamma > gamma* = B*Lbar/(2*cmin)  =>  R_i 关于 c_i 严格递增
  定理2（局部）   : P=0、固定历史、固定其他参与者行动、端点转移 ΔC=g_iΔ 下，
                    c_i=cmax 严格最优的充要阈值
                    gamma > gamma_dag = B*(kappa_i - (rho/n)*g_i)/(cmin+cmax)
  定理3（罚金端点）: 成功满贡献 vs 失败不贡献的 P 下界 P_hat
  推论（局部）    : 在 kappa_i > (rho/n)g_i 范围内 gamma_dag 随 g_i 递减

v3 特别加入罚金漏项反例：含 P>0 且 C(cmin)<B<=C(cmax) 时，
R(cmax)-R(cmin) 比旧式多 +P；旧“iff”在 P>0 下不成立。
"""
import math

# ---- 主数值例（03-theorems.tex 注 rem:not-tight）：B=1, cmin=.1, cmax=1 ----
B = 1.0
CMIN, CMAX = 0.1, 1.0
KAPPA = [0.6, 1.0, 1.4]
RHO_N = 1.5
N = len(KAPPA)
LBAR = max(KAPPA)
PENALTY = 10.0
DELTA = CMAX - CMIN


def payoff(i, c, g=0.0, gamma=1.0, penalty=0.0):
    """R_i(c) = -kappa_i c + gamma c^2/B + (rho/n) g c - penalty."""
    return -KAPPA[i] * c + gamma * c * c / B + RHO_N * g * c - penalty


def grid(lo, hi, n=401):
    return [lo + (hi - lo) * k / (n - 1) for k in range(n)]


def best_response(i, g=0.0, gamma=1.0, penalty=0.0):
    return max(grid(CMIN, CMAX), key=lambda c: payoff(i, c, g=g, gamma=gamma, penalty=penalty))


def rule(fill="="):
    print(fill * 78)


def approx(a, b, tol=1e-6):
    return abs(a - b) <= tol


passed = []


def check(name, cond):
    if not cond:
        raise AssertionError("FAIL: " + name)
    passed.append(name)
    print("  [ASSERT PASS] " + name)


# ===== 校验 1：定理1 的充分条件 gamma* =====================================
rule()
print("校验 1  定理1 充分阈值 gamma* = B*Lbar/(2*cmin)")
gamma_star = B * LBAR / (2.0 * CMIN)
print(f"  参数: B={B}, cmin={CMIN}, cmax={CMAX}, Lbar=max kappa={LBAR}")
print(f"  gamma* = {gamma_star:.4f}（这是本文单调性充分阈值，不是原文 Thm1 印出的界）")
print("  注: gamma=6.93 时最坏斜率仍为负 -> 收益非单调，但 c_max 仍可能是局部端点最优（校验 2）")
for g_ in (gamma_star - 0.07, gamma_star + 0.07):
    slopes = [-KAPPA[i] + 2 * g_ * CMIN / B for i in range(N)]
    print(f"  gamma={g_:7.3f} | 各 agent 在 cmin 处的斜率 {['%+.4f' % s for s in slopes]}"
          f" | 最坏 {'<0 非单调' if min(slopes) < 0 else '>=0 单调'}")

# ===== 校验 2：P=0、固定历史、局部端点阈值 gamma_dag =====================
rule()
print("校验 2  P=0 固定历史单智能体端点阈值 gamma_dag = B*max_i(kappa_i-(rho/n)*g_i)/(cmin+cmax)")
gamma_dag = B * max(k - RHO_N * 0.0 for k in KAPPA) / (CMIN + CMAX)
print(f"  g=0 时 gamma_dag = {B * max(KAPPA):.4f} / {CMIN + CMAX:.3f} = {gamma_dag:.4f}")
for g_ in (gamma_dag - 0.03, gamma_dag + 0.03):
    br = [best_response(i, gamma=g_) for i in range(N)]
    print(f"  gamma={g_:8.4f} | best response = {['%.3f' % b for b in br]}"
          f" | 判定 {'非满贡献' if min(br) < CMAX - 1e-9 else '全员满贡献'}")
    if g_ < gamma_dag:
        check("P=0 局部阈值下方 cmin 为端点最优", min(br) < CMAX - 1e-9)
    else:
        check("P=0 局部阈值上方 cmax 为端点最优", min(br) > CMAX - 1e-9)
print("  => 在该 P=0 局部端点比较内，阈值两侧最优反应翻转，与定理2 一致")

# ===== 校验 3：罚金漏项反例（commander 2026-12-15 要求钉入）=================
rule()
print("校验 3  含罚金端点反例：B=0.85, cmin=0.1, cmax=1, kappa=0.1, rho*g=0, P=3")
B2, cmin2, cmax2, k2, delta2 = 0.85, 0.1, 1.0, 0.1, 0.9
P2 = 3.0
old_gamma_dag2 = B2 * k2 / (cmin2 + cmax2)  # 旧公式 B*kappa/(cmin+cmax)
print(f"  旧阈值 gamma_dag_old = B*kappa/(cmin+cmax) = {old_gamma_dag2:.6f}")


def endpoint_payoffs(gamma, penalty_triggers):
    """低贡献端 C(cmin)<B 时失败；满贡献端 C(cmax)>=B 时成功。"""
    d_hi = -k2 * cmax2 + gamma * cmax2 * cmax2 / B2
    d_lo = -k2 * cmin2 + gamma * cmin2 * cmin2 / B2
    r_hi = d_hi
    r_lo = d_lo - (P2 if penalty_triggers else 0.0)
    return r_hi, r_lo


# 3a. 旧端点差恒等式漏 P
g_a = 0.5
r_hi, r_lo = endpoint_payoffs(g_a, True)
old_diff_formula = delta2 * (-k2 + g_a * (cmin2 + cmax2) / B2)
actual_diff = r_hi - r_lo
print(f"  gamma={g_a}: R(1)={r_hi:.6f}, R(0.1)={r_lo:.6f}")
print(f"    旧式 Δ[-κ+γ(cmin+cmax)/B] = {old_diff_formula:.6f}")
print(f"    实际 R(1)-R(0.1)          = {actual_diff:.6f}  （差 = P = {P2}）")
check("3a 实际端点差 = 旧式差 + P", approx(actual_diff, old_diff_formula + P2, 1e-9))

# 3b. 旧 iff 的负向反例：gamma < 旧阈值 但实际 cmax 仍严格优于 cmin
g_b = 0.05
r_hi_b, r_lo_b = endpoint_payoffs(g_b, True)
old_says_optimal = g_b > old_gamma_dag2
actual_optimal = r_hi_b > r_lo_b
print(f"  gamma={g_b}: R(1)={r_hi_b:.6f}, R(0.1)={r_lo_b:.6f}")
print(f"    旧 iff 预测 cmax 严格最优? {old_says_optimal}")
print(f"    实际 cmax 严格优于 cmin?    {actual_optimal}")
check("3b 负向反例：旧 iff 失效（<阈值仍严格偏好 cmax）",
      (not old_says_optimal) and actual_optimal)

# 3c. 含罚金修正端点条件
corrected_threshold = (B2 * k2 - B2 * P2 / delta2) / (cmin2 + cmax2)
print(f"  修正端点阈值 = [Bκ - B*P/Δ]/(cmin+cmax) = {corrected_threshold:.6f}")
for g_c in (0.05, 0.5):
    r_hi_c, r_lo_c = endpoint_payoffs(g_c, True)
    actual_c = r_hi_c > r_lo_c
    pred_c = g_c > corrected_threshold
    check(f"3c 修正含罚金条件在 gamma={g_c} 成立", actual_c == pred_c and actual_c)

# 3d. P=0 特例下旧公式两侧成立
for g_d in (old_gamma_dag2 - 0.01, old_gamma_dag2 + 0.01):
    r_hi_d, r_lo_d = endpoint_payoffs(g_d, False)
    actual_d = r_hi_d > r_lo_d
    pred_d = g_d > old_gamma_dag2
    print(f"  P=0 校核 gamma={g_d:.6f}: actual={actual_d}, 旧公式={pred_d}")
    check(f"3d P=0 时旧局部阈值两侧成立（gamma={g_d:.4f}）", actual_d == pred_d)

# 3e. 固定续局 C=B、罚金完全不触发（I=0）：修正公式退化为旧阈值
corrected_no_trigger = (B2 * k2 - B2 * 0.0 / delta2) / (cmin2 + cmax2)
check("3e 无罚金触发 I=0 时修正阈值退化为旧阈值",
      approx(corrected_no_trigger, old_gamma_dag2, 1e-12))

print("  说明：gamma=0.5 时旧充分方向仍为真（两者都判 cmax）；漏项体现在")
print("        端点差少 P，旧 iff 的失败由 gamma=0.05 的反例暴露。")

# ===== 校验 4：原文 gamma 下界字面引用的退化情形 ==========================
rule()
print("校验 4  原文 gamma 下界 ((Lbar*B - rho/n) / (cmin/B)) 的退化情形")
paper_lb = (LBAR * B - RHO_N) / (CMIN / B)
print(f"  参数 rho/n={RHO_N} > Lbar*B={LBAR * B}  ->  下界 = {paper_lb:.4f} (<=0)")
g_bad = 0.5
brs = [best_response(i, gamma=g_bad) for i in range(N)]
print(f"  取 gamma={g_bad}（满足 > 下界 {max(paper_lb, 0):.3f}），R_i 为凸函数 ->")
print(f"  best response = {['%.3f' % b for b in brs]}，全员停在 cmin，末位成绩 {CMIN} < B={B}")
print("  => 若原文下界字面成立，其定理将允许'失败均衡'，与'全员满贡献'结论冲突；")
print("     疑为公式归一化差异，需核原件附录 B（见 04 待核清单第 1 条）")

# ===== 校验 5：罚金端点比较 P_hat ==========================================
rule()
print("校验 5  罚金端点比较：成功满贡献 vs 失败不贡献的 P_hat（独立端点比较）")
p_hat_formula = lambda gm: LBAR * DELTA - gm * DELTA * (CMIN + CMAX) / B
bound = LBAR * DELTA
print(f"  仅依赖成本的充分界 Lbar*(cmax-cmin) = {bound:.4f}")
print(f"  {'gamma':>8}  {'P_hat':>10}  {'P_hat<=0?':>10}")
for gm in (0.5, 2.0, 8.0):
    ph = p_hat_formula(gm)
    print(f"  {gm:8.3f}  {ph:10.4f}  {('是' if ph <= 0 else '否'):>10}")
print("  => 本校验只检查独立端点比较公式 P_hat；它不使用 gamma_dag。")
print("     gamma_dag 是 P=0 局部端点阈值，不能与 P_hat 互推，也不能推出 P>0 罚金冗余")

# ===== 校验 6：局部比较静态 gamma_dag(g) ==================================
rule()
print("校验 6  推论：局部阈值 gamma_dag(g) 随转移斜率 g 递减（rho/n 固定）")
print(f"  {'g':>5}  {'gamma_dag':>12}")
prev = None
for g_ in (0.0, 0.25, 0.5, 0.75, 1.0):
    val = B * max(k - RHO_N * g_ for k in KAPPA) / (CMIN + CMAX)
    print(f"  {g_:5.2f}  {val:12.4f}")
    if prev is not None:
        check(f"gamma_dag 在 g={g_} 处严格递减", val < prev)
    prev = val
print("  => 在 kappa_i>(rho/n)g_i 范围内局部阈值随 g 下降；")
print("     注意 PO/FO 标签不自动确定 g_i 的大小与排序，需具体转移函数/实验")

rule()
print(f"全部数值校验通过（{len(passed)} 条 ASSERT PASS），含 3b 负向反例与 3c 修正断言。")
