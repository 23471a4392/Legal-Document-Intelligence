import React, { useEffect, useState } from "react";
import {
  FileText,
  ShieldAlert,
  CheckCircle2,
  AlertTriangle,
  Upload,
  Sparkles,
  Activity,
  ArrowUpRight,
} from "lucide-react";
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  PieChart,
  Pie,
  Cell,
} from "recharts";
import { apiRequest, uploadFilesWithProgress } from "../api/client";
import { DashboardStats, DocumentItem } from "../types";
import { RiskBadge } from "../components/RiskBadge";
import { DisclaimerBanner } from "../components/DisclaimerBanner";

interface DashboardPageProps {
  onOpenDocument: (docId: string) => void;
  onNavigateUpload: () => void;
}

const RISK_COLORS: Record<string, string> = {
  Critical: "#7D2935",
  High: "#B84A39",
  Medium: "#C8A45D",
  Low: "#6E7F56",
  Informational: "#8C6D46",
};

const CATEGORY_COLORS = ["#C8A45D", "#7D2935", "#8C6D46", "#B84A39", "#6E7F56", "#A6823B"];

export const DashboardPage: React.FC<DashboardPageProps> = ({
  onOpenDocument,
  onNavigateUpload,
}) => {
  const [stats, setStats] = useState<DashboardStats | null>(null);
  const [loading, setLoading] = useState(true);
  const [uploading, setUploading] = useState(false);
  const [demoLoading, setDemoLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const fetchStats = async () => {
    setLoading(true);
    try {
      const data = await apiRequest<DashboardStats>("/api/dashboard/stats");
      setStats(data);
    } catch (err: any) {
      setError(err?.message || "Failed to load dashboard metrics.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchStats();
  }, []);

  const handleQuickUpload = async (files: FileList | null) => {
    if (!files || files.length === 0) return;
    setUploading(true);
    setError(null);
    try {
      const res = await uploadFilesWithProgress(Array.from(files), () => {});
      await fetchStats();
      if (res.uploaded.length > 0) {
        onOpenDocument(res.uploaded[0].id);
      }
    } catch (err: any) {
      setError(err?.message || "Quick upload failed.");
    } finally {
      setUploading(false);
    }
  };

  const handleLoadDemo = async () => {
    setDemoLoading(true);
    setError(null);
    try {
      const res = await apiRequest<{ document: DocumentItem }>("/api/documents/demo", {
        method: "POST",
      });
      await fetchStats();
      onOpenDocument(res.document.id);
    } catch (err: any) {
      setError(err?.message || "Failed to load demo document.");
    } finally {
      setDemoLoading(false);
    }
  };

  if (loading && !stats) {
    return (
      <div className="p-8 text-sm text-[var(--text-secondary)]">
        Loading workspace intelligence...
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="font-editorial text-3xl font-semibold">Executive Overview</h1>
          <p className="text-sm text-[var(--text-secondary)]">
            Real-time metrics across your private legal document vault.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-3">
          <button
            type="button"
            onClick={handleLoadDemo}
            disabled={demoLoading}
            className="px-4 py-2 rounded-lg border border-[#C8A45D]/50 text-[#C8A45D] hover:bg-[#C8A45D]/10 text-xs font-medium flex items-center gap-2 transition"
          >
            <Sparkles className="w-4 h-4" />
            {demoLoading ? "Loading Demo..." : "Load Demo Sample"}
          </button>
          <button
            type="button"
            onClick={onNavigateUpload}
            className="px-4 py-2 rounded-lg bg-[#C8A45D] hover:bg-[#B8934B] text-[#121110] text-xs font-semibold flex items-center gap-2 transition"
          >
            <Upload className="w-4 h-4" />
            Upload PDF
          </button>
        </div>
      </div>

      <DisclaimerBanner compact />

      {error && (
        <div className="px-4 py-3 rounded-lg border border-[#7D2935] bg-[#7D2935]/15 text-[#E88D7D] text-xs">
          {error}
        </div>
      )}

      {/* KPI Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-5 gap-4">
        <div className="surface-card rounded-xl p-5">
          <div className="flex items-center justify-between text-xs text-[var(--text-secondary)] mb-2">
            <span>Documents Uploaded</span>
            <FileText className="w-4 h-4 text-[#C8A45D]" />
          </div>
          <div className="font-editorial text-3xl font-bold">
            {stats?.total_documents_uploaded ?? 0}
          </div>
        </div>

        <div className="surface-card rounded-xl p-5">
          <div className="flex items-center justify-between text-xs text-[var(--text-secondary)] mb-2">
            <span>Documents Analyzed</span>
            <CheckCircle2 className="w-4 h-4 text-[#C8A45D]" />
          </div>
          <div className="font-editorial text-3xl font-bold">
            {stats?.total_documents_analyzed ?? 0}
          </div>
        </div>

        <div className="surface-card rounded-xl p-5">
          <div className="flex items-center justify-between text-xs text-[var(--text-secondary)] mb-2">
            <span>High / Critical Risk</span>
            <ShieldAlert className="w-4 h-4 text-[#B84A39]" />
          </div>
          <div className="font-editorial text-3xl font-bold text-[#D96B59]">
            {stats?.high_risk_documents ?? 0}
          </div>
        </div>

        <div className="surface-card rounded-xl p-5">
          <div className="flex items-center justify-between text-xs text-[var(--text-secondary)] mb-2">
            <span>Medium Risk</span>
            <AlertTriangle className="w-4 h-4 text-[#C8A45D]" />
          </div>
          <div className="font-editorial text-3xl font-bold text-[#C8A45D]">
            {stats?.medium_risk_documents ?? 0}
          </div>
        </div>

        <div className="surface-card rounded-xl p-5">
          <div className="flex items-center justify-between text-xs text-[var(--text-secondary)] mb-2">
            <span>Low / Info Risk</span>
            <CheckCircle2 className="w-4 h-4 text-[#6E7F56]" />
          </div>
          <div className="font-editorial text-3xl font-bold text-[#8FA472]">
            {stats?.low_risk_documents ?? 0}
          </div>
        </div>
      </div>

      {/* Charts + Quick Upload */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Risk Distribution */}
        <div className="surface-card rounded-xl p-5">
          <h2 className="font-editorial text-xl font-semibold mb-1">Risk Distribution</h2>
          <p className="text-xs text-[var(--text-secondary)] mb-4">
            Analyzed documents by severity tier
          </p>
          <div className="h-56">
            {stats && stats.total_documents_analyzed > 0 ? (
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={stats.risk_distribution}>
                  <XAxis dataKey="name" tick={{ fill: "#B8AFA3", fontSize: 11 }} axisLine={false} tickLine={false} />
                  <YAxis allowDecimals={false} tick={{ fill: "#B8AFA3", fontSize: 11 }} axisLine={false} tickLine={false} />
                  <Tooltip
                    contentStyle={{
                      backgroundColor: "#1A1816",
                      borderColor: "#332E29",
                      color: "#F5F0E6",
                      fontSize: "12px",
                    }}
                  />
                  <Bar dataKey="value" radius={[6, 6, 0, 0]}>
                    {stats.risk_distribution.map((entry) => (
                      <Cell key={entry.name} fill={RISK_COLORS[entry.name] || "#8C6D46"} />
                    ))}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            ) : (
              <div className="h-full flex items-center justify-center text-xs text-[var(--text-secondary)]">
                Analyze a document to populate risk distribution.
              </div>
            )}
          </div>
        </div>

        {/* Document Category Distribution */}
        <div className="surface-card rounded-xl p-5">
          <h2 className="font-editorial text-xl font-semibold mb-1">Document Categories</h2>
          <p className="text-xs text-[var(--text-secondary)] mb-4">
            Classification of analyzed agreements
          </p>
          <div className="h-56">
            {stats && stats.category_distribution.length > 0 ? (
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie
                    data={stats.category_distribution}
                    dataKey="value"
                    nameKey="name"
                    cx="50%"
                    cy="50%"
                    innerRadius={45}
                    outerRadius={78}
                    paddingAngle={3}
                  >
                    {stats.category_distribution.map((entry, idx) => (
                      <Cell key={entry.name} fill={CATEGORY_COLORS[idx % CATEGORY_COLORS.length]} />
                    ))}
                  </Pie>
                  <Tooltip
                    contentStyle={{
                      backgroundColor: "#1A1816",
                      borderColor: "#332E29",
                      color: "#F5F0E6",
                      fontSize: "12px",
                    }}
                  />
                </PieChart>
              </ResponsiveContainer>
            ) : (
              <div className="h-full flex items-center justify-center text-xs text-[var(--text-secondary)]">
                No analyzed categories yet.
              </div>
            )}
          </div>
        </div>

        {/* Quick Upload Dropzone */}
        <div className="surface-card rounded-xl p-5 flex flex-col justify-between">
          <div>
            <h2 className="font-editorial text-xl font-semibold mb-1">Quick Upload</h2>
            <p className="text-xs text-[var(--text-secondary)] mb-4">
              Drop a PDF contract for immediate extraction & review
            </p>
          </div>
          <label className="flex-1 min-h-[160px] border-2 border-dashed border-[#C8A45D]/40 hover:border-[#C8A45D] rounded-xl flex flex-col items-center justify-center p-6 text-center cursor-pointer transition bg-[var(--bg-elevated)]/40">
            <Upload className="w-7 h-7 text-[#C8A45D] mb-2" />
            <span className="text-sm font-medium">
              {uploading ? "Uploading & Extracting..." : "Select PDF Document"}
            </span>
            <span className="text-xs text-[var(--text-secondary)] mt-1">
              Text PDFs & Scanned PDFs (OCR) up to 25 MB
            </span>
            <input
              type="file"
              accept=".pdf,application/pdf"
              className="hidden"
              onChange={(e) => handleQuickUpload(e.target.files)}
              disabled={uploading}
            />
          </label>
        </div>
      </div>

      {/* Recent Analyses + Recent Activity */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="surface-card rounded-xl p-5">
          <h2 className="font-editorial text-xl font-semibold mb-4">Recent Analysis History</h2>
          {stats && stats.recent_analyses.length > 0 ? (
            <div className="divide-y divide-[var(--border-subtle)]">
              {stats.recent_analyses.map((item) => (
                <button
                  key={item.document_id}
                  type="button"
                  onClick={() => onOpenDocument(item.document_id)}
                  className="w-full py-3 flex items-center justify-between gap-3 text-left hover:bg-[var(--bg-elevated)]/50 px-2 rounded-lg transition"
                >
                  <div className="min-w-0">
                    <div className="flex items-center gap-2">
                      <span className="text-sm font-medium truncate">{item.filename}</span>
                      {item.is_demo && (
                        <span className="text-[10px] px-1.5 py-0.5 rounded bg-[#C8A45D]/20 text-[#C8A45D] font-mono">
                          DEMO
                        </span>
                      )}
                    </div>
                    <div className="text-xs text-[var(--text-secondary)] mt-0.5">
                      {item.category} • Score: {item.overall_risk_score}/100
                    </div>
                  </div>
                  <div className="flex items-center gap-2 shrink-0">
                    <RiskBadge level={item.risk_level} />
                    <ArrowUpRight className="w-4 h-4 text-[var(--text-secondary)]" />
                  </div>
                </button>
              ))}
            </div>
          ) : (
            <p className="text-xs text-[var(--text-secondary)] py-8 text-center">
              No completed analyses yet. Upload a PDF or load the Demo Sample to begin.
            </p>
          )}
        </div>

        <div className="surface-card rounded-xl p-5">
          <div className="flex items-center gap-2 mb-4">
            <Activity className="w-4 h-4 text-[#C8A45D]" />
            <h2 className="font-editorial text-xl font-semibold">Recent Activity</h2>
          </div>
          {stats && stats.recent_activity.length > 0 ? (
            <div className="space-y-3">
              {stats.recent_activity.map((act) => (
                <div
                  key={act.id}
                  className="flex items-start justify-between gap-3 text-xs border-b border-[var(--border-subtle)] pb-2.5 last:border-0"
                >
                  <div>
                    <span className="font-semibold text-[#C8A45D]">{act.action}</span>
                    <span className="mx-1.5 text-[var(--text-secondary)]">—</span>
                    <span className="font-medium">{act.target_name}</span>
                    {act.details && (
                      <p className="text-[var(--text-secondary)] mt-0.5">{act.details}</p>
                    )}
                  </div>
                  <span className="text-[11px] font-mono text-[var(--text-secondary)] shrink-0">
                    {new Date(act.created_at).toLocaleDateString()}
                  </span>
                </div>
              ))}
            </div>
          ) : (
            <p className="text-xs text-[var(--text-secondary)] py-8 text-center">
              Activity will appear here as you upload and analyze documents.
            </p>
          )}
        </div>
      </div>
    </div>
  );
};
