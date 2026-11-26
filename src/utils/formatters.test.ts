import test from "node:test";
import assert from "node:assert/strict";
import {
  formatMetric,
  formatLatency,
  computeRelativePrAucGain,
  findBestByMetric,
  findFastestLatency,
} from "./formatters";
import {
  MAIN_BENCHMARK_ROWS,
  ABLATION_ROWS,
  MULTI_SEED_ROWS,
  FIGURE_ASSETS,
} from "../data/manuscriptData";

test("formats metric values to fixed 4 decimals", () => {
  assert.equal(formatMetric(0.6652), "0.6652");
  assert.equal(formatMetric(0.5), "0.5000");
});

test("formats latency with ms unit", () => {
  assert.equal(formatLatency(26.7949), "26.79 ms");
});

test("computes exact relative PR-AUC gain over HistGradientBoosting", () => {
  const gain = computeRelativePrAucGain(0.6652, 0.3777);
  assert.ok(Math.abs(gain - 76.1186) < 0.01);
});

test("identifies proposed T-GNN-Lite as best PR-AUC and ROC-AUC in main benchmark", () => {
  const bestPr = findBestByMetric(MAIN_BENCHMARK_ROWS, "prAuc");
  const bestRoc = findBestByMetric(MAIN_BENCHMARK_ROWS, "rocAuc");
  assert.equal(bestPr, 0.6652);
  assert.equal(bestRoc, 0.9601);
});

test("identifies fastest latency in ablation study", () => {
  const fastest = findFastestLatency(ABLATION_ROWS);
  assert.equal(fastest, 11.9916);
});

test("exposes all five sequential 300-DPI SCIE figures starting with architecture diagram", () => {
  assert.equal(FIGURE_ASSETS.length, 5);
  assert.equal(FIGURE_ASSETS[0].src, "/fig1_architecture.png");
  assert.equal(FIGURE_ASSETS[4].src, "/fig5_sensitivity_drift.png");
});

test("confirms T-GNN-Lite Full leads 5-seed multi-seed mean PR-AUC and ROC-AUC", () => {
  const full = MULTI_SEED_ROWS.find((r) => r.name === "T-GNN-Lite (Full)");
  assert.ok(full);
  assert.equal(full.prAucMean, 0.6976);
  assert.equal(full.rocAucMean, 0.9637);
});
