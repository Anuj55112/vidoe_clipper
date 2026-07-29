"use client";

import React from "react";
import { Activity, Database, Cpu, HardDrive, Layers, Server, Zap } from "lucide-react";
import { Modal } from "@/components/ui/modal";
import { Badge } from "@/components/ui/badge";
import { ProgressBar } from "@/components/ui/progress-bar";
import { useHealth } from "@/hooks";

interface HealthModalProps {
  isOpen: boolean;
  onClose: () => void;
}

export const HealthModal = ({ isOpen, onClose }: HealthModalProps) => {
  const { data: health, isLoading } = useHealth();

  if (!isOpen) return null;

  return (
    <Modal isOpen={isOpen} onClose={onClose} title="System Diagnostic & Resource Status" maxWidth="xl">
      {isLoading || !health ? (
        <div className="py-8 text-center text-xs font-mono text-slate-400">Fetching system diagnostics...</div>
      ) : (
        <div className="space-y-6">
          {/* Header Status Grid */}
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
            <div className="p-3 bg-slate-50 border border-slate-200 rounded-xl space-y-1">
              <div className="flex items-center gap-1.5 text-[10px] font-mono text-slate-500">
                <Server className="w-3.5 h-3.5 text-emerald-600" /> BACKEND
              </div>
              <Badge variant="success" size="sm">
                ONLINE
              </Badge>
            </div>

            <div className="p-3 bg-slate-50 border border-slate-200 rounded-xl space-y-1">
              <div className="flex items-center gap-1.5 text-[10px] font-mono text-slate-500">
                <Database className="w-3.5 h-3.5 text-indigo-600" /> DATABASE
              </div>
              <Badge variant={health.database === "connected" ? "success" : "error"} size="sm">
                {health.database}
              </Badge>
            </div>

            <div className="p-3 bg-slate-50 border border-slate-200 rounded-xl space-y-1">
              <div className="flex items-center gap-1.5 text-[10px] font-mono text-slate-500">
                <Zap className="w-3.5 h-3.5 text-amber-500" /> FFMPEG
              </div>
              <Badge variant={health.ffmpeg === "installed" ? "success" : "error"} size="sm">
                {health.ffmpeg}
              </Badge>
            </div>

            <div className="p-3 bg-slate-50 border border-slate-200 rounded-xl space-y-1">
              <div className="flex items-center gap-1.5 text-[10px] font-mono text-slate-500">
                <Cpu className="w-3.5 h-3.5 text-purple-600" /> ACCELERATOR
              </div>
              <Badge variant="info" size="sm">
                {health.gpu_detail || health.gpu}
              </Badge>
            </div>
          </div>

          {/* Processing Engine Settings */}
          <div className="p-4 bg-slate-50 border border-slate-200 rounded-xl space-y-3">
            <h4 className="text-xs font-mono font-bold uppercase tracking-wider text-slate-700">Processing Pipeline Engine</h4>
            <div className="grid grid-cols-2 gap-4 text-xs font-mono">
              <div className="flex justify-between border-b border-slate-200 pb-1.5">
                <span className="text-slate-500">Whisper Model:</span>
                <span className="text-slate-800 font-bold uppercase">{health.whisper_model}</span>
              </div>
              <div className="flex justify-between border-b border-slate-200 pb-1.5">
                <span className="text-slate-500">LLM Provider:</span>
                <span className="text-indigo-600 font-bold">{health.llm_provider}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-slate-500">Active Queue Tasks:</span>
                <span className="text-slate-800 font-bold">{health.queue.total_active}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-slate-500">Background Worker:</span>
                <span className={health.worker_running ? "text-emerald-600 font-bold" : "text-rose-600 font-bold"}>
                  {health.worker_running ? "RUNNING" : "STOPPED"}
                </span>
              </div>
            </div>
          </div>

          {/* System Memory & Disk Gauge */}
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div className="p-4 bg-slate-50 border border-slate-200 rounded-xl space-y-3">
              <div className="flex items-center justify-between text-xs font-mono">
                <span className="text-slate-500 flex items-center gap-1.5">
                  <HardDrive className="w-3.5 h-3.5 text-cyan-600" /> Disk Space
                </span>
                <span className="text-slate-800 font-bold">{health.disk.free_gb} GB Free</span>
              </div>
              <ProgressBar value={health.disk.used_pct} label="Disk Storage Used" showLabel />
            </div>

            <div className="p-4 bg-slate-50 border border-slate-200 rounded-xl space-y-3">
              <div className="flex items-center justify-between text-xs font-mono">
                <span className="text-slate-500 flex items-center gap-1.5">
                  <Layers className="w-3.5 h-3.5 text-indigo-600" /> Process Memory
                </span>
                <span className="text-slate-800 font-bold">{health.memory.rss_mb} MB RSS</span>
              </div>
              <ProgressBar value={Math.min(100, (health.memory.rss_mb / 4096) * 100)} label="Process RSS Memory" showLabel />
            </div>
          </div>
        </div>
      )}
    </Modal>
  );
};
