# Ransomware Early Detection — Simulation Study

A Python-based research prototype for **early detection of ransomware-like file-system activity**. It compares fixed-duration windows with adaptive event-count windows and tests whether exponentially weighted moving-average (EWMA) smoothing and persistence rules can reduce false alarms.

> **Research simulation only.** This project generates synthetic numeric event traces. It does not execute malware, perform encryption, monitor a live filesystem, or provide real-world endpoint protection.

## Key ideas
- Simulates **9 benign** and **6 ransomware-like** behavior profiles with background activity.
- Extracts file-I/O behavioral features, including read/write fractions, event rates, entropy, extension changes, and file-pairing features.
- Trains a **Random Forest** classifier on sliding windows.
- Compares a **fixed 5-second window** against an **event-count window (K = 25)**.
- Tests EWMA/persistence alarms, feature ablations, leave-one-ransomware-family-out generalization, and window-size sweeps.

## Saved experimental results

The included `results.json` summarizes **five random seeds**. These figures are specific to the synthetic simulation and should not be interpreted as real-world malware-detection performance.

| Scheme | Detection rate | Benign-process false-alarm rate | Mean files affected before alarm |
|---|---:|---:|---:|
| Fixed 5 s (baseline) | 99.83% | 3.32% | 99.93 |
| Event K=25, raw alarm | 100.00% | 14.51% | 6.41 |
| Event K=25 + EWMA/persistence | 100.00% | 8.98% | 10.62 |
| Proposed without pairing features | 100.00% | 6.64% | 10.81 |

**Interpretation:** In this controlled setup, event-based windows alerted sooner (fewer affected files) than the fixed 5-second baseline, with a higher false-alarm rate. EWMA/persistence reduced false alarms relative to the raw event-window alarm but increased the number of files affected before an alarm.

## Results visualization

![Average files affected before alarm](fig_files_lost.png)

![Window trade-off](fig_tradeoff.png)

## Requirements
- Python 3 (recent version)
- Python packages in `requirements.txt`
- Optional: Node.js and the `docx` npm package to regenerate the research-paper document

## Run the experiments

```bash
python -m pip install -r requirements.txt

# Run the experiment across five seeds (replaces results_raw.json).
python experiment.py 0 1 2 3 4

# Aggregate main experiments and redraw graphs.
python aggregate.py

# Optional: compare different fixed time windows.
python sweep_time.py
```

To reproduce the existing cross-window trade-off figure, keep the included `results_timesweep.json`, or aggregate the new time-sweep raw results to that format before running:

```bash
python fig2.py
```

To generate table data and the Word research document:

```bash
python build_data.py
npm install docx
node build_paper.js
```

The paper-generation step uses `paper_data.json` and the PNG charts.

## Repository files

| File | Role |
|---|---|
| `sim.py` | Synthetic behavior generator |
| `experiment.py` | Feature extraction, model training, experiments |
| `sweep_time.py` | Fixed-time-window sensitivity analysis |
| `aggregate.py` | Aggregate experiments and produce figures |
| `fig2.py` | Visualize cross-window trade-offs |
| `build_data.py` | Prepare formatted paper tables |
| `build_paper.js` | Assemble IEEE-style Word paper |
| `results*.json` | Saved experiment outputs |
| `fig_*.png` | Saved plots |

## Authors and attribution

**Sahil Giri, Madhav Maheshwari, and Heramb Raje** (as credited in the included paper-generation script).

**Background reference:** Cen et al., *Ransomware early detection: A survey*, Computer Networks, vol. 239, 2024. This repository presents a simulation study and does not claim to implement or reproduce that paper's entire methodology.

## Limitations
- Behavior profiles and traces are **synthetic**, not validated on real ransomware samples.
- Results depend on simulation assumptions, chosen features, and data splits.
- Leave-one-family-out tests are only a **proxy** for generalization and not a real zero-day benchmark.
