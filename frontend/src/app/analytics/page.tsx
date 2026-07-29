"use client";

import { useState } from "react";
import Link from "next/link";
import { BarChart3, RefreshCw, ExternalLink, TrendingUp, Eye, ThumbsUp, Share2, MessageSquare } from "lucide-react";
import {
  AreaChart,
  Area,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
} from "recharts";
import { usePublishJobs, useChannels } from "@/hooks";
import { api } from "@/lib/api";
import { Card, CardHeader, CardTitle, CardDescription, CardContent } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";

export default function AnalyticsDashboard() {
  const { jobs = [], isLoading, syncAnalytics, isSyncing } = usePublishJobs();
  const { channels = [] } = useChannels();
  const [syncingId, setSyncingId] = useState<number | null>(null);

  const publishedJobs = jobs.filter((j) => j.status === "published");
  const channelMap = new Map(channels.map((c) => [c.id, c]));

  // Compute stats
  const totalViews = publishedJobs.reduce((acc, j) => acc + (j.views || 0), 0);
  const totalLikes = publishedJobs.reduce((acc, j) => acc + (j.likes || 0), 0);
  const totalShares = publishedJobs.reduce((acc, j) => acc + (j.shares || 0), 0);
  const totalComments = publishedJobs.reduce((acc, j) => acc + (j.comments || 0), 0);

  const totalEngagement = totalLikes + totalComments + totalShares;
  const engagementRate = totalViews > 0 ? ((totalEngagement / totalViews) * 100).toFixed(1) : "0.0";

  // Chart data
  const chartData = publishedJobs.map((j) => ({
    name: j.clip_title?.substring(0, 15) || `Clip #${j.clip_id}`,
    views: j.views || 0,
    likes: j.likes || 0,
    shares: j.shares || 0,
  }));

  const handleSync = async (id: number) => {
    setSyncingId(id);
    try {
      await syncAnalytics(id);
    } catch (e) {
      console.error(e);
    } finally {
      setSyncingId(null);
    }
  };

  return (
    <div className="p-6 md:p-10 space-y-8 max-w-7xl mx-auto">
      {/* Header */}
      <div className="border-b border-slate-200 pb-6">
        <h1 className="text-2xl md:text-3xl font-extrabold text-slate-800 tracking-tight flex items-center gap-3">
          <BarChart3 className="w-6 h-6 text-indigo-600" />
          YouTube & Reels Retention Analytics
        </h1>
        <p className="text-sm text-slate-500 mt-1 font-sans">
          Track viewer retention rates, performance metrics, and engagement benchmarks.
        </p>
      </div>

      {/* Aggregate Metric Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-4">
        <Card className="bg-white border border-slate-200">
          <CardContent className="p-5 flex items-center justify-between">
            <div>
              <p className="text-[10px] font-mono font-bold uppercase tracking-wider text-slate-400">Total Views</p>
              <h3 className="text-2xl font-bold text-slate-800 font-mono mt-1">{totalViews.toLocaleString()}</h3>
            </div>
            <Eye className="w-5 h-5 text-indigo-600" />
          </CardContent>
        </Card>

        <Card className="bg-white border border-slate-200">
          <CardContent className="p-5 flex items-center justify-between">
            <div>
              <p className="text-[10px] font-mono font-bold uppercase tracking-wider text-slate-400">Total Likes</p>
              <h3 className="text-2xl font-bold text-slate-800 font-mono mt-1">{totalLikes.toLocaleString()}</h3>
            </div>
            <ThumbsUp className="w-5 h-5 text-emerald-600" />
          </CardContent>
        </Card>

        <Card className="bg-white border border-slate-200">
          <CardContent className="p-5 flex items-center justify-between">
            <div>
              <p className="text-[10px] font-mono font-bold uppercase tracking-wider text-slate-400">Shares</p>
              <h3 className="text-2xl font-bold text-slate-800 font-mono mt-1">{totalShares.toLocaleString()}</h3>
            </div>
            <Share2 className="w-5 h-5 text-purple-600" />
          </CardContent>
        </Card>

        <Card className="bg-white border border-slate-200">
          <CardContent className="p-5 flex items-center justify-between">
            <div>
              <p className="text-[10px] font-mono font-bold uppercase tracking-wider text-slate-400">Comments</p>
              <h3 className="text-2xl font-bold text-slate-800 font-mono mt-1">{totalComments.toLocaleString()}</h3>
            </div>
            <MessageSquare className="w-5 h-5 text-cyan-600" />
          </CardContent>
        </Card>

        <Card className="bg-white border border-slate-200">
          <CardContent className="p-5 flex items-center justify-between">
            <div>
              <p className="text-[10px] font-mono font-bold uppercase tracking-wider text-slate-400">Engagement Rate</p>
              <h3 className="text-2xl font-bold text-indigo-600 font-mono mt-1">{engagementRate}%</h3>
            </div>
            <TrendingUp className="w-5 h-5 text-amber-600" />
          </CardContent>
        </Card>
      </div>

      {/* Analytics Chart */}
      <Card className="bg-white border border-slate-200">
        <CardHeader>
          <CardTitle className="text-slate-800">View & Retention Trends</CardTitle>
          <CardDescription className="text-slate-500">Performance distribution across published clips.</CardDescription>
        </CardHeader>
        <CardContent>
          <div className="h-72 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={chartData}>
                <defs>
                  <linearGradient id="colorViews" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#6366f1" stopOpacity={0.2} />
                    <stop offset="95%" stopColor="#6366f1" stopOpacity={0} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="#00000010" />
                <XAxis dataKey="name" stroke="#00000040" fontSize={10} tickLine={false} />
                <YAxis stroke="#00000040" fontSize={10} tickLine={false} />
                <Tooltip
                  contentStyle={{ backgroundColor: "#ffffff", borderColor: "#e2e8f0", borderRadius: "12px", color: "#0f172a" }}
                />
                <Area type="monotone" dataKey="views" stroke="#6366f1" fillOpacity={1} fill="url(#colorViews)" />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </CardContent>
      </Card>

      {/* Performance Grid */}
      <Card className="bg-white border border-slate-200">
        <CardHeader>
          <CardTitle className="text-slate-800">Published Clips ({publishedJobs.length})</CardTitle>
        </CardHeader>
        <CardContent className="p-0 overflow-x-auto">
          {publishedJobs.length === 0 ? (
            <div className="p-8 text-center text-xs font-mono text-slate-400">
              No published clips found. Once you publish clips, their analytics will appear here.
            </div>
          ) : (
            <table className="w-full text-left border-collapse">
              <thead>
                <tr className="border-b border-slate-200 text-[10px] font-mono uppercase tracking-wider text-slate-500 bg-slate-50">
                  <th className="p-4 pl-6">Clip</th>
                  <th className="p-4">Channel</th>
                  <th className="p-4">Views</th>
                  <th className="p-4">Likes</th>
                  <th className="p-4">Shares</th>
                  <th className="p-4 text-right pr-6">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-200 text-xs font-sans">
                {publishedJobs.map((j) => {
                  const channel = channelMap.get(j.channel_id);
                  return (
                    <tr key={j.id} className="hover:bg-slate-50/50">
                      <td className="p-4 pl-6 font-medium text-slate-800 max-w-xs truncate">
                        {j.clip_title || `Clip #${j.clip_id}`}
                      </td>
                      <td className="p-4 font-mono text-indigo-600 uppercase">{channel?.name || "YouTube"}</td>
                      <td className="p-4 font-mono text-slate-700">{j.views.toLocaleString()}</td>
                      <td className="p-4 font-mono text-slate-700">{j.likes.toLocaleString()}</td>
                      <td className="p-4 font-mono text-slate-700">{j.shares.toLocaleString()}</td>
                      <td className="p-4 text-right pr-6">
                        <Button
                          variant="secondary"
                          size="sm"
                          isLoading={syncingId === j.id}
                          onClick={() => handleSync(j.id)}
                          leftIcon={<RefreshCw className="w-3.5 h-3.5" />}
                        >
                          Sync Now
                        </Button>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
