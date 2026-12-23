import json,collections
for arm in ("spgg","plain"):
    path=fr"runs\v7-{arm}\raw.jsonl"
    ev=[]
    with open(path,encoding="utf-8") as f:
        for line in f:
            r=json.loads(line)
            if r.get("phase") in ("baseline","eval","final_oos"):
                ev.append(r)
    print(arm,"eval rows",len(ev), "phases",collections.Counter(r["phase"] for r in ev))
    print(" keys", sorted(ev[0].keys()))
    break
