const fs = require("fs");
const {
  Document, Packer, Paragraph, TextRun, ImageRun, Table, TableRow, TableCell,
  AlignmentType, LineRuleType, WidthType, BorderStyle, SectionType, ShadingType, TabStopType,
  Footer, PageNumber,
} = require("docx");

const D = JSON.parse(fs.readFileSync("paper_data.json", "utf8"));
const FONT = "Times New Roman";
const COL = 5040; // one column width in DXA (3.5 in)

// ---------- helpers ----------
const run = (t, o = {}) => new TextRun({ text: t, font: FONT, size: o.size || 20, ...o });
// text with _{x} markers -> subscript runs
const runs = (t, o = {}) =>
  t.split(/(_\{[^}]+\})/).filter(Boolean).map((seg) =>
    seg.startsWith("_{") ? run(seg.slice(2, -1), { ...o, subScript: true }) : run(seg, o));
const P = (children, o = {}) =>
  new Paragraph({
    alignment: o.align || AlignmentType.JUSTIFIED,
    spacing: { after: o.after ?? 60, before: o.before ?? 0, line: o.line || 240, lineRule: LineRuleType.AUTO },
    indent: o.indent,
    keepNext: o.keepNext,
    tabStops: o.tabStops,
    children: Array.isArray(children) ? children : runs(children, o.r || {}),
  });
const body = (t) => P(t, { indent: { firstLine: 200 } });
const H1 = (t) =>
  P([run(t.toUpperCase(), { size: 18, smallCaps: false })], {
    align: AlignmentType.CENTER, before: 120, after: 60, keepNext: true,
  });
const H2 = (t) =>
  P([run(t, { italics: true, size: 20 })], { align: AlignmentType.LEFT, before: 60, after: 40, keepNext: true });
const bodyMixed = (parts) =>
  P(parts.flatMap((p) => (typeof p === "string" ? runs(p) : runs(p.t, p))), { indent: { firstLine: 200 } });

const eq = (text, num) =>
  P([run(text, { italics: true }), run("\t(" + num + ")")], {
    align: AlignmentType.LEFT, after: 60,
    tabStops: [{ type: TabStopType.CENTER, position: COL / 2 }, { type: TabStopType.RIGHT, position: COL }],
    // center formula via leading tab
  });
const eqLine = (text, num) =>
  new Paragraph({
    spacing: { after: 60, line: 240, lineRule: LineRuleType.AUTO },
    tabStops: [{ type: TabStopType.CENTER, position: COL / 2 }, { type: TabStopType.RIGHT, position: COL }],
    children: [run("\t"), ...runs(text, { italics: true }), run("\t(" + num + ")")],
  });

const capTable = (num, title) => [
  P([run("TABLE " + num, { size: 16 })], { align: AlignmentType.CENTER, after: 0, before: 80, keepNext: true }),
  P([run(title.toUpperCase(), { size: 16 })], { align: AlignmentType.CENTER, after: 40, keepNext: true }),
];
const capFig = (num, text) =>
  P([run("Fig. " + num + ". ", { size: 16 }), run(text, { size: 16 })], { align: AlignmentType.JUSTIFIED, after: 100 });

const none = { style: BorderStyle.NONE, size: 0, color: "FFFFFF" };
const rule = { style: BorderStyle.SINGLE, size: 6, color: "000000" };
function table(widths, header, rows, o = {}) {
  const sz = o.size || 15;
  const cell = (txt, w, i, isHead, isLast, bold) =>
    new TableCell({
      width: { size: w, type: WidthType.DXA },
      borders: {
        top: isHead ? rule : none,
        bottom: isHead || isLast ? rule : none,
        left: none, right: none,
      },
      margins: { top: 25, bottom: 25, left: 50, right: 50 },
      children: [
        new Paragraph({
          alignment: i === 0 ? AlignmentType.LEFT : AlignmentType.CENTER,
          spacing: { after: 0, line: 240, lineRule: LineRuleType.AUTO }, keepNext: !isLast,
          children: [run(txt, { size: sz, bold: isHead || bold })],
        }),
      ],
    });
  const trs = [new TableRow({ tableHeader: true, children: header.map((h, i) => cell(h, widths[i], i, true, false)) })];
  rows.forEach((r, ri) =>
    trs.push(new TableRow({
      cantSplit: true,
      children: r.map((c, i) => cell(c, widths[i], i, false, ri === rows.length - 1, o.boldRow === ri)),
    }))
  );
  return new Table({ width: { size: widths.reduce((a, b) => a + b, 0), type: WidthType.DXA }, columnWidths: widths, rows: trs });
}
const spacer = () => P("", { after: 60 });
const img = (file, wpx) =>
  new Paragraph({
    alignment: AlignmentType.CENTER, spacing: { after: 20 }, keepNext: true,
    children: [new ImageRun({ type: "png", data: fs.readFileSync(file), transformation: { width: wpx, height: Math.round((wpx * 750) / 1050) },
      altText: { title: file, description: file, name: file } })],
  });

