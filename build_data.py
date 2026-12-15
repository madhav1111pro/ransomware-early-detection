import json, numpy as np
o = json.load(open("results.json")); t = json.load(open("results_timesweep.json"))
S = list(o["E1"].keys())
f = lambda a, d=1: f"{a:.{d}f}"
pm = lambda v, d=1, sc=1: f"{v[0]*sc:.{d}f}±{v[1]*sc:.{d}f}"
short = ["Fixed 5 s window (baseline)", "Event K=25, raw alarm", "Event K=25 + EWMA (proposed)", "Proposed w/o pairing feats."]
T1 = []
for s, nm in zip(S, short):
    d = o["E1"][s]
    T1.append([nm, pm(d["det_rate"], 1, 100), pm(d["fpr"], 1, 100), pm(d["lost_mean"], 1), f(d["delay_median"][0], 2)])
macro = {}
for s in S:
    macro[s] = np.mean([v for k, v in o["per_benign"][s].items() if k != "file_vault"]) * 100
T1b = [f(macro[s], 1) for s in S]
ben = list(o["per_benign"][S[0]].keys())
T4 = [[b.replace("_", " ")] + [f(o["per_benign"][s][b] * 100, 0) for s in S[:3]] for b in ben]
E2 = []
for h, d in o["E2"].items():
    b = d[S[0]]; p = d[S[2]]
    E2.append([h.replace("_", " "), f(b["det_rate"][0]*100, 0), f(b["lost_mean"][0], 0), f(p["det_rate"][0]*100, 0), f(p["lost_mean"][0], 0)])
SW = []
for T in [1, 2, 5, 10, 20]:
    v = t[f"{T}|raw"]; SW.append([f"Time window, T = {T} s", f(v["fpr"][0]*100, 1), f(v["lost_mean"][0], 1)])
for K in [10, 25, 50, 100]:
    v = o["E4"][str(K)]; SW.append([f"Event window + EWMA, K = {K}", f(v["fpr"][0]*100, 1), f(v["lost_mean"][0], 1)])
json.dump(dict(T1=T1, T1b=T1b, T4=T4, E2=E2, SW=SW), open("paper_data.json", "w"), indent=1)
print(json.dumps(dict(T1=T1, T1b=T1b, T4=T4, E2=E2, SW=SW), indent=1))
from PIL import Image
for p in ["fig_files_lost.png", "fig_tradeoff.png"]: print(p, Image.open(p).size)
