"use client";

import React, { useState } from "react";
import { Command, Search, Activity, Sparkles, Loader2, HardDrive } from "lucide-react";
import { useHealth } from "@/hooks";
import { CommandPalette } from "./CommandPalette";
import { HealthModal } from "./HealthModal";

export const TopBar = () => {
  const [isHealthOpen, setIsHealthOpen] = useState(false);
  const { data: health } = useHealth();

  const activeProcessing = health?.queue?.processing || 0;
  const activePending = health?.queue?.pending || 0;

  return (
    <>
      <header className="h-16 border-b border-slate-200/80 bg-white/80 backdrop-blur-xl px-6 flex items-center justify-between shrink-0 relative z-10">
        {/* Global Search / Command Palette Trigger */}
        <button
          onClick={() => {
            const event = new KeyboardEvent("keydown", {
              key: "k",
              metaKey: true,
              bubbles: true,
            });
            window.dispatchEvent(event);
          }}
          className="flex items-center gap-3 px-3 py-1.5 bg-slate-100 hover:bg-slate-200/70 border border-slate-200/60 rounded-xl text-xs text-slate-500 hover:text-slate-900 transition-all w-64 md:w-80 group shadow-inner"
        >
          <Search className="w-3.5 h-3.5 text-slate-400 group-hover:text-indigo-600" />
          <span className="font-sans font-medium">Search or jump to...</span>
          <kbd className="ml-auto inline-flex items-center gap-1 font-mono text-[10px] bg-slate-200 px-1.5 py-0.5 rounded text-slate-600">
            <Command className="w-3 h-3" /> K
          </kbd>
        </button>

        {/* Right Info Bar */}
        <div className="flex items-center gap-4 text-xs font-mono">
          {/* Queue Task Indicator */}
          {activeProcessing > 0 || activePending > 0 ? (
            <div className="flex items-center gap-2 px-3 py-1.5 rounded-full bg-indigo-50 border border-indigo-200 text-indigo-600 animate-pulse">
              <Loader2 className="w-3.5 h-3.5 animate-spin" />
              <span>
                {activeProcessing > 0 ? `PROCESSING (${activeProcessing})` : `QUEUED (${activePending})`}
              </span>
            </div>
          ) : (
            <div className="hidden sm:flex items-center gap-2 text-slate-400">
              <Sparkles className="w-3.5 h-3.5 text-emerald-500" />
              <span>PIPELINE IDLE</span>
            </div>
          )}

          {/* Disk Meter Pill */}
          {health && (
            <div className="hidden lg:flex items-center gap-2 text-slate-500 border-l border-slate-200 pl-4">
              <HardDrive className="w-3.5 h-3.5 text-cyan-600" />
              <span>{health.disk.free_gb} GB FREE</span>
            </div>
          )}

          {/* Live Diagnostics Button */}
          <button
            onClick={() => setIsHealthOpen(true)}
            className="flex items-center gap-2 px-3 py-1.5 rounded-xl bg-slate-100 hover:bg-slate-200 border border-slate-200 text-slate-700 hover:text-slate-900 transition-colors"
          >
            <Activity className="w-3.5 h-3.5 text-emerald-500" />
            <span>DIAGNOSTICS</span>
          </button>
        </div>
      </header>

      <CommandPalette />
      <HealthModal isOpen={isHealthOpen} onClose={() => setIsHealthOpen(false)} />
    </>
  );
};
