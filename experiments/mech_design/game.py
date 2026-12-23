"""A deliberately small **surrogate** game used to illustrate mechanism-level saturation.

This module does NOT reproduce the training pipeline. What it reuses from
`experiments/spgg_train/config.py` is only the numeric parameter tuple
(lam=0.30, gamma=1.5, P=1.5, rho/n=0.6, n=3, B=1) plus the algebra of the reward:

    plain  R_i = -lam*kappa_i*e_i^2 + rho_n*C
    spgg   R_i = -lam*kappa_i*e_i^2 + gamma*(c_i/B)*c_i + rho_n*C - P*1(C<B)

What it *adds as assumptions* (and the real pipeline does not have these):

    A1  c_i = min(1, e_i)              continuous, deterministic "quality ~ effort" map
    A2  cost_i = lam*kappa_i*e_i^2     smooth quadratic; the pipeline uses lam*min(1,tokens/512)^2
    A3  success := (C >= B)            a smooth threshold on a continuous C
        aggregate(c) in {last, min, mean}

In the pipeline, by contrast, c_i = 1[extract_number(answer) == gold] is **binary**,
C = c_last, success = (last agent answered correctly), and effort enters only through tokens.
So this module is an *illustration of one possible mechanism geometry*, not a reduction of the
LLM pipeline. Its numbers are surrogate units, not dollars and not percentage points.

The equilibrium object returned is a damped best-response **candidate**, with its best-response
residual reported (`br_residual`); the penalty indicator at C = B is discontinuous, so a cycle is
possible and the residual is the honest check. Nothing here is an analytic theorem.
"""
import numpy as np

GRID = np.linspace(0.0, 1.0, 201)  # 0.005 resolution


def aggregate(kind, c):
    if kind == "last":
        return float(c[-1])
    if kind == "min":
        return float(np.min(c))
    if kind == "mean":
        return float(np.mean(c))
    raise ValueError(kind)


def payoffs(kind, kappa, gamma, P, B, lam=1.0, rho_n=1.5, i=None, others=None):
    """Payoff of agent i over the effort grid, holding every other agent at `others`."""
    n = len(kappa)
    vals = np.empty_like(GRID)
    o = np.asarray(others, dtype=float)
    for g, e in enumerate(GRID):
        c = np.empty(n)
        for j in range(n):
            c[j] = e if j == i else min(1.0, o[j])
        C = aggregate(kind, c)
        r = -lam * kappa[i] * e * e + rho_n * C - P * (1.0 if C < B else 0.0)
        if gamma > 0.0:
            r += gamma * (c[i] / B) * c[i]
        vals[g] = r
    return vals


def best_response(kind, kappa, gamma, P, B, i, others, lam=1.0, rho_n=1.5):
    vals = payoffs(kind, kappa, gamma, P, B, lam=lam, rho_n=rho_n, i=i, others=others)
    return float(GRID[int(np.argmax(vals))])


def iterate_candidate(kind, kappa, gamma, P, B, lam=1.0, rho_n=1.5,
                      rounds=80, alpha=0.35, start=0.4):
    """Damped best-response iteration from a fixed, explicit initial condition.

    Returns the final iterate plus the max best-response residual (grid step units).
    """
    n = len(kappa)
    e = np.full(n, start, dtype=float)
    for _ in range(rounds):
        new = e.copy()
        for i in range(n):
            others = e.copy()
            others[i] = 0.0
            br = best_response(kind, kappa, gamma, P, B, i, others, lam=lam, rho_n=rho_n)
            new[i] = (1.0 - alpha) * e[i] + alpha * br
        e = new
    resid = 0.0
    for i in range(n):
        others = e.copy()
        others[i] = 0.0
        br = best_response(kind, kappa, gamma, P, B, i, others, lam=lam, rho_n=rho_n)
        resid = max(resid, abs(e[i] - br))
    c = np.minimum(1.0, e)
    C = aggregate(kind, c)
    return {"effort": e, "C": C, "success_indicator": bool(C >= B - 1e-9),
            "kappa": np.asarray(kappa, float), "br_residual": float(resid),
            "initial": float(start), "rounds": rounds}


def free_ride_index(kappa, effort):
    k = np.asarray(kappa, float)
    f = np.asarray(effort, float)
    if k.std() == 0 or f.std() == 0:
        return 0.0
    return float(np.corrcoef(k, f)[0, 1])