// ---------- title block (single column) ----------
const title = [
  P([run("Event-Count Windowing with Smoothed Alarms for Pre-Encryption Ransomware Detection: A Controlled Simulation Study", { size: 40 })],
    { align: AlignmentType.CENTER, after: 160, line: 240 }),
  P([run("Sahil Giri, Madhav Maheshwari, and Heramb Raje", { size: 22 })], { align: AlignmentType.CENTER, after: 20 }),
  P([run("MIT World Peace University, Pune, India", { size: 20, italics: true })], { align: AlignmentType.CENTER, after: 200 }),
];

// ---------- content (two columns) ----------
const c = [];
c.push(P([
  run("Abstract—", { bold: true, italics: true, size: 18 }),
  run("Ransomware is easiest to stop before it has encrypted much of a victim’s data, yet many behavioural detectors judge activity over fixed time intervals, so the number of files lost before an alarm depends heavily on how fast the malware runs. This paper takes the timing and false-alarm concerns raised in a recent survey of ransomware early detection and studies a lightweight remedy: classifying sliding windows that contain a fixed number of file-system events rather than a fixed span of time, and raising an alarm only when an exponentially weighted score stays high for consecutive windows. Because no labelled early-stage traces were available to us, we evaluate on a synthetic, numeric event simulator with nine benign and six ransomware behaviour profiles, averaged over five random seeds. At comparable false-alarm rates the event-window scheme let 3.2 to 5.0 times fewer files be encrypted than a time-window baseline (for example 21.4 versus 99.9 files at about 3.5% and 3.3% false alarms). The smoothing step lowered false alarms of the raw event-window detector from 14.5% to 9.0%, but a legitimate file-encryption tool remained largely indistinguishable from ransomware (79% false alarms), and an entropy-lowering ransomware variant evaded every configuration when held out of training. Because the data are simulated, the results show the mechanism rather than real-world performance.", { bold: true, size: 18 }),
], { after: 60 }));
c.push(P([
  run("Index Terms—", { bold: true, italics: true, size: 18 }),
  run("ransomware, early detection, behavioural analysis, sliding windows, random forest, exponentially weighted moving average.", { bold: true, size: 18 }),
], { after: 100 }));

// I. INTRODUCTION
c.push(H1("I. Introduction"));
c.push(body("Ransomware encrypts a victim’s files and demands payment for the key. Once the ciphertext exists and the original data are gone, recovery without the key is usually infeasible, so defenders care most about the moments before or just after encryption begins. A recent survey by Cen et al. [1] reviews detection methods aimed at exactly this pre-encryption stage, groups behavioural approaches by the signal they observe (network activity, API calls, operating-system events and data-centric file activity), and lists open problems that include deciding when encryption has started, telling malicious encryption from legitimate cryptography, coping with unseen variants, and evaluating how early a detector actually fires."));
c.push(body("Data-centric monitors in the literature commonly summarise file activity over a time interval and compare it against learned or hand-set thresholds [2], [3]. Interval-based summaries have an awkward property: the volume of damage that can occur inside one interval depends on the malware’s speed. A sample that touches hundreds of files per second can encrypt a great deal inside a single multi-second window, while a throttled sample may look unremarkable in the same window."));
c.push(body("We therefore ask a narrow question that is a small, testable slice of the survey’s future-work themes: does measuring windows in file-system events instead of seconds, and smoothing the resulting scores over time, reduce the files lost before an alarm at a comparable false-alarm rate? Our contributions are as follows."));
c.push(P("1) A lightweight detector that pairs event-count sliding windows with an exponentially weighted alarm rule requiring persistence.", { indent: { left: 200 } }));
c.push(P("2) A numeric simulator of benign and ransomware file-activity profiles, including hard cases (a legitimate encryption tool and an entropy-lowering ransomware variant), released with the code for reproduction.", { indent: { left: 200 } }));
c.push(P("3) A fair-comparison study that sweeps the window length of both the baseline and the proposed scheme, adds ablation and leave-one-family-out tests, and reports the failures as well as the gains.", { indent: { left: 200 } }));

