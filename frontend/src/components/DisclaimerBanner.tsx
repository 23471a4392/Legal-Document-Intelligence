import React from "react";
import { Scale } from "lucide-react";

export const DisclaimerBanner: React.FC<{ compact?: boolean }> = ({ compact }) => {
  return (
    <div
      className={`rounded-lg border border-[#C8A45D]/35 bg-[#C8A45D]/10 text-[var(--text-secondary)] flex items-start gap-3 ${
        compact ? "px-3 py-2 text-xs" : "px-4 py-3 text-xs sm:text-sm"
      }`}
    >
      <Scale className="w-4 h-4 text-[#C8A45D] shrink-0 mt-0.5" />
      <p className="leading-relaxed">
        <strong className="text-[var(--text-primary)] font-semibold">Legal Notice:</strong>{" "}
        LegalLens provides AI-assisted document understanding and risk indicators—never certified
        legal assessments, legal advice, or a substitute for review by a qualified lawyer.
      </p>
    </div>
  );
};
