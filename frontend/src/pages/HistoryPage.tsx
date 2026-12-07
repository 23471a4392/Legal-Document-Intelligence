import React, { useEffect, useState } from "react";
import { Search, Trash2, Download, ExternalLink, FileText } from "lucide-react";
import { apiRequest, downloadAuthorizedFile } from "../api/client";
import { DocumentItem } from "../types";
import { RiskBadge } from "../components/RiskBadge";

interface HistoryPageProps {
  onOpenDocument: (docId: string) => void;
}

export const HistoryPage: React.FC<HistoryPageProps> = ({ onOpenDocument }) => {
  const [documents, setDocuments] = useState<DocumentItem[]>([]);
  const [search, setSearch] = useState("");
  const [riskFilter, setRiskFilter] = useState("All");
  const [dateFrom, setDateFrom] = useState("");
  const [dateTo, setDateTo] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const fetchDocs = async () => {
    setLoading(true);
    setError(null);
    const params = new URLSearchParams();
    if (search.trim()) params.set("search", search.trim());
    if (riskFilter !== "All") params.set("risk_level", riskFilter);
    if (dateFrom) params.set("date_from", dateFrom);
    if (dateTo) params.set("date_to", dateTo);

    try {
      const res = await apiRequest<{ documents: DocumentItem[] }>(
        `/api/documents?${params.toString()}`
      );
      setDocuments(res.documents);
    } catch (err: any) {
      setError(err?.message || "Failed to load document history.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchDocs();
  }, [riskFilter, dateFrom, dateTo]);

  const handleDelete = async (docId: string) => {
    try {
      await apiRequest(`/api/documents/${docId}`, { method: "DELETE" });
      await fetchDocs();
    } catch (err: any) {
      setError(err?.message || "Failed to delete document.");
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="font-editorial text-3xl font-semibold">Document History</h1>
        <p className="text-sm text-[var(--text-secondary)]">
          Search, filter, reopen past analyses, export reports, or permanently delete files.
        </p>
      </div>

      {/* Filters Bar */}
      <div className="surface-card rounded-xl p-4 grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-3">
        <div className="lg:col-span-2 relative">
          <Search className="w-4 h-4 text-[var(--text-secondary)] absolute left-3 top-1/2 -translate-y-1/2" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            onKeyDown={(e) => e.key === "Enter" && fetchDocs()}
            placeholder="Search by document name (press Enter)..."
            className="w-full pl-9 pr-3 py-2 rounded-lg bg-[var(--bg-primary)] border border-[var(--border-subtle)] text-xs focus:outline-none focus:border-[#C8A45D]"
          />
        </div>

        <select
          value={riskFilter}
          onChange={(e) => setRiskFilter(e.target.value)}
          className="px-3 py-2 rounded-lg bg-[var(--bg-primary)] border border-[var(--border-subtle)] text-xs focus:outline-none focus:border-[#C8A45D]"
        >
          <option value="All">All Risk Levels</option>
          <option value="Critical">Critical</option>
          <option value="High">High</option>
          <option value="Medium">Medium</option>
          <option value="Low">Low</option>
          <option value="Informational">Informational</option>
          <option value="Unanalyzed">Unanalyzed</option>
        </select>

        <input
          type="date"
          value={dateFrom}
          onChange={(e) => setDateFrom(e.target.value)}
          className="px-3 py-2 rounded-lg bg-[var(--bg-primary)] border border-[var(--border-subtle)] text-xs focus:outline-none focus:border-[#C8A45D]"
          title="From date"
        />

        <div className="flex gap-2">
          <input
            type="date"
            value={dateTo}
            onChange={(e) => setDateTo(e.target.value)}
            className="flex-1 px-3 py-2 rounded-lg bg-[var(--bg-primary)] border border-[var(--border-subtle)] text-xs focus:outline-none focus:border-[#C8A45D]"
            title="To date"
          />
          <button
            type="button"
            onClick={fetchDocs}
            className="px-3 py-2 rounded-lg bg-[#C8A45D] text-[#121110] font-semibold text-xs"
          >
            Go
          </button>
        </div>
      </div>

      {error && (
        <div className="px-4 py-3 rounded-lg border border-[#7D2935] bg-[#7D2935]/15 text-[#E88D7D] text-xs">
          {error}
        </div>
      )}

      {/* Table */}
      <div className="surface-card rounded-xl overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-[var(--bg-elevated)] border-b border-[var(--border-subtle)] text-[var(--text-secondary)] uppercase tracking-wider text-[11px]">
              <tr>
                <th className="px-4 py-3">Document</th>
                <th className="px-4 py-3">Category</th>
                <th className="px-4 py-3">Pages / Size</th>
                <th className="px-4 py-3">Risk</th>
                <th className="px-4 py-3">Uploaded</th>
                <th className="px-4 py-3 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[var(--border-subtle)]">
              {loading ? (
                <tr>
                  <td colSpan={6} className="px-4 py-8 text-center text-[var(--text-secondary)]">
                    Loading documents...
                  </td>
                </tr>
              ) : documents.length === 0 ? (
                <tr>
                  <td colSpan={6} className="px-4 py-10 text-center text-[var(--text-secondary)]">
                    No documents match your filters.
                  </td>
                </tr>
              ) : (
                documents.map((doc) => (
                  <tr key={doc.id} className="hover:bg-[var(--bg-elevated)]/40 transition">
                    <td className="px-4 py-3 font-medium">
                      <div className="flex items-center gap-2">
                        <FileText className="w-4 h-4 text-[#C8A45D] shrink-0" />
                        <span className="truncate max-w-[220px]">{doc.filename}</span>
                        {doc.is_demo && (
                          <span className="text-[10px] px-1.5 py-0.5 rounded bg-[#C8A45D]/20 text-[#C8A45D] font-mono">
                            DEMO
                          </span>
                        )}
                      </div>
                    </td>
                    <td className="px-4 py-3 text-[var(--text-secondary)]">{doc.category}</td>
                    <td className="px-4 py-3 font-mono text-[var(--text-secondary)]">
                      {doc.page_count}p • {(doc.file_size / 1024).toFixed(1)} KB
                    </td>
                    <td className="px-4 py-3">
                      <div className="flex items-center gap-2">
                        <RiskBadge level={doc.risk_level} />
                        {doc.overall_risk_score !== null && doc.overall_risk_score !== undefined && (
                          <span className="font-mono text-[11px]">{doc.overall_risk_score}/100</span>
                        )}
                      </div>
                    </td>
                    <td className="px-4 py-3 font-mono text-[var(--text-secondary)]">
                      {new Date(doc.created_at).toLocaleDateString()}
                    </td>
                    <td className="px-4 py-3">
                      <div className="flex items-center justify-end gap-2">
                        <button
                          type="button"
                          onClick={() => onOpenDocument(doc.id)}
                          className="px-2.5 py-1.5 rounded-md border border-[var(--border-subtle)] hover:border-[#C8A45D] flex items-center gap-1"
                          title="Open Analysis"
                        >
                          <ExternalLink className="w-3.5 h-3.5 text-[#C8A45D]" />
                          Open
                        </button>
                        {doc.analysis_id && (
                          <button
                            type="button"
                            onClick={() =>
                              downloadAuthorizedFile(
                                `/api/reports/${doc.id}/pdf`,
                                `${doc.filename}_Report.pdf`
                              )
                            }
                            className="px-2.5 py-1.5 rounded-md border border-[var(--border-subtle)] hover:border-[#C8A45D] flex items-center gap-1"
                            title="Download PDF Report"
                          >
                            <Download className="w-3.5 h-3.5 text-[#C8A45D]" />
                            PDF
                          </button>
                        )}
                        <button
                          type="button"
                          onClick={() => handleDelete(doc.id)}
                          className="p-1.5 rounded-md hover:bg-[#7D2935]/20 text-[#D96B59]"
                          title="Delete document"
                        >
                          <Trash2 className="w-3.5 h-3.5" />
                        </button>
                      </div>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