// II. RELATED WORK
c.push(H1("II. Background and Related Work"));
c.push(body("Early ransomware analyses characterised the input–output behaviour of file-encrypting families, observing that encryption produces distinctive read, write, rename and delete patterns over many user files [4]. Systems built on these observations include ShieldFS, which models per-process filesystem activity and can restore files that a flagged process modified [3], and CryptoLock, which combines indicators such as data entropy, similarity to earlier content and file-type changes to decide when a process behaves like ransomware [2]. Other work executes samples in instrumented environments that imitate a real user’s files to provoke and observe encryption [5], and applies machine learning to features gathered by dynamic analysis [6]."));
c.push(body("The survey [1] also stresses that many published detectors are judged after damage has occurred, and that comparing detectors by accuracy alone hides how much data was already encrypted when the alarm sounded. We follow that view and use files encrypted before the alarm as the main cost measure. Shannon entropy [7] is a standard cue because well-encrypted data are close to uniformly random; we use the entropy of each written block as one input, together with several other window statistics."));

// III. METHOD
c.push(H1("III. Proposed Approach"));
c.push(H2("A. Event stream and window features"));
c.push(body("We treat a process as producing a stream of file events, each carrying a timestamp, an operation type (read, write, create, rename, delete), a byte count, the Shannon entropy of the data block involved, a file identifier, a directory identifier and a flag marking a changed file extension. The entropy of a block with byte frequencies p_{i} is"));
c.push(eqLine("H = − Σ p_{i} log_{2} p_{i}", 1));
c.push(body("A window yields sixteen features: the number of events; the fractions of reads, writes, renames, deletes and creates; the mean and maximum entropy of written blocks; the fraction of writes whose entropy exceeds 7.5 bits; the number of distinct files and directories; the fraction of events with an extension change; three pairing features described next; and the event rate. The pairing features look at files that are both read and written inside the window: the mean entropy increase from read to write, the share of writes that can be paired with a read, and how widely the high-entropy writes are spread over distinct files. The intent was to separate in-place encryption of many files from a compressor that funnels many reads into one output file."));
c.push(H2("B. Windowing schemes"));
c.push(body("The baseline uses non-overlapping windows that each span T seconds, raising an alarm when the classifier’s probability for a window reaches 0.5. The proposed scheme instead slides a window of K consecutive events with a stride of K/2, so a window closes after a fixed amount of activity regardless of how quickly that activity occurred."));
c.push(H2("C. Smoothed alarm rule"));
c.push(body("Let p_{k} be the classifier’s ransomware probability for window k. We maintain an exponentially weighted score [8]"));
c.push(eqLine("s_{k} = α p_{k} + (1 − α) s_{k−1}", 2));
c.push(body("with s_{1} = p_{1}, and raise an alarm at the first window at which s_{k} ≥ τ for m consecutive windows. We fix α = 0.5, τ = 0.5 and m = 2 without tuning them on the test data. Persistence is meant to suppress isolated windows that look suspicious, at the cost of one extra window of delay."));
c.push(H2("D. Classifier and cost metric"));
c.push(body("Windows are scored by a random forest [9] with 60 trees, depth limit 10, balanced class weights, implemented in scikit-learn [10]. A window is labelled positive only if it contains at least one ransomware encryption event, so the quiet prefix of a delayed-start sample counts as benign. The primary cost is FL, the number of distinct files encrypted by the moment the alarm fires; if no alarm fires, FL is the total number the sample encrypted. We also report the detection rate, the false-alarm rate on benign processes, and the median delay from the first encryption event to the alarm."));

