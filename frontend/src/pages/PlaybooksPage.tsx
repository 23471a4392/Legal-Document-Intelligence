import React, { useEffect, useState } from "react";
import { ShieldCheck, CheckCircle2, AlertTriangle, XCircle, Play } from "lucide-react";
import { apiRequest } from "../api/client";
import { DocumentItem } from "../types";
import { RiskBadge } from "../components/RiskBadge";

interface PlaybookRule {
  rule_id: string;
  title: string;
  severity: string;
  description: string;
  remediation: string;
}

interface Playbook {
  id: string;
  name: string;
  category: string;
  description: string;
  rule_count: number;
  rules: PlaybookRule[];
}

interface RuleEvaluation {
  rule_id: string;
  title: string;
  severity: string;
  status: "PASS" | "WARN" | "FAIL";
  finding: string;
  remediation: string;
}

interface EvaluationResult {
  document_id: string;
  document_name: string;
  playbook_id: string;
  playbook_name: string;
  compliance_score: number;
  summary: {
    total_rules: number;
    passed: number;
    warned: number;
    failed: number;
    missing_clauses_from_ai: number;
  };
  results: RuleEvaluation[];
}

export const PlaybooksPage: React.FC<{ selectedDocId: string | null }> = ({ selectedDocId }) => {
  const [playbooks, setPlaybooks] = useState<Playbook[]>([]);
  const [documents, setDocuments] = useState<DocumentItem[]>([]);
  const [docId, setDocId] = useState<string>(selectedDocId || "");
  const [playbookId, setPlaybookId] = useState<string>("saas-procurement");
  const [evaluation, setEvaluation] = useState<EvaluationResult | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    Promise.all([
      apiRequest<{ playbooks: Playbook[] }>("/api/playbooks"),
      apiRequest<{ documents: DocumentItem[] }>("/api/documents"),
    ])
      .then(([pbRes, docRes]) => {
        setPlaybooks(pbRes.playbooks);
        setDocuments(docRes.documents);
        if (!docId && docRes.documents.length > 0) {
          setDocId(docRes.documents[0].id);
        }
      })
      .catch((err) => setError(err?.message || "Failed to load playbooks."));
  }, []);

  const handleEvaluate = async () => {
    if (!docId || !playbookId) return;
    setLoading(true);
    setError(null);
    try {
      const res = await apiRequest<{ evaluation: EvaluationResult }>("/api/playbooks/evaluate", {
        method: "POST",
        body: JSON.stringify({ document_id: docId, playbook_id: playbookId }),
      });
      setEvaluation(res.evaluation);
    } catch (err: any) {
      setError(err?.message || "Playbook evaluation failed.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="font-editorial text-3xl font-semibold">Compliance Playbooks</h1>
        <p className="text-sm text-[var(--text-secondary)]">
          Evaluate uploaded contracts against standardized corporate legal policy rulesets.
        </p>
      </div>

      {error && (
        <div className="px-4 py-3 rounded-lg border border-[#7D2935] bg-[#7D2935]/15 text-[#E88D7D] text-xs">
          {error}
        </div>
      )}

      <div className="surface-card rounded-xl p-5 grid grid-cols-1 md:grid-cols-3 gap-4 items-end">
        <div>
          <label className="block text-xs text-[var(--text-secondary)] mb-1.5">Target Document</label>
          <select
            value={docId}
            onChange={(e) => setDocId(e.target.value)}
            className="w-full px-3 py-2 rounded-lg bg-[var(--bg-primary)] border border-[var(--border-subtle)] text-xs"
          >
            <option value="">Select document...</option>
            {documents.map((d) => (
              <option key={d.id} value={d.id}>
                {d.filename} ({d.page_count}p)
              </option>
            ))}
          </select>
        </div>

        <div>
          <label className="block text-xs text-[var(--text-secondary)] mb-1.5">Legal Playbook</label>
          <select
            value={playbookId}
            onChange={(e) => setPlaybookId(e.target.value)}
            className="w-full px-3 py-2 rounded-lg bg-[var(--bg-primary)] border border-[var(--border-subtle)] text-xs"
          >
            {playbooks.map((pb) => (
              <option key={pb.id} value={pb.id}>
                {pb.name} ({pb.rule_count} rules)
              </option>
            ))}
          </select>
        </div>

        <button
          type="button"
          onClick={handleEvaluate}
          disabled={!docId || loading}
          className="px-4 py-2.5 rounded-lg bg-[#C8A45D] hover:bg-[#B8934B] text-[#121110] font-semibold text-xs flex items-center justify-center gap-2 disabled:opacity-40 transition"
        >
          <Play className="w-4 h-4" />
          {loading ? "Evaluating..." : "Run Playbook Check"}
        </button>
      </div>

      {evaluation && (
        <div className="space-y-4">
          <div className="surface-card rounded-xl p-5 flex flex-wrap items-center justify-between gap-4">
            <div className="flex items-center gap-3">
              <ShieldCheck className="w-7 h-7 text-[#C8A45D]" />
              <div>
                <h2 className="font-editorial text-2xl font-semibold">{evaluation.playbook_name}</h2>
                <p className="text-xs text-[var(--text-secondary)]">
                  Document: {evaluation.document_name}
                </p>
              </div>
            </div>
            <div className="flex items-center gap-4 text-xs font-mono">
              <span className="text-[#8FA472]">PASS: {evaluation.summary.passed}</span>
              <span className="text-[#C8A45D]">WARN: {evaluation.summary.warned}</span>
              <span className="text-[#D96B59]">FAIL: {evaluation.summary.failed}</span>
              <span className="px-3 py-1 rounded-full border border-[#C8A45D] text-[#C8A45D] font-bold">
                Score: {evaluation.compliance_score}%
              </span>
            </div>
          </div>

          <div className="space-y-3">
            {evaluation.results.map((r) => (
              <div
                key={r.rule_id}
                className="surface-card rounded-xl p-4 flex flex-col sm:flex-row sm:items-start justify-between gap-3"
              >
                <div className="space-y-1">
                  <div className="flex items-center gap-2 flex-wrap">
                    {r.status === "PASS" && <CheckCircle2 className="w-4 h-4 text-[#8FA472]" />}
                    {r.status === "WARN" && <AlertTriangle className="w-4 h-4 text-[#C8A45D]" />}
                    {r.status === "FAIL" && <XCircle className="w-4 h-4 text-[#D96B59]" />}
                    <span className="font-mono text-xs text-[#C8A45D]">{r.rule_id}</span>
                    <span className="text-sm font-semibold">{r.title}</span>
                    <RiskBadge level={r.severity} />
                  </div>
                  <p className="text-xs text-[var(--text-secondary)]">{r.finding}</p>
                  {r.status !== "PASS" && (
                    <p className="text-xs text-[#C8A45D]">
                      <strong>Remediation:</strong> {r.remediation}
                    </p>
                  )}
                </div>
                <span className="font-mono text-xs px-2.5 py-1 rounded bg-[var(--bg-elevated)] border border-[var(--border-subtle)] shrink-0">
                  {r.status}
                </span>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
};
