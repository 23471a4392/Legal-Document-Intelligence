import React, { useEffect, useState } from "react";
import {
  Upload,
  FileText,
  Trash2,
  Sparkles,
  AlertCircle,
  Calendar,
  Users,
  HelpCircle,
  MessageSquare,
  Download,
  ChevronDown,
  ChevronUp,
  Settings,
} from "lucide-react";
import {
  apiRequest,
  downloadAuthorizedFile,
  uploadFilesWithProgress,
} from "../api/client";
import { DocumentAnalysis, DocumentItem } from "../types";
import { RiskBadge } from "../components/RiskBadge";
import { DisclaimerBanner } from "../components/DisclaimerBanner";
import { PdfPreviewer } from "../components/PdfPreviewer";

interface UploadAnalyzePageProps {
  selectedDocId: string | null;
  onSelectDoc: (docId: string | null) => void;
  onNavigateChat: (docId: string) => void;
  onNavigateSettings: () => void;
}

export const UploadAnalyzePage: React.FC<UploadAnalyzePageProps> = ({
  selectedDocId,
  onSelectDoc,
  onNavigateChat,
  onNavigateSettings,
}) => {
  const [documents, setDocuments] = useState<DocumentItem[]>([]);
  const [activeDoc, setActiveDoc] = useState<DocumentItem | null>(null);
  const [analysis, setAnalysis] = useState<DocumentAnalysis | null>(null);

  const [dragActive, setDragActive] = useState(false);
  const [uploadProgress, setUploadProgress] = useState<number | null>(null);
  const [analyzing, setAnalyzing] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [needsApiKey, setNeedsApiKey] = useState(false);
  const [targetPage, setTargetPage] = useState<number | undefined>(undefined);
  const [categoryFilter, setCategoryFilter] = useState<string>("All");
  const [expandedClauseIdx, setExpandedClauseIdx] = useState<number | null>(0);

  const loadDocuments = async () => {
    try {
      const res = await apiRequest<{ documents: DocumentItem[] }>("/api/documents");
      setDocuments(res.documents);
      if (!selectedDocId && res.documents.length > 0) {
        onSelectDoc(res.documents[0].id);
      }
    } catch (err: any) {
      setError(err?.message || "Failed to load documents.");
    }
  };

  useEffect(() => {
    loadDocuments();
  }, []);

  useEffect(() => {
    if (!selectedDocId) {
      setActiveDoc(null);
      setAnalysis(null);
      return;
    }

    async function loadDetail() {
      setError(null);
      setNeedsApiKey(false);
      try {
        const docRes = await apiRequest<{ document: DocumentItem }>(`/api/documents/${selectedDocId}`);
        setActiveDoc(docRes.document);
        if (docRes.document.analysis_id) {
          const anRes = await apiRequest<{ analysis: DocumentAnalysis }>(`/api/analysis/${selectedDocId}`);
          setAnalysis(anRes.analysis);
        } else {
          setAnalysis(null);
        }
      } catch (err: any) {
        setError(err?.message || "Failed to load document details.");
      }
    }
    loadDetail();
  }, [selectedDocId]);

  const handleFiles = async (fileList: FileList | null) => {
    if (!fileList || fileList.length === 0) return;
    setError(null);
    setNeedsApiKey(false);
    setUploadProgress(0);
    try {
      const res = await uploadFilesWithProgress(Array.from(fileList), setUploadProgress);
      await loadDocuments();
      if (res.errors.length > 0) {
        setError(res.errors.map((e: any) => `${e.filename}: ${e.error}`).join(" | "));
      }
      if (res.uploaded.length > 0) {
        onSelectDoc(res.uploaded[0].id);
      }
    } catch (err: any) {
      setError(err?.message || "Upload failed.");
    } finally {
      setUploadProgress(null);
    }
  };

  const handleAnalyze = async () => {
    if (!activeDoc) return;
    setAnalyzing(true);
    setError(null);
    setNeedsApiKey(false);
    try {
      const res = await apiRequest<{ analysis: DocumentAnalysis }>(`/api/analysis/${activeDoc.id}`, {
        method: "POST",
      });
      setAnalysis(res.analysis);
      await loadDocuments();
    } catch (err: any) {
      if (err?.code === "AI_KEY_REQUIRED") {
        setNeedsApiKey(true);
      }
      setError(err?.message || "AI analysis failed.");
    } finally {
      setAnalyzing(false);
    }
  };

  const handleDelete = async (docId: string) => {
    try {
      await apiRequest(`/api/documents/${docId}`, { method: "DELETE" });
      if (selectedDocId === docId) {
        onSelectDoc(null);
      }
      await loadDocuments();
    } catch (err: any) {
      setError(err?.message || "Failed to delete document.");
    }
  };

  const clauseCategories = analysis
    ? ["All", ...Array.from(new Set(analysis.clauses.map((c) => c.category)))]
    : ["All"];

  const filteredClauses =
    analysis?.clauses.filter(
      (c) => categoryFilter === "All" || c.category === categoryFilter
    ) || [];

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="font-editorial text-3xl font-semibold">Documents & AI Intelligence</h1>
          <p className="text-sm text-[var(--text-secondary)]">
            Upload PDF contracts, inspect pages, and run 14-point legal clause & risk extraction.
          </p>
        </div>
      </div>

      {/* Drag & Drop Upload Zone */}
      <div
        onDragOver={(e) => {
          e.preventDefault();
          setDragActive(true);
        }}
        onDragLeave={() => setDragActive(false)}
        onDrop={(e) => {
          e.preventDefault();
          setDragActive(false);
          handleFiles(e.dataTransfer.files);
        }}
        className={`surface-card rounded-xl p-6 border-2 border-dashed transition ${
          dragActive ? "border-[#C8A45D] bg-[#C8A45D]/10" : "border-[var(--border-subtle)]"
        }`}
      >
        <div className="flex flex-col md:flex-row items-center justify-between gap-4">
          <div className="flex items-center gap-4">
            <div className="w-12 h-12 rounded-xl bg-[#C8A45D]/15 border border-[#C8A45D]/40 flex items-center justify-center shrink-0">
              <Upload className="w-6 h-6 text-[#C8A45D]" />
            </div>
            <div>
              <h2 className="text-sm font-semibold">Drag & Drop PDF Contracts Here</h2>
              <p className="text-xs text-[var(--text-secondary)] mt-0.5">
                Supports multiple text-based or scanned PDFs (OCR). Max 25 MB per file.
              </p>
            </div>
          </div>

          <label className="px-4 py-2.5 rounded-lg bg-[#C8A45D] hover:bg-[#B8934B] text-[#121110] text-xs font-semibold cursor-pointer transition shrink-0">
            Browse PDF Files
            <input
              type="file"
              accept=".pdf,application/pdf"
              multiple
              className="hidden"
              onChange={(e) => handleFiles(e.target.files)}
            />
          </label>
        </div>

        {uploadProgress !== null && (
          <div className="mt-4">
            <div className="flex justify-between text-xs mb-1">
              <span>Uploading & extracting text...</span>
              <span className="font-mono">{uploadProgress}%</span>
            </div>
            <div className="w-full h-2 rounded-full bg-[var(--bg-elevated)] overflow-hidden">
              <div
                className="h-full bg-[#C8A45D] transition-all duration-200"
                style={{ width: `${uploadProgress}%` }}
              />
            </div>
          </div>
        )}
      </div>

      {error && (
        <div className="px-4 py-3 rounded-lg border border-[#7D2935] bg-[#7D2935]/15 text-[#E88D7D] text-xs flex flex-col sm:flex-row sm:items-center justify-between gap-3">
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

      {/* Document Strip Selector */}
      {documents.length > 0 && (
        <div className="flex items-center gap-2 overflow-x-auto pb-2">
          {documents.map((doc) => {
            const isSelected = doc.id === activeDoc?.id;
            return (
              <div
                key={doc.id}
                className={`flex items-center gap-2 px-3.5 py-2 rounded-lg border text-xs shrink-0 transition cursor-pointer ${
                  isSelected
                    ? "border-[#C8A45D] bg-[#C8A45D]/15 text-[var(--text-primary)]"
                    : "border-[var(--border-subtle)] bg-[var(--bg-secondary)] text-[var(--text-secondary)] hover:border-[#C8A45D]/50"
                }`}
                onClick={() => onSelectDoc(doc.id)}
              >
                <FileText className="w-3.5 h-3.5 text-[#C8A45D]" />
                <span className="font-medium max-w-[180px] truncate">{doc.filename}</span>
                <span className="font-mono text-[10px] opacity-75">{doc.page_count}p</span>
                {doc.is_demo && (
                  <span className="text-[10px] px-1.5 py-0.5 rounded bg-[#C8A45D]/20 text-[#C8A45D] font-mono">
                    DEMO
                  </span>
                )}
                <button
                  type="button"
                  onClick={(e) => {
                    e.stopPropagation();
                    handleDelete(doc.id);
                  }}
                  className="ml-1 p-1 rounded hover:bg-[#7D2935]/30 text-[var(--text-secondary)] hover:text-[#E88D7D]"
                  title="Delete document"
                >
                  <Trash2 className="w-3.5 h-3.5" />
                </button>
              </div>
            );
          })}
        </div>
      )}

      {/* Main Split Workspace: Left PDF Preview + Right AI Intelligence */}
      {activeDoc ? (
        <div className="grid grid-cols-1 xl:grid-cols-12 gap-6 items-start">
          {/* PDF Previewer */}
          <div className="xl:col-span-5">
            <PdfPreviewer docId={activeDoc.id} targetPage={targetPage} />
          </div>

          {/* Intelligence & Risk Panel */}
          <div className="xl:col-span-7 space-y-5">
            {/* Document Action Header */}
            <div className="surface-card rounded-xl p-5 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
              <div>
                <div className="flex items-center gap-2 flex-wrap">
                  <h2 className="font-editorial text-2xl font-semibold">{activeDoc.filename}</h2>
                  {activeDoc.is_ocr && (
                    <span className="text-[10px] px-2 py-0.5 rounded bg-[#8C6D46]/25 text-[#C8A45D] font-mono">
                      OCR EXTRACTED
                    </span>
                  )}
                </div>
                <p className="text-xs text-[var(--text-secondary)] mt-1">
                  {activeDoc.page_count} pages • {(activeDoc.file_size / 1024).toFixed(1)} KB • Status:{" "}
                  <span className="uppercase font-mono text-[#C8A45D]">{activeDoc.status}</span>
                </p>
              </div>

              <div className="flex flex-wrap items-center gap-2">
                <button
                  type="button"
                  onClick={handleAnalyze}
                  disabled={analyzing}
                  className="px-4 py-2 rounded-lg bg-[#C8A45D] hover:bg-[#B8934B] text-[#121110] text-xs font-semibold flex items-center gap-1.5 transition disabled:opacity-50"
                >
                  <Sparkles className="w-4 h-4" />
                  {analyzing
                    ? "Analyzing with AI..."
                    : analysis
                    ? "Re-Analyze"
                    : "Analyze with AI"}
                </button>

                <button
                  type="button"
                  onClick={() => onNavigateChat(activeDoc.id)}
                  className="px-3 py-2 rounded-lg border border-[var(--border-subtle)] hover:border-[#C8A45D] text-xs font-medium flex items-center gap-1.5 transition"
                >
                  <MessageSquare className="w-3.5 h-3.5 text-[#C8A45D]" />
                  Ask AI
                </button>

                {analysis && (
                  <button
                    type="button"
                    onClick={() =>
                      downloadAuthorizedFile(
                        `/api/reports/${activeDoc.id}/pdf`,
                        `${activeDoc.filename}_Report.pdf`
                      )
                    }
                    className="px-3 py-2 rounded-lg border border-[var(--border-subtle)] hover:border-[#C8A45D] text-xs font-medium flex items-center gap-1.5 transition"
                  >
                    <Download className="w-3.5 h-3.5 text-[#C8A45D]" />
                    PDF Report
                  </button>
                )}
              </div>
            </div>

            {analysis ? (
              <div className="space-y-5">
                <DisclaimerBanner compact />

                {/* Risk Score & Priority Card */}
                <div className="surface-card rounded-xl p-5 grid grid-cols-1 sm:grid-cols-3 gap-4 items-center">
                  <div className="flex items-center gap-4">
                    <div className="w-16 h-16 rounded-full border-4 border-[#C8A45D] flex flex-col items-center justify-center shrink-0">
                      <span className="font-editorial text-2xl font-bold leading-none">
                        {analysis.overall_risk_score}
                      </span>
                      <span className="text-[9px] text-[var(--text-secondary)]">/100</span>
                    </div>
                    <div>
                      <div className="text-xs text-[var(--text-secondary)]">Overall Risk Score</div>
                      <div className="mt-1">
                        <RiskBadge level={analysis.risk_level} />
                      </div>
                      <div className="text-[10px] text-[var(--text-secondary)] mt-1">
                        AI indicator (not certified)
                      </div>
                    </div>
                  </div>

                  <div>
                    <div className="text-xs text-[var(--text-secondary)]">Review Priority</div>
                    <div className="text-sm font-semibold text-[#C8A45D] mt-0.5">
                      {analysis.review_priority}
                    </div>
                    <div className="text-xs text-[var(--text-secondary)] mt-1">
                      Category: {analysis.document_category}
                    </div>
                  </div>

                  <div className="flex flex-wrap gap-1.5 justify-start sm:justify-end">
                    {Object.entries(analysis.risk_distribution || {}).map(([lvl, cnt]) => (
                      <span
                        key={lvl}
                        className="text-[11px] font-mono px-2 py-1 rounded bg-[var(--bg-elevated)] border border-[var(--border-subtle)]"
                      >
                        {lvl}: {cnt}
                      </span>
                    ))}
                  </div>
                </div>

                {/* Executive Summary */}
                <div className="surface-card rounded-xl p-5">
                  <h3 className="font-editorial text-xl font-semibold mb-2">Executive Summary</h3>
                  <p className="text-sm text-[var(--text-secondary)] leading-relaxed whitespace-pre-line">
                    {analysis.executive_summary}
                  </p>
                </div>

                {/* Parties & Dates */}
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  <div className="surface-card rounded-xl p-5">
                    <div className="flex items-center gap-2 mb-3">
                      <Users className="w-4 h-4 text-[#C8A45D]" />
                      <h3 className="font-editorial text-lg font-semibold">Parties & Organizations</h3>
                    </div>
                    {analysis.parties.length > 0 ? (
                      <ul className="space-y-2 text-xs">
                        {analysis.parties.map((p, i) => (
                          <li key={i} className="flex items-center justify-between gap-2">
                            <div>
                              <span className="font-semibold">{p.name}</span>
                              <span className="text-[var(--text-secondary)] ml-1.5">({p.role})</span>
                            </div>
                            <button
                              type="button"
                              onClick={() => setTargetPage(p.page_number)}
                              className="font-mono text-[#C8A45D] hover:underline shrink-0"
                            >
                              p.{p.page_number}
                            </button>
                          </li>
                        ))}
                      </ul>
                    ) : (
                      <p className="text-xs text-[var(--text-secondary)]">No parties extracted.</p>
                    )}
                  </div>

                  <div className="surface-card rounded-xl p-5">
                    <div className="flex items-center gap-2 mb-3">
                      <Calendar className="w-4 h-4 text-[#C8A45D]" />
                      <h3 className="font-editorial text-lg font-semibold">Dates & Deadlines</h3>
                    </div>
                    {analysis.dates_and_deadlines.length > 0 ? (
                      <ul className="space-y-2 text-xs">
                        {analysis.dates_and_deadlines.map((d, i) => (
                          <li key={i} className="flex items-center justify-between gap-2">
                            <div>
                              <span className="font-semibold">{d.label}:</span>{" "}
                              <span className="text-[var(--text-secondary)]">{d.value}</span>
                            </div>
                            <button
                              type="button"
                              onClick={() => setTargetPage(d.page_number)}
                              className="font-mono text-[#C8A45D] hover:underline shrink-0"
                            >
                              p.{d.page_number}
                            </button>
                          </li>
                        ))}
                      </ul>
                    ) : (
                      <p className="text-xs text-[var(--text-secondary)]">No dates extracted.</p>
                    )}
                  </div>
                </div>

                {/* Clause Findings */}
                <div className="surface-card rounded-xl p-5">
                  <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 mb-4">
                    <h3 className="font-editorial text-xl font-semibold">
                      Extracted Clauses & Risk Findings ({filteredClauses.length})
                    </h3>
                    <select
                      value={categoryFilter}
                      onChange={(e) => setCategoryFilter(e.target.value)}
                      className="px-3 py-1.5 rounded-lg bg-[var(--bg-primary)] border border-[var(--border-subtle)] text-xs focus:outline-none focus:border-[#C8A45D]"
                    >
                      {clauseCategories.map((cat) => (
                        <option key={cat} value={cat}>
                          {cat}
                        </option>
                      ))}
                    </select>
                  </div>

                  <div className="space-y-3">
                    {filteredClauses.map((clause, idx) => {
                      const isOpen = expandedClauseIdx === idx;
                      return (
                        <div
                          key={idx}
                          className="rounded-xl border border-[var(--border-subtle)] bg-[var(--bg-elevated)]/40 overflow-hidden"
                        >
                          <button
                            type="button"
                            onClick={() => setExpandedClauseIdx(isOpen ? null : idx)}
                            className="w-full px-4 py-3 flex items-center justify-between gap-3 text-left"
                          >
                            <div className="min-w-0">
                              <div className="flex items-center gap-2 flex-wrap">
                                <span className="text-sm font-semibold">{clause.clause_title}</span>
                                <RiskBadge level={clause.risk_level} />
                                <span className="text-[11px] px-2 py-0.5 rounded bg-[var(--bg-secondary)] border border-[var(--border-subtle)] text-[var(--text-secondary)]">
                                  {clause.category}
                                </span>
                              </div>
                            </div>
                            <div className="flex items-center gap-3 shrink-0">
                              <span
                                onClick={(e) => {
                                  e.stopPropagation();
                                  setTargetPage(clause.page_number);
                                }}
                                className="text-xs font-mono text-[#C8A45D] hover:underline"
                              >
                                Page {clause.page_number}
                              </span>
                              {isOpen ? (
                                <ChevronUp className="w-4 h-4" />
                              ) : (
                                <ChevronDown className="w-4 h-4" />
                              )}
                            </div>
                          </button>

                          {isOpen && (
                            <div className="px-4 pb-4 pt-2 border-t border-[var(--border-subtle)] space-y-3 text-xs">
                              <div>
                                <div className="font-semibold text-[#C8A45D] mb-1">
                                  Original Extracted Text
                                </div>
                                <blockquote className="p-3 rounded-lg bg-[var(--bg-primary)] border-l-2 border-[#C8A45D] italic text-[var(--text-secondary)] leading-relaxed">
                                  "{clause.original_text}"
                                </blockquote>
                              </div>

                              <div>
                                <div className="font-semibold mb-1">Plain-English Explanation</div>
                                <p className="text-[var(--text-secondary)] leading-relaxed">
                                  {clause.explanation}
                                </p>
                              </div>

                              <div>
                                <div className="font-semibold mb-1">Why It Matters</div>
                                <p className="text-[var(--text-secondary)] leading-relaxed">
                                  {clause.why_it_matters}
                                </p>
                              </div>

                              {clause.lawyer_questions && clause.lawyer_questions.length > 0 && (
                                <div>
                                  <div className="font-semibold flex items-center gap-1.5 mb-1 text-[#C8A45D]">
                                    <HelpCircle className="w-3.5 h-3.5" />
                                    Suggested Questions for a Qualified Lawyer
                                  </div>
                                  <ul className="list-disc pl-5 space-y-1 text-[var(--text-secondary)]">
                                    {clause.lawyer_questions.map((q, qi) => (
                                      <li key={qi}>{q}</li>
                                    ))}
                                  </ul>
                                </div>
                              )}
                            </div>
                          )}
                        </div>
                      );
                    })}
                  </div>
                </div>

                {/* Missing Clauses & Unusual Conditions */}
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  <div className="surface-card rounded-xl p-5">
                    <h3 className="font-editorial text-lg font-semibold mb-3">
                      Missing Clauses Detected
                    </h3>
                    {analysis.missing_clauses.length > 0 ? (
                      <div className="space-y-3 text-xs">
                        {analysis.missing_clauses.map((m, i) => (
                          <div key={i} className="p-3 rounded-lg bg-[var(--bg-elevated)]/40 border border-[var(--border-subtle)]">
                            <div className="flex items-center justify-between gap-2 mb-1">
                              <span className="font-semibold">{m.clause_name}</span>
                              <RiskBadge level={m.importance} />
                            </div>
                            <p className="text-[var(--text-secondary)]">{m.explanation}</p>
                            <p className="text-[#C8A45D] mt-1">
                              <strong>Recommendation:</strong> {m.recommended_addition}
                            </p>
                          </div>
                        ))}
                      </div>
                    ) : (
                      <p className="text-xs text-[var(--text-secondary)]">No critical missing clauses flagged.</p>
                    )}
                  </div>

                  <div className="surface-card rounded-xl p-5">
                    <h3 className="font-editorial text-lg font-semibold mb-3">
                      Recommendations
                    </h3>
                    {analysis.recommendations.length > 0 ? (
                      <ul className="space-y-2 text-xs text-[var(--text-secondary)] list-disc pl-4">
                        {analysis.recommendations.map((rec, i) => (
                          <li key={i} className="leading-relaxed">{rec}</li>
                        ))}
                      </ul>
                    ) : (
                      <p className="text-xs text-[var(--text-secondary)]">No additional recommendations.</p>
                    )}
                  </div>
                </div>
              </div>
            ) : (
              <div className="surface-card rounded-xl p-10 text-center space-y-3">
                <Sparkles className="w-8 h-8 text-[#C8A45D] mx-auto" />
                <h3 className="font-editorial text-2xl font-semibold">Ready for AI Intelligence</h3>
                <p className="text-xs text-[var(--text-secondary)] max-w-md mx-auto">
                  Text has been extracted from all {activeDoc.page_count} pages. Click{" "}
                  <strong>Analyze with AI</strong> above to run the 14-point clause extraction and
                  risk assessment engine.
                </p>
              </div>
            )}
          </div>
        </div>
      ) : (
        <div className="surface-card rounded-xl p-12 text-center text-sm text-[var(--text-secondary)]">
          Upload a PDF document above to preview it and begin AI analysis.
        </div>
      )}
    </div>
  );
};
