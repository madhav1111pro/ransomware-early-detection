import json, numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
o = json.load(open("results.json")); t = json.load(open("results_timesweep.json"))
Ks = sorted(int(k) for k in o["E4"])
ev_x = [o["E4"][str(k)]["fpr"][0]*100 for k in Ks]; ev_y = [o["E4"][str(k)]["lost_mean"][0] for k in Ks]
Ts = [1,2,5,10,20]
tm_x = [t[f"{T}|raw"]["fpr"][0]*100 for T in Ts]; tm_y = [t[f"{T}|raw"]["lost_mean"][0] for T in Ts]
fig, ax = plt.subplots(figsize=(3.5, 2.5), dpi=300)
ax.plot(tm_x, tm_y, "s--", ms=3.5, lw=1, color="#d62728", label="Fixed time window")
ax.plot(ev_x, ev_y, "o-", ms=3.5, lw=1, color="#1f77b4", label="Event window + EWMA (proposed)")
for T, x, y in zip(Ts, tm_x, tm_y): ax.annotate(f"{T}s", (x, y), fontsize=5, xytext=(3, 3), textcoords="offset points")
for K, x, y in zip(Ks, ev_x, ev_y): ax.annotate(f"K={K}", (x, y), fontsize=5, xytext=(3, -8), textcoords="offset points")
ax.set_yscale("log"); ax.set_xlabel("Benign-process false-alarm rate (%)", fontsize=7)
ax.set_ylabel("Mean files encrypted before alarm", fontsize=7)
ax.tick_params(labelsize=6); ax.legend(fontsize=5.5, frameon=False)
ax.spines[["top","right"]].set_visible(False); fig.tight_layout(); fig.savefig("fig_tradeoff.png")
