import React from "react";
import { RiskLevel } from "../types";

const RISK_STYLES: Record<string, string> = {
  Critical:
    "bg-[#7D2935]/20 text-[#E07A88] border-[#7D2935]/60 dark:bg-[#7D2935]/30 dark:text-[#F2A0AB]",
  High:
    "bg-[#B84A39]/15 text-[#D96B59] border-[#B84A39]/50 dark:bg-[#B84A39]/25 dark:text-[#E88D7D]",
  Medium:
    "bg-[#C8A45D]/15 text-[#A6823B] border-[#C8A45D]/50 dark:bg-[#C8A45D]/20 dark:text-[#E0BE79]",
  Low:
    "bg-[#6E7F56]/15 text-[#5D6E46] border-[#6E7F56]/45 dark:bg-[#6E7F56]/25 dark:text-[#A3B888]",
  Informational:
    "bg-[#8C6D46]/15 text-[#7D613D] border-[#8C6D46]/40 dark:bg-[#8C6D46]/25 dark:text-[#C9AD88]",
};

export const RiskBadge: React.FC<{ level?: RiskLevel | string | null }> = ({ level }) => {
  const label = level || "Unanalyzed";
  const style =
    RISK_STYLES[label] ||
    "bg-[#3D3731]/20 text-[#B8AFA3] border-[#3D3731]/50";

  return (
    <span
      className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium border tracking-wide ${style}`}
    >
      {label}
    </span>
  );
};
