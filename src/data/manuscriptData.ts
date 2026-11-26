export interface BenchmarkRow {
  name: string;
  precision: number;
  recall: number;
  f1: number;
  rocAuc: number;
  prAuc: number;
  latencyMs: number;
  highlight?: boolean;
}

export interface MultiSeedRow {
  name: string;
  precisionMean: number;
  precisionSd: number;
  recallMean: number;
  recallSd: number;
  f1Mean: number;
  f1Sd: number;
  rocAucMean: number;
  rocAucSd: number;
  prAucMean: number;
  prAucSd: number;
  latencyMean: number;
  latencySd: number;
  highlight?: boolean;
}

export interface FigureAsset {
  id: string;
  title: string;
  caption: string;
  src: string;
  filename: string;
}

export const MANUSCRIPT_META = {
  title:
    "T-GNN-Lite: Causal Temporal-Decay Graph Diffusion with Cost-Sensitive Gradient Boosting for Real-Time Anomalous Blockchain Transaction Detection Under Distribution Shift",
  subtitle: "Prepared for IEEE Access / Elsevier Computers & Security (SCIE)",
  docxPath: "/T_GNN_Lite_Manuscript.docx",
  docxFilename: "T_GNN_Lite_Manuscript.docx",
  guideDocxPath: "/SCIE_Journal_Submission_Guide.docx",
  guideDocxFilename: "SCIE_Journal_Submission_Guide.docx",
  datasetStats: {
    totalTx: 10000,
    features: 24,
    edges: 44934,
    illicitRatioPct: 4.04,
    trainTx: 7000,
    trainIllicit: 286,
    testTx: 3000,
    testIllicit: 118,
  },
  confusionMatrix: {
    tp: 58,
    fp: 17,
    fn: 60,
    tn: 2865,
    threshold: 0.15,
    fprPct: 0.59,
    fpPer1k: 5.67,
  },
  significanceTests: {
    prVsHistGbdt: { t: 8.552, p: 0.001026 },
    f1VsHistGbdt: { t: 6.442, p: 0.002987 },
    prVsRf: { t: 12.573, p: 0.00023 },
  },
};

export interface JournalTarget {
  rank: string;
  journal: string;
  publisher: string;
  indexing: string;
  turnaround: string;
  reviewModel: string;
  apcNote: string;
  fitNote: string;
}

export const TARGET_JOURNALS: JournalTarget[] = [
  {
    rank: "Top Speed (1-Round)",
    journal: "IEEE Access",
    publisher: "IEEE",
    indexing: "SCIE (IF ~3.4–3.9)",
    turnaround: "~4 weeks first decision",
    reviewModel: "Binary Accept/Reject (minimal revision cycles)",
    apcNote: "Gold OA (~USD 1,995)",
    fitNote:
      "Fastest path with minimal review rounds; judges soundness, 5-seed statistics, and reproducibility directly.",
  },
  {
    rank: "Top Security Fit",
    journal: "Computers & Security",
    publisher: "Elsevier",
    indexing: "SCIE Q1 (IF ~5.4–6.8)",
    turnaround: "~2 days desk / 8–9 weeks",
    reviewModel: "Standard peer review (Minor / Major)",
    apcNote: "Subscription ($0) or OA",
    fitNote:
      "Core security readership; closely aligns with SOC alert-fatigue metrics (0.59% FPR) and mempool CPU speed.",
  },
  {
    rank: "Top ML Impact",
    journal: "Expert Systems with Applications",
    publisher: "Elsevier",
    indexing: "SCIE Q1 (IF ~7.5–8.5)",
    turnaround: "~5 days desk / 60–75 days",
    reviewModel: "Strict methodological review",
    apcNote: "Subscription ($0) or OA",
    fitNote:
      "Recently published CoSemiGNN (2026) and Liang et al. (2025); consider adding an Elliptic mainnet table to avoid major revision requests.",
  },
  {
    rank: "Hybrid AI Alternative",
    journal: "Engineering Applications of AI",
    publisher: "Elsevier",
    indexing: "SCIE Q1 (IF ~8.0–9.0)",
    turnaround: "~4–8 weeks first decision",
    reviewModel: "Traditional peer review",
    apcNote: "Subscription ($0) or OA",
    fitNote:
      "Strong match for decoupled sparse diffusion + GBDT pipelines engineered for CPU deployment limits.",
  },
];

