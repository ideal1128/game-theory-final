import json, statistics as st
from pathlib import Path
runs=Path("runs")
def rows(tag):
    out={}
    for a in ("spgg","plain"):
        rs=[json.loads(l) for l in (runs/f"{tag}-{a}"/"raw.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
        out[a]=rs
    return out
R=rows("v7")
def final(a):
    rs=R[a]
    return [r for r in rs if r.get("phase")=="final_oos"]
for a in ("spgg","plain"):
    rs=final(a)
    print(a, len(rs), sorted({r["qid"] for r in rs})[:3], "B" , rs[0].get("B"))
sp={r["qid"]:r for r in final("spgg")}
pl={r["qid"]:r for r in final("plain")}
q=sorted(set(sp)&set(pl))
B=0.6
cross=sum(1 for k in q if (sp[k]["C"]>=B)!=(pl[k]["C"]>=B))
print("quorum-crossing items:",cross,"of",len(q))
# gamma vs rho coefficient ratio
gam=1.5; B=0.6; rho_n=0.6
print("own-c coefficient: spgg gamma*2/B =",gam*2/B," plain rho/n =",rho_n," ratio",(gam*2/B)/rho_n)
# constant offsets
print("per-item constant for spgg when C<B: -(gamma) - P =",-(gam)-1.5)
