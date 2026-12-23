import json, collections, statistics
def load(arm, phase):
    runs=collections.defaultdict(dict)
    with open(fr"runs\v7-{arm}\raw.jsonl",encoding="utf-8") as f:
        for line in f:
            r=json.loads(line)
            if r.get("phase")==phase:
                runs[r["qid"]][int(r["agent"])]=r
    trips=[]
    for qid,ag in runs.items():
        if len(ag)!=3: continue
        c1=ag[0]["samples"]["corrects"]; c2=ag[1]["samples"]["corrects"]; c3=ag[2]["samples"]["corrects"]
        for j in range(min(len(c1),len(c2),len(c3))):
            trips.append((qid, c1[j], c2[j], c3[j]))
    return trips
for arm in ("spgg","plain"):
    for phase in ("baseline","final_oos"):
        t=load(arm,phase)
        byq=collections.defaultdict(list)
        for q,a,b,c in t: byq[q].append((a,b,c))
        num=den=0; items=0
        for q,rows in byq.items():
            hi=[c for a,b,c in rows if a==1 and b==1]
            lo=[c for a,b,c in rows if a==0 and b==0]
            if hi and lo:
                items+=1; num+=statistics.mean(hi)-statistics.mean(lo); den+=1
        hi_all=[c for q,a,b,c in t if a==1 and b==1]
        lo_all=[c for q,a,b,c in t if a==0 and b==0]
        print(f"{arm} {phase}: runs={len(t)} items_with_variation={items} "
              f"P(last|both_ok)={statistics.mean(hi_all):.3f}(n={len(hi_all)}) "
              f"P(last|both_bad)={statistics.mean(lo_all):.3f}(n={len(lo_all)}) "
              f"within-item diff={num/den:+.3f}")
