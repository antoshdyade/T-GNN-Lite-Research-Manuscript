import { useState } from "react";
import { Download, FileText, Maximize2, X } from "lucide-react";
import {
  MANUSCRIPT_META,
  RESEARCH_HIGHLIGHTS,
  ABSTRACT_SECTIONS,
  EQUATIONS,
  FIGURE_ASSETS,
  TARGET_JOURNALS,
  type FigureAsset,
} from "./data/manuscriptData";
import { MetricsTable } from "./components/MetricsTable";

export default function App() {
  const [selectedFigure, setSelectedFigure] = useState<FigureAsset | null>(
    null,
  );
  const [downloadFeedback, setDownloadFeedback] = useState<string>("");

  function handleDocxDownloadClick() {
    setDownloadFeedback(
      "Downloading T_GNN_Lite_Manuscript.docx (includes SCIE highlights, nomenclature, 5-seed statistics, SOC confusion analysis, and all five 300-DPI figures).",
    );
  }

  return (
    <div className="min-h-screen flex flex-col bg-[#FAF9F5] text-stone-900">
      {/* 3-Zone Top Bar Contract */}
      <header className="border-b border-stone-200 bg-[#FAF9F5]/95 backdrop-blur-xs sticky top-0 z-30">
        <div className="max-w-6xl mx-auto px-6 py-4 flex items-center justify-between gap-8">
          <a
            href="#top"
            className="text-lg font-bold tracking-tight text-stone-900 whitespace-nowrap shrink-0"
            style={{ fontFamily: "var(--font-display)" }}
          >
            T-GNN-Lite Archive
          </a>

          <nav
            aria-label="Manuscript sections"
            className="hidden md:flex items-center gap-6 text-sm text-stone-600"
          >
            <a
              href="#abstract"
              className="hover:text-stone-900 hover:underline underline-offset-4 transition-colors whitespace-nowrap shrink-0"
            >
              Abstract
            </a>
            <a
              href="#formulation"
              className="hover:text-stone-900 hover:underline underline-offset-4 transition-colors whitespace-nowrap shrink-0"
            >
              Methodology
            </a>
            <a
              href="#results"
              className="hover:text-stone-900 hover:underline underline-offset-4 transition-colors whitespace-nowrap shrink-0"
            >
              Results
            </a>
            <a
              href="#figures"
              className="hover:text-stone-900 hover:underline underline-offset-4 transition-colors whitespace-nowrap shrink-0"
            >
              Figures
            </a>
            <a
              href="#journal-guide"
              className="hover:text-stone-900 hover:underline underline-offset-4 transition-colors whitespace-nowrap shrink-0"
            >
              Journal Guide
            </a>
          </nav>

          <a
            href={MANUSCRIPT_META.docxPath}
            download={MANUSCRIPT_META.docxFilename}
            onClick={handleDocxDownloadClick}
            className="inline-flex items-center gap-2 px-4 py-2 text-xs font-medium text-white bg-blue-900 hover:bg-blue-950 rounded-md transition-colors whitespace-nowrap shrink-0 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-900"
          >
            <Download className="w-3.5 h-3.5" aria-hidden="true" />
            <span>Download .docx</span>
          </a>
        </div>
      </header>

      <main id="top" className="flex-1 max-w-6xl w-full mx-auto px-6 py-10">
        {/* Manuscript Header & Primary Export Focal Anchor */}
        <section className="pb-12">
          <div className="flex flex-wrap items-center gap-2 text-xs font-mono text-stone-500 mb-4">
            <span>{MANUSCRIPT_META.subtitle}</span>
            <span aria-hidden="true">·</span>
            <span>N = 10,000 Transactions</span>
            <span aria-hidden="true">·</span>
            <span>44,934 Causal Edges</span>
            <span aria-hidden="true">·</span>
            <span>4.04% Illicit Class Ratio</span>
          </div>

          <h1
            className="text-3xl md:text-4xl lg:text-[2.6rem] font-bold leading-tight text-stone-950 max-w-4xl text-balance"
            style={{ fontFamily: "var(--font-display)" }}
          >
            {MANUSCRIPT_META.title}
          </h1>

          <div className="mt-8 grid grid-cols-1 lg:grid-cols-12 gap-8 items-stretch">
            <div className="lg:col-span-8 bg-white border border-stone-200 rounded-lg p-6 flex flex-col justify-between">
              <div>
                <h2 className="text-sm font-semibold text-stone-900 mb-2">
                  Complete Publication Package (Word .docx)
                </h2>
                <p className="text-sm text-stone-600 leading-relaxed max-w-2xl">
                  Includes Elsevier Highlights, Structured Abstract, revised
                  human-authored academic prose, Nomenclature &amp; Hyperparameter
                  Tables, System Architecture Diagram (Fig. 1), Algorithm 1,
                  native Word Equation Editor (OMML) expressions, 5-seed
                  paired t-tests, SOC confusion analysis, all five 300-DPI
                  figures, CRediT / Availability statements, and 40 verified
                  references with DOI links.
                </p>
              </div>

              <div className="mt-6 flex flex-wrap items-center gap-3">
                <a
                  href={MANUSCRIPT_META.docxPath}
                  download={MANUSCRIPT_META.docxFilename}
                  onClick={handleDocxDownloadClick}
                  data-testid="primary-docx-download"
                  className="inline-flex items-center gap-2.5 px-5 py-3 text-sm font-medium text-white bg-blue-900 hover:bg-blue-950 rounded-md transition-colors whitespace-nowrap shrink-0 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-900"
                >
                  <FileText className="w-4 h-4" aria-hidden="true" />
                  <span>Download Complete Manuscript (.docx)</span>
                </a>

                <a
                  href={MANUSCRIPT_META.guideDocxPath}
                  download={MANUSCRIPT_META.guideDocxFilename}
                  data-testid="guide-docx-download"
                  className="inline-flex items-center gap-2 px-4 py-3 text-sm font-medium text-blue-900 bg-blue-50 hover:bg-blue-100 border border-blue-900/20 rounded-md transition-colors whitespace-nowrap shrink-0 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-900"
                >
                  <Download className="w-4 h-4" aria-hidden="true" />
                  <span>Journal Submission Guide (.docx)</span>
                </a>

                <span className="text-xs font-mono text-stone-500">
                  T_GNN_Lite_Manuscript.docx · 1.44 MB · 421 OMML Equations · 40 DOIs
                </span>
              </div>

              {downloadFeedback && (
                <p
                  role="status"
                  className="mt-3 text-xs text-blue-900 font-medium"
                >
                  {downloadFeedback}
                </p>
              )}
            </div>

            <div className="lg:col-span-4 bg-white border border-stone-200 rounded-lg p-6 grid grid-cols-2 gap-4">
              <div>
                <p className="text-xs font-mono uppercase tracking-wider text-stone-500">
                  Test PR-AUC
                </p>
                <p className="mt-1 text-2xl font-mono font-semibold tabular-nums text-blue-900">
                  0.6652
                </p>
                <p className="text-xs text-stone-500 mt-0.5">
                  +76.1% vs. HistGBDT
                </p>
              </div>
              <div>
                <p className="text-xs font-mono uppercase tracking-wider text-stone-500">
                  Test ROC-AUC
                </p>
                <p className="mt-1 text-2xl font-mono font-semibold tabular-nums text-stone-900">
                  0.9601
                </p>
                <p className="text-xs text-stone-500 mt-0.5">
                  t = 15..20 split
                </p>
              </div>
              <div>
                <p className="text-xs font-mono uppercase tracking-wider text-stone-500">
                  Illicit F1
                </p>
                <p className="mt-1 text-2xl font-mono font-semibold tabular-nums text-stone-900">
                  0.6010
                </p>
                <p className="text-xs text-stone-500 mt-0.5">
                  Precision 0.7733
                </p>
              </div>
              <div>
                <p className="text-xs font-mono uppercase tracking-wider text-stone-500">
                  CPU Latency
                </p>
                <p className="mt-1 text-2xl font-mono font-semibold tabular-nums text-stone-900">
                  26.79 ms
                </p>
                <p className="text-xs text-stone-500 mt-0.5">
                  11.99 ms at α = 0
                </p>
              </div>
            </div>
          </div>
        </section>

        {/* Structured Abstract */}
        <section
          id="abstract"
          aria-labelledby="abstract-heading"
          className="py-12 border-t border-stone-200"
        >
          <p className="text-xs uppercase tracking-widest text-stone-500 font-mono mb-2">
            Structured Abstract
          </p>
          <h2
            id="abstract-heading"
            className="text-2xl md:text-3xl font-semibold text-stone-900 mb-6"
            style={{ fontFamily: "var(--font-display)" }}
          >
            Manuscript Summary
          </h2>

          <div className="max-w-3xl space-y-4 text-base leading-relaxed text-stone-800">
            {ABSTRACT_SECTIONS.map((sec) => (
              <p key={sec.label}>
                <strong className="font-semibold text-stone-950">
                  {sec.label}:{" "}
                </strong>
                {sec.text}
              </p>
            ))}
          </div>

          <div className="mt-8 max-w-3xl bg-white border border-stone-200 rounded-lg p-5">
            <h3 className="text-xs font-mono uppercase tracking-wider text-stone-500 mb-3">
              SCIE Research Highlights
            </h3>
            <ul className="space-y-2 text-sm text-stone-700 list-disc pl-5">
              {RESEARCH_HIGHLIGHTS.map((item) => (
                <li key={item} className="leading-relaxed">
                  {item}
                </li>
              ))}
            </ul>
          </div>
        </section>

        {/* Mathematical Formulation */}
        <section
          id="formulation"
          aria-labelledby="formulation-heading"
          className="py-12 border-t border-stone-200"
        >
          <p className="text-xs uppercase tracking-widest text-stone-500 font-mono mb-2">
            Section 3 · Mathematical Architecture
          </p>
          <h2
            id="formulation-heading"
            className="text-2xl md:text-3xl font-semibold text-stone-900 mb-6"
            style={{ fontFamily: "var(--font-display)" }}
          >
            T-GNN-Lite Core Equations &amp; Complexity
          </h2>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {EQUATIONS.map((eq) => (
              <div
                key={eq.num}
                className="bg-white border border-stone-200 rounded-lg p-5 flex flex-col justify-between"
              >
                <div className="flex items-center justify-between gap-2 mb-3">
                  <span className="text-xs font-medium text-stone-700">
                    {eq.label}
                  </span>
                  <span className="text-xs font-mono text-stone-400">
                    ({eq.num})
                  </span>
                </div>
                <code className="text-xs md:text-sm font-mono text-stone-900 bg-stone-50 border border-stone-200 rounded px-3 py-2.5 overflow-x-auto whitespace-nowrap">
                  {eq.formula}
                </code>
              </div>
            ))}

            <div className="bg-white border border-stone-200 rounded-lg p-5 flex flex-col justify-between">
              <div className="flex items-center justify-between gap-2 mb-3">
                <span className="text-xs font-medium text-stone-700">
                  Asymptotic Diffusion Complexity
                </span>
                <span className="text-xs font-mono text-stone-400">
                  O(K|E|d)
                </span>
              </div>
              <p className="text-sm text-stone-600 leading-relaxed">
                Replaces <span className="font-mono">O(L|E|d²)</span>{" "}
                backpropagation message passing with parameter-free CSR sparse
                matrix multiplication, enabling single-thread CPU deployment.
              </p>
            </div>
          </div>
        </section>

        {/* Interactive Results & Ablation Tables */}
        <MetricsTable />

        {/* 300-DPI Publication Figures */}
        <section
          id="figures"
          aria-labelledby="figures-heading"
          className="py-12 border-t border-stone-200"
        >
          <p className="text-xs uppercase tracking-widest text-stone-500 font-mono mb-2">
            Sections 3.2 &amp; 5 · High-Resolution Visuals (300 DPI)
          </p>
          <h2
            id="figures-heading"
            className="text-2xl md:text-3xl font-semibold text-stone-900 mb-6"
            style={{ fontFamily: "var(--font-display)" }}
          >
            Architecture Diagram &amp; Empirical Figures
          </h2>

          <div className="space-y-8">
            {FIGURE_ASSETS.map((fig) => (
              <figure
                key={fig.id}
                className="bg-white border border-stone-200 rounded-lg p-6"
              >
                <div className="flex flex-wrap items-center justify-between gap-4 mb-4">
                  <h3 className="text-base font-semibold text-stone-900">
                    {fig.title}
                  </h3>
                  <div className="flex items-center gap-3">
                    <button
                      type="button"
                      onClick={() => setSelectedFigure(fig)}
                      className="inline-flex items-center gap-1.5 px-3 py-1.5 text-xs font-medium text-stone-700 bg-stone-100 hover:bg-stone-200 rounded-md transition-colors whitespace-nowrap shrink-0 cursor-pointer focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-900"
                    >
                      <Maximize2 className="w-3.5 h-3.5" aria-hidden="true" />
                      <span>Inspect</span>
                    </button>
                    <a
                      href={fig.src}
                      download={fig.filename}
                      className="inline-flex items-center gap-1.5 px-3 py-1.5 text-xs font-medium text-blue-900 border border-blue-900/25 hover:bg-blue-950/5 rounded-md transition-colors whitespace-nowrap shrink-0"
                    >
                      <Download className="w-3.5 h-3.5" aria-hidden="true" />
                      <span>Download PNG</span>
                    </a>
                  </div>
                </div>

                <div className="bg-stone-50 border border-stone-200 rounded p-3 flex justify-center">
                  <img
                    src={fig.src}
                    alt={fig.title}
                    className="max-h-[420px] w-auto object-contain"
                  />
                </div>

                <figcaption className="mt-3 text-xs font-serif italic text-stone-600 leading-relaxed">
                  {fig.caption}
                </figcaption>
              </figure>
            ))}
          </div>
        </section>

        {/* SCIE Journal Selection & Minimal-Revision Submission Guide */}
        <section
          id="journal-guide"
          aria-labelledby="journal-guide-heading"
          className="py-12 border-t border-stone-200"
        >
          <div className="flex flex-col md:flex-row md:items-end justify-between gap-4 mb-6">
            <div>
              <p className="text-xs uppercase tracking-widest text-stone-500 font-mono mb-2">
                Submission Strategy · Fast-Track SCIE Selection
              </p>
              <h2
                id="journal-guide-heading"
                className="text-2xl md:text-3xl font-semibold text-stone-900"
                style={{ fontFamily: "var(--font-display)" }}
              >
                Recommended SCIE Journals &amp; Review Readiness
              </h2>
            </div>

            <a
              href={MANUSCRIPT_META.guideDocxPath}
              download={MANUSCRIPT_META.guideDocxFilename}
              className="inline-flex items-center gap-2 px-4 py-2 text-xs font-medium text-blue-900 bg-white border border-blue-900/25 hover:bg-blue-50 rounded-md transition-colors whitespace-nowrap shrink-0 self-start"
            >
              <Download className="w-3.5 h-3.5" aria-hidden="true" />
              <span>Download Submission Guide &amp; Cover Letter (.docx)</span>
            </a>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {TARGET_JOURNALS.map((j) => (
              <div
                key={j.journal}
                className="bg-white border border-stone-200 rounded-lg p-5 flex flex-col justify-between"
              >
                <div>
                  <div className="flex items-center justify-between gap-2 mb-2">
                    <span className="text-xs font-mono font-semibold text-blue-900">
                      {j.rank}
                    </span>
                    <span className="text-xs font-mono text-stone-500">
                      {j.indexing}
                    </span>
                  </div>
                  <h3 className="text-base font-semibold text-stone-900">
                    {j.journal}{" "}
                    <span className="text-xs font-normal text-stone-500">
                      ({j.publisher})
                    </span>
                  </h3>
                  <p className="mt-2 text-sm text-stone-600 leading-relaxed">
                    {j.fitNote}
                  </p>
                </div>

                <div className="mt-4 pt-3 border-t border-stone-100 grid grid-cols-2 gap-2 text-xs text-stone-600">
                  <div>
                    <span className="font-semibold text-stone-800">Speed: </span>
                    {j.turnaround}
                  </div>
                  <div>
                    <span className="font-semibold text-stone-800">Fee: </span>
                    {j.apcNote}
                  </div>
                  <div className="col-span-2">
                    <span className="font-semibold text-stone-800">
                      Review Model:{" "}
                    </span>
                    {j.reviewModel}
                  </div>
                </div>
              </div>
            ))}
          </div>
        </section>
      </main>

      <footer className="border-t border-stone-200 py-8">
        <div className="max-w-6xl mx-auto px-6 flex flex-col sm:flex-row items-center justify-between gap-4 text-xs text-stone-500">
          <span>
            T-GNN-Lite Research Archive · Prepared for Q1 Scopus / SCI Peer
            Review
          </span>
          <a
            href={MANUSCRIPT_META.docxPath}
            download={MANUSCRIPT_META.docxFilename}
            className="font-medium text-blue-900 hover:underline underline-offset-4"
          >
            Download T_GNN_Lite_Manuscript.docx
          </a>
        </div>
      </footer>

      {/* Accessible Figure Lightbox Modal */}
      {selectedFigure && (
        <div
          role="dialog"
          aria-modal="true"
          aria-label={selectedFigure.title}
          className="fixed inset-0 z-50 bg-stone-950/75 flex items-center justify-center p-4"
          onClick={() => setSelectedFigure(null)}
        >
          <div
            className="bg-white border border-stone-200 rounded-lg max-w-5xl w-full p-6"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="flex items-center justify-between gap-4 mb-4">
              <h3 className="text-base font-semibold text-stone-900">
                {selectedFigure.title}
              </h3>
              <button
                type="button"
                aria-label="Close figure preview"
                onClick={() => setSelectedFigure(null)}
                className="p-2 text-stone-600 hover:text-stone-900 rounded-md hover:bg-stone-100 cursor-pointer"
              >
                <X className="w-4 h-4" aria-hidden="true" />
              </button>
            </div>
            <div className="bg-stone-50 border border-stone-200 rounded p-4 flex justify-center">
              <img
                src={selectedFigure.src}
                alt={selectedFigure.title}
                className="max-h-[70vh] w-auto object-contain"
              />
            </div>
            <p className="mt-3 text-xs italic text-stone-600">
              {selectedFigure.caption}
            </p>
          </div>
        </div>
      )}
    </div>
  );
}
