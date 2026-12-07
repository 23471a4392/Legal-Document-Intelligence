import React, { useState } from "react";
import { Eye, EyeOff, Scale, ShieldCheck, ArrowRight, KeyRound } from "lucide-react";
import { apiRequest, setToken } from "../api/client";
import { User } from "../types";
import { DisclaimerBanner } from "../components/DisclaimerBanner";

interface AuthPageProps {
  onAuthenticated: (user: User) => void;
}

type AuthMode = "login" | "register" | "forgot";

export const AuthPage: React.FC<AuthPageProps> = ({ onAuthenticated }) => {
  const [mode, setMode] = useState<AuthMode>("login");
  const [email, setEmail] = useState("");
  const [fullName, setFullName] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);

  // Forgot/Reset password state
  const [resetToken, setResetToken] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [resetStage, setResetStage] = useState<"request" | "confirm">("request");
  const [infoMessage, setInfoMessage] = useState<string | null>(null);

  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  const validateEmail = (val: string) => /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(val.trim());
  const validatePassword = (val: string) => val.length >= 8 && /[A-Za-z]/.test(val) && /\d/.test(val);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setInfoMessage(null);

    if (!validateEmail(email)) {
      setError("Please enter a valid email address.");
      return;
    }

    if (mode === "register") {
      if (fullName.trim().length < 2) {
        setError("Full name must be at least 2 characters.");
        return;
      }
      if (!validatePassword(password)) {
        setError("Password must be at least 8 characters and include both a letter and a number.");
        return;
      }
    } else if (mode === "login" && !password) {
      setError("Please enter your password.");
      return;
    }

    setLoading(true);
    try {
      if (mode === "login") {
        const res = await apiRequest<{ access_token: string; user: User }>("/api/auth/login", {
          method: "POST",
          body: JSON.stringify({ email: email.trim(), password }),
        });
        setToken(res.access_token);
        onAuthenticated(res.user);
      } else if (mode === "register") {
        const res = await apiRequest<{ access_token: string; user: User }>("/api/auth/register", {
          method: "POST",
          body: JSON.stringify({
            email: email.trim(),
            full_name: fullName.trim(),
            password,
          }),
        });
        setToken(res.access_token);
        onAuthenticated(res.user);
      } else if (mode === "forgot") {
        if (resetStage === "request") {
          const res = await apiRequest<{ message: string; local_dev_reset_token?: string | null }>(
            "/api/auth/forgot-password",
            {
              method: "POST",
              body: JSON.stringify({ email: email.trim() }),
            }
          );
          setInfoMessage(
            res.local_dev_reset_token
              ? `${res.message} Token: ${res.local_dev_reset_token}`
              : res.message
          );
          if (res.local_dev_reset_token) {
            setResetToken(res.local_dev_reset_token);
          }
          setResetStage("confirm");
        } else {
          if (!resetToken.trim() || !validatePassword(newPassword)) {
            setError("Provide the reset token and a new password (8+ chars with letter & number).");
            setLoading(false);
            return;
          }
          const res = await apiRequest<{ message: string }>("/api/auth/reset-password", {
            method: "POST",
            body: JSON.stringify({
              email: email.trim(),
              reset_token: resetToken.trim(),
              new_password: newPassword,
            }),
          });
          setInfoMessage(res.message);
          setMode("login");
          setResetStage("request");
          setPassword("");
        }
      }
    } catch (err: any) {
      setError(err?.message || "Authentication failed.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen flex flex-col lg:flex-row bg-[var(--bg-primary)] text-[var(--text-primary)]">
      {/* Left Editorial Brand Panel */}
      <div className="lg:w-5/12 bg-[#171513] text-[#F5F0E6] p-8 lg:p-14 flex flex-col justify-between border-b lg:border-b-0 lg:border-r border-[#332E29]">
        <div>
          <div className="flex items-center gap-3 mb-10">
            <div className="w-10 h-10 rounded-lg bg-[#C8A45D]/15 border border-[#C8A45D]/45 flex items-center justify-center">
              <Scale className="w-5 h-5 text-[#C8A45D]" />
            </div>
            <div>
              <h1 className="font-editorial text-2xl font-bold tracking-wide text-[#F5F0E6]">
                LegalLens
              </h1>
              <p className="text-[11px] uppercase tracking-[0.2em] text-[#C8A45D]">
                Document Intelligence
              </p>
            </div>
          </div>

          <h2 className="font-editorial text-4xl lg:text-5xl font-semibold leading-tight text-[#F5F0E6] mb-5">
            Understand Every Clause.
            <span className="block text-[#C8A45D] italic mt-1">Identify Every Risk.</span>
          </h2>

          <p className="text-sm text-[#B8AFA3] leading-relaxed max-w-md mb-8">
            Private, AI-assisted contract intelligence for legal teams, founders, and counsel.
            Extract obligations, surface hidden liabilities, compare agreements, and interrogate
            every page with grounded citations.
          </p>

          <div className="space-y-3 text-xs text-[#D6CFC2]">
            <div className="flex items-center gap-2.5">
              <ShieldCheck className="w-4 h-4 text-[#C8A45D]" />
              <span>Private per-user storage — zero public document URLs</span>
            </div>
            <div className="flex items-center gap-2.5">
              <ShieldCheck className="w-4 h-4 text-[#C8A45D]" />
              <span>14-point clause extraction with page-level evidence</span>
            </div>
            <div className="flex items-center gap-2.5">
              <ShieldCheck className="w-4 h-4 text-[#C8A45D]" />
              <span>Supports Gemini & OpenAI with encrypted key storage</span>
            </div>
          </div>
        </div>

        <div className="mt-10 pt-6 border-t border-[#332E29]">
          <DisclaimerBanner compact />
        </div>
      </div>

      {/* Right Auth Form Panel */}
      <div className="flex-1 flex items-center justify-center p-6 sm:p-12">
        <div className="w-full max-w-md surface-card rounded-2xl p-8 shadow-2xl">
          <div className="mb-6">
            <h3 className="font-editorial text-3xl font-semibold">
              {mode === "login" && "Welcome Back"}
              {mode === "register" && "Create Workspace"}
              {mode === "forgot" && "Reset Password"}
            </h3>
            <p className="text-sm text-[var(--text-secondary)] mt-1">
              {mode === "login" && "Sign in to access your private legal document vault."}
              {mode === "register" && "Set up your encrypted LegalLens account."}
              {mode === "forgot" && "Recover access to your LegalLens workspace."}
            </p>
          </div>

          {error && (
            <div className="mb-4 px-4 py-3 rounded-lg border border-[#7D2935] bg-[#7D2935]/15 text-[#E88D7D] text-xs">
              {error}
            </div>
          )}

          {infoMessage && (
            <div className="mb-4 px-4 py-3 rounded-lg border border-[#C8A45D]/50 bg-[#C8A45D]/10 text-[#C8A45D] text-xs break-all">
              {infoMessage}
            </div>
          )}

          <form onSubmit={handleSubmit} className="space-y-4">
            {mode === "register" && (
              <div>
                <label className="block text-xs font-medium text-[var(--text-secondary)] mb-1.5">
                  Full Name
                </label>
                <input
                  type="text"
                  value={fullName}
                  onChange={(e) => setFullName(e.target.value)}
                  placeholder="Elena Vance"
                  className="w-full px-3.5 py-2.5 rounded-lg bg-[var(--bg-primary)] border border-[var(--border-subtle)] text-sm focus:outline-none focus:border-[#C8A45D]"
                  required
                />
              </div>
            )}

            <div>
              <label className="block text-xs font-medium text-[var(--text-secondary)] mb-1.5">
                Work Email
              </label>
              <input
                type="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="counsel@firm.com"
                className="w-full px-3.5 py-2.5 rounded-lg bg-[var(--bg-primary)] border border-[var(--border-subtle)] text-sm focus:outline-none focus:border-[#C8A45D]"
                required
              />
            </div>

            {mode !== "forgot" && (
              <div>
                <label className="block text-xs font-medium text-[var(--text-secondary)] mb-1.5">
                  Password
                </label>
                <div className="relative">
                  <input
                    type={showPassword ? "text" : "password"}
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    placeholder={mode === "register" ? "8+ chars, letter & number" : "Enter password"}
                    className="w-full px-3.5 py-2.5 pr-10 rounded-lg bg-[var(--bg-primary)] border border-[var(--border-subtle)] text-sm focus:outline-none focus:border-[#C8A45D]"
                    required
                  />
                  <button
                    type="button"
                    onClick={() => setShowPassword((s) => !s)}
                    className="absolute right-3 top-1/2 -translate-y-1/2 text-[var(--text-secondary)] hover:text-[#C8A45D]"
                    aria-label="Toggle password visibility"
                  >
                    {showPassword ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                  </button>
                </div>
              </div>
            )}

            {mode === "forgot" && resetStage === "confirm" && (
              <>
                <div>
                  <label className="block text-xs font-medium text-[var(--text-secondary)] mb-1.5">
                    Reset Token
                  </label>
                  <input
                    type="text"
                    value={resetToken}
                    onChange={(e) => setResetToken(e.target.value)}
                    placeholder="Paste reset token"
                    className="w-full px-3.5 py-2.5 rounded-lg bg-[var(--bg-primary)] border border-[var(--border-subtle)] text-sm font-mono focus:outline-none focus:border-[#C8A45D]"
                    required
                  />
                </div>
                <div>
                  <label className="block text-xs font-medium text-[var(--text-secondary)] mb-1.5">
                    New Password
                  </label>
                  <input
                    type="password"
                    value={newPassword}
                    onChange={(e) => setNewPassword(e.target.value)}
                    placeholder="8+ chars, letter & number"
                    className="w-full px-3.5 py-2.5 rounded-lg bg-[var(--bg-primary)] border border-[var(--border-subtle)] text-sm focus:outline-none focus:border-[#C8A45D]"
                    required
                  />
                </div>
              </>
            )}

            <button
              type="submit"
              disabled={loading}
              className="w-full py-2.5 px-4 rounded-lg bg-[#C8A45D] hover:bg-[#B8934B] text-[#121110] font-semibold text-sm flex items-center justify-center gap-2 transition disabled:opacity-50"
            >
              {loading
                ? "Processing..."
                : mode === "login"
                ? "Sign In"
                : mode === "register"
                ? "Create Account"
                : resetStage === "request"
                ? "Generate Reset Token"
                : "Confirm Password Reset"}
              <ArrowRight className="w-4 h-4" />
            </button>
          </form>

          <div className="mt-6 pt-5 border-t border-[var(--border-subtle)] flex flex-wrap items-center justify-between gap-2 text-xs text-[var(--text-secondary)]">
            {mode === "login" ? (
              <>
                <button
                  type="button"
                  onClick={() => {
                    setMode("register");
                    setError(null);
                  }}
                  className="hover:text-[#C8A45D] underline-offset-4 hover:underline"
                >
                  Create an account
                </button>
                <button
                  type="button"
                  onClick={() => {
                    setMode("forgot");
                    setResetStage("request");
                    setError(null);
                  }}
                  className="flex items-center gap-1 hover:text-[#C8A45D]"
                >
                  <KeyRound className="w-3.5 h-3.5" /> Forgot password?
                </button>
              </>
            ) : (
              <button
                type="button"
                onClick={() => {
                  setMode("login");
                  setError(null);
                  setInfoMessage(null);
                }}
                className="hover:text-[#C8A45D] underline-offset-4 hover:underline"
              >
                Back to Sign In
              </button>
            )}
          </div>
        </div>
      </div>
    </div>
  );
};
