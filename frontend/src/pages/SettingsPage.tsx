import React, { useEffect, useState } from "react";
import { Save, Trash2, Shield, Key, Sun, Moon, User as UserIcon, Lock } from "lucide-react";
import { apiRequest } from "../api/client";
import { User, UserSettings } from "../types";

interface SettingsPageProps {
  user: User;
  onUserUpdated: (user: User) => void;
  theme: "dark" | "light";
  onThemeChange: (theme: "dark" | "light") => void;
}

export const SettingsPage: React.FC<SettingsPageProps> = ({
  user,
  onUserUpdated,
  theme,
  onThemeChange,
}) => {
  const [settings, setSettings] = useState<UserSettings | null>(null);
  const [fullName, setFullName] = useState(user.full_name);

  // Password change
  const [currentPassword, setCurrentPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");

  // AI & Retention
  const [aiProvider, setAiProvider] = useState<"gemini" | "openai">(user.ai_provider);
  const [apiKeyInput, setApiKeyInput] = useState("");
  const [retentionDays, setRetentionDays] = useState<number>(user.retention_days);

  const [statusMsg, setStatusMsg] = useState<string | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const loadSettings = async () => {
    try {
      const res = await apiRequest<{ settings: UserSettings }>("/api/settings");
      setSettings(res.settings);
      setAiProvider(res.settings.ai_provider);
      setRetentionDays(res.settings.retention_days);
    } catch (err: any) {
      setErrorMsg(err?.message || "Failed to load settings.");
    }
  };

  useEffect(() => {
    loadSettings();
  }, []);

  const notify = (msg: string) => {
    setErrorMsg(null);
    setStatusMsg(msg);
    setTimeout(() => setStatusMsg(null), 4000);
  };

  const handleProfileSave = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      const res = await apiRequest<{ user: User }>("/api/auth/profile", {
        method: "PUT",
        body: JSON.stringify({ full_name: fullName }),
      });
      onUserUpdated(res.user);
      notify("Profile updated.");
    } catch (err: any) {
      setErrorMsg(err?.message || "Failed to update profile.");
    }
  };

  const handlePasswordChange = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await apiRequest("/api/auth/change-password", {
        method: "POST",
        body: JSON.stringify({
          current_password: currentPassword,
          new_password: newPassword,
        }),
      });
      setCurrentPassword("");
      setNewPassword("");
      notify("Password changed successfully.");
    } catch (err: any) {
      setErrorMsg(err?.message || "Failed to change password.");
    }
  };

  const handleSaveAiAndRetention = async (clearKey = false) => {
    try {
      const res = await apiRequest<{ settings: UserSettings }>("/api/settings", {
        method: "PUT",
        body: JSON.stringify({
          theme_preference: theme,
          ai_provider: aiProvider,
          ai_api_key: apiKeyInput.trim() || undefined,
          clear_api_key: clearKey,
          retention_days: retentionDays,
        }),
      });
      setSettings(res.settings);
      setApiKeyInput("");
      notify(clearKey ? "Saved API key cleared." : "AI & retention settings saved.");
    } catch (err: any) {
      setErrorMsg(err?.message || "Failed to save settings.");
    }
  };

  const handleThemeToggle = async (next: "dark" | "light") => {
    onThemeChange(next);
    try {
      await apiRequest("/api/settings", {
        method: "PUT",
        body: JSON.stringify({ theme_preference: next }),
      });
    } catch {
      // UI already updated
    }
  };

  const handlePurgeExpired = async () => {
    try {
      const res = await apiRequest<{ deleted_count: number }>("/api/settings/purge-expired", {
        method: "POST",
      });
      notify(`Purged ${res.deleted_count} expired document(s).`);
    } catch (err: any) {
      setErrorMsg(err?.message || "Purge failed.");
    }
  };

  const handleDeleteAll = async () => {
    if (!window.confirm("Permanently delete ALL your uploaded documents and analyses?")) return;
    try {
      const res = await apiRequest<{ deleted_count: number }>("/api/settings/all-documents", {
        method: "DELETE",
      });
      notify(`Deleted ${res.deleted_count} document(s).`);
    } catch (err: any) {
      setErrorMsg(err?.message || "Delete all failed.");
    }
  };

  return (
    <div className="space-y-6 max-w-4xl">
      <div>
        <h1 className="font-editorial text-3xl font-semibold">Workspace Settings</h1>
        <p className="text-sm text-[var(--text-secondary)]">
          Manage your profile, security, theme, AI provider credentials, and data privacy controls.
        </p>
      </div>

      {statusMsg && (
        <div className="px-4 py-3 rounded-lg border border-[#6E7F56] bg-[#6E7F56]/15 text-[#A3B888] text-xs">
          {statusMsg}
        </div>
      )}
      {errorMsg && (
        <div className="px-4 py-3 rounded-lg border border-[#7D2935] bg-[#7D2935]/15 text-[#E88D7D] text-xs">
          {errorMsg}
        </div>
      )}

      {/* Profile & Theme */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        <form onSubmit={handleProfileSave} className="surface-card rounded-xl p-5 space-y-4">
          <div className="flex items-center gap-2">
            <UserIcon className="w-4 h-4 text-[#C8A45D]" />
            <h2 className="font-editorial text-xl font-semibold">User Profile</h2>
          </div>
          <div>
            <label className="block text-xs text-[var(--text-secondary)] mb-1">Email</label>
            <input
              type="text"
              value={user.email}
              disabled
              className="w-full px-3 py-2 rounded-lg bg-[var(--bg-elevated)] border border-[var(--border-subtle)] text-xs opacity-70"
            />
          </div>
          <div>
            <label className="block text-xs text-[var(--text-secondary)] mb-1">Full Name</label>
            <input
              type="text"
              value={fullName}
              onChange={(e) => setFullName(e.target.value)}
              className="w-full px-3 py-2 rounded-lg bg-[var(--bg-primary)] border border-[var(--border-subtle)] text-xs focus:outline-none focus:border-[#C8A45D]"
            />
          </div>
          <button
            type="submit"
            className="px-4 py-2 rounded-lg bg-[#C8A45D] text-[#121110] font-semibold text-xs flex items-center gap-1.5"
          >
            <Save className="w-3.5 h-3.5" /> Save Profile
          </button>
        </form>

        <div className="surface-card rounded-xl p-5 space-y-4">
          <div className="flex items-center gap-2">
            {theme === "dark" ? (
              <Moon className="w-4 h-4 text-[#C8A45D]" />
            ) : (
              <Sun className="w-4 h-4 text-[#C8A45D]" />
            )}
            <h2 className="font-editorial text-xl font-semibold">Theme Preference</h2>
          </div>
          <p className="text-xs text-[var(--text-secondary)]">
            Switch between Charcoal Legal Dark and Warm Ivory Parchment Light.
          </p>
          <div className="grid grid-cols-2 gap-3 pt-2">
            <button
              type="button"
              onClick={() => handleThemeToggle("dark")}
              className={`p-3 rounded-xl border text-xs font-medium flex items-center justify-center gap-2 transition ${
                theme === "dark"
                  ? "border-[#C8A45D] bg-[#C8A45D]/15 text-[#C8A45D]"
                  : "border-[var(--border-subtle)]"
              }`}
            >
              <Moon className="w-4 h-4" /> Charcoal Dark
            </button>
            <button
              type="button"
              onClick={() => handleThemeToggle("light")}
              className={`p-3 rounded-xl border text-xs font-medium flex items-center justify-center gap-2 transition ${
                theme === "light"
                  ? "border-[#C8A45D] bg-[#C8A45D]/15 text-[#A6823B]"
                  : "border-[var(--border-subtle)]"
              }`}
            >
              <Sun className="w-4 h-4" /> Ivory Light
            </button>
          </div>
        </div>
      </div>

      {/* AI Provider Configuration */}
      <div className="surface-card rounded-xl p-5 space-y-4">
        <div className="flex items-center justify-between flex-wrap gap-2">
          <div className="flex items-center gap-2">
            <Key className="w-4 h-4 text-[#C8A45D]" />
            <h2 className="font-editorial text-xl font-semibold">AI Provider Configuration</h2>
          </div>
          {settings && (
            <span
              className={`text-[11px] font-mono px-2.5 py-0.5 rounded-full border ${
                settings.ai_ready
                  ? "border-[#6E7F56] bg-[#6E7F56]/15 text-[#A3B888]"
                  : "border-[#7D2935] bg-[#7D2935]/15 text-[#E88D7D]"
              }`}
            >
              {settings.ai_ready ? "AI READY" : "API KEY REQUIRED"}
            </span>
          )}
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div>
            <label className="block text-xs text-[var(--text-secondary)] mb-1">Active Provider</label>
            <select
              value={aiProvider}
              onChange={(e) => setAiProvider(e.target.value as "gemini" | "openai")}
              className="w-full px-3 py-2 rounded-lg bg-[var(--bg-primary)] border border-[var(--border-subtle)] text-xs"
            >
              <option value="gemini">Google Gemini API (Recommended)</option>
              <option value="openai">OpenAI API</option>
            </select>
          </div>

          <div>
            <label className="block text-xs text-[var(--text-secondary)] mb-1">
              Personal API Key (Encrypted at Rest)
            </label>
            <input
              type="password"
              value={apiKeyInput}
              onChange={(e) => setApiKeyInput(e.target.value)}
              placeholder={
                settings?.has_user_api_key
                  ? `Saved: ${settings.masked_user_api_key}`
                  : "Paste Gemini or OpenAI API key..."
              }
              className="w-full px-3 py-2 rounded-lg bg-[var(--bg-primary)] border border-[var(--border-subtle)] text-xs font-mono"
            />
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-3">
          <button
            type="button"
            onClick={() => handleSaveAiAndRetention(false)}
            className="px-4 py-2 rounded-lg bg-[#C8A45D] text-[#121110] font-semibold text-xs flex items-center gap-1.5"
          >
            <Save className="w-3.5 h-3.5" /> Save AI Settings
          </button>
          {settings?.has_user_api_key && (
            <button
              type="button"
              onClick={() => handleSaveAiAndRetention(true)}
              className="px-3 py-2 rounded-lg border border-[#7D2935] text-[#E88D7D] text-xs"
            >
              Clear Saved Key
            </button>
          )}
        </div>
      </div>

      {/* Password Management */}
      <form onSubmit={handlePasswordChange} className="surface-card rounded-xl p-5 space-y-4">
        <div className="flex items-center gap-2">
          <Lock className="w-4 h-4 text-[#C8A45D]" />
          <h2 className="font-editorial text-xl font-semibold">Password Management</h2>
        </div>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <input
            type="password"
            value={currentPassword}
            onChange={(e) => setCurrentPassword(e.target.value)}
            placeholder="Current password"
            className="px-3 py-2 rounded-lg bg-[var(--bg-primary)] border border-[var(--border-subtle)] text-xs"
            required
          />
          <input
            type="password"
            value={newPassword}
            onChange={(e) => setNewPassword(e.target.value)}
            placeholder="New password (8+ chars, letter & number)"
            className="px-3 py-2 rounded-lg bg-[var(--bg-primary)] border border-[var(--border-subtle)] text-xs"
            required
          />
        </div>
        <button
          type="submit"
          className="px-4 py-2 rounded-lg border border-[#C8A45D] text-[#C8A45D] hover:bg-[#C8A45D]/10 text-xs font-semibold"
        >
          Update Password
        </button>
      </form>

      {/* Data Retention & Privacy */}
      <div className="surface-card rounded-xl p-5 space-y-4">
        <div className="flex items-center gap-2">
          <Shield className="w-4 h-4 text-[#C8A45D]" />
          <h2 className="font-editorial text-xl font-semibold">Data Retention & Privacy</h2>
        </div>

        {settings && (
          <div className="text-xs text-[var(--text-secondary)] space-y-1.5 bg-[var(--bg-elevated)]/40 p-3.5 rounded-lg border border-[var(--border-subtle)]">
            <p>• {settings.privacy_info.storage_isolation}</p>
            <p>• {settings.privacy_info.key_security}</p>
            <p>• {settings.privacy_info.legal_disclaimer}</p>
          </div>
        )}

        <div className="flex flex-wrap items-end gap-3">
          <div>
            <label className="block text-xs text-[var(--text-secondary)] mb-1">
              Retention Window (Days)
            </label>
            <input
              type="number"
              min={1}
              max={3650}
              value={retentionDays}
              onChange={(e) => setRetentionDays(Number(e.target.value))}
              className="w-32 px-3 py-2 rounded-lg bg-[var(--bg-primary)] border border-[var(--border-subtle)] text-xs font-mono"
            />
          </div>
          <button
            type="button"
            onClick={() => handleSaveAiAndRetention(false)}
            className="px-3 py-2 rounded-lg border border-[var(--border-subtle)] hover:border-[#C8A45D] text-xs"
          >
            Save Retention
          </button>
          <button
            type="button"
            onClick={handlePurgeExpired}
            className="px-3 py-2 rounded-lg border border-[#C8A45D]/50 text-[#C8A45D] text-xs"
          >
            Purge Expired Now
          </button>
          <button
            type="button"
            onClick={handleDeleteAll}
            className="px-3 py-2 rounded-lg bg-[#7D2935] hover:bg-[#5E1E27] text-[#F5F0E6] text-xs flex items-center gap-1.5 ml-auto"
          >
            <Trash2 className="w-3.5 h-3.5" /> Delete All Documents
          </button>
        </div>
      </div>
    </div>
  );
};
