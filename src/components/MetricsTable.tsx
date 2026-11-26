import { useState } from "react";
import {
  MAIN_BENCHMARK_ROWS,
  ABLATION_ROWS,
  MULTI_SEED_ROWS,
  MANUSCRIPT_META,
  type BenchmarkRow,
} from "../data/manuscriptData";
import {
  formatMetric,
  formatLatency,
  findBestByMetric,
} from "../utils/formatters";

type TableTab = "benchmark" | "multiseed" | "ablation";

export function MetricsTable() {
  const [activeTab, setActiveTab] = useState<TableTab>("benchmark");

  const rows: BenchmarkRow[] =
    activeTab === "benchmark" ? MAIN_BENCHMARK_ROWS : ABLATION_ROWS;

  const bestF1 = findBestByMetric(rows, "f1");
  const bestRoc = findBestByMetric(rows, "rocAuc");
  const bestPr = findBestByMetric(rows, "prAuc");

  const { confusionMatrix, significanceTests } = MANUSCRIPT_META;

  return (
    <section
      id="results"
      aria-labelledby="results-heading"
      className="py-12 border-t border-stone-200"
    >
      <div className="flex flex-col md:flex-row md:items-end justify-between gap-4 mb-6">
        <div>
          <p className="text-xs uppercase tracking-widest text-stone-500 font-mono mb-2">
            Section 5 · Empirical Evaluation (t = 15..20)
          </p>
          <h2
            id="results-heading"
            className="text-2xl md:text-3xl font-semibold text-stone-900"
            style={{ fontFamily: "var(--font-display)" }}
          >
            Out-of-Time Detection Performance &amp; Statistical Robustness
          </h2>
        </div>

        <div
          role="tablist"
          aria-label="Evaluation result tables"
          className="inline-flex items-center gap-1 p-1 bg-stone-200/70 rounded-lg self-start shrink-0"
        >
          <button
            type="button"
            role="tab"
            aria-selected={activeTab === "benchmark"}
            onClick={() => setActiveTab("benchmark")}
            className={`px-3 py-2 text-xs font-medium rounded-md transition-colors whitespace-nowrap shrink-0 cursor-pointer focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-900 ${
              activeTab === "benchmark"
                ? "bg-white text-stone-900 shadow-xs"
                : "text-stone-600 hover:text-stone-900"
            }`}
          >
            Main (Table 4)
          </button>
          <button
            type="button"
            role="tab"
            aria-selected={activeTab === "multiseed"}
            onClick={() => setActiveTab("multiseed")}
            className={`px-3 py-2 text-xs font-medium rounded-md transition-colors whitespace-nowrap shrink-0 cursor-pointer focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-900 ${
              activeTab === "multiseed"
                ? "bg-white text-stone-900 shadow-xs"
                : "text-stone-600 hover:text-stone-900"
            }`}
          >
            5-Seed Stats (Table 5)
          </button>
          <button
            type="button"
            role="tab"
            aria-selected={activeTab === "ablation"}
            onClick={() => setActiveTab("ablation")}
            className={`px-3 py-2 text-xs font-medium rounded-md transition-colors whitespace-nowrap shrink-0 cursor-pointer focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-900 ${
              activeTab === "ablation"
                ? "bg-white text-stone-900 shadow-xs"
                : "text-stone-600 hover:text-stone-900"
            }`}
          >
            Ablation (Table 6)
          </button>
        </div>
      </div>

      <div className="bg-white border border-stone-200 rounded-lg overflow-x-auto">
        {activeTab === "multiseed" ? (
          <table className="w-full text-left border-collapse">
            <thead>
              <tr className="border-b border-stone-300 bg-stone-100/80 text-[11px] uppercase tracking-wider text-stone-600 font-mono">
                <th scope="col" className="py-3 px-3 font-semibold">
                  Model (5 Seeds: Mean ± SD)
                </th>
                <th scope="col" className="py-3 px-2.5 text-right font-semibold">
                  Precision
                </th>
                <th scope="col" className="py-3 px-2.5 text-right font-semibold">
                  Recall
                </th>
                <th scope="col" className="py-3 px-2.5 text-right font-semibold">
                  F1 (Illicit)
                </th>
                <th scope="col" className="py-3 px-2.5 text-right font-semibold">
                  ROC-AUC
                </th>
                <th scope="col" className="py-3 px-2.5 text-right font-semibold">
                  PR-AUC
                </th>
                <th scope="col" className="py-3 px-3 text-right font-semibold">
                  Latency (ms/1k)
                </th>
              </tr>
            </thead>
            <tbody className="divide-y divide-stone-200 text-xs">
              {MULTI_SEED_ROWS.map((row) => (
                <tr
                  key={row.name}
                  className={
                    row.highlight
                      ? "bg-blue-950/[0.04] font-semibold text-stone-900"
                      : "text-stone-700 hover:bg-stone-50 transition-colors"
                  }
                >
                  <td className="py-3 px-3 whitespace-nowrap">{row.name}</td>
                  <td className="py-3 px-2.5 text-right font-mono tabular-nums whitespace-nowrap">
                    {row.precisionMean.toFixed(4)} ± {row.precisionSd.toFixed(4)}
                  </td>
                  <td className="py-3 px-2.5 text-right font-mono tabular-nums whitespace-nowrap">
                    {row.recallMean.toFixed(4)} ± {row.recallSd.toFixed(4)}
                  </td>
                  <td
                    className={`py-3 px-2.5 text-right font-mono tabular-nums whitespace-nowrap ${
                      row.highlight ? "text-blue-900 font-semibold" : ""
                    }`}
                  >
                    {row.f1Mean.toFixed(4)} ± {row.f1Sd.toFixed(4)}
                  </td>
                  <td
                    className={`py-3 px-2.5 text-right font-mono tabular-nums whitespace-nowrap ${
                      row.highlight ? "text-blue-900 font-semibold" : ""
                    }`}
                  >
                    {row.rocAucMean.toFixed(4)} ± {row.rocAucSd.toFixed(4)}
                  </td>
                  <td
                    className={`py-3 px-2.5 text-right font-mono tabular-nums whitespace-nowrap ${
                      row.highlight ? "text-blue-900 font-semibold" : ""
                    }`}
                  >
                    {row.prAucMean.toFixed(4)} ± {row.prAucSd.toFixed(4)}
                  </td>
                  <td className="py-3 px-3 text-right font-mono tabular-nums whitespace-nowrap">
                    {row.latencyMean.toFixed(2)} ± {row.latencySd.toFixed(2)}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        ) : (
          <table className="w-full text-left border-collapse">
            <thead>
              <tr className="border-b border-stone-300 bg-stone-100/80 text-xs uppercase tracking-wider text-stone-600 font-mono">
                <th scope="col" className="py-3.5 px-4 font-semibold">
                  {activeTab === "benchmark" ? "Model" : "Model Variant"}
                </th>
                <th scope="col" className="py-3.5 px-4 text-right font-semibold">
                  Precision
                </th>
                <th scope="col" className="py-3.5 px-4 text-right font-semibold">
                  Recall
                </th>
                <th scope="col" className="py-3.5 px-4 text-right font-semibold">
                  F1 (Illicit)
                </th>
                <th scope="col" className="py-3.5 px-4 text-right font-semibold">
                  ROC-AUC
                </th>
                <th scope="col" className="py-3.5 px-4 text-right font-semibold">
                  PR-AUC
                </th>
                <th scope="col" className="py-3.5 px-4 text-right font-semibold">
                  Latency / 1k tx
                </th>
              </tr>
            </thead>
            <tbody className="divide-y divide-stone-200 text-sm">
              {rows.map((row) => (
                <tr
                  key={row.name}
                  className={
                    row.highlight
                      ? "bg-blue-950/[0.04] font-semibold text-stone-900"
                      : "text-stone-700 hover:bg-stone-50 transition-colors"
                  }
                >
                  <td className="py-3.5 px-4 whitespace-nowrap">{row.name}</td>
                  <td className="py-3.5 px-4 text-right font-mono tabular-nums">
                    {formatMetric(row.precision)}
                  </td>
                  <td className="py-3.5 px-4 text-right font-mono tabular-nums">
                    {formatMetric(row.recall)}
                  </td>
                  <td
                    className={`py-3.5 px-4 text-right font-mono tabular-nums ${
                      row.f1 === bestF1 ? "text-blue-900 font-semibold" : ""
                    }`}
                  >
                    {formatMetric(row.f1)}
                  </td>
                  <td
                    className={`py-3.5 px-4 text-right font-mono tabular-nums ${
                      row.rocAuc === bestRoc ? "text-blue-900 font-semibold" : ""
                    }`}
                  >
                    {formatMetric(row.rocAuc)}
                  </td>
                  <td
                    className={`py-3.5 px-4 text-right font-mono tabular-nums ${
                      row.prAuc === bestPr ? "text-blue-900 font-semibold" : ""
                    }`}
                  >
                    {formatMetric(row.prAuc)}
                  </td>
                  <td className="py-3.5 px-4 text-right font-mono tabular-nums">
                    {formatLatency(row.latencyMs)}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>

      <div className="mt-3 flex flex-col sm:flex-row sm:items-center justify-between gap-2 text-xs text-stone-500 leading-relaxed">
        <p>
          {activeTab === "benchmark"
            ? "Table 4: Out-of-time evaluation across t = 15..20 (N = 3,000 test transactions, 118 illicit). T-GNN-Lite improves PR-AUC by +76.1% relative over HistGradientBoosting while sustaining 26.79 ms/1k CPU latency."
            : activeTab === "multiseed"
              ? `Table 5: Paired t-test across 5 seeds confirms significant gains vs. HistGBDT (PR-AUC t = ${significanceTests.prVsHistGbdt.t.toFixed(3)}, p = ${significanceTests.prVsHistGbdt.p.toFixed(4)}; F1 t = ${significanceTests.f1VsHistGbdt.t.toFixed(3)}, p = ${significanceTests.f1VsHistGbdt.p.toFixed(4)}) and Random Forest (PR-AUC p = ${significanceTests.prVsRf.p.toFixed(4)}).`
              : "Table 6: Component ablation on t = 15..20. Disabling temporal decay (λ = 0) reduces PR-AUC by −0.2403 and disabling 2-hop diffusion reduces PR-AUC by −0.2256; α = 0 lowers latency to 11.99 ms/1k."}
        </p>
        <p className="font-mono text-stone-600 whitespace-nowrap shrink-0">
          SOC Confusion (N=3,000): TP={confusionMatrix.tp} · FP={confusionMatrix.fp} · FN={confusionMatrix.fn} · TN={confusionMatrix.tn} (FPR {confusionMatrix.fprPct}%)
        </p>
      </div>
    </section>
  );
}
