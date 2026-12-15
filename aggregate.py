import json
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

R = json.load(open("results_raw.json"))
S = len(R)


def ms(vals):
    v = np.array(vals, float)
    return float(np.nanmean(v)), float(np.nanstd(v))


schemes = list(R[0]["E1"].keys())
out = {"n_seeds": S, "E1": {}, "E2": {}, "E4": {}, "per_benign": {}, "per_ransom": {}}
for s in schemes:
    d = {}
    for k in ["det_rate", "fpr", "lost_mean", "lost_median", "delay_median"]:
        d[k] = ms([r["E1"][s][k] for r in R])
    out["E1"][s] = d
    out["per_benign"][s] = {b: ms([r["E1"][s]["per_benign"][b] for r in R])[0]
                            for b in R[0]["E1"][s]["per_benign"]}
    out["per_ransom"][s] = {b: ms([r["E1"][s]["per_ransom"][b] for r in R])[0]
                            for b in R[0]["E1"][s]["per_ransom"]}
for held in R[0]["E2"]:
    out["E2"][held] = {}
    for s in R[0]["E2"][held]:
        out["E2"][held][s] = {k: ms([r["E2"][held][s][k] for r in R])
                              for k in ["det_rate", "fpr", "lost_mean"]}
for K in R[0]["E4"]:
    out["E4"][K] = {k: ms([r["E4"][K][k] for r in R])
                    for k in ["det_rate", "fpr", "lost_mean", "lost_median"]}
json.dump(out, open("results.json", "w"), indent=1)

# ---- print compact tables
print("E1 (mean over %d seeds; +-std)" % S)
for s, d in out["E1"].items():
    print(f"{s[:52]:52s} det={d['det_rate'][0]:.3f}±{d['det_rate'][1]:.3f} "
          f"fpr={d['fpr'][0]:.3f}±{d['fpr'][1]:.3f} "
          f"lost_mean={d['lost_mean'][0]:.1f}±{d['lost_mean'][1]:.1f} "
          f"lost_med={d['lost_median'][0]:.1f} delay_med={d['delay_median'][0]:.2f}s")
print("\nPer-benign FPR")
for s, d in out["per_benign"].items():
    print(s[:40], {k: round(v, 2) for k, v in d.items()})
print("\nPer-ransomware mean files lost")
for s, d in out["per_ransom"].items():
    print(s[:40], {k: round(v, 1) for k, v in d.items()})
print("\nE2 leave-one-family-out")
for h, d in out["E2"].items():
    for s, v in d.items():
        print(f"{h:15s} {s[:34]:34s} det={v['det_rate'][0]:.2f} fpr={v['fpr'][0]:.2f} lost={v['lost_mean'][0]:.1f}")
print("\nE4 window sweep")
for K, v in out["E4"].items():
    print(K, {k: (round(a, 3), round(b, 3)) for k, (a, b) in v.items()})

# ---- Figure 1: files lost per ransomware family, baseline vs proposed
short = {schemes[0]: "Fixed 5 s window", schemes[1]: "Event window, raw",
         schemes[2]: "Event window + EWMA (proposed)"}
fams = list(out["per_ransom"][schemes[0]].keys())
x = np.arange(len(fams)); w = 0.27
fig, ax = plt.subplots(figsize=(3.5, 2.5), dpi=300)
for i, s in enumerate(schemes[:3]):
    ax.bar(x + (i - 1) * w, [out["per_ransom"][s][f] for f in fams], w, label=short[s])
ax.set_xticks(x); ax.set_xticklabels([f.replace("_", "\n") for f in fams], fontsize=5.5)
ax.set_ylabel("Mean files encrypted\nbefore alarm", fontsize=7)
ax.tick_params(axis="y", labelsize=6); ax.legend(fontsize=5.5, frameon=False)
ax.spines[["top", "right"]].set_visible(False)
fig.tight_layout(); fig.savefig("fig_files_lost.png"); plt.close(fig)

# ---- Figure 2: window size trade-off
Ks = sorted(int(k) for k in out["E4"])
fig, ax = plt.subplots(figsize=(3.5, 2.3), dpi=300)
ax.errorbar(Ks, [out["E4"][str(k)]["lost_mean"][0] for k in Ks],
            yerr=[out["E4"][str(k)]["lost_mean"][1] for k in Ks], marker="o", ms=3,
            lw=1, capsize=2, color="#1f77b4")
ax.set_xlabel("Window length K (events)", fontsize=7)
ax.set_ylabel("Mean files encrypted\nbefore alarm", fontsize=7, color="#1f77b4")
ax.tick_params(labelsize=6)
ax2 = ax.twinx()
ax2.errorbar(Ks, [out["E4"][str(k)]["fpr"][0] for k in Ks],
             yerr=[out["E4"][str(k)]["fpr"][1] for k in Ks], marker="s", ms=3, lw=1,
             capsize=2, color="#d62728")
ax2.set_ylabel("Benign-process false-alarm rate", fontsize=7, color="#d62728")
ax2.tick_params(labelsize=6)
ax.spines[["top"]].set_visible(False); ax2.spines[["top"]].set_visible(False)
fig.tight_layout(); fig.savefig("fig_tradeoff.png"); plt.close(fig)