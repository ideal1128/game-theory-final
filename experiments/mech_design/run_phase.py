"""Phase sweep over the **surrogate** game in `game.py` (no LLM, no network, no cost).

This is an illustrative exercise, not a reduction of the training pipeline:

* reused from the pipeline: only the numeric parameter tuple
  (lam=0.30, gamma=1.5, P=1.5, rho/n=0.6, n=3, B=1) and the reward algebra;
* assumed here (not in the pipeline): continuous quality c_i = min(1, e_i),
  smooth quadratic cost lam*kappa_i*e_i^2, and a smooth indicator (C >= B);
* the pipeline is binary (c_i = 1[answer correct], C = c_last) and reports a
  0/1 accuracy, so surrogate "success" is a *proxy indicator*, not GSM8K accuracy.

The quantities plotted are therefore surrogate units: `gap_S` is a difference of proxy
indicators, `C` is a continuous quality level, and "cost" is a dimensionless quadratic sum.

Usage (from the repository root E:\\ds_workplace\\projects\\game-theory-final):
    python experiments/mech_design/run_phase.py
"""
import json
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from game import iterate_candidate, free_ride_index  # noqa: E402

LAM, RHO_N, GAM, PEN, B = 0.30, 0.60, 1.5, 1.5, 1.0
FIG = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "figures")
HERE = os.path.dirname(os.path.abspath(__file__))
COSTS = {"kappa = 1 (our pipeline uses a uniform cost)": [1.0, 1.0, 1.0],
         "kappa_n = 2 (counterfactual: harder last task)": [1.0, 1.0, 2.0]}
SHORT = {list(COSTS)[0]: "kappa = 1", list(COSTS)[1]: "kappa_n = 2"}


def pair(kind, kappa, gamma, P, B=B, rho_n=RHO_N, lam=LAM):
    sp = iterate_candidate(kind, kappa, gamma, P, B, lam=lam, rho_n=rho_n)
    pl = iterate_candidate(kind, kappa, 0.0, 0.0, B, lam=lam, rho_n=rho_n)
    return sp, pl


def gamma_curves():
    gammas = np.round(np.arange(0.0, 1.5001, 0.1), 3)
    out = {}
    for kind in ("last", "min", "mean"):
        for sname, kappa in COSTS.items():
            gS = np.zeros(len(gammas)); gC = np.zeros(len(gammas))
            res = np.zeros(len(gammas))
            for i, g in enumerate(gammas):
                sp, pl = pair(kind, kappa, float(g), PEN)
                gS[i] = float(sp["success_indicator"]) - float(pl["success_indicator"])
                gC[i] = sp["C"] - pl["C"]
                res[i] = max(sp["br_residual"], pl["br_residual"])
            out[(kind, sname)] = {"gamma": gammas, "gap_S": gS, "gap_C": gC, "br_residual": res}
    return out


def rho_curve():
    rhos = np.round(np.arange(0.05, 1.2001, 0.05), 3)
    out = {}
    for sname, kappa in COSTS.items():
        gS = np.zeros(len(rhos))
        res = np.zeros(len(rhos))
        for i, r in enumerate(rhos):
            sp, pl = pair("last", kappa, GAM, PEN, rho_n=float(r))
            gS[i] = float(sp["success_indicator"]) - float(pl["success_indicator"])
            res[i] = max(sp["br_residual"], pl["br_residual"])
        out[sname] = {"rho_n": rhos, "gap_S": gS, "br_residual": res}
    return out


def effort_rows():
    rows = []
    for kind in ("last", "min", "mean"):
        for sname, kappa in COSTS.items():
            sp, pl = pair(kind, kappa, GAM, PEN)
            sp_cost = LAM * sum(k * e * e for k, e in zip(kappa, sp["effort"]))
            pl_cost = LAM * sum(k * e * e for k, e in zip(kappa, pl["effort"]))
            rows.append({"kind": kind, "cost_profile": sname,
                         "sp_effort": [round(float(x), 4) for x in sp["effort"]],
                         "pl_effort": [round(float(x), 4) for x in pl["effort"]],
                         "sp_C": round(float(sp["C"]), 4), "pl_C": round(float(pl["C"]), 4),
                         "sp_proxy_success": sp["success_indicator"],
                         "pl_proxy_success": pl["success_indicator"],
                         "sp_cost": round(float(sp_cost), 4), "pl_cost": round(float(pl_cost), 4),
                         "sp_br_residual": round(sp["br_residual"], 4),
                         "pl_br_residual": round(pl["br_residual"], 4),
                         "sp_fri": round(free_ride_index(kappa, sp["effort"]), 3),
                         "pl_fri": round(free_ride_index(kappa, pl["effort"]), 3),
                         "e_star_plain_last_analytic": round(RHO_N / (2 * LAM * kappa[-1]), 3)})
    return rows


