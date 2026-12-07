export type RiskLevel = "Critical" | "High" | "Medium" | "Low" | "Informational";

export interface User {
  id: string;
  email: string;
  full_name: string;
  theme_preference: "dark" | "light";
  ai_provider: "gemini" | "openai";
  retention_days: number;
  created_at: string;
}

export interface DocumentItem {
  id: string;
  filename: string;
  file_size: number;
  page_count: number;
  category: string;
  status: string;
  is_ocr: boolean;
  is_demo: boolean;
  error_message?: string | null;
  created_at: string;
  analysis_id?: string | null;
  overall_risk_score?: number | null;
  risk_level?: RiskLevel | null;
  pages?: { page: number; text: string }[];
  extracted_text?: string;
}

export interface ClauseFinding {
  clause_title: string;
  category: string;
  original_text: string;
  page_number: number;
  explanation: string;
  risk_level: RiskLevel;
  why_it_matters: string;
  lawyer_questions: string[];
}

export interface MissingClause {
  clause_name: string;
  importance: string;
  explanation: string;
  recommended_addition: string;
}

export interface UnusualCondition {
  title: string;
  original_text: string;
  page_number: number;
  risk_level: RiskLevel;
  explanation: string;
}

export interface DocumentAnalysis {
  id: string;
  document_id: string;
  document_name: string;
  is_demo: boolean;
  page_count: number;
  provider_used: string;
  model_used: string;
  executive_summary: string;
  document_category: string;
  overall_risk_score: number;
  risk_level: RiskLevel;
  review_priority: string;
  parties: { name: string; role: string; page_number: number }[];
  dates_and_deadlines: { label: string; value: string; page_number: number }[];
  clauses: ClauseFinding[];
  missing_clauses: MissingClause[];
  unusual_conditions: UnusualCondition[];
  risk_distribution: Record<string, number>;
  recommendations: string[];
  created_at: string;
}

export interface ChatMessage {
  id: string;
  role: "user" | "assistant";
  content: string;
  page_references: number[];
  follow_up_questions: string[];
  created_at: string;
}

export interface ComparisonDimension {
  dimension: string;
  doc_a_summary: string;
  doc_b_summary: string;
  key_difference: string;
  risk_impact: RiskLevel;
}

export interface ComparisonResult {
  id: string;
  doc_a_id: string;
  doc_b_id: string;
  doc_a_name: string;
  doc_b_name: string;
  provider_used: string;
  result: {
    summary: string;
    safer_for_signer: string;
    dimensions: ComparisonDimension[];
  };
  created_at: string;
}

export interface DashboardStats {
  total_documents_uploaded: number;
  total_documents_analyzed: number;
  high_risk_documents: number;
  medium_risk_documents: number;
  low_risk_documents: number;
  risk_distribution: { name: string; value: number }[];
  category_distribution: { name: string; value: number }[];
  recent_analyses: {
    document_id: string;
    filename: string;
    category: string;
    overall_risk_score: number;
    risk_level: RiskLevel;
    is_demo: boolean;
    created_at: string;
  }[];
  recent_activity: {
    id: string;
    action: string;
    target_name: string;
    details: string;
    created_at: string;
  }[];
}

export interface UserSettings {
  theme_preference: "dark" | "light";
  ai_provider: "gemini" | "openai";
  has_user_api_key: boolean;
  masked_user_api_key: string;
  env_gemini_configured: boolean;
  env_openai_configured: boolean;
  ai_ready: boolean;
  retention_days: number;
  privacy_info: {
    storage_isolation: string;
    key_security: string;
    legal_disclaimer: string;
  };
}