// IV. SETUP
c.push(H1("IV. Experimental Setup"));
c.push(H2("A. Simulated traces"));
c.push(body("We had no labelled early-stage ransomware traces available, and we deliberately avoided writing or running any real encryption code. Instead, every trace is a sequence of numbers produced by a generator. Each of the fifteen profiles in Table I draws file counts, timing gaps and block entropies from distributions we chose to mimic the behaviours described in the survey and in the literature it covers; 30% of original files are given the high entropy of already-compressed documents, and unrelated background activity amounting to 20–80% of the events is interleaved into every trace. Forty traces were generated per profile."));
c.push(...capTable("I", "Simulated behaviour profiles"));
const prof = [
  ["editor", "Benign", "Sparse read-then-save of single documents"],
  ["compiler", "Benign", "Many writes of new mid-entropy files"],
  ["archiver", "Benign", "Many reads, one high-entropy output"],
  ["media export", "Benign", "High-entropy reads and writes"],
  ["backup copy", "Benign", "Read and copy, entropy unchanged"],
  ["av scan", "Benign", "Read-only sweep"],
  ["sync client", "Benign", "Renames plus small writes"],
  ["encrypted backup", "Benign", "Legitimate encryption to one archive"],
  ["file vault", "Benign", "In-place encryption of 15–60 chosen files"],
  ["fast full", "Ransom", "Read then overwrite, many files, fast"],
  ["partial", "Ransom", "Encrypts only a small block per file"],
  ["slow throttled", "Ransom", "Same as fast full but 1–8 s gaps"],
  ["delayed start", "Ransom", "Benign-like reads before encrypting"],
  ["copy delete", "Ransom", "Writes encrypted copy, deletes original"],
  ["encoded", "Ransom", "Ciphertext text-encoded, entropy near 6"],
];
c.push(table([1250, 620, 3170], ["Profile", "Class", "Distinguishing behaviour"], prof, { size: 15 }));
c.push(spacer());
c.push(H2("B. Protocol"));
c.push(body("For each of five random seeds we regenerate all traces, split them half and half into training and test sets at the trace level, train on the training windows and evaluate on complete test traces. We report means and standard deviations over the five seeds. Three experiments are run: (E1) the main comparison, including an ablation that removes the three pairing features; (E2) leave-one-ransomware-family-out, in which one ransomware profile is absent from training and appears only at test time, as a proxy for unseen variants; and (E3) a sweep of the window length for both schemes, using the same seeds and splits."));
c.push(bodyMixed([
  { t: "Disclosure of a design change. ", italics: true },
  "Our first version of the simulator produced 100% detection and no false alarms for every method, so it could not separate them. We then added the background noise, the compressed originals, the file-vault profile and the encoded ransomware profile, and all results below come from this harder version. The first version’s results are not reported.",
]));

