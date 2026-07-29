import React from "react";

export interface InputProps extends React.InputHTMLAttributes<HTMLInputElement> {
  label?: string;
  error?: string;
  leftIcon?: React.ReactNode;
}

export const Input = React.forwardRef<HTMLInputElement, InputProps>(
  ({ label, error, leftIcon, className = "", ...props }, ref) => {
    return (
      <div className="w-full space-y-1.5">
        {label && (
          <label className="block text-xs font-mono font-medium uppercase tracking-wider text-slate-500">
            {label}
          </label>
        )}
        <div className="relative flex items-center">
          {leftIcon && (
            <div className="absolute left-3 text-slate-400 pointer-events-none">
              {leftIcon}
            </div>
          )}
          <input
            ref={ref}
            className={`w-full bg-slate-50 text-slate-800 placeholder-slate-400 text-sm rounded-lg border border-slate-200 px-3.5 py-2.5 transition-colors focus:outline-none focus:border-indigo-600/50 focus:ring-2 focus:ring-indigo-600/10 font-sans ${
              leftIcon ? "pl-10" : ""
            } ${error ? "border-rose-500 focus:border-rose-500" : ""} ${className}`}
            {...props}
          />
        </div>
        {error && <p className="text-xs text-rose-600 font-mono mt-1">{error}</p>}
      </div>
    );
  }
);

Input.displayName = "Input";