export const RESEARCH_HIGHLIGHTS = [
  "Decoupled 2-hop sparse graph propagation avoids backpropagation while keeping complexity O(K|E|d).",
  "Exponential edge-lag decay suppresses dormant-UTXO camouflage and lifts test PR-AUC by +76.1% over HistGBDT.",
  "Five-seed evaluation reaches 0.6976 ± 0.0843 PR-AUC (p = 0.0010 vs. HistGBDT, paired t-test).",
  "An 8-dimensional structural Isolation Forest limits false alarms to 0.59% under emerging attack typologies.",
  "Single-thread CPU throughput stays at 26.79 ms/1,000 tx (11.99 ms/1k at α = 0).",
];

export const ABSTRACT_SECTIONS = [
  {
    label: "Background and Objective",
    text: "Transaction monitoring on permissionless blockchains runs into two persistent bottlenecks: confirmed illicit transfers account for under 5% of ledger volume, and attack patterns shift quickly over time. Tree ensembles score single transactions fast but miss multi-hop laundering structure; deep graph neural networks (GNNs) and sequence Transformers capture structure yet run too slowly for mempool or block-window triage on commodity CPUs.",
  },
  {
    label: "Methods",
    text: "We present T-GNN-Lite, a decoupled anomaly detector that separates causal neighborhood propagation from tree training. Instead of iterative message passing, the model constructs a backward-only, exponentially time-decayed transition operator in Compressed Sparse Row (CSR) format, extracts two-hop diffused features, local heterophily differences, and six causal graph invariants in O(K|E|d) operations, and scores the resulting representation using tempered cost-sensitive Histogram Gradient Boosted Decision Trees paired with a compact subspace Isolation Forest.",
  },
  {
    label: "Results",
    text: "Tested on a chronological split (t = 1..14 training, t = 15..20 testing; 10,000 transactions, 44,934 causal edges, 4.04% illicit prevalence) incorporating aged-UTXO edge mixing and post-shift drift, T-GNN-Lite attains 0.6652 PR-AUC, 0.9601 ROC-AUC, and 0.6010 illicit F1 (5-seed mean 0.6976 ± 0.0843 PR-AUC, p = 0.0010 against HistGBDT). End-to-end single-thread CPU latency is 26.79 ms per 1,000 transactions with a 0.59% false positive rate. Removing edge decay or two-hop propagation lowers PR-AUC to 0.4249 and 0.4396, respectively.",
  },
  {
    label: "Conclusions",
    text: "Decoupling causal time-decayed graph diffusion from gradient boosting recovers multi-hop forensic signals under distribution shift without GPU message-passing overhead.",
  },
];

export const MAIN_BENCHMARK_ROWS: BenchmarkRow[] = [
  {
    name: "Random Forest (RF)",
    precision: 0.4375,
    recall: 0.0593,
    f1: 0.1045,
    rocAuc: 0.8718,
    prAuc: 0.2287,
    latencyMs: 22.4646,
  },
  {
    name: "Isolation Forest (Unsup.)",
    precision: 0.1324,
    recall: 0.661,
    f1: 0.2207,
    rocAuc: 0.8017,
    prAuc: 0.2564,
    latencyMs: 53.235,
  },
  {
    name: "Neural MLP (AE-Bottleneck)",
    precision: 0.2462,
    recall: 0.1356,
    f1: 0.1749,
    rocAuc: 0.6986,
    prAuc: 0.1583,
    latencyMs: 4.3892,
  },
  {
    name: "HistGradientBoosting (Std)",
    precision: 0.4015,
    recall: 0.4492,
    f1: 0.424,
    rocAuc: 0.8933,
    prAuc: 0.3777,
    latencyMs: 4.4679,
  },
  {
    name: "T-GNN-Lite (Proposed)",
    precision: 0.7733,
    recall: 0.4915,
    f1: 0.601,
    rocAuc: 0.9601,
    prAuc: 0.6652,
    latencyMs: 26.7949,
    highlight: true,
  },
];

