import json, collections, statistics
def load(arm):
    d=collections.defaultdict(dict)
    with open(fr"runs\v7-{arm}\raw.jsonl",encoding="utf-8") as f:
        for line in f:
            r=json.loads(line)
            if r.get("phase") in ("baseline","final_oos"):
                d[(r["phase"],r["qid"])][int(r["agent"])]=r
    return d
for arm in ("spgg","plain"):
    d=load(arm)
    for phase in ("baseline","final_oos"):
        buckets=collections.defaultdict(lambda:[0,0])
        xs=[];ys=[]
        for (ph,qid),ag in d.items():
            if ph!=phase or len(ag)!=3: continue
            c0,c1=ag[0]["c_val"],ag[1]["c_val"]
            lc=ag[2]["c_val"]
            s=(c0+c1)/2
            key="both_ok" if (c0>=1 and c1>=1) else ("both_bad" if (c0<=0 and c1<=0) else "mixed")
            buckets[key][0]+=1; buckets[key][1]+=lc
            xs.append(s); ys.append(lc)
        n=len(xs); mx=statistics.mean(xs); my=statistics.mean(ys)
        cov=sum((a-mx)*(b-my) for a,b in zip(xs,ys))/n
        sd=(statistics.pstdev(xs)*statistics.pstdev(ys)) or 1
        parts=[f"{k}:{buckets[k][1]/buckets[k][0]:.2f}(n={buckets[k][0]})" for k in ("both_ok","mixed","both_bad")]
        print(f"{arm:6s} {phase:9s} n={n} meanC_last={my:.3f} corr={cov/sd:+.3f} | " + " ".join(parts))
