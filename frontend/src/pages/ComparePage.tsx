import React, { useEffect, useState } from "react";
import { GitCompare, Upload, AlertCircle, Settings } from "lucide-react";
import { apiRequest, uploadFilesWithProgress } from "../api/client";
import { ComparisonResult, DocumentItem } from "../types";
import { RiskBadge } from "../components/RiskBadge";
import { DisclaimerBanner } from "../components/DisclaimerBanner";

interface ComparePageProps {
  onNavigateSettings: () => void;
}

export const ComparePage: React.FC<ComparePageProps> = ({ onNavigateSettings }) => {
  const [documents, setDocuments] = useState<DocumentItem[]>([]);
  const [docAId, setDocAId] = useState("");
  const [docBId, setDocBId] = useState("");
  const [comparison, setComparison] = useState<ComparisonResult | null>(null);
  const [comparing, setComparing] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [needsApiKey, setNeedsApiKey] = useState(false);

  const loadDocs = async () => {
    try {
      const res = await apiRequest<{ documents: DocumentItem[] }>("/api/documents");
      setDocuments(res.documents);
      if (res.documents.length >= 2 && !docAId && !docBId) {
        setDocAId(res.documents[0].id);
        setDocBId(res.documents[1].id);
      }
    } catch (err: any) {
      setError(err?.message || "Failed to load documents.");
    }
  };

  useEffect(() => {
    loadDocs();
  }, []);

  const handleQuickUpload = async (slot: "A" | "B", files: FileList | null) => {
    if (!files || files.length === 0) return;
    setError(null);
    try {
      const res = await uploadFilesWithProgress([files[0]], () => {});
      await loadDocs();
      if (res.uploaded.length > 0) {
        if (slot === "A") setDocAId(res.uploaded[0].id);
        else setDocBId(res.uploaded[0].id);
      }
    } catch (err: any) {
      setError(err?.message || "Upload failed.");
    }
  };

  const handleCompare = async () => {
    if (!docAId || !docBId) {
      setError("Select two documents to compare.");
      return;
    }
    setComparing(true);
    setError(null);
    setNeedsApiKey(false);
    try {
      const res = await apiRequest<{ comparison: ComparisonResult }>("/api/compare", {
        method: "POST",
        body: JSON.stringify({ doc_a_id: docAId, doc_b_id: docBId }),
      });
      setComparison(res.comparison);
    } catch (err: any) {
      if (err?.code === "AI_KEY_REQUIRED") setNeedsApiKey(true);
      setError(err?.message || "Comparison failed.");
    } finally {
      setComparing(false);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="font-editorial text-3xl font-semibold">Contract Comparison</h1>
        <p className="text-sm text-[var(--text-secondary)]">
          Side-by-side structural analysis across clauses, payment, duration, termination, liability, and penalties.
        </p>
      </div>

      <DisclaimerBanner compact />

      {error && (
        <div className="px-4 py-3 rounded-lg border border-[#7D2935] bg-[#7D2935]/15 text-[#E88D7D] text-xs flex flex-col sm:flex-row sm:items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <AlertCircle className="w-4 h-4 shrink-0" />
            <span>{error}</span>
          </div>
          {needsApiKey && (
            <button
              type="button"
              onClick={onNavigateSettings}
              className="px-3 py-1.5 rounded-md bg-[#C8A45D] text-[#121110] font-semibold flex items-center gap-1.5 shrink-0"
            >
              <Settings className="w-3.5 h-3.5" /> Configure AI Key
            </button>
          )}
        </div>
      )}

      {/* Selector Cards */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        <div className="surface-card rounded-xl p-5 space-y-3">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold uppercase tracking-wider text-[#C8A45D]">
              Document A (Baseline)
            </span>
            <label className="text-xs text-[#C8A45D] hover:underline cursor-pointer flex items-center gap-1">
              <Upload className="w-3.5 h-3.5" /> Upload New
              <input
                type="file"
                accept=".pdf,application/pdf"
                className="hidden"
                onChange={(e) => handleQuickUpload("A", e.target.files)}
              />
            </label>
          </div>
          <select
            value={docAId}
            onChange={(e) => setDocAId(e.target.value)}
            className="w-full px-3 py-2.5 rounded-lg bg-[var(--bg-primary)] border border-[var(--border-subtle)] text-sm focus:outline-none focus:border-[#C8A45D]"
          >
            <option value="">Select Document A...</option>
            {documents.map((d) => (
              <option key={d.id} value={d.id}>
                {d.filename} ({d.page_count}p)
              </option>
            ))}
          </select>
        </div>

        <div className="surface-card rounded-xl p-5 space-y-3">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold uppercase tracking-wider text-[#C8A45D]">
              Document B (Counterparty / Revision)
            </span>
            <label className="text-xs text-[#C8A45D] hover:underline cursor-pointer flex items-center gap-1">
              <Upload className="w-3.5 h-3.5" /> Upload New
              <input
                type="file"
                accept=".pdf,application/pdf"
                className="hidden"
                onChange={(e) => handleQuickUpload("B", e.target.files)}
              />
            </label>
          </div>
          <select
            value={docBId}
            onChange={(e) => setDocBId(e.target.value)}
            className="w-full px-3 py-2.5 rounded-lg bg-[var(--bg-primary)] border border-[var(--border-subtle)] text-sm focus:outline-none focus:border-[#C8A45D]"
          >
            <option value="">Select Document B...</option>
            {documents.map((d) => (
              <option key={d.id} value={d.id}>
                {d.filename} ({d.page_count}p)
              </option>
            ))}
          </select>
        </div>
      </div>

      <div className="flex justify-end">
        <button
          type="button"
          onClick={handleCompare}
          disabled={comparing || !docAId || !docBId}
          className="px-5 py-2.5 rounded-lg bg-[#C8A45D] hover:bg-[#B8934B] text-[#121110] font-semibold text-sm flex items-center gap-2 disabled:opacity-40 transition"
        >
          <GitCompare className="w-4 h-4" />
          {comparing ? "Comparing Contracts..." : "Run Side-by-Side Comparison"}
        </button>
      </div>

      {comparison && (
        <div className="space-y-5">
          <div className="surface-card rounded-xl p-5">
            <div className="flex flex-wrap items-center justify-between gap-2 mb-2">
              <h2 className="font-editorial text-2xl font-semibold">Comparison Summary</h2>
              <span className="text-xs px-3 py-1 rounded-full bg-[#C8A45D]/15 text-[#C8A45D] border border-[#C8A45D]/40">
                More Favorable: {comparison.result.safer_for_signer}
              </span>
            </div>
            <p className="text-sm text-[var(--text-secondary)] leading-relaxed">
              {comparison.result.summary}
            </p>
          </div>

          <div className="space-y-4">
            {comparison.result.dimensions.map((dim, idx) => (
              <div key={idx} className="surface-card rounded-xl p-5 space-y-3">
                <div className="flex items-center justify-between gap-2">
                  <h3 className="font-editorial text-xl font-semibold">{dim.dimension}</h3>
                  <RiskBadge level={dim.risk_impact} />
                </div>

                <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs">
                  <div className="p-3.5 rounded-lg bg-[var(--bg-elevated)]/50 border border-[var(--border-subtle)]">
                    <div className="font-semibold text-[#C8A45D] mb-1">
                      {comparison.doc_a_name}
                    </div>
                    <p className="text-[var(--text-secondary)] leading-relaxed">
                      {dim.doc_a_summary}
                    </p>
                  </div>
                  <div className="p-3.5 rounded-lg bg-[var(--bg-elevated)]/50 border border-[var(--border-subtle)]">
                    <div className="font-semibold text-[#C8A45D] mb-1">
                      {comparison.doc_b_name}
                    </div>
                    <p className="text-[var(--text-secondary)] leading-relaxed">
                      {dim.doc_b_summary}
                    </p>
                  </div>
                </div>

                <div className="text-xs pt-1">
                  <span className="font-semibold">Key Difference: </span>
                  <span className="text-[var(--text-secondary)]">{dim.key_difference}</span>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
};
