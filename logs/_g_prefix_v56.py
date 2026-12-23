import json, collections, statistics, glob, os
def scan(tag):
    out=[]
    for path in glob.glob(fr"runs\{tag}\raw.jsonl"):
        d=collections.defaultdict(dict)
        with open(path,encoding="utf-8") as f:
            for line in f:
                r=json.loads(line)
                if r.get("phase") in ("baseline","final","final_oos"):
                    d[(r["phase"],r["qid"])][int(r["agent"])]=r
        for phase in ("baseline","final","final_oos"):
            buckets=collections.defaultdict(lambda:[0,0]); xs=[];ys=[]
            for (ph,qid),ag in d.items():
                if ph!=phase or len(ag)!=3: continue
                ok0=ag[0]["correct"]; ok1=ag[1]["correct"]; ok2=ag[2]["correct"]
                key="both_ok" if (ok0 and ok1) else ("both_bad" if (not ok0 and not ok1) else "mixed")
                buckets[key][0]+=1; buckets[key][1]+=ok2
                xs.append((ok0+ok1)/2); ys.append(ok2)
            if not xs: continue
            n=len(xs); mx=statistics.mean(xs); my=statistics.mean(ys)
            cov=sum((a-mx)*(b-my) for a,b in zip(xs,ys))/n
            sd=(statistics.pstdev(xs)*statistics.pstdev(ys)) or 1
            print(f"{tag:12s} {phase:9s} n={n} last={my:.3f} corr={cov/sd:+.3f} "
                  + " ".join(f"{k}:{buckets[k][1]/buckets[k][0]:.2f}({buckets[k][0]})" for k in ("both_ok","mixed","both_bad")))
for tag in sorted(os.path.basename(p.rstrip('\\')) for p in glob.glob(r"runs\v5*")):
    scan(tag)
for tag in sorted(os.path.basename(p.rstrip('\\')) for p in glob.glob(r"runs\v6*")):
    scan(tag)
