import React, { useEffect, useState } from "react";
import { Download, Printer, FileSpreadsheet, FileText } from "lucide-react";
import { apiRequest, downloadAuthorizedFile } from "../api/client";
import { DocumentAnalysis, DocumentItem } from "../types";
import { RiskBadge } from "../components/RiskBadge";
import { DisclaimerBanner } from "../components/DisclaimerBanner";

interface ReportsPageProps {
  selectedDocId: string | null;
}

export const ReportsPage: React.FC<ReportsPageProps> = ({ selectedDocId }) => {
  const [analyzedDocs, setAnalyzedDocs] = useState<DocumentItem[]>([]);
  const [activeDocId, setActiveDocId] = useState<string>(selectedDocId || "");
  const [analysis, setAnalysis] = useState<DocumentAnalysis | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    apiRequest<{ documents: DocumentItem[] }>("/api/documents")
      .then((res) => {
        const done = res.documents.filter((d) => Boolean(d.analysis_id));
        setAnalyzedDocs(done);
        if (!activeDocId && done.length > 0) {
          setActiveDocId(done[0].id);
        }
      })
      .catch((err) => setError(err?.message || "Failed to load analyzed documents."));
  }, []);

  useEffect(() => {
    if (!activeDocId) {
      setAnalysis(null);
      return;
    }
    apiRequest<{ analysis: DocumentAnalysis }>(`/api/analysis/${activeDocId}`)
      .then((res) => setAnalysis(res.analysis))
      .catch(() => setAnalysis(null));
  }, [activeDocId]);

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 no-print">
        <div>
          <h1 className="font-editorial text-3xl font-semibold">Intelligence Reports</h1>
          <p className="text-sm text-[var(--text-secondary)]">
            Export executive legal intelligence reports in PDF or CSV, or print directly.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <select
            value={activeDocId}
            onChange={(e) => setActiveDocId(e.target.value)}
            className="px-3 py-2 rounded-lg bg-[var(--bg-secondary)] border border-[var(--border-subtle)] text-xs max-w-[240px]"
          >
            <option value="">Select analyzed document...</option>
            {analyzedDocs.map((d) => (
              <option key={d.id} value={d.id}>
                {d.filename}
              </option>
            ))}
          </select>

          {analysis && (
            <>
              <button
                type="button"
                onClick={() => window.print()}
                className="px-3 py-2 rounded-lg border border-[var(--border-subtle)] hover:border-[#C8A45D] text-xs flex items-center gap-1.5"
              >
                <Printer className="w-3.5 h-3.5 text-[#C8A45D]" /> Print
              </button>
              <button
                type="button"
                onClick={() =>
                  downloadAuthorizedFile(
                    `/api/reports/${activeDocId}/csv`,
                    `${analysis.document_name}_Report.csv`
                  )
                }
                className="px-3 py-2 rounded-lg border border-[var(--border-subtle)] hover:border-[#C8A45D] text-xs flex items-center gap-1.5"
              >
                <FileSpreadsheet className="w-3.5 h-3.5 text-[#C8A45D]" /> CSV
              </button>
              <button
                type="button"
                onClick={() =>
                  downloadAuthorizedFile(
                    `/api/reports/${activeDocId}/pdf`,
                    `${analysis.document_name}_Report.pdf`
                  )
                }
                className="px-4 py-2 rounded-lg bg-[#C8A45D] hover:bg-[#B8934B] text-[#121110] font-semibold text-xs flex items-center gap-1.5"
              >
                <Download className="w-3.5 h-3.5" /> Download PDF
              </button>
            </>
          )}
        </div>
      </div>

      {error && (
        <div className="px-4 py-3 rounded-lg border border-[#7D2935] bg-[#7D2935]/15 text-[#E88D7D] text-xs">
          {error}
        </div>
      )}

      {analysis ? (
        <div className="surface-card rounded-xl p-8 space-y-6">
          <div className="border-b border-[var(--border-subtle)] pb-5 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
            <div>
              <p className="text-xs uppercase tracking-[0.2em] text-[#C8A45D] font-semibold">
                LegalLens Intelligence Report
              </p>
              <h2 className="font-editorial text-3xl font-bold mt-1">{analysis.document_name}</h2>
              <p className="text-xs text-[var(--text-secondary)] mt-1">
                Category: {analysis.document_category} • Pages: {analysis.page_count} • Analyzed:{" "}
                {new Date(analysis.created_at).toLocaleString()}
              </p>
            </div>
            <div className="text-left sm:text-right">
              <div className="font-editorial text-3xl font-bold text-[#C8A45D]">
                {analysis.overall_risk_score} / 100
              </div>
              <div className="mt-1">
                <RiskBadge level={analysis.risk_level} />
              </div>
            </div>
          </div>

          <DisclaimerBanner />

          <div>
            <h3 className="font-editorial text-xl font-semibold mb-2">Executive Summary</h3>
            <p className="text-sm text-[var(--text-secondary)] leading-relaxed whitespace-pre-line">
              {analysis.executive_summary}
            </p>
          </div>

          <div>
            <h3 className="font-editorial text-xl font-semibold mb-3">
              Important Clauses & Risk Analysis ({analysis.clauses.length})
            </h3>
            <div className="space-y-3">
              {analysis.clauses.map((c, idx) => (
                <div
                  key={idx}
                  className="p-4 rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-elevated)]/30 space-y-1.5 text-xs"
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className="font-semibold text-sm">{c.clause_title}</span>
                    <div className="flex items-center gap-2">
                      <span className="font-mono text-[#C8A45D]">Page {c.page_number}</span>
                      <RiskBadge level={c.risk_level} />
                    </div>
                  </div>
                  <p className="text-[var(--text-secondary)]">{c.explanation}</p>
                  <p className="text-[var(--text-secondary)] italic">"{c.original_text}"</p>
                </div>
              ))}
            </div>
          </div>

          {analysis.recommendations.length > 0 && (
            <div>
              <h3 className="font-editorial text-xl font-semibold mb-2">Recommendations</h3>
              <ul className="list-disc pl-5 space-y-1.5 text-xs text-[var(--text-secondary)]">
                {analysis.recommendations.map((r, i) => (
                  <li key={i}>{r}</li>
                ))}
              </ul>
            </div>
          )}
        </div>
      ) : (
        <div className="surface-card rounded-xl p-12 text-center text-sm text-[var(--text-secondary)]">
          <FileText className="w-8 h-8 text-[#C8A45D] mx-auto mb-2" />
          Analyze at least one document to generate printable PDF and CSV reports.
        </div>
      )}
    </div>
  );
};