def main():
    os.makedirs(FIG, exist_ok=True)
    gc = gamma_curves(); rc = rho_curve(); eff = effort_rows()

    fig, axes = plt.subplots(1, 3, figsize=(14, 4.3))
    ax = axes[0]
    for (kind, sname), d in gc.items():
        if kind == "last":
            ax.step(d["gamma"], d["gap_S"], where="mid", lw=1.7,
                    ls="-" if sname == list(COSTS)[0] else "--",
                    label=f"last, {SHORT[sname]}")
            bad = d["br_residual"] > 0.005
            ax.scatter(d["gamma"][bad], d["gap_S"][bad], marker="x", s=42, color="0.35",
                       zorder=3, label="not a fixed point (residual 0.169)")
    ax.axhline(0, color="0.4", lw=0.8)
    ax.set_xlabel(r"$\gamma$ (synergy coefficient)")
    ax.set_ylabel("proxy success gap (surrogate units)")
    ax.set_title("Surrogate, C = c_last: uniform cost gives\nno proxy gap; a harder last task gives one")
    ax.legend(fontsize=7)

    ax = axes[1]
    for sname, d in rc.items():
        ax.plot(d["rho_n"], d["gap_S"], lw=1.7, label=SHORT[sname])
        bad = d["br_residual"] > 0.005
        if bad.any():
            ax.scatter(d["rho_n"][bad], d["gap_S"][bad], marker="x", s=30, color="0.35",
                       zorder=3)
    ax.axvline(RHO_N, color="#c0504d", ls=":", lw=1.2)
    ax.text(RHO_N + 0.02, 0.55, r"pipeline $\rho/n$ = 0.6" + "\n" + r"= $2\lambda$ (boundary)",
            fontsize=8, color="#c0504d")
    ax.set_xlabel(r"$\rho/n$ (public-good share per agent)")
    ax.set_ylabel("proxy success gap (surrogate units)")
    ax.set_title("Surrogate, C = c_last, gamma = 1.5: the gap needs\nan interior optimum for the last agent")
    ax.legend(fontsize=7, loc="lower right")

    ax = axes[2]
    for (kind, sname), d in gc.items():
        if sname == list(COSTS)[0]:
            ax.step(d["gamma"], d["gap_S"], where="mid", lw=1.7, label=f"aggregate = {kind}")
    ax.axhline(0, color="0.4", lw=0.8)
    ax.set_xlabel(r"$\gamma$ (synergy coefficient)")
    ax.set_ylabel("proxy success gap (surrogate units)")
    ax.set_title("Surrogate, uniform cost: min/mean show a gap,\nlast is flat in this exercise")
    ax.legend(fontsize=8, loc="lower right")
    fig.tight_layout()
    fig.savefig(os.path.join(FIG, "mech-identifiability.png"), dpi=170)
    plt.close(fig)

    fig, axes = plt.subplots(1, 3, figsize=(12, 4.0), sharey=True)
    for ax, kind in zip(axes, ("last", "min", "mean")):
        for j, sname in enumerate(COSTS):
            r = next(x for x in eff if x["kind"] == kind and x["cost_profile"] == sname)
            base = np.arange(3) + (j - 0.5) * 0.42
            ax.bar(base - 0.1, r["pl_effort"], 0.2, color="0.65",
                   label="ablation" if j == 0 else None)
            ax.bar(base + 0.1, r["sp_effort"], 0.2, color="#c0504d",
                   label="SPGG" if j == 0 else None)
            ax.text(base[0], 1.05, "kappa=1" if j == 0 else "kappa_n=2", fontsize=7,
                    ha="center", color="0.35")
        ax.set_xticks(np.arange(3)); ax.set_xticklabels(["agent 1", "agent 2", "agent 3"])
        ax.set_ylim(0, 1.16); ax.set_title(f"surrogate, aggregate = {kind}")
    axes[0].set_ylabel("surrogate effort e_i")
    axes[0].legend(fontsize=8, loc="upper left")
    fig.tight_layout()
    fig.savefig(os.path.join(FIG, "mech-effort-shift.png"), dpi=170)
    plt.close(fig)

    def cvt(d):
        if isinstance(d, dict):
            return {(" | ".join(k) if isinstance(k, tuple) else k): cvt(v) for k, v in d.items()}
        if isinstance(d, np.ndarray):
            return np.round(d.astype(float), 4).tolist()
        if isinstance(d, (np.floating, np.integer)):
            return d.item()
        return d

    with open(os.path.join(HERE, "phase_results.json"), "w", encoding="utf-8") as f:
        json.dump(cvt({"note": "surrogate exercise, not a pipeline reduction",
                       "constants": {"lam": LAM, "rho_n": RHO_N, "gamma": GAM, "P": PEN, "B": B,
                                     "grid_step": 0.005, "alpha": 0.35, "start": 0.4, "rounds": 80},
                       "gamma_curves": gc, "rho_curve": rc, "effort": eff}),
                  f, ensure_ascii=False, indent=1)
    for (kind, sname), d in gc.items():
        print(f"{kind:5s} {SHORT[sname]:10s} proxy gap max {d['gap_S'].max():.2f} "
              f"C gap max {np.abs(d['gap_C']).max():.3f} BR resid max {d['br_residual'].max():.4f}")
    for sname, d in rc.items():
        nz = [round(float(x), 3) for x, g in zip(d["rho_n"], d["gap_S"]) if g != 0]
        print(f"rho sweep {SHORT[sname]}: nonzero proxy gap at rho_n {nz[:2]} ... "
              f"{nz[-2:] if len(nz) > 2 else ''}; BR resid max {d['br_residual'].max():.4f}")
    for r in eff:
        print(r)


if __name__ == "__main__":
    main()