// V. RESULTS
c.push(H1("V. Results"));
c.push(H2("A. Main comparison"));
c.push(...capTable("II", "Main comparison (mean ± std, 5 seeds)"));
const t1 = D.T1.map((r, i) => [r[0], r[1], r[2], D.T1b[i], r[3], r[4]]);
c.push(table([1470, 740, 740, 780, 760, 550], ["Method", "Det. (%)", "FPR (%)", "FPR* (%)", "Files lost", "Delay (s)"], t1, { size: 14, boldRow: 2 }));
c.push(P([run("Det.: detection rate. FPR: benign processes flagged. FPR*: mean over the eight benign profiles excluding the file vault. Delay: median seconds from first encryption event to alarm.", { size: 14 })], { after: 80, before: 30 }));
c.push(body("Table II shows that the event-window detectors lose far fewer files than the 5 s baseline: 6.4 (raw) and 10.6 (with smoothing) against 99.9, and they alarm within 0.23 to 0.43 s of the first encryption event instead of 4.7 s. Raw event windows are, however, much noisier, flagging 14.5% of benign processes, dominated by the compiler profile (49%) and the file vault (92%). Smoothing reduces this to 9.0% at the price of about four extra lost files. Excluding the file vault, the proposed scheme flags 0.7% of benign profiles on average, below the baseline’s 2.2%; including it, the proposed scheme’s 9.0% is well above the baseline’s 3.3%, so the choice of operating point matters and the two schemes must be compared along a curve, as done next."));
c.push(...[
  img("fig_files_lost.png", 322),
  capFig(1, "Mean files encrypted before the alarm, per ransomware profile. The fixed window is competitive only for the throttled sample."),
]);
c.push(body("Figure 1 shows the per-profile picture. The time-window baseline does well only against the throttled sample (about one file lost), because at one file every few seconds a 5 s window closes quickly relative to the damage; against the fast, partial, copy-and-delete and encoded samples it lets more than 100 files be encrypted."));
c.push(H2("B. Fair comparison across window lengths"));
c.push(body("A single baseline setting could be an unlucky choice, so Table III and Fig. 2 sweep the time window T for the baseline and the event window K for the proposed scheme. Along the whole range the proposed scheme lets fewer files be encrypted at similar false-alarm rates: 4.4 versus 22.3 files near 15% false alarms, 10.6 versus 43.6 near 9%, 21.4 versus 99.9 near 3.5% and 3.3%, and 42.8 versus 136.9 near 1.8% and 1.3%, a factor of 3.2 to 5.0. The rates are close but not identical, so this is an approximate rather than an exactly matched comparison."));
c.push(...capTable("III", "Window-length sweep (mean, 5 seeds)"));
c.push(table([2820, 1100, 1120], ["Configuration", "FPR (%)", "Files lost"], D.SW, { size: 15 }));
c.push(spacer());
c.push(img("fig_tradeoff.png", 322));
c.push(capFig(2, "False-alarm rate against files encrypted before the alarm (log scale). Lower-left is better."));
c.push(H2("C. Ablation of the pairing features"));
c.push(body("Removing the three pairing features did not hurt: files lost stayed at 10.8 (versus 10.6) and the overall false-alarm rate fell from 9.0% to 6.6%, although the file-vault false-alarm rate is the driver of that difference. We therefore cannot claim that the read-to-write pairing features helped in this setup. The archiver and the legitimate encrypted backup were never flagged in either variant, so other features, such as the number of distinct files touched, were enough to separate them here."));
c.push(H2("D. Benign profiles"));
c.push(...capTable("IV", "False alarms per benign profile (%)"));
c.push(table([1750, 1050, 1120, 1120], ["Profile", "Fixed 5 s", "Event, raw", "Proposed"], D.T4, { size: 15 }));
c.push(spacer());
c.push(body("Table IV shows that the file vault, which encrypts a small chosen set of files in place, is flagged by 79% of runs even with smoothing. Its per-file behaviour matches fast ransomware, and only the total volume differs, which a local window cannot see. This reproduces, in miniature, the survey’s point that legitimate encryption is hard to tell apart from malicious encryption [1]."));
c.push(H2("E. Unseen ransomware families"));
c.push(...capTable("V", "Leave-one-family-out (mean, 5 seeds)"));
c.push(table([1440, 900, 900, 900, 900], ["Held-out", "Fixed det.", "Fixed lost", "Prop. det.", "Prop. lost"], D.E2, { size: 15 }));
c.push(P([run("det.: detection rate (%); lost: mean files encrypted before alarm.", { size: 14 })], { after: 80, before: 30 }));
c.push(body("For five of the six held-out families the proposed scheme detected all or nearly all runs, whereas the baseline missed 32% of the partial-encryption runs and 20% of the throttled ones. The encoded variant, which lowers the entropy of its output to near 6 bits, defeated both approaches when unseen (1% and 13% detection). This is a limit of entropy-based cues rather than of windowing, and it agrees with the survey’s warning that ransomware obfuscation complicates detection [1]."));

// VI. DISCUSSION
c.push(H1("VI. Discussion and Limitations"));
c.push(body("The most robust finding is the trade-off shift shown in Fig. 2: measuring windows in events removes the dependence of files lost on encryption speed and gives a lower curve at every false-alarm level we tried. The reason is straightforward. A time window must wait a fixed number of seconds before it can decide, and a fast sample encrypts many files in that time, whereas an event window decides after a fixed amount of activity."));
c.push(body("Several caveats limit what this study shows. First, all traces are simulated from distributions we designed, and the ransomware speeds we chose strongly influence how large the time-window baseline’s losses are; a real deployment could show smaller or larger factors. Second, the simulator was revised once after the first version proved too easy, so the reported difficulty reflects our judgement of what is hard. Third, the smoothing parameters were fixed rather than tuned. Applying the same smoothing rule to time windows did not close the gap (for example 6.6% false alarms with 51.5 files lost at T = 1 s, and only 70.5% detection at T = 5 s), but those variants are not shown in the tables. Fourth, the file vault and encoded profiles expose two weaknesses that windowing does not address: legitimate in-place encryption and low-entropy ciphertext. Finally, we did not measure computational overhead, though the features are simple counts over a short buffer."));
c.push(body("Natural next steps are evaluation on real recorded traces from sandboxed samples, adding cumulative per-process features (for example the running number of high-entropy targets since the process started) to separate a bounded vault from unbounded ransomware, use of entropy-independent cues such as file-content similarity, and an allow-list for approved encryption tools."));

