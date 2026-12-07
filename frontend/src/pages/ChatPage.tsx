import React, { useEffect, useRef, useState } from "react";
import { Send, Trash2, MessageSquare, Sparkles, Settings, AlertCircle } from "lucide-react";
import { apiRequest } from "../api/client";
import { ChatMessage, DocumentItem } from "../types";
import { DisclaimerBanner } from "../components/DisclaimerBanner";

interface ChatPageProps {
  selectedDocId: string | null;
  onSelectDoc: (docId: string) => void;
  onNavigateSettings: () => void;
}

const STARTER_QUESTIONS = [
  "What is this agreement about?",
  "What are my obligations?",
  "What happens if I terminate this contract?",
  "Are there any hidden charges?",
  "Which clauses are risky?",
  "What are the payment conditions?",
];

export const ChatPage: React.FC<ChatPageProps> = ({
  selectedDocId,
  onSelectDoc,
  onNavigateSettings,
}) => {
  const [documents, setDocuments] = useState<DocumentItem[]>([]);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [input, setInput] = useState("");
  const [sending, setSending] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [needsApiKey, setNeedsApiKey] = useState(false);
  const endRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    apiRequest<{ documents: DocumentItem[] }>("/api/documents")
      .then((res) => {
        setDocuments(res.documents);
        if (!selectedDocId && res.documents.length > 0) {
          onSelectDoc(res.documents[0].id);
        }
      })
      .catch((err) => setError(err?.message || "Failed to load documents."));
  }, []);

  useEffect(() => {
    if (!selectedDocId) return;
    setError(null);
    apiRequest<{ messages: ChatMessage[] }>(`/api/chat/${selectedDocId}`)
      .then((res) => setMessages(res.messages))
      .catch((err) => setError(err?.message || "Failed to load chat history."));
  }, [selectedDocId]);

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  const sendQuestion = async (questionText: string) => {
    if (!selectedDocId || !questionText.trim() || sending) return;
    setSending(true);
    setError(null);
    setNeedsApiKey(false);
    try {
      const res = await apiRequest<{
        user_message: ChatMessage;
        assistant_message: ChatMessage;
      }>(`/api/chat/${selectedDocId}`, {
        method: "POST",
        body: JSON.stringify({ question: questionText.trim() }),
      });
      setMessages((prev) => [...prev, res.user_message, res.assistant_message]);
      setInput("");
    } catch (err: any) {
      if (err?.code === "AI_KEY_REQUIRED") {
        setNeedsApiKey(true);
      }
      setError(err?.message || "Failed to send message.");
    } finally {
      setSending(false);
    }
  };

  const handleClear = async () => {
    if (!selectedDocId) return;
    try {
      await apiRequest(`/api/chat/${selectedDocId}`, { method: "DELETE" });
      setMessages([]);
    } catch (err: any) {
      setError(err?.message || "Failed to clear conversation.");
    }
  };

  return (
    <div className="space-y-4 h-full flex flex-col">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="font-editorial text-3xl font-semibold">AI Document Assistant</h1>
          <p className="text-sm text-[var(--text-secondary)]">
            Ask questions grounded in the selected contract with page-level citations.
          </p>
        </div>

        <div className="flex items-center gap-2">
          <select
            value={selectedDocId || ""}
            onChange={(e) => onSelectDoc(e.target.value)}
            className="px-3 py-2 rounded-lg bg-[var(--bg-secondary)] border border-[var(--border-subtle)] text-xs max-w-[260px] focus:outline-none focus:border-[#C8A45D]"
          >
            <option value="" disabled>
              Select a document...
            </option>
            {documents.map((d) => (
              <option key={d.id} value={d.id}>
                {d.filename} ({d.page_count}p)
              </option>
            ))}
          </select>

          <button
            type="button"
            onClick={handleClear}
            disabled={!selectedDocId || messages.length === 0}
            className="px-3 py-2 rounded-lg border border-[var(--border-subtle)] hover:border-[#7D2935] text-xs flex items-center gap-1.5 disabled:opacity-40 transition"
          >
            <Trash2 className="w-3.5 h-3.5 text-[#D96B59]" />
            Clear
          </button>
        </div>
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

      {/* Chat Thread */}
      <div className="surface-card rounded-xl flex-1 min-h-[440px] max-h-[620px] flex flex-col overflow-hidden">
        <div className="flex-1 overflow-y-auto p-5 space-y-4">
          {!selectedDocId ? (
            <div className="h-full flex flex-col items-center justify-center text-center py-12 text-[var(--text-secondary)]">
              <MessageSquare className="w-8 h-8 text-[#C8A45D] mb-2" />
              <p className="text-sm">Upload or select a document to start chatting.</p>
            </div>
          ) : messages.length === 0 ? (
            <div className="py-8 text-center space-y-4">
              <Sparkles className="w-7 h-7 text-[#C8A45D] mx-auto" />
              <div>
                <h3 className="font-editorial text-xl font-semibold">Interrogate This Agreement</h3>
                <p className="text-xs text-[var(--text-secondary)] mt-1">
                  Select a prompt below or ask any question about clauses, obligations, or risks.
                </p>
              </div>
              <div className="flex flex-wrap justify-center gap-2 max-w-2xl mx-auto">
                {STARTER_QUESTIONS.map((q) => (
                  <button
                    key={q}
                    type="button"
                    onClick={() => sendQuestion(q)}
                    className="px-3 py-1.5 rounded-full border border-[#C8A45D]/40 bg-[#C8A45D]/10 hover:bg-[#C8A45D]/20 text-xs text-[var(--text-primary)] transition"
                  >
                    {q}
                  </button>
                ))}
              </div>
            </div>
          ) : (
            messages.map((msg) => (
              <div
                key={msg.id}
                className={`flex ${msg.role === "user" ? "justify-end" : "justify-start"}`}
              >
                <div
                  className={`max-w-[85%] rounded-xl px-4 py-3 text-sm leading-relaxed ${
                    msg.role === "user"
                      ? "bg-[#C8A45D] text-[#121110] font-medium"
                      : "bg-[var(--bg-elevated)] border border-[var(--border-subtle)] text-[var(--text-primary)]"
                  }`}
                >
                  <p className="whitespace-pre-line">{msg.content}</p>

                  {msg.role === "assistant" && msg.page_references && msg.page_references.length > 0 && (
                    <div className="mt-2.5 pt-2 border-t border-[var(--border-subtle)] flex flex-wrap items-center gap-1.5">
                      <span className="text-[11px] text-[var(--text-secondary)]">References:</span>
                      {msg.page_references.map((pg) => (
                        <span
                          key={pg}
                          className="text-[11px] font-mono px-2 py-0.5 rounded bg-[#C8A45D]/15 text-[#C8A45D] border border-[#C8A45D]/30"
                        >
                          Page {pg}
                        </span>
                      ))}
                    </div>
                  )}

                  {msg.role === "assistant" &&
                    msg.follow_up_questions &&
                    msg.follow_up_questions.length > 0 && (
                      <div className="mt-2.5 flex flex-wrap gap-1.5">
                        {msg.follow_up_questions.map((fq, idx) => (
                          <button
                            key={idx}
                            type="button"
                            onClick={() => sendQuestion(fq)}
                            className="text-[11px] px-2.5 py-1 rounded-full border border-[var(--border-subtle)] hover:border-[#C8A45D] text-[var(--text-secondary)] hover:text-[#C8A45D] transition text-left"
                          >
                            {fq}
                          </button>
                        ))}
                      </div>
                    )}
                </div>
              </div>
            ))
          )}
          <div ref={endRef} />
        </div>

        {/* Input Bar */}
        <form
          onSubmit={(e) => {
            e.preventDefault();
            sendQuestion(input);
          }}
          className="p-3 border-t border-[var(--border-subtle)] bg-[var(--bg-elevated)] flex items-center gap-2"
        >
          <input
            type="text"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder={
              selectedDocId
                ? "Ask about obligations, penalties, termination, or specific clauses..."
                : "Select a document first..."
            }
            disabled={!selectedDocId || sending}
            className="flex-1 px-3.5 py-2.5 rounded-lg bg-[var(--bg-primary)] border border-[var(--border-subtle)] text-sm focus:outline-none focus:border-[#C8A45D]"
          />
          <button
            type="submit"
            disabled={!selectedDocId || !input.trim() || sending}
            className="px-4 py-2.5 rounded-lg bg-[#C8A45D] hover:bg-[#B8934B] text-[#121110] font-semibold text-xs flex items-center gap-1.5 disabled:opacity-40 transition"
          >
            <Send className="w-4 h-4" />
            {sending ? "Thinking..." : "Send"}
          </button>
        </form>
      </div>
    </div>
  );
};
