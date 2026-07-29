"use client";

import { useState } from "react";
import Link from "next/link";
import {
  Send,
  Calendar,
  Clock,
  ExternalLink,
  Trash2,
  RefreshCw,
  Search,
  Filter,
  CheckCircle2,
  AlertCircle,
  Play,
} from "lucide-react";
import { usePublishJobs, useChannels } from "@/hooks";
import { api } from "@/lib/api";
import { PublishJob } from "@/types";
import { Card, CardHeader, CardTitle, CardContent } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Input } from "@/components/ui/input";
import { Modal } from "@/components/ui/modal";

export default function PostsPage() {
  const { jobs = [], isLoading, publishNow, isPublishingNow, rescheduleJob, cancelJob } = usePublishJobs();
  const { channels = [] } = useChannels();

  const [filterStatus, setFilterStatus] = useState<string>("all");
  const [searchQuery, setSearchQuery] = useState<string>("");
  const [publishingId, setPublishingId] = useState<number | null>(null);

  // Edit schedule modal
  const [editingJob, setEditingJob] = useState<PublishJob | null>(null);
  const [newScheduleTime, setNewScheduleTime] = useState("");
  const [statusMsg, setStatusMsg] = useState("");

  const channelMap = new Map(channels.map((c) => [c.id, c]));

  const filteredJobs = jobs.filter((j) => {
    const matchesStatus = filterStatus === "all" || j.status === filterStatus;
    const titleMatch = (j.clip_title || "").toLowerCase().includes(searchQuery.toLowerCase());
    return matchesStatus && titleMatch;
  });

  const handleTriggerPublishNow = async (jobId: number) => {
    setPublishingId(jobId);
    try {
      setStatusMsg("Triggering immediate publishing to social platform...");
      await publishNow(jobId);
      setStatusMsg("Publishing job dispatched!");
    } catch (err: any) {
      setStatusMsg(`Publish failed: ${err.message}`);
    } finally {
      setPublishingId(null);
      setTimeout(() => setStatusMsg(""), 4000);
    }
  };

  const handleSaveReschedule = async () => {
    if (!editingJob || !newScheduleTime) return;
    try {
      setStatusMsg("Updating post schedule time...");
      await rescheduleJob({ id: editingJob.id, scheduled_time: newScheduleTime });
      setEditingJob(null);
      setStatusMsg("Post rescheduled successfully!");
    } catch (err: any) {
      setStatusMsg(`Reschedule failed: ${err.message}`);
    } finally {
      setTimeout(() => setStatusMsg(""), 4000);
    }
  };

  return (
    <div className="p-6 md:p-10 space-y-8 max-w-7xl mx-auto">
      {/* Header */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 border-b border-slate-200 pb-6">
        <div>
          <h1 className="text-2xl md:text-3xl font-extrabold text-slate-800 tracking-tight flex items-center gap-3">
            <Send className="w-6 h-6 text-indigo-600" />
            Social Post Status & Scheduler
          </h1>
          <p className="text-sm text-slate-500 mt-1 font-sans">
            Monitor, reschedule, and trigger automated social media uploads for YouTube Shorts and Instagram Reels.
          </p>
        </div>

        {statusMsg && <span className="text-xs font-mono text-indigo-600 animate-pulse">{statusMsg}</span>}
      </div>

      {/* Filter Strip & Search */}
      <div className="flex flex-col sm:flex-row items-center justify-between gap-4 bg-slate-50 border border-slate-200 p-3 rounded-2xl">
        <div className="flex items-center gap-1.5 overflow-x-auto w-full sm:w-auto">
          {["all", "scheduled", "queued", "publishing", "published", "failed"].map((st) => (
            <button
              key={st}
              onClick={() => setFilterStatus(st)}
              className={`px-3 py-1.5 rounded-xl text-xs font-mono font-medium uppercase tracking-wider transition-all ${
                filterStatus === st
                  ? "bg-indigo-600 text-white shadow-sm"
                  : "text-slate-600 hover:text-slate-900 hover:bg-slate-100"
              }`}
            >
              {st}
            </button>
          ))}
        </div>

        <Input
          placeholder="Filter by title..."
          value={searchQuery}
          onChange={(e) => setSearchQuery(e.target.value)}
          leftIcon={<Search className="w-4 h-4 text-slate-400" />}
          className="w-full sm:w-64"
        />
      </div>

      {/* Posts Data Table */}
      <Card className="bg-white border border-slate-200">
        <CardContent className="p-0 overflow-x-auto">
          {isLoading ? (
            <div className="p-8 text-center text-xs font-mono text-slate-400">Loading social post queue...</div>
          ) : filteredJobs.length === 0 ? (
            <div className="p-12 text-center text-slate-400 space-y-2 font-mono text-xs">
              <Send className="w-8 h-8 mx-auto text-slate-350" />
              <p>No matching post jobs found.</p>
            </div>
          ) : (
            <table className="w-full text-left border-collapse">
              <thead>
                <tr className="border-b border-slate-200 text-[10px] font-mono uppercase tracking-wider text-slate-450 bg-slate-50">
                  <th className="p-4 pl-6">Clip Title</th>
                  <th className="p-4">Platform Channel</th>
                  <th className="p-4">Status</th>
                  <th className="p-4">Scheduled / Published</th>
                  <th className="p-4 text-right pr-6">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-200 text-xs font-sans">
                {filteredJobs.map((job) => {
                  const channel = channelMap.get(job.channel_id);
                  const isProcessing = publishingId === job.id;

                  return (
                    <tr key={job.id} className="hover:bg-slate-50/50 transition-colors">
                      <td className="p-4 pl-6 font-medium text-slate-800 max-w-xs truncate">
                        {job.clip_title || `Clip #${job.clip_id}`}
                      </td>

                      <td className="p-4">
                        <span className="font-mono text-indigo-600 font-bold uppercase">
                          {channel?.platform || "Social"}
                        </span>
                        <span className="text-slate-500 block text-[10px]">{channel?.name || "Default Account"}</span>
                      </td>

                      <td className="p-4">
                        <Badge
                          variant={
                            job.status === "published"
                              ? "success"
                              : job.status === "scheduled" || job.status === "queued"
                              ? "info"
                              : job.status === "publishing"
                              ? "warning"
                              : "error"
                          }
                          size="sm"
                        >
                          {job.status}
                        </Badge>
                      </td>

                      <td className="p-4 font-mono text-slate-500 text-[11px]">
                        {job.published_time
                          ? `Published: ${new Date(job.published_time).toLocaleString()}`
                          : job.scheduled_time
                          ? `Scheduled: ${new Date(job.scheduled_time).toLocaleString()}`
                          : "Immediate Queue"}
                      </td>

                      <td className="p-4 text-right pr-6 space-x-2">
                        {job.platform_post_url && (
                          <a
                            href={job.platform_post_url}
                            target="_blank"
                            rel="noopener noreferrer"
                            className="inline-flex items-center gap-1 text-indigo-600 hover:text-indigo-800 font-medium mr-2"
                          >
                            <ExternalLink className="w-3.5 h-3.5" /> View
                          </a>
                        )}

                        {job.status !== "published" && (
                          <Button
                            variant="primary"
                            size="sm"
                            isLoading={isProcessing}
                            onClick={() => handleTriggerPublishNow(job.id)}
                          >
                            Publish Now
                          </Button>
                        )}

                        <Button
                          variant="ghost"
                          size="sm"
                          onClick={() => cancelJob(job.id)}
                          className="hover:text-rose-600 hover:bg-rose-50 px-2"
                        >
                          <Trash2 className="w-3.5 h-3.5" />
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
