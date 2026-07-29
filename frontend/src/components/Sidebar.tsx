"use client";

import React, { useState } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { motion } from "framer-motion";
import {
  LayoutDashboard,
  FileText,
  Send,
  BarChart3,
  Settings,
  Activity,
  ChevronLeft,
  ChevronRight,
  Zap,
} from "lucide-react";
import { useHealth } from "@/hooks";
import { HealthModal } from "./HealthModal";

export const Sidebar = () => {
  const [isCollapsed, setIsCollapsed] = useState(false);
  const [isHealthOpen, setIsHealthOpen] = useState(false);
  const pathname = usePathname();
  const { data: health } = useHealth();

  const navItems = [
    {
      name: "Dashboard",
      href: "/",
      icon: LayoutDashboard,
      shortcut: "G D",
    },
    {
      name: "Campaigns",
      href: "/campaigns",
      icon: FileText,
      shortcut: "G C",
    },
    {
      name: "Post Status",
      href: "/posts",
      icon: Send,
      shortcut: "G P",
    },
    {
      name: "Analytics",
      href: "/analytics",
      icon: BarChart3,
      shortcut: "G A",
    },
    {
      name: "Settings",
      href: "/settings",
      icon: Settings,
      shortcut: "G S",
    },
  ];

  return (
    <>
      <motion.aside
        animate={{ width: isCollapsed ? 64 : 256 }}
        transition={{ duration: 0.2, ease: "easeInOut" }}
        className="h-full border-r border-slate-200/80 bg-white/95 backdrop-blur-2xl flex flex-col justify-between shrink-0 relative z-20 overflow-hidden"
      >
        {/* Toggle Collapse Button */}
        <button
          onClick={() => setIsCollapsed(!isCollapsed)}
          className="absolute -right-3 top-6 w-6 h-6 rounded-full bg-white border border-slate-200 flex items-center justify-center text-slate-500 hover:text-indigo-600 hover:bg-slate-50 transition-colors shadow-md z-30"
          title={isCollapsed ? "Expand Sidebar" : "Collapse Sidebar"}
        >
          {isCollapsed ? <ChevronRight className="w-3.5 h-3.5" /> : <ChevronLeft className="w-3.5 h-3.5" />}
        </button>

        <div className="flex flex-col">
          {/* Header logo */}
          <div className="h-16 px-4 border-b border-slate-100 flex items-center gap-3 shrink-0">
            <div className="w-8 h-8 rounded-lg bg-gradient-to-tr from-indigo-500 to-purple-600 flex items-center justify-center shadow-md shadow-indigo-500/10 shrink-0">
              <Zap className="w-4 h-4 text-white" />
            </div>
            {!isCollapsed && (
              <motion.div
                initial={{ opacity: 0 }}
                animate={{ opacity: 1 }}
                exit={{ opacity: 0 }}
                transition={{ duration: 0.15 }}
                className="overflow-hidden whitespace-nowrap"
              >
                <h1 className="font-bold text-sm tracking-wide text-slate-900 font-sans">
                  CLIP ME DADDY
                </h1>
                <p className="text-[9px] text-slate-400 font-mono tracking-wider uppercase">Studio Desktop v3.0</p>
              </motion.div>
            )}
          </div>

          {/* Navigation Links */}
          <nav className="p-3 space-y-1">
            {navItems.map((item) => {
              const Icon = item.icon;
              const isActive = pathname === item.href || (item.href !== "/" && pathname.startsWith(item.href));

              return (
                <Link
                  key={item.href}
                  href={item.href}
                  className={`flex items-center justify-between px-3 py-2.5 rounded-xl text-sm font-medium transition-all group relative ${
                    isActive
                      ? "bg-indigo-50 text-indigo-600 shadow-sm border border-indigo-100"
                      : "text-slate-600 hover:text-slate-900 hover:bg-slate-50"
                  }`}
                  title={isCollapsed ? item.name : undefined}
                >
                  <div className="flex items-center gap-3">
                    <Icon className={`w-4 h-4 shrink-0 ${isActive ? "text-indigo-600" : "text-slate-400 group-hover:text-slate-700"}`} />
                    {!isCollapsed && (
                      <motion.span
                        initial={{ opacity: 0 }}
                        animate={{ opacity: 1 }}
                        className="whitespace-nowrap"
                      >
                        {item.name}
                      </motion.span>
                    )}
                  </div>
                  {!isCollapsed && (
                    <span className="text-[9px] font-mono text-slate-400 group-hover:text-slate-500">{item.shortcut}</span>
                  )}
                </Link>
              );
            })}
          </nav>
        </div>

        {/* Live System Status Trigger */}
        <div className="p-3 border-t border-slate-100 shrink-0">
          <button
            onClick={() => setIsHealthOpen(true)}
            className="w-full flex items-center justify-between p-2.5 rounded-xl bg-slate-50 hover:bg-slate-100 border border-slate-200/80 transition-all text-left group"
          >
            <div className="flex items-center gap-2">
              <span className="w-2 h-2 rounded-full bg-emerald-500 animate-pulse shrink-0" />
              {!isCollapsed && (
                <motion.div
                  initial={{ opacity: 0 }}
                  animate={{ opacity: 1 }}
                  className="text-[11px] font-mono text-slate-700 group-hover:text-slate-900 whitespace-nowrap"
                >
                  <div>SYSTEM ONLINE</div>
                  <div className="text-[9px] text-slate-400">{health?.gpu_detail || "MPS GPU"}</div>
                </motion.div>
              )}
            </div>
            {!isCollapsed && <Activity className="w-3.5 h-3.5 text-slate-400 group-hover:text-indigo-600 shrink-0" />}
          </button>
        </div>
      </motion.aside>

      <HealthModal isOpen={isHealthOpen} onClose={() => setIsHealthOpen(false)} />
    </>
  );
};