// VII. CONCLUSION
c.push(H1("VII. Conclusion"));
c.push(body("Motivated by the survey’s call for detection that is both early and reliable, we compared time windows with event-count windows and smoothed alarms in a controlled simulation. Event-count windows let 3.2 to 5.0 times fewer files be encrypted at comparable false-alarm rates, and smoothing reduced the noise of raw event windows, but legitimate encryption and entropy-lowering ransomware remained unsolved. Because the evidence comes from simulated behaviour, the next step is to test the idea on real traces."));

// References
c.push(H1("References"));
const refs = [
  "M. Cen, F. Jiang, X. Qin, Q. Jiang, and R. Doss, “Ransomware early detection: A survey,” Computer Networks, vol. 239, 2024.",
  "N. Scaife, H. Carter, P. Traynor, and K. R. B. Butler, “CryptoLock (and drop it): Stopping ransomware attacks on user data,” in Proc. IEEE Int. Conf. Distributed Computing Systems (ICDCS), 2016.",
  "A. Continella et al., “ShieldFS: A self-healing, ransomware-aware filesystem,” in Proc. Annual Computer Security Applications Conf. (ACSAC), 2016, doi: 10.1145/2991079.2991110.",
  "A. Kharraz, W. Robertson, D. Balzarotti, L. Bilge, and E. Kirda, “Cutting the Gordian knot: A look under the hood of ransomware attacks,” in Proc. Detection of Intrusions and Malware, and Vulnerability Assessment (DIMVA), 2015.",
  "A. Kharraz, S. Arshad, C. Mulliner, W. Robertson, and E. Kirda, “UNVEIL: A large-scale, automated approach to detecting ransomware,” in Proc. USENIX Security Symp., 2016.",
  "D. Sgandurra, L. Muñoz-González, R. Mohsen, and E. C. Lupu, “Automated dynamic analysis of ransomware: Benefits, limitations and use for detection,” arXiv:1609.03020, 2016.",
  "C. E. Shannon, “A mathematical theory of communication,” Bell Syst. Tech. J., vol. 27, no. 3, pp. 379–423, 1948.",
  "S. W. Roberts, “Control chart tests based on geometric moving averages,” Technometrics, vol. 1, no. 3, pp. 239–250, 1959.",
  "L. Breiman, “Random forests,” Machine Learning, vol. 45, no. 1, pp. 5–32, 2001.",
  "F. Pedregosa et al., “Scikit-learn: Machine learning in Python,” J. Mach. Learn. Res., vol. 12, pp. 2825–2830, 2011.",
];
refs.forEach((r, i) =>
  c.push(new Paragraph({
    alignment: AlignmentType.JUSTIFIED, spacing: { after: 30, line: 240, lineRule: LineRuleType.AUTO },
    indent: { left: 300, hanging: 300 },
    children: [run("[" + (i + 1) + "]\t", { size: 16 }), run(r, { size: 16 })],
    tabStops: [{ type: TabStopType.LEFT, position: 300 }],
  }))
);

const page = { size: { width: 12240, height: 15840 }, margin: { top: 1080, bottom: 1300, left: 900, right: 900 } };
const doc = new Document({
  styles: { default: { document: { run: { font: FONT, size: 20 } } } },
  sections: [
    { properties: { page }, children: title },
    {
      properties: { type: SectionType.CONTINUOUS, page, column: { count: 2, space: 360, equalWidth: true } },
      footers: {
        default: new Footer({ children: [new Paragraph({ alignment: AlignmentType.CENTER, children: [new TextRun({ children: [PageNumber.CURRENT], font: FONT, size: 16 })] })] }),
      },
      children: c,
    },
  ],
});
Packer.toBuffer(doc).then((b) => { fs.writeFileSync("Ransomware_Early_Detection_IEEE.docx", b); console.log("ok"); });