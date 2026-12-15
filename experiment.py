"""
Early-window behavioural ransomware detection: fixed time windows vs adaptive
event-count windows with smoothed (EWMA + persistence) alarms.

Run:  python experiment.py
Outputs: results.json, results_table.csv, fig_files_lost.png, fig_tradeoff.png
"""
import json, sys, time, warnings
warnings.filterwarnings('ignore')
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sim import gen_trace, BENIGN, RANSOM, READ, WRITE, CREATE, RENAME, DELETE

FEATS = ["n_ev", "frac_read", "frac_write", "frac_rename", "frac_delete",
         "frac_create", "mean_ent", "max_ent", "frac_hi_ent", "n_files",
         "n_dirs", "ext_frac", "ent_delta", "paired_frac", "hi_target_div",
         "rate"]
PAIR_FEATS = ["ent_delta", "paired_frac", "hi_target_div"]  # ablated in E3


def window_features(ev, lo, hi):
    op = ev["op"][lo:hi]; ent = ev["ent"][lo:hi]; lf = ev["lfile"][lo:hi]
    t = ev["t"][lo:hi]; n = len(op)
    if n == 0:
        return np.zeros(len(FEATS))
    w = op == WRITE; r = op == READ
    nw = max(int(w.sum()), 1)
    went = ent[w]
    hi_w = w & (ent > 7.5)
    n_hi = int(hi_w.sum())
    # pair read->write on the same logical file inside the window
    read_ent = {}
    for i in np.where(r)[0]:
        read_ent[lf[i]] = ent[i]
    deltas = [ent[i] - read_ent[lf[i]] for i in np.where(w)[0] if lf[i] in read_ent]
    paired_frac = len(deltas) / nw
    ent_delta = float(np.mean(deltas)) if deltas else 0.0
    hi_div = (len(set(lf[hi_w])) / n_hi) if n_hi else 0.0
    dur = max(t[-1] - t[0], 1e-3)
    return np.array([
        n, r.mean(), w.mean(), (op == RENAME).mean(), (op == DELETE).mean(),
        (op == CREATE).mean(), went.mean() if w.any() else 0.0,
        went.max() if w.any() else 0.0, n_hi / nw, len(set(lf)),
        len(set(ev["dir"][lo:hi])), ev["ext_change"][lo:hi].mean(),
        ent_delta, paired_frac, hi_div, n / dur])


def windows_time(ev, T=5.0):
    """non-overlapping fixed time windows -> list of (lo, hi)"""
    t = ev["t"]; out = []; start = 0; edge = t[0] + T
    for i in range(len(t)):
        if t[i] >= edge:
            out.append((start, i)); start = i
            while edge <= t[i]:
                edge += T
    if start < len(t):
        out.append((start, len(t)))
    return out