export const ABLATION_ROWS: BenchmarkRow[] = [
  {
    name: "T-GNN-Lite (Full Model)",
    precision: 0.7733,
    recall: 0.4915,
    f1: 0.601,
    rocAuc: 0.9601,
    prAuc: 0.6652,
    latencyMs: 27.4256,
    highlight: true,
  },
  {
    name: "w/o Temporal Decay (λ = 0)",
    precision: 0.3706,
    recall: 0.4492,
    f1: 0.4061,
    rocAuc: 0.8758,
    prAuc: 0.4249,
    latencyMs: 24.7151,
  },
  {
    name: "w/o 2-Hop Graph Diffusion",
    precision: 0.5057,
    recall: 0.3729,
    f1: 0.4293,
    rocAuc: 0.8816,
    prAuc: 0.4396,
    latencyMs: 20.1758,
  },
  {
    name: "w/o Isolation Scoring (α = 0)",
    precision: 0.7763,
    recall: 0.5,
    f1: 0.6082,
    rocAuc: 0.9612,
    prAuc: 0.6711,
    latencyMs: 11.9916,
  },
  {
    name: "w/o Cost-Sensitive Loss",
    precision: 0.7848,
    recall: 0.5254,
    f1: 0.6294,
    rocAuc: 0.9566,
    prAuc: 0.6626,
    latencyMs: 26.1562,
  },
];

export const MULTI_SEED_ROWS: MultiSeedRow[] = [
  {
    name: "Random Forest (RF)",
    precisionMean: 0.54,
    precisionSd: 0.2822,
    recallMean: 0.0373,
    recallSd: 0.0165,
    f1Mean: 0.0673,
    f1Sd: 0.0274,
    rocAucMean: 0.8775,
    rocAucSd: 0.0091,
    prAucMean: 0.2304,
    prAucSd: 0.0152,
    latencyMean: 24.8,
    latencySd: 2.97,
  },
  {
    name: "Isolation Forest (Unsup.)",
    precisionMean: 0.1382,
    precisionSd: 0.0322,
    recallMean: 0.3915,
    recallSd: 0.155,
    f1Mean: 0.1983,
    f1Sd: 0.0354,
    rocAucMean: 0.7381,
    rocAucSd: 0.0438,
    prAucMean: 0.1524,
    prAucSd: 0.0679,
  latencyMean: 57.3,
    latencySd: 3.9,
  },
  {
    name: "Neural MLP (AE-Bottleneck)",
    precisionMean: 0.2938,
    precisionSd: 0.0838,
    recallMean: 0.0831,
    recallSd: 0.0434,
    f1Mean: 0.123,
    f1Sd: 0.0507,
    rocAucMean: 0.6791,
    rocAucSd: 0.0762,
    prAucMean: 0.1356,
    prAucSd: 0.0197,
    latencyMean: 1.92,
    latencySd: 0.82,
  },
  {
    name: "HistGradientBoosting (Std)",
    precisionMean: 0.4011,
    precisionSd: 0.0629,
    recallMean: 0.2746,
    recallSd: 0.1032,
    f1Mean: 0.3156,
    f1Sd: 0.065,
    rocAucMean: 0.898,
    rocAucSd: 0.0076,
    prAucMean: 0.3243,
    prAucSd: 0.0389,
    latencyMean: 7.19,
    latencySd: 1.92,
  },
  {
    name: "T-GNN-Lite (α = 0)",
    precisionMean: 0.7773,
    precisionSd: 0.028,
    recallMean: 0.4678,
    recallSd: 0.1149,
    f1Mean: 0.5784,
    f1Sd: 0.0947,
    rocAucMean: 0.9635,
    rocAucSd: 0.0165,
    prAucMean: 0.6893,
    prAucSd: 0.0841,
    latencyMean: 16.61,
    latencySd: 5.73,
  },
  {
    name: "T-GNN-Lite (Full)",
    precisionMean: 0.7338,
    precisionSd: 0.0617,
    recallMean: 0.5203,
    recallSd: 0.103,
    f1Mean: 0.6067,
    f1Sd: 0.0883,
    rocAucMean: 0.9637,
    rocAucSd: 0.0177,
    prAucMean: 0.6976,
    prAucSd: 0.0843,
    latencyMean: 29.9,
    latencySd: 3.56,
    highlight: true,
  },
];

