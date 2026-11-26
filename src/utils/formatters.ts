import type { BenchmarkRow } from "../data/manuscriptData";

export function formatMetric(value: number, decimals = 4): string {
  return value.toFixed(decimals);
}

export function formatLatency(msPer1k: number): string {
  return `${msPer1k.toFixed(2)} ms`;
}

export function computeRelativePrAucGain(
  proposedPrAuc: number,
  baselinePrAuc: number,
): number {
  if (baselinePrAuc <= 0) {
    return 0;
  }
  return ((proposedPrAuc - baselinePrAuc) / baselinePrAuc) * 100;
}

export function findBestByMetric(
  rows: BenchmarkRow[],
  key: keyof Pick<BenchmarkRow, "precision" | "recall" | "f1" | "rocAuc" | "prAuc">,
): number {
  return rows.reduce((max, row) => (row[key] > max ? row[key] : max), -Infinity);
}

export function findFastestLatency(rows: BenchmarkRow[]): number {
  return rows.reduce(
    (min, row) => (row.latencyMs < min ? row.latencyMs : min),
    Infinity,
  );
}
