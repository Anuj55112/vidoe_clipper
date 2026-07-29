"use client";

import { useState } from "react";
import Link from "next/link";
import { motion } from "framer-motion";
import {
  Video,
  Upload,
  Play,
  Trash2,
  Sparkles,
  Layers,
  CheckCircle2,
  Clock,
  AlertCircle,
  FileVideo,
  ArrowRight,
  TrendingUp,
} from "lucide-react";
import { useProjects, useCampaigns, usePublishJobs, useHealth } from "@/hooks";
import { Card, CardHeader, CardTitle, CardDescription, CardContent, CardFooter } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Badge } from "@/components/ui/badge";
import { ProgressBar } from "@/components/ui/progress-bar";
import { Skeleton } from "@/components/ui/skeleton";

export default function DashboardPage() {
  const {
    data: projects = [],
    isLoading: isLoadingProjects,
    createProject,
    isCreating,
    uploadVideo,
    isUploading,
    generateClips,
    deleteProject,
  } = useProjects();

  const { data: campaigns = [] } = useCampaigns();
  const { jobs = [] } = usePublishJobs();
  const { data: health } = useHealth();

  const [ingestTab, setIngestTab] = useState<"youtube" | "local">("youtube");
  const [youtubeUrl, setYoutubeUrl] = useState("");
  const [projectName, setProjectName] = useState("");
  const [selectedCampaignId, setSelectedCampaignId] = useState<number | undefined>();
  const [localFile, setLocalFile] = useState<File | null>(null);
  const [statusMessage, setStatusMessage] = useState("");

  const handleIngest = async (e: React.FormEvent) => {
    e.preventDefault();
    setStatusMessage("");

    try {
      if (ingestTab === "youtube") {
        if (!youtubeUrl) return;
        const name = projectName || "YouTube Stream Ingest";
        setStatusMessage("Initializing YouTube ingest pipeline...");
        const newProj = await createProject({
          name,
          source_type: "youtube",
          source_path_or_url: youtubeUrl,
          campaign_id: selectedCampaignId || null,
        });
        setYoutubeUrl("");
        setProjectName("");
        setStatusMessage("Project created! Downloading & processing in background.");
        
        // Trigger background processing pipeline immediately
        await generateClips({ id: newProj.id, campaign_id: selectedCampaignId || null });
      } else {
        if (!localFile) return;
        const name = projectName || localFile.name.replace(/\.[^/.]+$/, "");
        setStatusMessage("Uploading video file to server...");
        const newProj = await uploadVideo({ name, file: localFile });
        setLocalFile(null);
        setProjectName("");
        setStatusMessage("Video uploaded! Added to pipeline queue.");

        // Trigger background processing pipeline immediately
        await generateClips({ id: newProj.id, campaign_id: selectedCampaignId || null });
      }
      setTimeout(() => setStatusMessage(""), 5000);
    } catch (err: any) {
      setStatusMessage(`Error: ${err.message || "Failed to create project"}`);
    }
  };

  const activeProcessingProject = projects.find(
    (p) => p.status === "processing" || p.status === "pending"
  );

  const activeQueueItem = activeProcessingProject?.queue_items?.length
    ? [...activeProcessingProject.queue_items].sort((a: any, b: any) => b.id - a.id)[0]
    : null;

  const overallProgress = activeQueueItem ? activeQueueItem.progress : 0;

  const getStepStatus = (stepIndex: number, queueItem: any) => {
    if (!queueItem) return "idle";
    const { status, progress, current_step = "" } = queueItem;
    const stepName = current_step.toLowerCase();

    if (status === "failed") return "failed";

    if (stepIndex === 1) {
      if (progress > 90.0 || status === "completed" || (!stepName.includes("download") && progress > 5)) {
        return "completed";
      }
      if (status === "processing" || stepName.includes("download") || stepName.includes("initializing")) {
        return "processing";
      }
      return "idle";
    }
    
    if (stepIndex === 2) {
      if (progress > 45.0 || status === "completed") {
        return "completed";
      }
      if (stepName.includes("transcrib") || stepName.includes("audio") || stepName.includes("vocal") || (progress >= 30.0 && progress <= 45.0)) {
        return "processing";
      }
      return "idle";
    }

    if (stepIndex === 3) {
      if (progress > 70.0 || status === "completed") {
        return "completed";
      }
      if (stepName.includes("scene") || stepName.includes("hook") || stepName.includes("analyz") || stepName.includes("face") || (progress > 45.0 && progress <= 70.0)) {
        return "processing";
      }
      return "idle";
    }

    if (stepIndex === 4) {
      if (status === "completed" || progress === 100.0) {
        return "completed";
      }
      if (stepName.includes("render") || (progress >= 75.0 && progress < 100.0)) {
        return "processing";
      }
      return "idle";
    }

    return "idle";
  };

  return (
    <motion.div
      initial={{ opacity: 0, y: 10 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.2 }}
      className="p-6 md:p-10 space-y-10 max-w-7xl mx-auto z-10 relative"
    >
      {/* Header Banner */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 border-b border-slate-200 pb-6">
        <div>
          <h1 className="text-2xl md:text-3xl font-extrabold text-slate-800 tracking-tight flex items-center gap-3">
            Clip Mission Control
            <Badge variant="success" size="sm" className="bg-emerald-50 text-emerald-700 border-emerald-200">
              Studio Live
            </Badge>
          </h1>
          <p className="text-sm text-slate-500 mt-1 font-sans">
            AI-powered short-form clipping, face tracking, and campaign brief compliance engine.
          </p>
        </div>

        <div className="flex items-center gap-3">
          <Link href="/campaigns">
            <Button variant="outline" size="sm" leftIcon={<Layers className="w-3.5 h-3.5" />}>
              Campaign Rules ({campaigns.length})
            </Button>
          </Link>
          <Link href="/posts">
            <Button variant="primary" size="sm" leftIcon={<TrendingUp className="w-3.5 h-3.5" />}>
              Scheduled Posts ({jobs.length})
            </Button>
          </Link>
        </div>
      </div>

      {/* System Metrics Strip */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        {[
          { label: "Total Projects", val: projects.length, icon: FileVideo, color: "text-indigo-600 bg-indigo-50 border-indigo-100" },
          { label: "Total Clips Exported", val: projects.reduce((acc, p) => acc + (p.clips?.length || 0), 0), icon: Sparkles, color: "text-purple-600 bg-purple-50 border-purple-100" },
          { label: "Active Ingest Tasks", val: health?.queue?.total_active || 0, icon: Clock, color: "text-amber-600 bg-amber-50 border-amber-100" },
          { label: "GPU Accelerator", val: health?.gpu_detail || "Metal GPU", icon: CheckCircle2, color: "text-emerald-600 bg-emerald-50 border-emerald-100" }
        ].map((card, i) => {
          const Icon = card.icon;
          return (
            <motion.div
              key={i}
              whileHover={{ y: -3 }}
              transition={{ duration: 0.15 }}
            >
              <Card className="bg-white border border-slate-200 hover:border-slate-300 hover:shadow-md transition-all">
                <CardContent className="p-5 flex items-center justify-between">
                  <div>
                    <p className="text-[10px] font-mono font-bold uppercase tracking-wider text-slate-400">{card.label}</p>
                    <h3 className="text-xl font-bold text-slate-800 font-mono mt-1">{card.val}</h3>
                  </div>
                  <div className={`w-9 h-9 rounded-xl flex items-center justify-center border ${card.color}`}>
                    <Icon className="w-4 h-4" />
                  </div>
                </CardContent>
              </Card>
            </motion.div>
          );
        })}
      </div>

      {/* Main Grid Section: Ingest Form & Processing Monitor */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
        {/* Ingest Form (2 Columns) */}
        <Card className="lg:col-span-2 bg-white border border-slate-200">
          <CardHeader className="flex flex-row items-center justify-between">
            <div>
              <CardTitle className="text-slate-800">Ingest Pipeline</CardTitle>
              <CardDescription className="text-slate-500">
                Provide a YouTube URL or upload a local podcast recording to generate vertical clips automatically.
              </CardDescription>
            </div>
            {/* Ingest Tab Switcher */}
            <div className="flex bg-slate-100 p-1 rounded-lg border border-slate-200 text-xs shrink-0">
              <button
                onClick={() => setIngestTab("youtube")}
                className={`px-3 py-1.5 rounded-md font-medium transition-all ${
                  ingestTab === "youtube" ? "bg-indigo-600 text-white shadow-sm" : "text-slate-600 hover:text-slate-900"
                }`}
              >
                YouTube URL
              </button>
              <button
                onClick={() => setIngestTab("local")}
                className={`px-3 py-1.5 rounded-md font-medium transition-all ${
                  ingestTab === "local" ? "bg-indigo-600 text-white shadow-sm" : "text-slate-600 hover:text-slate-900"
                }`}
              >
                Local Video File
              </button>
            </div>
          </CardHeader>

          <CardContent>
            <form onSubmit={handleIngest} className="space-y-4">
              {ingestTab === "youtube" ? (
                <Input
                  label="YouTube Stream / Podcast URL"
                  placeholder="https://www.youtube.com/watch?v=..."
                  value={youtubeUrl}
                  onChange={(e) => setYoutubeUrl(e.target.value)}
                  leftIcon={<Video className="w-4 h-4 text-slate-400" />}
                  required
                />
              ) : (
                <div className="space-y-1.5">
                  <label className="block text-xs font-mono font-medium uppercase tracking-wider text-slate-500">
                    Upload Local MP4 / MOV Video
                  </label>
                  <div className="border border-dashed border-slate-200 hover:border-indigo-500/50 rounded-xl p-8 text-center bg-slate-50 hover:bg-slate-100/50 transition-all cursor-pointer relative flex flex-col items-center justify-center">
                    <input
                      type="file"
                      accept="video/*"
                      onChange={(e) => setLocalFile(e.target.files?.[0] || null)}
                      className="absolute inset-0 opacity-0 cursor-pointer"
                      required
                    />
                    <Upload className="w-8 h-8 text-indigo-600 mb-2" />
                    <span className="text-xs font-semibold text-slate-700">
                      {localFile ? localFile.name : "Click or drag & drop video file here"}
                    </span>
                    <span className="text-[10px] text-slate-400 mt-1">Supports MP4, MOV, MKV up to 4GB</span>
                  </div>
                </div>
              )}

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <Input
                  label="Project Title (Optional)"
                  placeholder="e.g. Founder Interview Ep 42"
                  value={projectName}
                  onChange={(e) => setProjectName(e.target.value)}
                />

                <div className="space-y-1.5">
                  <label className="block text-xs font-mono font-medium uppercase tracking-wider text-slate-500">
                    Attach Campaign Brief (Optional)
                  </label>
                  <select
                    value={selectedCampaignId || ""}
                    onChange={(e) => setSelectedCampaignId(e.target.value ? Number(e.target.value) : undefined)}
                    className="w-full bg-slate-50 text-slate-800 text-sm rounded-lg border border-slate-200 px-3.5 py-2.5 focus:outline-none focus:border-indigo-500/50"
                  >
                    <option value="">No Campaign Brief attached</option>
                    {campaigns.map((c) => (
                      <option key={c.id} value={c.id}>
                        {c.name}
                      </option>
                    ))}
                  </select>
                </div>
              </div>

              <div className="pt-2 flex items-center justify-between">
                <span className="text-xs font-mono text-indigo-600">{statusMessage}</span>
                <Button
                  type="submit"
                  variant="primary"
                  isLoading={isCreating || isUploading}
                  leftIcon={<Sparkles className="w-4 h-4" />}
                >
                  Start Automated Ingest
                </Button>
              </div>
            </form>
          </CardContent>
        </Card>

        {/* Active Pipeline Monitor (1 Column) */}
        <Card className="bg-white border border-slate-200">
          <CardHeader>
            <CardTitle className="flex items-center gap-2 text-slate-800">
              <Clock className="w-4 h-4 text-amber-500 animate-spin" />
              Pipeline Activity
            </CardTitle>
            <CardDescription className="text-slate-500">Live status of background ingestion.</CardDescription>
          </CardHeader>

          <CardContent className="space-y-6">
            {activeProcessingProject ? (
              <div className="space-y-4">
                <div className="p-4 bg-slate-50 border border-slate-200 rounded-xl space-y-3">
                  <div className="flex justify-between items-start">
                    <div>
                      <h4 className="text-sm font-semibold text-slate-800">{activeProcessingProject.name}</h4>
                      <p className="text-[10px] font-mono text-slate-400">ID #{activeProcessingProject.id}</p>
                    </div>
                    <Badge variant="warning" size="sm">
                      {activeProcessingProject.status}
                    </Badge>
                  </div>

                  <ProgressBar 
                    value={overallProgress} 
                    showLabel 
                    label={activeQueueItem?.current_step || "Overall Pipeline Progress"} 
                  />

                  <div className="space-y-1.5 pt-2 border-t border-slate-200 text-xs font-mono text-slate-600">
                    {/* Step 1: Ingest & Download */}
                    <div className={`flex items-center justify-between ${
                      getStepStatus(1, activeQueueItem) === "processing" ? "font-bold text-amber-600" :
                      getStepStatus(1, activeQueueItem) === "completed" ? "text-slate-700 font-medium" : "text-slate-400"
                    }`}>
                      <span>1. Ingest & Download</span>
                      {getStepStatus(1, activeQueueItem) === "completed" && <CheckCircle2 className="w-3.5 h-3.5 text-emerald-500" />}
                      {getStepStatus(1, activeQueueItem) === "processing" && <Clock className="w-3.5 h-3.5 text-amber-500 animate-spin" />}
                      {getStepStatus(1, activeQueueItem) === "failed" && <AlertCircle className="w-3.5 h-3.5 text-rose-500" />}
                      {getStepStatus(1, activeQueueItem) === "idle" && <span>--</span>}
                    </div>

                    {/* Step 2: Whisper Transcription */}
                    <div className={`flex items-center justify-between ${
                      getStepStatus(2, activeQueueItem) === "processing" ? "font-bold text-amber-600" :
                      getStepStatus(2, activeQueueItem) === "completed" ? "text-slate-700 font-medium" : "text-slate-400"
                    }`}>
                      <span>2. Whisper Transcription</span>
                      {getStepStatus(2, activeQueueItem) === "completed" && <CheckCircle2 className="w-3.5 h-3.5 text-emerald-500" />}
                      {getStepStatus(2, activeQueueItem) === "processing" && <Clock className="w-3.5 h-3.5 text-amber-500 animate-spin" />}
                      {getStepStatus(2, activeQueueItem) === "failed" && <AlertCircle className="w-3.5 h-3.5 text-rose-500" />}
                      {getStepStatus(2, activeQueueItem) === "idle" && <span>--</span>}
                    </div>

                    {/* Step 3: Audio & Face Tracking */}
                    <div className={`flex items-center justify-between ${
                      getStepStatus(3, activeQueueItem) === "processing" ? "font-bold text-amber-600" :
                      getStepStatus(3, activeQueueItem) === "completed" ? "text-slate-700 font-medium" : "text-slate-400"
                    }`}>
                      <span>3. Audio & Face Tracking</span>
                      {getStepStatus(3, activeQueueItem) === "completed" && <CheckCircle2 className="w-3.5 h-3.5 text-emerald-500" />}
                      {getStepStatus(3, activeQueueItem) === "processing" && <Clock className="w-3.5 h-3.5 text-amber-500 animate-spin" />}
                      {getStepStatus(3, activeQueueItem) === "failed" && <AlertCircle className="w-3.5 h-3.5 text-rose-500" />}
                      {getStepStatus(3, activeQueueItem) === "idle" && <span>--</span>}
                    </div>

                    {/* Step 4: 9:16 Render & Export */}
                    <div className={`flex items-center justify-between ${
                      getStepStatus(4, activeQueueItem) === "processing" ? "font-bold text-amber-600" :
                      getStepStatus(4, activeQueueItem) === "completed" ? "text-slate-700 font-medium" : "text-slate-400"
                    }`}>
                      <span>4. 9:16 Render & Export</span>
                      {getStepStatus(4, activeQueueItem) === "completed" && <CheckCircle2 className="w-3.5 h-3.5 text-emerald-500" />}
                      {getStepStatus(4, activeQueueItem) === "processing" && <Clock className="w-3.5 h-3.5 text-amber-500 animate-spin" />}
                      {getStepStatus(4, activeQueueItem) === "failed" && <AlertCircle className="w-3.5 h-3.5 text-rose-500" />}
                      {getStepStatus(4, activeQueueItem) === "idle" && <span>--</span>}
                    </div>
                  </div>
                </div>
              </div>
            ) : (
              <div className="text-center py-8 text-slate-400 space-y-2">
                <CheckCircle2 className="w-8 h-8 text-emerald-500 mx-auto" />
                <p className="text-xs font-mono">No active background tasks.</p>
                <p className="text-[10px]">All queued projects have finished rendering.</p>
              </div>
            )}
          </CardContent>
        </Card>
      </div>

      {/* Project Workbench Cards List */}
      <div className="space-y-4">
        <div className="flex items-center justify-between border-b border-slate-200 pb-4">
          <h2 className="text-lg font-bold text-slate-800 tracking-tight flex items-center gap-2">
            <Layers className="w-5 h-5 text-indigo-600" />
            Project Library ({projects.length})
          </h2>
        </div>

        {isLoadingProjects ? (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
            <Skeleton className="h-48" />
            <Skeleton className="h-48" />
            <Skeleton className="h-48" />
          </div>
        ) : projects.length === 0 ? (
          <Card className="p-12 text-center text-slate-400 space-y-3 bg-white border border-slate-200">
            <FileVideo className="w-12 h-12 mx-auto text-slate-300" />
            <h3 className="text-base font-semibold text-slate-800">No projects created yet</h3>
            <p className="text-xs max-w-sm mx-auto">
              Paste a YouTube URL above or upload a video file to generate automated vertical clips.
            </p>
          </Card>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
            {projects.map((project) => (
              <motion.div
                key={project.id}
                whileHover={{ y: -4, scale: 1.005 }}
                transition={{ duration: 0.15 }}
              >
                <Card className="flex flex-col justify-between group bg-white border border-slate-200 hover:border-indigo-500/40 hover:shadow-md transition-all">
                  <CardHeader>
                    <div className="space-y-1">
                      <div className="flex items-center justify-between gap-2">
                        <Badge
                          variant={
                            project.status === "completed"
                              ? "success"
                              : project.status === "processing" || project.status === "pending"
                              ? "warning"
                              : "error"
                          }
                          size="sm"
                        >
                          {project.status}
                        </Badge>
                        <span className="text-[10px] font-mono text-slate-400">
                          {new Date(project.created_at).toLocaleDateString()}
                        </span>
                      </div>
                      <CardTitle className="line-clamp-1 group-hover:text-indigo-600 transition-colors text-slate-800 font-semibold">
                        {project.name}
                      </CardTitle>
                    </div>
                  </CardHeader>

                  <CardContent className="space-y-4">
                    <div className="grid grid-cols-2 gap-2 p-3 bg-slate-50 border border-slate-200 rounded-lg text-xs font-mono">
                      <div>
                        <span className="text-slate-400 block text-[9px]">SOURCE</span>
                        <span className="text-slate-800 uppercase font-bold">{project.source_type}</span>
                      </div>
                      <div>
                        <span className="text-slate-400 block text-[9px]">CLIPS GENERATED</span>
                        <span className="text-indigo-600 font-bold">{project.clips?.length || 0} Clips</span>
                      </div>
                    </div>

                    {/* Progress indicator for active project */}
                    {(project.status === "processing" || project.status === "pending") && (() => {
                      const queueItem = project.queue_items?.length
                        ? [...project.queue_items].sort((a: any, b: any) => b.id - a.id)[0]
                        : null;
                      const progressVal = queueItem ? queueItem.progress : 0;
                      return (
                        <div className="space-y-1.5 pt-1">
                          <ProgressBar value={progressVal} showLabel={false} />
                          <span className="text-[10px] font-mono text-slate-500 block truncate">
                            {queueItem?.current_step || "Queued..."}
                          </span>
                        </div>
                      );
                    })()}

                    {project.clips && project.clips.length > 0 && (
                      <div className="space-y-1.5">
                        <span className="text-[10px] font-mono text-slate-400 uppercase">Top Clip Headline</span>
                        <p className="text-xs text-slate-700 line-clamp-1 italic font-medium">
                          "{project.clips[0].title || "Untitled Clip"}"
                        </p>
                      </div>
                    )}
                  </CardContent>

                  <CardFooter className="gap-2">
                    <Link href={`/projects/${project.id}`} className="w-full">
                      <Button variant="secondary" size="sm" className="w-full" rightIcon={<ArrowRight className="w-3.5 h-3.5" />}>
                        Open Studio Workbench
                      </Button>
                    </Link>

                    <Button
                      variant="ghost"
                      size="sm"
                      onClick={() => deleteProject(project.id)}
                      className="hover:text-rose-600 hover:bg-rose-50 px-2"
                    >
                      <Trash2 className="w-4 h-4" />
                    </Button>
                  </CardFooter>
                </Card>
              </motion.div>
            ))}
          </div>
        )}
      </div>
    </motion.div>
  );
}