export const EQUATIONS = [
  {
    num: "1",
    label: "Causal Temporal-Decay Edge Weighting",
    formula: "W_vu = I[(u -> v) in E  AND  t_u <= t_v] * exp(-lambda * (t_v - t_u))",
  },
  {
    num: "2",
    label: "Row-Normalized Causal Transition Operator",
    formula: "P_hat_vu = W_vu / sum_u W_vu   (0 if isolated)",
  },
  {
    num: "3",
    label: "Parameter-Free 2-Hop Sparse Feature Diffusion",
    formula: "H^(1) = P_hat * X,    H^(2) = P_hat * H^(1) = P_hat^2 * X",
  },
  {
    num: "4",
    label: "Multi-Scale Heterophily & Topological Concatenation",
    formula: "Z_v = [ x_v || h_v^(1) || h_v^(2) || (x_v - h_v^(1)) || g_v^topo ] in R^(4d + 6)",
  },
  {
    num: "5",
    label: "Cost-Sensitive GBDT & Subspace Isolation Fusion",
    formula: "S_hybrid(v) = (1 - alpha) * sigma(F_M(Z_tilde_v)) + alpha * s_iso(Z_tilde_v^iso)",
  },
];

export const FIGURE_ASSETS: FigureAsset[] = [
  {
    id: "fig1",
    title: "Fig. 1. T-GNN-Lite Decoupled System Architecture",
    caption:
      "End-to-end causal temporal-decay CSR sparse diffusion, heterophily encoding, dual-branch Cost-Sensitive HistGBDT & Subspace Isolation Forest scoring, and F_1.25 alert fusion.",
    src: "/fig1_architecture.png",
    filename: "fig1_architecture.png",
  },
  {
    id: "fig2",
    title: "Fig. 2. ROC & Precision-Recall Curves (t = 15..20)",
    caption:
      "Out-of-time evaluation demonstrating T-GNN-Lite achieving 0.9601 ROC-AUC and 0.6652 PR-AUC (+76.1% relative over HistGradientBoosting).",
    src: "/fig2_roc_pr.png",
    filename: "fig2_roc_pr.png",
  },
  {
    id: "fig3",
    title: "Fig. 3. Detection Quality vs. CPU Inference Latency",
    caption:
      "Empirical Pareto frontier across baselines and T-GNN-Lite variants (alpha = 0 at 11.99 ms/1k tx and Full Model at 26.79 ms/1k tx).",
    src: "/fig3_pareto_latency.png",
    filename: "fig3_pareto_latency.png",
  },
  {
    id: "fig4",
    title: "Fig. 4. Permutation Importance by Diffusion Modality",
    caption:
      "Diffused and topological modalities contribute 75.9% of total out-of-time PR-AUC importance (1-hop 33.5%, 2-hop 40.9%) versus 24.1% from raw 0-hop features.",
    src: "/fig4_feature_importance.png",
    filename: "fig4_feature_importance.png",
  },
  {
    id: "fig5",
    title: "Fig. 5. Decay Sensitivity (λ) & Per-Epoch Drift Resilience",
    caption:
      "Sensitivity sweep over exponential decay rate λ and per-epoch PR-AUC trajectory across t = 15..20 after zero-day typology onset at t = 16.",
    src: "/fig5_sensitivity_drift.png",
    filename: "fig5_sensitivity_drift.png",
  },
];
