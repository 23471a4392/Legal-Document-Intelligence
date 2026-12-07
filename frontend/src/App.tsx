import React, { useEffect, useState } from "react";
import {
  LayoutDashboard,
  FileSearch,
  MessageSquare,
  GitCompare,
  History,
  FileSpreadsheet,
  Settings,
  LogOut,
  Scale,
  Sun,
  Moon,
  Menu,
  X,
  ShieldCheck,
} from "lucide-react";
import { apiRequest, clearToken, getToken } from "./api/client";
import { User } from "./types";
import { AuthPage } from "./pages/AuthPage";
import { DashboardPage } from "./pages/DashboardPage";
import { UploadAnalyzePage } from "./pages/UploadAnalyzePage";
import { ChatPage } from "./pages/ChatPage";
import { ComparePage } from "./pages/ComparePage";
import { HistoryPage } from "./pages/HistoryPage";
import { ReportsPage } from "./pages/ReportsPage";
import { PlaybooksPage } from "./pages/PlaybooksPage";
import { SettingsPage } from "./pages/SettingsPage";

type NavRoute =
  | "dashboard"
  | "documents"
  | "chat"
  | "compare"
  | "playbooks"
  | "history"
  | "reports"
  | "settings";

export default function App() {
  const [user, setUser] = useState<User | null>(null);
  const [authChecking, setAuthChecking] = useState(true);
  const [route, setRoute] = useState<NavRoute>("dashboard");
  const [selectedDocId, setSelectedDocId] = useState<string | null>(null);
  const [theme, setTheme] = useState<"dark" | "light">("dark");
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);

  useEffect(() => {
    const html = document.documentElement;
    if (theme === "dark") {
      html.classList.add("dark");
      html.classList.remove("light");
    } else {
      html.classList.remove("dark");
      html.classList.add("light");
    }
  }, [theme]);

  useEffect(() => {
    const token = getToken();
    if (!token) {
      setAuthChecking(false);
      return;
    }
    apiRequest<{ user: User }>("/api/auth/me")
      .then((res) => {
        setUser(res.user);
        setTheme(res.user.theme_preference || "dark");
      })
      .catch(() => {
        clearToken();
      })
      .finally(() => setAuthChecking(false));
  }, []);

  const handleLogout = () => {
    clearToken();
    setUser(null);
    setSelectedDocId(null);
    setRoute("dashboard");
  };

  const openDocumentInWorkspace = (docId: string) => {
    setSelectedDocId(docId);
    setRoute("documents");
  };

  const openDocumentInChat = (docId: string) => {
    setSelectedDocId(docId);
    setRoute("chat");
  };

  if (authChecking) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-[var(--bg-primary)] text-[var(--text-secondary)] text-sm">
        Initializing LegalLens secure session...
      </div>
    );
  }

  if (!user) {
    return (
      <AuthPage
        onAuthenticated={(u) => {
          setUser(u);
          setTheme(u.theme_preference || "dark");
          setRoute("dashboard");
        }}
      />
    );
  }

  const navItems: { id: NavRoute; label: string; icon: React.ReactNode }[] = [
    { id: "dashboard", label: "Dashboard", icon: <LayoutDashboard className="w-4 h-4" /> },
    { id: "documents", label: "Documents & AI", icon: <FileSearch className="w-4 h-4" /> },
    { id: "chat", label: "AI Chat", icon: <MessageSquare className="w-4 h-4" /> },
    { id: "compare", label: "Compare", icon: <GitCompare className="w-4 h-4" /> },
    { id: "playbooks", label: "Playbooks", icon: <ShieldCheck className="w-4 h-4" /> },
    { id: "history", label: "History", icon: <History className="w-4 h-4" /> },
    { id: "reports", label: "Reports", icon: <FileSpreadsheet className="w-4 h-4" /> },
    { id: "settings", label: "Settings", icon: <Settings className="w-4 h-4" /> },
  ];

  return (
    <div className="min-h-screen flex bg-[var(--bg-primary)] text-[var(--text-primary)]">
      {/* Mobile Header */}
      <div className="lg:hidden fixed top-0 inset-x-0 z-30 h-14 px-4 bg-[var(--bg-secondary)] border-b border-[var(--border-subtle)] flex items-center justify-between no-print">
        <div className="flex items-center gap-2.5">
          <Scale className="w-5 h-5 text-[#C8A45D]" />
          <span className="font-editorial text-xl font-bold">LegalLens</span>
        </div>
        <button
          type="button"
          onClick={() => setMobileMenuOpen((o) => !o)}
          className="p-2 rounded-lg hover:bg-[var(--bg-elevated)]"
          aria-label="Toggle navigation"
        >
          {mobileMenuOpen ? <X className="w-5 h-5" /> : <Menu className="w-5 h-5" />}
        </button>
      </div>

      {/* Sidebar */}
      <aside
        className={`fixed lg:static inset-y-0 left-0 z-40 w-64 bg-[var(--bg-secondary)] border-r border-[var(--border-subtle)] flex flex-col justify-between transition-transform duration-200 no-print ${
          mobileMenuOpen ? "translate-x-0" : "-translate-x-full lg:translate-x-0"
        }`}
      >
        <div>
          <div className="p-6 border-b border-[var(--border-subtle)] flex items-center gap-3">
            <div className="w-9 h-9 rounded-lg bg-[#C8A45D]/15 border border-[#C8A45D]/40 flex items-center justify-center">
              <Scale className="w-5 h-5 text-[#C8A45D]" />
            </div>
            <div>
              <div className="font-editorial text-xl font-bold leading-none">LegalLens</div>
              <div className="text-[10px] uppercase tracking-[0.18em] text-[#C8A45D] mt-1">
                Legal Intelligence
              </div>
            </div>
          </div>

          <nav className="p-3 space-y-1">
            {navItems.map((item) => {
              const active = route === item.id;
              return (
                <button
                  key={item.id}
                  type="button"
                  onClick={() => {
                    setRoute(item.id);
                    setMobileMenuOpen(false);
                  }}
                  className={`w-full px-3.5 py-2.5 rounded-lg text-xs font-medium flex items-center gap-3 transition ${
                    active
                      ? "bg-[#C8A45D]/15 text-[#C8A45D] border border-[#C8A45D]/40"
                      : "text-[var(--text-secondary)] hover:bg-[var(--bg-elevated)] hover:text-[var(--text-primary)]"
                  }`}
                >
                  {item.icon}
                  <span>{item.label}</span>
                </button>
              );
            })}
          </nav>
        </div>

        <div className="p-4 border-t border-[var(--border-subtle)] space-y-3">
          <div className="flex items-center justify-between px-2">
            <div className="min-w-0">
              <div className="text-xs font-semibold truncate">{user.full_name}</div>
              <div className="text-[11px] text-[var(--text-secondary)] truncate">{user.email}</div>
            </div>
            <button
              type="button"
              onClick={() => setTheme(theme === "dark" ? "light" : "dark")}
              className="p-2 rounded-lg border border-[var(--border-subtle)] hover:border-[#C8A45D] text-[#C8A45D]"
              title="Toggle theme"
            >
              {theme === "dark" ? <Sun className="w-3.5 h-3.5" /> : <Moon className="w-3.5 h-3.5" />}
            </button>
          </div>

          <button
            type="button"
            onClick={handleLogout}
            className="w-full px-3 py-2 rounded-lg border border-[#7D2935]/60 text-[#E88D7D] hover:bg-[#7D2935]/15 text-xs font-medium flex items-center justify-center gap-2 transition"
          >
            <LogOut className="w-3.5 h-3.5" />
            Sign Out
          </button>
        </div>
      </aside>

      {/* Main Content */}
      <main className="flex-1 min-w-0 pt-16 lg:pt-0 p-5 sm:p-8 overflow-y-auto">
        <div className="max-w-7xl mx-auto">
          {route === "dashboard" && (
            <DashboardPage
              onOpenDocument={openDocumentInWorkspace}
              onNavigateUpload={() => setRoute("documents")}
            />
          )}
          {route === "documents" && (
            <UploadAnalyzePage
              selectedDocId={selectedDocId}
              onSelectDoc={setSelectedDocId}
              onNavigateChat={openDocumentInChat}
              onNavigateSettings={() => setRoute("settings")}
            />
          )}
          {route === "chat" && (
            <ChatPage
              selectedDocId={selectedDocId}
              onSelectDoc={setSelectedDocId}
              onNavigateSettings={() => setRoute("settings")}
            />
          )}
          {route === "compare" && (
            <ComparePage onNavigateSettings={() => setRoute("settings")} />
          )}
          {route === "playbooks" && <PlaybooksPage selectedDocId={selectedDocId} />}
          {route === "history" && (
            <HistoryPage onOpenDocument={openDocumentInWorkspace} />
          )}
          {route === "reports" && <ReportsPage selectedDocId={selectedDocId} />}
          {route === "settings" && (
            <SettingsPage
              user={user}
              onUserUpdated={setUser}
              theme={theme}
              onThemeChange={setTheme}
            />
          )}
        </div>
      </main>
    </div>
  );
}
