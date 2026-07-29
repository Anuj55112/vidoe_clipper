import React from "react";

export interface ProgressBarProps {
  value: number;
  max?: number;
  showLabel?: boolean;
  label?: string;
  className?: string;
}

export const ProgressBar = ({
  value,
  max = 100,
  showLabel = false,
  label,
  className = "",
}: ProgressBarProps) => {
  const percentage = Math.min(100, Math.max(0, (value / max) * 100));

  return (
    <div className={`w-full space-y-1.5 ${className}`}>
      {(showLabel || label) && (
        <div className="flex justify-between items-center text-xs font-mono">
          <span className="text-slate-500">{label || "Progress"}</span>
          <span className="text-indigo-650 font-bold">{Math.round(percentage)}%</span>
        </div>
      )}
      <div className="w-full h-2 bg-slate-100 rounded-full overflow-hidden relative">
        <div
          className="h-full bg-gradient-to-r from-indigo-600 via-indigo-500 to-purple-650 rounded-full transition-all duration-300 relative overflow-hidden"
          style={{ width: `${percentage}%` }}
        >
          <div className="absolute inset-0 bg-white/20 animate-pulse" />
        </div>
      </div>
    </div>
  );
};
