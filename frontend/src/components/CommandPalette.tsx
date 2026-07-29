"use client";

import React, { useState, useEffect } from "react";
import { useRouter } from "next/navigation";
import {
  Search,
  LayoutDashboard,
  FileText,
  Send,
  BarChart3,
  Settings,
  Activity,
  PlusCircle,
  Video,
  Sparkles,
  Command,
} from "lucide-react";
import { Modal } from "@/components/ui/modal";

export const CommandPalette = () => {
  const [isOpen, setIsOpen] = useState(false);
  const [query, setQuery] = useState("");
  const router = useRouter();

  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        setIsOpen((prev) => !prev);
      }
    };
    window.addEventListener("keydown", handleKeyDown);
    return () => window.removeEventListener("keydown", handleKeyDown);
  }, []);

  const actions = [
    {
      id: "dashboard",
      name: "Go to Dashboard",
      category: "Navigation",
      icon: LayoutDashboard,
      shortcut: "G D",
      perform: () => router.push("/"),
    },
    {
      id: "campaigns",
      name: "Go to Campaigns",
      category: "Navigation",
      icon: FileText,
      shortcut: "G C",
      perform: () => router.push("/campaigns"),
    },
    {
      id: "posts",
      name: "Go to Post Status",
      category: "Navigation",
      icon: Send,
      shortcut: "G P",
      perform: () => router.push("/posts"),
    },
    {
      id: "analytics",
      name: "Go to Retention Analytics",
      category: "Navigation",
      icon: BarChart3,
      shortcut: "G A",
      perform: () => router.push("/analytics"),
    },
    {
      id: "settings",
      name: "Go to System Settings",
      category: "Navigation",
      icon: Settings,
      shortcut: "G S",
      perform: () => router.push("/settings"),
    },
    {
      id: "ingest-url",
      name: "Ingest YouTube Video URL",
      category: "Actions",
      icon: Video,
      shortcut: "⌘ N",
      perform: () => {
        router.push("/");
      },
    },
    {
      id: "upload-video",
      name: "Upload Local Video File",
      category: "Actions",
      icon: PlusCircle,
      shortcut: "⌘ U",
      perform: () => {
        router.push("/");
      },
    },
    {
      id: "health",
      name: "View Live System Diagnostics",
      category: "System",
      icon: Activity,
      shortcut: "⌘ H",
      perform: () => {
        router.push("/settings");
      },
    },
  ];

  const filteredActions = actions.filter((action) =>
    action.name.toLowerCase().includes(query.toLowerCase()) ||
    action.category.toLowerCase().includes(query.toLowerCase())
  );

  return (
    <Modal isOpen={isOpen} onClose={() => setIsOpen(false)} maxWidth="lg">
      <div className="space-y-4">
        <div className="flex items-center gap-3 px-3 py-2 bg-slate-50 border border-slate-200 rounded-xl">
          <Search className="w-4 h-4 text-slate-400 shrink-0" />
          <input
            type="text"
            placeholder="Type a command or search..."
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            className="w-full bg-transparent text-sm text-slate-800 placeholder-slate-400 focus:outline-none font-sans"
            autoFocus
          />
          <kbd className="hidden sm:inline-flex items-center gap-1 text-[10px] font-mono text-slate-505 bg-slate-200 px-1.5 py-0.5 rounded">
            <Command className="w-3 h-3 text-slate-500" /> K
          </kbd>
        </div>

        <div className="max-h-[300px] overflow-y-auto space-y-1">
          {filteredActions.length === 0 ? (
            <p className="text-xs text-slate-450 font-mono text-center py-6">No commands found for "{query}"</p>
          ) : (
            filteredActions.map((action) => {
              const Icon = action.icon;
              return (
                <button
                  key={action.id}
                  onClick={() => {
                    action.perform();
                    setIsOpen(false);
                    setQuery("");
                  }}
                  className="w-full flex items-center justify-between px-3 py-2.5 rounded-lg text-left text-sm hover:bg-slate-100 transition-colors text-slate-650 hover:text-slate-900 group"
                >
                  <div className="flex items-center gap-3">
                    <Icon className="w-4 h-4 text-indigo-600" />
                    <span>{action.name}</span>
                  </div>
                  <span className="text-[10px] font-mono text-slate-400 group-hover:text-slate-500">{action.shortcut}</span>
                </button>
              );
            })
          )}
        </div>
      </div>
    </Modal>
  );
};
