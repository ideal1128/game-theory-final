"""Local, network-free checks for the surrogate mechanism exercise.

Run from the repository root:
    python experiments/mech_design/selftest.py      (exit 0 == every check passed)

These checks pin down the claims the write-up is allowed to make:

1. the analytic corner for the *last* agent (plain e* = rho_n/(2*lam*kappa_n)) agrees with the
   raw-best-response corner check at the grid resolution;
2. the damped iteration ends at a point that is a best response to itself (residual <= grid step);
3. adding the synergy term never lowers any agent's surrogate effort (componentwise);
4. the surrogate cost is the plain quadratic sum and grows with the last agent's cost;
5. the REAL v5 data do **not** show a zero success difference (guard against the overclaim
   "success gap is always 0" / "the theory predicts zero");
6. `game.py` still declares itself a surrogate, not a pipeline reduction.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from game import GRID, iterate_candidate  # noqa: E402

LAM, RHO_N, GAM, PEN, B = 0.30, 0.60, 1.5, 1.5, 1.0
HERE = os.path.dirname(os.path.abspath(__file__))
RUNS = os.path.join(os.path.dirname(os.path.dirname(HERE)), "runs", "spgg_runs")
checks = []


def check(name, cond, detail=""):
    checks.append((name, bool(cond), detail))
    print(("PASS " if cond else "FAIL ") + name + ("  " + detail if detail else ""))


def succ(path):
    hit = total = 0
    with open(path, encoding="utf-8") as f:
        for line in f:
            r = json.loads(line)
            total += 1
            hit += 1 if r["last_correct"] > 0 else 0
    return hit, total


def main():
    # 1. analytic corner
    pl = iterate_candidate("last", [1.0, 1.0, 1.0], 0.0, 0.0, B, lam=LAM, rho_n=RHO_N)
    check("analytic corner: plain last e* = rho_n/(2*lam*1) = 1.0",
          abs(pl["effort"][-1] - min(1.0, RHO_N / (2 * LAM))) <= GRID[1] - GRID[0] + 1e-9,
          f"got {pl['effort'][-1]:.4f}")
    pl2 = iterate_candidate("last", [1.0, 1.0, 2.0], 0.0, 0.0, B, lam=LAM, rho_n=RHO_N)
    check("analytic corner: plain last e* = rho_n/(2*lam*2) = 0.5",
          abs(pl2["effort"][-1] - min(1.0, RHO_N / (2 * LAM * 2.0))) <= GRID[1] - GRID[0] + 1e-9,
          f"got {pl2['effort'][-1]:.4f}")

    # 2. best-response residual at the final iterate
    worst = 0.0
    for kind in ("last", "min", "mean"):
        for kappa in ([1.0, 1.0, 1.0], [1.0, 1.0, 2.0]):
            for gamma, P in ((0.0, 0.0), (GAM, PEN)):
                r = iterate_candidate(kind, kappa, gamma, P, B, lam=LAM, rho_n=RHO_N)
                worst = max(worst, r["br_residual"])
    check("damped iterate is a self best response (residual <= grid step)",
          worst <= GRID[1] - GRID[0] + 1e-12, f"worst residual {worst:.6f}")

    # 2b. the known cycle is reported, not hidden (gamma = 0.3, last aggregation)
    cyc = iterate_candidate("last", [1.0, 1.0, 1.0], 0.3, PEN, B, lam=LAM, rho_n=RHO_N)
    check("known gamma=0.3 cycle is reported with residual > 0.1 (not a fixed point)",
          cyc["br_residual"] > 0.1, f"residual {cyc['br_residual']:.4f}")
    good = iterate_candidate("last", [1.0, 1.0, 1.0], GAM, PEN, B, lam=LAM, rho_n=RHO_N)
    check("gamma=1.5 point is a fixed point (per-point claim, not global)",
          good["br_residual"] <= GRID[1] - GRID[0] + 1e-12,
          f"residual {good['br_residual']:.6f}")

    # 3. synergy weakly raises every agent's effort
    ok = True
    for kind in ("last", "min", "mean"):
        for kappa in ([1.0, 1.0, 1.0], [1.0, 1.0, 2.0]):
            sp = iterate_candidate(kind, kappa, GAM, PEN, B, lam=LAM, rho_n=RHO_N)
            pl = iterate_candidate(kind, kappa, 0.0, 0.0, B, lam=LAM, rho_n=RHO_N)
            if any(s < p - 1e-12 for s, p in zip(sp["effort"], pl["effort"])):
                ok = False
    check("SPGG effort >= ablation effort componentwise", ok)

    # 4. cost is the quadratic sum and increases with kappa_n
    kappa = [1.0, 1.0, 2.0]
    sp = iterate_candidate("last", kappa, GAM, PEN, B, lam=LAM, rho_n=RHO_N)
    cost = LAM * sum(k * e * e for k, e in zip(kappa, sp["effort"]))
    check("surrogate cost = lam * sum(kappa_i * e_i^2)", abs(cost - 1.2) < 1e-6, f"cost {cost:.4f}")
    check("cost increases with the last agent's cost weight",
          cost > LAM * sum(e * e for e in sp["effort"]) + 1e-9)

    # 5. the real data are NOT a zero gap
    f_sp = os.path.join(RUNS, "v5eval-spgg.json.raw.jsonl")
    f_pl = os.path.join(RUNS, "v5eval-plain.json.raw.jsonl")
    if os.path.exists(f_sp) and os.path.exists(f_pl):
        hs, n = succ(f_sp)
        hp, _ = succ(f_pl)
        gap = hs / n - hp / n
        check("real v5 success gap is negative and non-zero (no 'always zero' claim)",
              gap < -0.01, f"spgg {hs}/{n} vs plain {hp}/{n}, gap {gap:+.3f}")
    else:
        check("real v5 raw files present for the non-zero-gap check", False, "files missing")

    # 6. self-description guard
    src = open(os.path.join(HERE, "game.py"), encoding="utf-8").read()
    check("game.py declares itself a surrogate, not a pipeline reduction",
          "NOT reproduce" in src and "surrogate" in src.lower())

    bad = [c for c in checks if not c[1]]
    print(f"\n{len(checks) - len(bad)}/{len(checks)} checks passed")
    if bad:
        print("FAILED: " + ", ".join(c[0] for c in bad))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
