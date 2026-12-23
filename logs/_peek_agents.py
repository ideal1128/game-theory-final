import json,collections
rows=[json.loads(l) for l in open(r"runs\v7-spgg\raw.jsonl",encoding="utf-8") if '"final_oos"' in l][:6]
for r in rows: print(r["qid"], repr(r["agent"]), r["phase"], round(r["c_val"],3), r["k_samples"], r["samples"])
