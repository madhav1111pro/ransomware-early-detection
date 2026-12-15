"""Fair-comparison sweep: vary the fixed time-window length T (baseline family),
using exactly the same seeds / train-test splits as experiment.py."""
import json, sys, warnings
import numpy as np
warnings.filterwarnings("ignore")
from experiment import (make_set, fit, evaluate, summarize, windows_time, ALL)

out = []
for seed in [0, 1, 2, 3, 4]:
    tr, names = make_set(seed)
    rng = np.random.default_rng(seed + 999)
    idx = rng.permutation(len(tr)); cut = len(tr) // 2
    tri, tei = idx[:cut], idx[cut:]
    tr_tr = [tr[i] for i in tri]; te_tr = [tr[i] for i in tei]
    te_nm = [names[i] for i in tei]
    row = {}
    for T in [1, 2, 5, 10, 20]:
        w = (lambda e, T=T: windows_time(e, float(T)))
        clf = fit(tr_tr, w, ALL, seed)
        for mode, m in [("raw", 1), ("ewma", 2)]:
            s = summarize(evaluate(te_tr, te_nm, clf, w, ALL, mode, m=m))
            row[f"{T}|{mode}"] = dict(det_rate=s["det_rate"], fpr=s["fpr"],
                                      lost_mean=s["lost_mean"])
    out.append(row)
    print("seed", seed, "done", flush=True)
json.dump(out, open("results_timesweep_raw.json", "w"), indent=1)
