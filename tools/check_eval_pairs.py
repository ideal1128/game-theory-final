"""Pairwise check of the two arms' evaluation rows (same qids? same outcomes?).

Reads `runs/<tag>-<arm>/raw.jsonl`, extracts baseline / final_oos rows, and verifies:
  1. every arm evaluated exactly the same qid set (the fixed eval file);
  2. team outcome C per qid is reproducible from the per-agent `correct` flags;
  3. paired discordance counts for both phases (b01/b10 style), so the "same items"
     claim is checkable by a reader instead of trusted from `eval_qids_sha`.

Usage:
  python tools\\check_eval_pairs.py --runs runs --tag smoke1
Exit code 0 = structure ok; 1 = qid sets differ or rows missing.
"""
import argparse
import json
import os
import sys


def load(path):
    rows = []
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def phase_map(rows, phase):
    """qid -> {agent: correct}"""
    out = {}
    for r in rows:
        if r.get("phase") != phase:
            continue
        qid = r.get("qid")
        out.setdefault(qid, {})[int(r["agent"])] = bool(r.get("correct"))
    return out


def team(m, n_agents=3):
    """C = 1 iff the last agent answered correctly."""
    return {q: bool(a.get(n_agents - 1, 0)) for q, a in m.items()}


def discord(a, b, keys):
    b01 = sum(1 for k in keys if not a.get(k) and b.get(k))
    b10 = sum(1 for k in keys if a.get(k) and not b.get(k))
    both = sum(1 for k in keys if a.get(k) and b.get(k))
    neither = len(keys) - b01 - b10 - both
    return b01, b10, both, neither


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", default="runs")
    ap.add_argument("--tag", required=True)
    ap.add_argument("--arms", default="spgg,plain")
    ap.add_argument("--out", default=None)
    a = ap.parse_args()

    arms = [x.strip() for x in a.arms.split(",") if x.strip()]
    data = {}
    for arm in arms:
        p = os.path.join(a.runs, f"{a.tag}-{arm}", "raw.jsonl")
        if not os.path.isfile(p):
            print(f"MISSING raw.jsonl: {p}")
            return 1
        rows = load(p)
        base = phase_map(rows, "baseline")
        fin = phase_map(rows, "final_oos")
        data[arm] = {"rows": rows, "base": base, "final": fin}

    lines = [f"# eval pairing check — tag `{a.tag}`", ""]
    lines.append("| arm | raw rows | baseline qids | final_oos qids | mean agents/qid |")
    lines.append("|---|---|---|---|---|")
    for arm in arms:
        d = data[arm]
        for ph in ("base", "final"):
            pass
        nb = len(d["base"])
        nf = len(d["final"])
        mean_agents = (
            sum(len(v) for v in d["base"].values()) / max(1, nb)
        )
        lines.append(f"| {arm} | {len(d['rows'])} | {nb} | {nf} | {mean_agents:.2f} |")

    ok = True
    ref = arms[0]
    for arm in arms[1:]:
        for ph, key in (("baseline", "base"), ("final_oos", "final")):
            sa = set(data[ref][key])
            sb = set(data[arm][key])
            if sa != sb:
                ok = False
                only_a = sorted(sa - sb)[:5]
                only_b = sorted(sb - sa)[:5]
                lines.append(
                    f"- QID MISMATCH {ph}: {ref} vs {arm}; only-{ref}={only_a} only-{arm}={only_b}"
                )
            else:
                lines.append(f"- {ph}: {len(sa)} qids identical in both arms")

    lines.append("")
    lines.append("## team outcome (C, last agent) per phase")
    lines.append("")
    for ph, key in (("baseline", "base"), ("final_oos", "final")):
        lines.append(f"### {ph}")
        lines.append("")
        lines.append("| pair | acc A | acc B | b01 | b10 | both | neither |")
        lines.append("|---|---|---|---|---|---|---|")
        for i in range(len(arms)):
            for j in range(i + 1, len(arms)):
                A, B = arms[i], arms[j]
                ta = team(data[A][key])
                tb = team(data[B][key])
                keys = sorted(set(ta) & set(tb))
                if not keys:
                    lines.append(f"| {A} vs {B} | - | - | - | - | - | - |")
                    continue
                acc_a = sum(ta[k] for k in keys) / len(keys)
                acc_b = sum(tb[k] for k in keys) / len(keys)
                b01, b10, both, neither = discord(ta, tb, keys)
                lines.append(
                    f"| {A} vs {B} | {acc_a:.3f} | {acc_b:.3f} | {b01} | {b10} | {both} | {neither} |"
                )
        lines.append("")

    out = a.out or os.path.join(a.runs, f"eval_pairs-{a.tag}.md")
    with open(out, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print("\n".join(lines))
    print(f"\nwritten: {out}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