def windows_count(ev, K=25):
    n = len(ev["t"]); s = max(K // 2, 1)
    out = [(i, i + K) for i in range(0, max(n - K, 0) + 1, s)]
    return out if out else [(0, n)]


def build(traces, wfun, feat_idx):
    X, y, meta = [], [], []
    for ti, (ev, lab, st) in enumerate(traces):
        for (lo, hi) in wfun(ev):
            X.append(window_features(ev, lo, hi)[feat_idx])
            y.append(int(lab == 1 and ev["enc"][lo:hi].any()))
            meta.append((ti, lo, hi))
    return np.array(X), np.array(y), meta


def files_encrypted_before(ev, upto_idx):
    m = (ev["enc"][:upto_idx] == 1) & (ev["op"][:upto_idx] != READ)
    return len(set(ev["lfile"][:upto_idx][m]))


def evaluate(traces, names, clf, wfun, feat_idx, mode, alpha=0.5, tau=0.5, m=1):
    """mode 'raw': alarm at first window with p>=tau; 'ewma': smoothed + m consecutive."""
    res = []
    for ti, (ev, lab, st) in enumerate(traces):
        wins = wfun(ev)
        X = np.array([window_features(ev, lo, hi)[feat_idx] for lo, hi in wins])
        p = clf.predict_proba(X)[:, 1]
        alarm = None; s = 0.0; run = 0
        for k, (lo, hi) in enumerate(wins):
            if mode == "raw":
                fire = p[k] >= tau
            else:
                s = alpha * p[k] + (1 - alpha) * s if k else p[k]
                run = run + 1 if s >= tau else 0
                fire = run >= m
            if fire:
                alarm = hi; break
        total_enc = files_encrypted_before(ev, len(ev["t"]))
        if lab == 1:
            first_enc = int(np.argmax(ev["enc"] == 1))
            if alarm is None:
                lost, delay, det = total_enc, np.nan, 0
            else:
                lost = files_encrypted_before(ev, alarm)
                delay = max(ev["t"][alarm - 1] - ev["t"][first_enc], 0.0); det = 1
            res.append(dict(name=names[ti], ransom=1, det=det, lost=lost, delay=delay))
        else:
            res.append(dict(name=names[ti], ransom=0, det=int(alarm is not None),
                            lost=0, delay=np.nan))
    return res


def summarize(res):
    R = [r for r in res if r["ransom"]]; B = [r for r in res if not r["ransom"]]
    lost = np.array([r["lost"] for r in R], float)
    dl = np.array([r["delay"] for r in R], float)
    per_b = {}
    for nme in BENIGN:
        v = [r["det"] for r in B if r["name"] == nme]
        per_b[nme] = float(np.mean(v)) if v else np.nan
    return dict(det_rate=float(np.mean([r["det"] for r in R])),
                fpr=float(np.mean([r["det"] for r in B])),
                lost_mean=float(lost.mean()), lost_median=float(np.median(lost)),
                delay_median=float(np.nanmedian(dl)) if np.isfinite(dl).any() else np.nan,
                per_benign=per_b,
                per_ransom={n: float(np.mean([r["lost"] for r in R if r["name"] == n]))
                            for n in RANSOM})


def make_set(seed, n_per=40):
    rng = np.random.default_rng(seed)
    tr, names = [], []
    for p in BENIGN + RANSOM:
        for _ in range(n_per):
            tr.append(gen_trace(p, rng)); names.append(p)
    return tr, names


def fit(tr_tr, wfun, feat_idx, seed):
    X, y, _ = build(tr_tr, wfun, feat_idx)
    clf = RandomForestClassifier(n_estimators=60, max_depth=10, min_samples_leaf=3,
                                 class_weight="balanced", n_jobs=-1, random_state=seed)
    clf.fit(X, y)
    return clf


ALL = list(range(len(FEATS)))
NOPAIR = [i for i, f in enumerate(FEATS) if f not in PAIR_FEATS]
SCHEMES = {
    "Fixed 5 s window (baseline)": dict(w=lambda e: windows_time(e, 5.0), mode="raw", feats=ALL),
    "Event window K=25, raw alarm": dict(w=lambda e: windows_count(e, 25), mode="raw", feats=ALL),
    "Event window K=25 + EWMA/persistence (proposed)":
        dict(w=lambda e: windows_count(e, 25), mode="ewma", feats=ALL, m=2),
    "Proposed without pairing features (ablation)":
        dict(w=lambda e: windows_count(e, 25), mode="ewma", feats=NOPAIR, m=2),
}


def run_seed(seed):
    tr, names = make_set(seed)
    rng = np.random.default_rng(seed + 999)
    idx = rng.permutation(len(tr)); cut = len(tr) // 2
    tri, tei = idx[:cut], idx[cut:]
    tr_tr = [tr[i] for i in tri]; te_tr = [tr[i] for i in tei]
    te_nm = [names[i] for i in tei]
    out = {"E1": {}, "E2": {}, "E4": {}}
    # E1: in-distribution
    for nm, cfg in SCHEMES.items():
        clf = fit(tr_tr, cfg["w"], cfg["feats"], seed)
        out["E1"][nm] = summarize(evaluate(te_tr, te_nm, clf, cfg["w"], cfg["feats"],
                                           cfg["mode"], m=cfg.get("m", 1)))
    # E2: leave-one-ransomware-family-out (zero-day proxy), proposed vs baseline
    for held in RANSOM:
        tr_l = [t for t, n in zip(tr_tr, [names[i] for i in tri]) if n != held]
        te_l = [t for t, n in zip(te_tr, te_nm) if n == held or n in BENIGN]
        nm_l = [n for n in te_nm if n == held or n in BENIGN]
        out["E2"][held] = {}
        for nm in list(SCHEMES)[:3]:
            cfg = SCHEMES[nm]
            clf = fit(tr_l, cfg["w"], cfg["feats"], seed)
            s = summarize(evaluate(te_l, nm_l, clf, cfg["w"], cfg["feats"],
                                   cfg["mode"], m=cfg.get("m", 1)))
            out["E2"][held][nm] = dict(det_rate=s["det_rate"], fpr=s["fpr"],
                                       lost_mean=s["lost_mean"])
    # E4: window-size sweep for proposed scheme
    for K in [10, 25, 50, 100]:
        w = (lambda e, K=K: windows_count(e, K))
        clf = fit(tr_tr, w, ALL, seed)
        s = summarize(evaluate(te_tr, te_nm, clf, w, ALL, "ewma", m=2))
        out["E4"][K] = dict(det_rate=s["det_rate"], fpr=s["fpr"],
                            lost_mean=s["lost_mean"], lost_median=s["lost_median"])
    return out


if __name__ == "__main__":
    seeds = [int(x) for x in sys.argv[1:]] or [0, 1, 2, 3, 4]
    allres = []
    for sd in seeds:
        t0 = time.time(); allres.append(run_seed(sd))
        print(f"seed {sd} done in {time.time()-t0:.0f}s", flush=True)
    json.dump(allres, open("results_raw.json", "w"), indent=1, default=float)