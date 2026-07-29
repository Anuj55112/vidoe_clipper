"use client";

import { useState, useEffect, useRef, use } from "react";
import Link from "next/link";
import { motion, AnimatePresence } from "framer-motion";
import {
  Play,
  Sparkles,
  Type,
  Sliders,
  Send,
  ArrowLeft,
  CheckCircle2,
  AlertTriangle,
  RefreshCw,
  Copy,
  Clock,
  Video,
  Volume2,
  ShieldCheck,
  Zap,
  AlertCircle,
} from "lucide-react";
import { useProject, useChannels, usePublishJobs } from "@/hooks";
import { api } from "@/lib/api";
import { Clip } from "@/types";
import { Card, CardHeader, CardTitle, CardContent, CardDescription } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Input } from "@/components/ui/input";
import { Modal } from "@/components/ui/modal";
import { ProgressBar } from "@/components/ui/progress-bar";

export default function ProjectStudioPage({ params }: { params: Promise<{ id: string }> }) {
  const resolvedParams = use(params);
  const projectId = Number(resolvedParams.id);

  const {
    project,
    isLoading,
    queue,
    updateClip,
    rerenderClip,
    isRerendering,
    generateCopywriter,
    isGeneratingCopy,
  } = useProject(projectId);

  const { channels = [] } = useChannels();
  const { createJob, isPublishingNow } = usePublishJobs();

  // Active Clip State & Ref (prevents background polling closure resets)
  const [selectedClip, setSelectedClip] = useState<Clip | null>(null);
  const selectedClipRef = useRef<Clip | null>(null);

  // Copywriter form states
  const [copyTitle, setCopyTitle] = useState("");
  const [copyCaption, setCopyCaption] = useState("");
  const [copyHashtags, setCopyHashtags] = useState("");

  // Subtitle & Render states
  const [captionStyle, setCaptionStyle] = useState<"Alex Hormozi" | "Mr Beast" | "Minimal" | "Podcast">("Alex Hormozi");
  const [voiceEnhance, setVoiceEnhance] = useState(true);
  const [normalizeAudio, setNormalizeAudio] = useState(true);
  const [bypassCopyright, setBypassCopyright] = useState(true);

  // Inspector Sub-tab: "copywriter" | "subtitles" | "audio" | "publish"
  const [activeTab, setActiveTab] = useState<"copywriter" | "subtitles" | "audio" | "publish">("copywriter");

  // Schedule modal state
  const [isScheduleOpen, setIsScheduleOpen] = useState(false);
  const [selectedChannelId, setSelectedChannelId] = useState<number | undefined>();
  const [scheduledTime, setScheduledTime] = useState("");
  const [statusMsg, setStatusMsg] = useState("");

  // Keep clip selection stable during polling
  useEffect(() => {
    if (project?.clips && project.clips.length > 0) {
      if (!selectedClipRef.current) {
        const first = project.clips[0];
        setSelectedClip(first);
        selectedClipRef.current = first;
      } else {
        const found = project.clips.find((c) => c.id === selectedClipRef.current?.id);
        if (found) {
          setSelectedClip(found);
          selectedClipRef.current = found;
        }
      }
    }
  }, [project?.clips]);

  // Sync copywriter inputs when clip changes
  useEffect(() => {
    if (selectedClip) {
      setCopyTitle(selectedClip.title || selectedClip.youtube_shorts_title || "");
      setCopyCaption(selectedClip.tiktok_caption || selectedClip.instagram_caption || "");
      setCopyHashtags(selectedClip.hashtags || "");
      setCaptionStyle(selectedClip.caption_style || "Alex Hormozi");
      setVoiceEnhance(selectedClip.is_voice_enhanced ?? true);
      setNormalizeAudio(selectedClip.is_audio_normalized ?? true);
      setBypassCopyright(selectedClip.is_copyright_bypass ?? true);
    }
  }, [selectedClip?.id]);

  // Auto-trigger pipeline if pending with no queue items or clips
  useEffect(() => {
    if (project && project.status === "pending" && (!project.clips || project.clips.length === 0) && !queue) {
      console.log(`Auto-triggering generation for project ${projectId}...`);
      api.generateProjectClips(projectId, project.campaign_id)
        .then(() => {
          setStatusMsg("AI processing pipeline initiated!");
        })
        .catch((err) => {
          console.error("Failed to auto-trigger project generation:", err);
        });
    }
  }, [project, queue, projectId]);

  const handleSelectClip = (clip: Clip) => {
    setSelectedClip(clip);
    selectedClipRef.current = clip;
  };

  const handleRunAICopywriter = async () => {
    if (!selectedClip) return;
    try {
      setStatusMsg("AI Copywriter processing transcript...");
      const res = await generateCopywriter(selectedClip.id);
      if (res?.clip) {
        handleSelectClip(res.clip);
        setCopyTitle(res.clip.title || res.clip.youtube_shorts_title || "");
        setCopyCaption(res.clip.tiktok_caption || res.clip.instagram_caption || "");
        setCopyHashtags(res.clip.hashtags || "");
        setStatusMsg("Copywriting generated successfully!");
      }
    } catch (err: any) {
      setStatusMsg(`Copywriter failed: ${err.message}`);
    } finally {
      setTimeout(() => setStatusMsg(""), 4000);
    }
  };

  const handleApplyCopywriter = async () => {
    if (!selectedClip) return;
    try {
      setStatusMsg("Saving copywriter edits to database & scheduled posts...");
      await updateClip({
        clipId: selectedClip.id,
        data: {
          title: copyTitle,
          youtube_shorts_title: copyTitle,
          tiktok_caption: copyCaption,
          instagram_caption: copyCaption,
          hashtags: copyHashtags,
        },
      });
      setStatusMsg("Copywriter changes applied!");
    } catch (err: any) {
      setStatusMsg(`Failed to save: ${err.message}`);
    } finally {
      setTimeout(() => setStatusMsg(""), 4000);
    }
  };

  const handleRerender = async () => {
    if (!selectedClip) return;
    try {
      setStatusMsg("Submitting re-render job with new subtitle & audio filters...");
      await rerenderClip({
        clipId: selectedClip.id,
        req: {
          caption_style: captionStyle,
          voice_enhance: voiceEnhance,
          normalize_audio: normalizeAudio,
          bypass_copyright: bypassCopyright,
        },
      });
      setStatusMsg("Clip rendering complete!");
    } catch (err: any) {
      setStatusMsg(`Render error: ${err.message}`);
    } finally {
      setTimeout(() => setStatusMsg(""), 4000);
    }
  };

  const handleCreatePublishSchedule = async () => {
    if (!selectedClip || !selectedChannelId) return;
    try {
      setStatusMsg("Scheduling social post...");
      await createJob({
        clip_id: selectedClip.id,
        channel_id: selectedChannelId,
        scheduled_time: scheduledTime || null,
      });
      setIsScheduleOpen(false);
      setStatusMsg("Post scheduled successfully!");
    } catch (err: any) {
      setStatusMsg(`Failed to schedule: ${err.message}`);
    } finally {
      setTimeout(() => setStatusMsg(""), 4000);
    }
  };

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

  if (isLoading || !project) {
    return (
      <div className="flex items-center justify-center h-full text-xs font-mono text-white/50">
        Loading studio workbench...
      </div>
    );
  }

  if (project.status === "processing" || project.status === "pending") {
    const progressVal = queue ? queue.progress : 0;
    const currentStep = queue?.current_step || "Queueing project for analysis...";
    
    return (
      <div className="h-screen flex flex-col overflow-hidden bg-slate-50">
        {/* Studio Top Navigation Bar */}
        <div className="h-14 px-6 border-b border-slate-200 bg-white flex items-center justify-between shrink-0">
          <div className="flex items-center gap-4">
            <Link href="/">
              <Button variant="ghost" size="sm" leftIcon={<ArrowLeft className="w-4 h-4" />}>
                Dashboard
              </Button>
            </Link>
            <div className="h-4 w-px bg-slate-200" />
            <div className="flex items-center gap-2">
              <h1 className="text-sm font-bold text-slate-800 tracking-tight">{project.name}</h1>
              <Badge variant="warning" size="sm">
                {project.status}
              </Badge>
            </div>
          </div>
          {statusMsg && <span className="text-xs font-mono text-indigo-600 animate-pulse">{statusMsg}</span>}
        </div>

        {/* Dynamic Loading Panel */}
        <div className="flex-1 flex flex-col items-center justify-center p-6 bg-slate-50">
          <Card className="w-full max-w-xl bg-white border border-slate-200 shadow-xl rounded-2xl overflow-hidden">
            <CardHeader className="text-center pb-2">
              <CardTitle className="flex items-center justify-center gap-2.5 text-slate-800">
                <Clock className="w-5 h-5 text-amber-500 animate-spin" />
                Pipeline Analysis Active
              </CardTitle>
              <CardDescription className="text-slate-500 font-sans">
                We are analyzing transcript speech, tracking faces, and generating custom dynamic subtitles.
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-6 p-6">
              <ProgressBar value={progressVal} showLabel label={currentStep} />

              <div className="space-y-3 pt-4 border-t border-slate-200 text-xs font-mono text-slate-600">
                {/* Step 1: Ingest & Download */}
                <div className={`flex items-center justify-between ${
                  getStepStatus(1, queue) === "processing" ? "font-bold text-amber-600" :
                  getStepStatus(1, queue) === "completed" ? "text-slate-700 font-medium" : "text-slate-400"
                }`}>
                  <span>1. Ingest & Download</span>
                  {getStepStatus(1, queue) === "completed" && <CheckCircle2 className="w-4 h-4 text-emerald-500" />}
                  {getStepStatus(1, queue) === "processing" && <Clock className="w-4 h-4 text-amber-500 animate-spin" />}
                  {getStepStatus(1, queue) === "failed" && <AlertCircle className="w-4 h-4 text-rose-500" />}
                  {getStepStatus(1, queue) === "idle" && <span>--</span>}
                </div>

                {/* Step 2: Whisper Transcription */}
                <div className={`flex items-center justify-between ${
                  getStepStatus(2, queue) === "processing" ? "font-bold text-amber-600" :
                  getStepStatus(2, queue) === "completed" ? "text-slate-700 font-medium" : "text-slate-400"
                }`}>
                  <span>2. Whisper Transcription</span>
                  {getStepStatus(2, queue) === "completed" && <CheckCircle2 className="w-4 h-4 text-emerald-500" />}
                  {getStepStatus(2, queue) === "processing" && <Clock className="w-4 h-4 text-amber-500 animate-spin" />}
                  {getStepStatus(2, queue) === "failed" && <AlertCircle className="w-4 h-4 text-rose-500" />}
                  {getStepStatus(2, queue) === "idle" && <span>--</span>}
                </div>

                {/* Step 3: Audio & Face Tracking */}
                <div className={`flex items-center justify-between ${
                  getStepStatus(3, queue) === "processing" ? "font-bold text-amber-600" :
                  getStepStatus(3, queue) === "completed" ? "text-slate-700 font-medium" : "text-slate-400"
                }`}>
                  <span>3. Audio & Face Tracking</span>
                  {getStepStatus(3, queue) === "completed" && <CheckCircle2 className="w-4 h-4 text-emerald-500" />}
                  {getStepStatus(3, queue) === "processing" && <Clock className="w-4 h-4 text-amber-500 animate-spin" />}
                  {getStepStatus(3, queue) === "failed" && <AlertCircle className="w-4 h-4 text-rose-500" />}
                  {getStepStatus(3, queue) === "idle" && <span>--</span>}
                </div>

                {/* Step 4: 9:16 Render & Export */}
                <div className={`flex items-center justify-between ${
                  getStepStatus(4, queue) === "processing" ? "font-bold text-amber-600" :
                  getStepStatus(4, queue) === "completed" ? "text-slate-700 font-medium" : "text-slate-400"
                }`}>
                  <span>4. 9:16 Render & Export</span>
                  {getStepStatus(4, queue) === "completed" && <CheckCircle2 className="w-4 h-4 text-emerald-500" />}
                  {getStepStatus(4, queue) === "processing" && <Clock className="w-4 h-4 text-amber-500 animate-spin" />}
                  {getStepStatus(4, queue) === "failed" && <AlertCircle className="w-4 h-4 text-rose-500" />}
                  {getStepStatus(4, queue) === "idle" && <span>--</span>}
                </div>
              </div>
            </CardContent>
          </Card>
        </div>
      </div>
    );
  }

  return (
    <motion.div
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
      transition={{ duration: 0.2 }}
      className="h-full flex flex-col overflow-hidden bg-background"
    >
      {/* Studio Top Navigation Bar */}
      <div className="h-14 px-6 border-b border-slate-200 bg-white flex items-center justify-between shrink-0">
        <div className="flex items-center gap-4">
          <Link href="/">
            <Button variant="ghost" size="sm" leftIcon={<ArrowLeft className="w-4 h-4" />}>
              Dashboard
            </Button>
          </Link>
          <div className="h-4 w-px bg-slate-200" />
          <div className="flex items-center gap-2">
            <h1 className="text-sm font-bold text-slate-800 tracking-tight">{project.name}</h1>
            <Badge variant="neutral" size="sm">
              {project.clips?.length || 0} Clips Exported
            </Badge>
          </div>
        </div>

        {statusMsg && <span className="text-xs font-mono text-indigo-600 animate-pulse">{statusMsg}</span>}
      </div>

      {/* Main Studio Workspace Grid */}
      <div className="flex-1 grid grid-cols-1 lg:grid-cols-12 overflow-hidden">
        {/* Left Column: Clips List Selector (3 Cols) */}
        <div className="lg:col-span-3 border-r border-slate-200/80 bg-slate-50 flex flex-col overflow-hidden">
          <div className="p-4 border-b border-slate-200 flex items-center justify-between">
            <span className="text-xs font-mono font-bold uppercase tracking-wider text-slate-600">
              Extracted Viral Clips
            </span>
            <Badge variant="info" size="sm">
              9:16 Verticals
            </Badge>
          </div>

          <div className="flex-1 overflow-y-auto p-3 space-y-2">
            {!project.clips || project.clips.length === 0 ? (
              <div className="p-8 text-center text-xs font-mono text-white/40 space-y-2">
                <Video className="w-8 h-8 mx-auto text-white/20" />
                <p>No clips generated yet.</p>
              </div>
            ) : (
              project.clips.map((clip) => {
                const isSelected = selectedClip?.id === clip.id;
                return (
                  <div
                    key={clip.id}
                    onClick={() => handleSelectClip(clip)}
                    className={`p-3 rounded-xl border text-left cursor-pointer transition-all ${
                      isSelected
                        ? "bg-indigo-50 border-indigo-300 text-indigo-950 shadow-md"
                        : "bg-white border-slate-200 hover:bg-slate-50 text-slate-700"
                    }`}
                  >
                    <div className="flex items-center justify-between mb-1.5">
                      <Badge variant={clip.virality_score >= 80 ? "success" : "warning"} size="sm">
                        SCORE {clip.virality_score}/100
                      </Badge>
                      <span className="text-[10px] font-mono text-slate-400">{clip.duration.toFixed(1)}s</span>
                    </div>

                    <h4 className="text-xs font-semibold line-clamp-2 text-slate-800 leading-snug">
                      {clip.title || `Clip #${clip.id}`}
                    </h4>
                  </div>
                );
              })
            )}
          </div>
        </div>

        {/* Middle Column: Integrated 9:16 Preview Player + Precision Audio Timeline Workspace (4 Cols) */}
        <div className="lg:col-span-4 border-r border-slate-200/80 bg-slate-50 flex flex-col overflow-hidden relative">
          {/* Top segment: Video Player Viewport */}
          <div className="flex-1 flex items-center justify-center p-4 relative">
            {selectedClip && selectedClip.video_path ? (
              <div className="relative aspect-[9/16] h-full max-h-[460px] rounded-2xl overflow-hidden border border-slate-200 bg-black shadow-2xl group transition-all duration-200 hover:border-slate-300">
                <video
                  key={selectedClip.video_path}
                  src={api.getMediaUrl(selectedClip.video_path)}
                  controls={true}
                  className="w-full h-full object-cover"
                />

                {/* Face Tracking Bounding Box Mock Overlay - Fades in on Hover */}
                <div className="absolute inset-0 border-2 border-dashed border-cyan-400/20 pointer-events-none rounded-xl opacity-0 group-hover:opacity-100 transition-opacity duration-300">
                  <div className="absolute top-[20%] left-[35%] w-[30%] h-[25%] border border-cyan-400 bg-cyan-400/5 rounded-full flex flex-col items-center justify-center text-[8px] font-mono text-cyan-300">
                    <span className="w-1 h-1 rounded-full bg-cyan-400 animate-ping mb-0.5" />
                    FACE LOCKED
                  </div>
                </div>

                {/* Top Status HUD overlay */}
                <div className="absolute top-3 left-3 right-3 flex items-center justify-between pointer-events-none">
                  <div className="bg-black/75 backdrop-blur-md px-2.5 py-1 rounded-full border border-white/10 flex items-center gap-1.5 text-[9px] font-mono text-emerald-400">
                    <span className="w-1.5 h-1.5 rounded-full bg-emerald-400 animate-pulse" />
                    YuNet Active
                  </div>
                  <div className="bg-black/75 backdrop-blur-md px-2 py-0.5 rounded-md border border-white/10 text-[8px] font-mono text-white/50">
                    9:16 VERTICAL
                  </div>
                </div>
              </div>
            ) : (
              <div className="aspect-[9/16] h-full max-h-[460px] rounded-2xl border border-dashed border-slate-200 bg-white flex flex-col items-center justify-center p-6 text-center text-slate-400 space-y-2">
                <Video className="w-12 h-12 text-slate-300" />
                <p className="text-xs font-mono">Select a clip to initialize preview</p>
              </div>
            )}
          </div>

          {/* Bottom segment: Precision Audio Waveform Timeline */}
          {selectedClip && (
            <div className="h-32 border-t border-slate-200 bg-white p-4 space-y-2 shrink-0 select-none">
              <div className="flex items-center justify-between text-[10px] font-mono text-slate-500">
                <span className="flex items-center gap-1"><Clock className="w-3.5 h-3.5" /> PRECISION TIMELINE</span>
                <span>{selectedClip.start_time.toFixed(1)}s - {selectedClip.end_time.toFixed(1)}s</span>
              </div>

              {/* Waveform Visualization Grid */}
              <div className="h-12 bg-slate-50 border border-slate-200 rounded-lg relative flex items-center justify-between px-2 overflow-hidden group/timeline">
                {/* Active Trim Zone Background Highlight */}
                <div className="absolute inset-y-0 left-[20%] right-[30%] bg-indigo-500/10 border-x border-indigo-500/50" />

                {/* Animated Waveform Bars */}
                {Array.from({ length: 48 }).map((_, i) => {
                  const isHighlighted = i >= 10 && i <= 33;
                  const height = Math.max(15, Math.sin(i * 0.3) * 35 + 20 + (i % 3) * 8);
                  return (
                    <div
                      key={i}
                      style={{ height: `${height}%` }}
                      className={`w-0.5 rounded-full transition-colors duration-150 ${
                        isHighlighted 
                          ? "bg-indigo-600 group-hover/timeline:bg-indigo-500 shadow-[0_0_8px_rgba(109,40,217,0.2)]" 
                          : "bg-slate-300"
                      }`}
                    />
                  );
                })}

                {/* Draggable Playhead Pin */}
                <div className="absolute left-[45%] inset-y-0 w-px bg-cyan-600 shadow-[0_0_8px_rgba(8,145,178,0.8)] z-10 flex flex-col items-center justify-start">
                  <div className="w-1.5 h-1.5 rounded-full bg-cyan-600 -mt-0.5" />
                </div>
              </div>

              <div className="flex justify-between items-center text-[9px] font-mono text-slate-400">
                <span>0.0s</span>
                <span>PLAYHEAD: {(selectedClip.start_time + selectedClip.duration * 0.45).toFixed(1)}s</span>
                <span>{selectedClip.duration ? `${selectedClip.duration.toFixed(1)}s` : "Rollover"}</span>
              </div>
            </div>
          )}
        </div>

        {/* Right Column: Tabbed Clip Inspector & Controls (5 Cols) */}
        <div className="lg:col-span-5 bg-white flex flex-col overflow-hidden">
          {/* Sub-tab Navigation Strip */}
          <div className="flex border-b border-slate-200 bg-slate-50">
            <button
              onClick={() => setActiveTab("copywriter")}
              className={`flex-1 py-3 text-xs font-mono font-medium transition-all border-b-2 flex items-center justify-center gap-1.5 ${
                activeTab === "copywriter"
                  ? "border-indigo-600 text-indigo-600 bg-indigo-50/50"
                  : "border-transparent text-slate-500 hover:text-slate-800"
              }`}
            >
              <Sparkles className="w-3.5 h-3.5" /> AI Writer
            </button>
            <button
              onClick={() => setActiveTab("subtitles")}
              className={`flex-1 py-3 text-xs font-mono font-medium transition-all border-b-2 flex items-center justify-center gap-1.5 ${
                activeTab === "subtitles"
                  ? "border-indigo-600 text-indigo-600 bg-indigo-50/50"
                  : "border-transparent text-slate-500 hover:text-slate-800"
              }`}
            >
              <Type className="w-3.5 h-3.5" /> Subtitles
            </button>
            <button
              onClick={() => setActiveTab("audio")}
              className={`flex-1 py-3 text-xs font-mono font-medium transition-all border-b-2 flex items-center justify-center gap-1.5 ${
                activeTab === "audio"
                  ? "border-indigo-600 text-indigo-600 bg-indigo-50/50"
                  : "border-transparent text-slate-500 hover:text-slate-800"
              }`}
            >
              <Sliders className="w-3.5 h-3.5" /> Enhancements
            </button>
            <button
              onClick={() => setActiveTab("publish")}
              className={`flex-1 py-3 text-xs font-mono font-medium transition-all border-b-2 flex items-center justify-center gap-1.5 ${
                activeTab === "publish"
                  ? "border-indigo-600 text-indigo-600 bg-indigo-50/50"
                  : "border-transparent text-slate-500 hover:text-slate-800"
              }`}
            >
              <Send className="w-3.5 h-3.5" /> Publish
            </button>
          </div>

          {/* Inspector Content */}
          <div className="flex-1 overflow-y-auto p-6 space-y-6">
            {!selectedClip ? (
              <div className="text-center py-12 text-xs font-mono text-slate-400">Select a clip to edit settings</div>
            ) : (
              <>
                {/* TAB 1: AI Copywriter */}
                {activeTab === "copywriter" && (
                  <div className="space-y-4">
                    <div className="flex items-center justify-between">
                      <h3 className="text-xs font-mono font-bold uppercase tracking-wider text-slate-700">
                        AI Copywriter Generator
                      </h3>
                      <Button
                        variant="secondary"
                        size="sm"
                        isLoading={isGeneratingCopy}
                        onClick={handleRunAICopywriter}
                        leftIcon={<Sparkles className="w-3.5 h-3.5 text-indigo-600" />}
                      >
                        Auto-Generate Text
                      </Button>
                    </div>

                    <Input
                      label="Viral Hook Headline"
                      value={copyTitle}
                      onChange={(e) => setCopyTitle(e.target.value)}
                    />

                    <div className="space-y-1.5">
                      <label className="block text-xs font-mono font-medium uppercase tracking-wider text-slate-500">
                        Social Caption / Description
                      </label>
                      <textarea
                        rows={4}
                        value={copyCaption}
                        onChange={(e) => setCopyCaption(e.target.value)}
                        className="w-full bg-slate-50 text-slate-800 placeholder-slate-400 text-sm rounded-lg border border-slate-200 p-3 focus:outline-none focus:border-indigo-500/50"
                      />
                    </div>

                    <Input
                      label="Targeted Topic Hashtags"
                      value={copyHashtags}
                      onChange={(e) => setCopyHashtags(e.target.value)}
                    />

                    <Button
                      variant="primary"
                      className="w-full"
                      onClick={handleApplyCopywriter}
                      leftIcon={<CheckCircle2 className="w-4 h-4" />}
                    >
                      Apply & Update Post Details
                    </Button>
                  </div>
                )}

                {/* TAB 2: Subtitle Presets */}
                {activeTab === "subtitles" && (
                  <div className="space-y-4">
                    <h3 className="text-xs font-mono font-bold uppercase tracking-wider text-slate-700">
                      Burned Subtitle Presets
                    </h3>

                    <div className="grid grid-cols-2 gap-3">
                      {[
                        { name: "Alex Hormozi", desc: "Impact font, yellow highlight, karaoke timing" },
                        { name: "Mr Beast", desc: "Big green text, dark shadow" },
                        { name: "Minimal", desc: "Clean white bottom text" },
                        { name: "Podcast", desc: "Yellow highlights, grey text" },
                      ].map((preset) => (
                        <button
                          key={preset.name}
                          onClick={() => setCaptionStyle(preset.name as any)}
                          className={`p-3 rounded-xl border text-left transition-all ${
                            captionStyle === preset.name
                              ? "bg-indigo-50 border-indigo-350 text-indigo-950 shadow-sm"
                              : "bg-slate-50 border-slate-200 text-slate-600 hover:text-slate-900 hover:bg-slate-100/50"
                          }`}
                        >
                          <div className="font-bold text-xs text-slate-800">{preset.name}</div>
                          <div className="text-[10px] text-slate-400 mt-1">{preset.desc}</div>
                        </button>
                      ))}
                    </div>

                    <Button
                      variant="primary"
                      className="w-full"
                      isLoading={isRerendering}
                      onClick={handleRerender}
                      leftIcon={<RefreshCw className="w-4 h-4" />}
                    >
                      Re-Render Clip Subtitles
                    </Button>
                  </div>
                )}

                {/* TAB 3: Audio & Copyright Enhancements */}
                {activeTab === "audio" && (
                  <div className="space-y-4">
                    <h3 className="text-xs font-mono font-bold uppercase tracking-wider text-slate-700">
                      Audio Processing & Filters
                    </h3>

                    <div className="space-y-3 p-4 bg-slate-50 border border-slate-200 rounded-xl text-xs font-mono">
                      <label className="flex items-center justify-between cursor-pointer">
                        <span className="text-slate-700 flex items-center gap-2">
                          <Volume2 className="w-4 h-4 text-indigo-600" /> Voice Frequency Equalizer (Highpass 80Hz)
                        </span>
                        <input
                          type="checkbox"
                          checked={voiceEnhance}
                          onChange={(e) => setVoiceEnhance(e.target.checked)}
                          className="accent-indigo-600 rounded"
                        />
                      </label>

                      <label className="flex items-center justify-between cursor-pointer border-t border-slate-200 pt-3">
                        <span className="text-slate-700 flex items-center gap-2">
                          <Zap className="w-4 h-4 text-amber-500" /> Loudness Normalization (-16 LUFS)
                        </span>
                        <input
                          type="checkbox"
                          checked={normalizeAudio}
                          onChange={(e) => setNormalizeAudio(e.target.checked)}
                          className="accent-indigo-600 rounded"
                        />
                      </label>

                      <label className="flex items-center justify-between cursor-pointer border-t border-slate-200 pt-3">
                        <span className="text-slate-700 flex items-center gap-2">
                          <ShieldCheck className="w-4 h-4 text-emerald-600" /> Copyright Fingerprint Bypass (+1.5% Pitch Shift)
                        </span>
                        <input
                          type="checkbox"
                          checked={bypassCopyright}
                          onChange={(e) => setBypassCopyright(e.target.checked)}
                          className="accent-indigo-600 rounded"
                        />
                      </label>
                    </div>

                    <Button
                      variant="primary"
                      className="w-full"
                      isLoading={isRerendering}
                      onClick={handleRerender}
                      leftIcon={<RefreshCw className="w-4 h-4" />}
                    >
                      Apply Audio Filters & Re-Render
                    </Button>
                  </div>
                )}

                {/* TAB 4: Publish & Schedule */}
                {activeTab === "publish" && (
                  <div className="space-y-4">
                    <h3 className="text-xs font-mono font-bold uppercase tracking-wider text-slate-700">
                      Social Upload & Scheduling
                    </h3>

                    <div className="p-4 bg-slate-50 border border-slate-200 rounded-xl space-y-3">
                      <div className="text-xs text-slate-600 font-sans">
                        Schedule this clip for automated publishing to YouTube Shorts or Instagram Reels.
                      </div>

                      <Button
                        variant="primary"
                        className="w-full"
                        onClick={() => setIsScheduleOpen(true)}
                        leftIcon={<Send className="w-4 h-4" />}
                      >
                        Open Social Schedule Picker
                      </Button>
                    </div>
                  </div>
                )}
              </>
            )}
          </div>
        </div>
      </div>

      {/* Schedule Picker Modal */}
      <Modal isOpen={isScheduleOpen} onClose={() => setIsScheduleOpen(false)} title="Schedule Social Post">
        <div className="space-y-4">
          <div className="space-y-1.5">
            <label className="block text-xs font-mono uppercase tracking-wider text-white/60">
              Select Social Account
            </label>
            <select
              value={selectedChannelId || ""}
              onChange={(e) => setSelectedChannelId(Number(e.target.value))}
              className="w-full bg-[#18181b] border border-white/10 text-white rounded-lg p-2.5 text-sm"
            >
              <option value="">Select channel...</option>
              {channels.map((ch) => (
                <option key={ch.id} value={ch.id}>
                  {ch.platform.toUpperCase()} — {ch.name}
                </option>
              ))}
            </select>
          </div>

          <div className="space-y-1.5">
            <label className="block text-xs font-mono uppercase tracking-wider text-white/60">
              Scheduled Date & Time (Local Time)
            </label>
            <input
              type="datetime-local"
              value={scheduledTime}
              onChange={(e) => setScheduledTime(e.target.value)}
              className="w-full bg-[#18181b] border border-white/10 text-white rounded-lg p-2.5 text-sm font-mono"
            />
          </div>

          <Button
            variant="primary"
            className="w-full"
            disabled={!selectedChannelId}
            onClick={handleCreatePublishSchedule}
          >
            Confirm Post Schedule
          </Button>
        </div>
      </Modal>
    </motion.div>
  );
}
