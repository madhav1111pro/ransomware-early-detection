"""
Synthetic file-I/O behaviour trace generator (numeric only).

No real ransomware or encryption code is involved. Each trace is a sequence of
abstract file-system events described by numbers (timestamp, operation type,
byte count, Shannon entropy of the data block, logical file id, ...).
Profiles are hand-designed to mimic the behavioural characteristics discussed in
the ransomware early-detection literature, so results are a controlled
proof-of-concept and NOT a substitute for evaluation on real samples.
"""
import numpy as np

READ, WRITE, CREATE, RENAME, DELETE = 0, 1, 2, 3, 4

BENIGN = ["editor", "compiler", "archiver", "media_export", "backup_copy",
          "av_scan", "sync_client", "encrypted_backup", "file_vault"]
RANSOM = ["fast_full", "partial", "slow_throttled", "delayed_start", "copy_delete", "encoded"]


def _clip_ent(x):
    return np.clip(x, 0.0, 8.0)


def _events(n):
    return {k: np.zeros(n) for k in
            ["t", "op", "nbytes", "ent", "file", "dir", "ext_change", "enc"]}


def _core(profile, rng):
    """Return (events_dict, label, encrypt_start_index or None)."""
    n_files = int(rng.integers(150, 400))
    doc_ent = rng.uniform(3.5, 6.0, n_files)            # entropy of original files
    comp = rng.random(n_files) < 0.30                    # already-compressed originals
    doc_ent[comp] = rng.uniform(7.0, 7.8, comp.sum())
    dirs = rng.integers(0, int(rng.integers(5, 40)), n_files)
    rows = []  # (t, op, nbytes, ent, file, dir, ext_change, enc)
    t = 0.0

    def add(op, nb, ent, f, d, ext=0, enc=0):
        rows.append((t, op, nb, float(_clip_ent(ent)), f, d, ext, enc))

    label = 1 if profile in RANSOM else 0
    start_idx = None

    if profile == "editor":
        for i in range(int(rng.integers(60, 200))):
            f = int(rng.integers(0, n_files)); t += rng.exponential(2.0)
            add(READ, 4e3, doc_ent[f] + rng.normal(0, .2), f, dirs[f])
            t += rng.exponential(1.5)
            add(WRITE, 4e3, doc_ent[f] + rng.normal(0, .2), f, dirs[f])
    elif profile == "compiler":
        for i in range(int(rng.integers(150, 400))):
            f = int(rng.integers(0, n_files)); t += rng.exponential(.05)
            add(READ, 2e4, rng.uniform(4.0, 5.5), f, dirs[f])
            t += rng.exponential(.03)
            add(WRITE, 3e4, rng.uniform(5.0, 6.6), n_files + f, dirs[f], 1)  # new .o files
    elif profile == "archiver":  # compression: many reads -> one high-entropy output
        A = 10**6 + 1; d = int(rng.integers(0, 5))
        for i in range(int(rng.integers(100, n_files))):
            f = i % n_files; t += rng.exponential(.04)
            add(READ, 5e4, doc_ent[f] + rng.normal(0, .2), f, dirs[f])
            t += rng.exponential(.01)
            add(WRITE, 4e4, rng.normal(7.9, .05), A, d)
    elif profile == "encrypted_backup":  # legit encryption: same signature as archiver
        A = 10**6 + 2; d = int(rng.integers(0, 5))
        for i in range(int(rng.integers(100, n_files))):
            f = i % n_files; t += rng.exponential(.05)
            add(READ, 5e4, doc_ent[f] + rng.normal(0, .2), f, dirs[f])
            t += rng.exponential(.01)
            add(WRITE, 5e4, rng.normal(7.99, .01), A, d)
    elif profile == "file_vault":  # legitimate in-place encryption of a small selection
        for f in rng.permutation(n_files)[: int(rng.integers(15, 60))]:
            t += rng.uniform(.01, .06)
            add(READ, 6e4, doc_ent[f] + rng.normal(0, .2), f, dirs[f])
            t += rng.uniform(.005, .02)
            add(WRITE, 6e4, rng.normal(7.98, .03), f, dirs[f], 1)
    elif profile == "media_export":
        for i in range(int(rng.integers(60, 200))):
            f = int(rng.integers(0, n_files)); t += rng.exponential(.3)
            add(READ, 1e6, rng.normal(7.5, .15), f, dirs[f])
            t += rng.exponential(.2)
            add(WRITE, 8e5, rng.normal(7.6, .15), n_files + f, dirs[f], 1)
    elif profile == "backup_copy":
        for i in range(int(rng.integers(100, n_files))):
            f = i % n_files; t += rng.exponential(.08)
            e = doc_ent[f] + rng.normal(0, .2)
            add(READ, 5e4, e, f, dirs[f])
            add(CREATE, 0, 0, n_files + f, dirs[f])
            add(WRITE, 5e4, e + rng.normal(0, .05), n_files + f, dirs[f])
    elif profile == "av_scan":
        for i in range(int(rng.integers(150, 500))):
            f = int(rng.integers(0, n_files)); t += rng.exponential(.02)
            add(READ, 3e4, doc_ent[f] + rng.normal(0, .3), f, dirs[f])
    elif profile == "sync_client":
        for i in range(int(rng.integers(80, 250))):
            f = int(rng.integers(0, n_files)); t += rng.exponential(.15)
            add(RENAME, 0, 0, f, dirs[f], 0)
            t += rng.exponential(.05)
            add(WRITE, 2e4, doc_ent[f] + rng.normal(0, .3), f, dirs[f])
    else:
        # ---------------- ransomware profiles ----------------
        rate = {"fast_full": (.005, .03), "partial": (.01, .05),
                "slow_throttled": (1.0, 8.0), "delayed_start": (.01, .06),
                "copy_delete": (.01, .06), "encoded": (.01, .05)}[profile]
        if profile == "delayed_start":
            # benign-looking prefix: recon / idle reads before encryption
            for i in range(int(rng.integers(60, 250))):
                f = int(rng.integers(0, n_files)); t += rng.exponential(.5)
                add(READ, 4e3, doc_ent[f] + rng.normal(0, .3), f, dirs[f])
        start_idx = len(rows)
        order = rng.permutation(n_files)[: int(rng.integers(100, n_files))]
        for f in order:
            t += rng.uniform(*rate)
            add(READ, 6e4, doc_ent[f] + rng.normal(0, .2), f, dirs[f])
            t += rng.uniform(*rate) * .3
            if profile == "partial":   # only header block encrypted, small write
                e = rng.normal(7.6, .25) if rng.random() > .3 else rng.normal(6.9, .4)
                add(WRITE, 1.6e4, e, f, dirs[f], 1, 1)
            elif profile == "encoded":
                add(WRITE, 8e4, rng.normal(6.0, .12), f, dirs[f], 1, 1)
            elif profile == "copy_delete":
                add(CREATE, 0, 0, n_files + int(f), dirs[f], 1, 1)
                add(WRITE, 6e4, rng.normal(7.98, .02), n_files + int(f), dirs[f], 1, 1)
                add(DELETE, 0, 0, f, dirs[f], 0, 1)
            else:
                add(WRITE, 6e4, rng.normal(7.98, .03), f, dirs[f], 1, 1)
                if rng.random() < .5:
                    add(RENAME, 0, 0, f, dirs[f], 1, 1)

    a = np.array(rows, dtype=float)
    ev = {k: a[:, i] for i, k in enumerate(
        ["t", "op", "nbytes", "ent", "file", "dir", "ext_change", "enc"])}
    # logical file id: copies (n_files+f) map back to f so read/write can be paired
    f_ = ev["file"]
    ev["lfile"] = np.where(f_ >= 10**6, f_, np.where(f_ >= n_files, f_ - n_files, f_))
    return ev, label, start_idx


def gen_trace(profile, rng):
    """Core profile trace + interleaved unrelated background activity."""
    ev, label, st = _core(profile, rng)
    n = len(ev["t"])
    m = int(n * rng.uniform(0.2, 0.8))
    if m == 0:
        return ev, label, st
    t0, t1 = ev["t"][0], ev["t"][-1]
    noise = {
        "t": rng.uniform(t0, t1, m),
        "op": rng.choice([READ, WRITE, RENAME, CREATE], m, p=[.55, .3, .08, .07]).astype(float),
        "nbytes": rng.uniform(1e3, 1e5, m),
        "ent": np.clip(np.where(rng.random(m) < .25, rng.normal(7.4, .3, m),
                                rng.uniform(3.0, 6.5, m)), 0, 8),
        "file": 3 * 10**6 + rng.integers(0, 400, m).astype(float),
        "dir": 100 + rng.integers(0, 30, m).astype(float),
        "ext_change": (rng.random(m) < .05).astype(float),
        "enc": np.zeros(m),
    }
    noise["lfile"] = noise["file"].copy()
    out = {k: np.concatenate([ev[k], noise[k]]) for k in ev}
    o = np.argsort(out["t"], kind="stable")
    out = {k: v[o] for k, v in out.items()}
    return out, label, st