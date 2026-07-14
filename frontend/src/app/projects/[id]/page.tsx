"use client";

import { useState, useEffect } from "react";
import Link from "next/link";
import { useParams } from "next/navigation";

const API_BASE = "http://localhost:8000/api";

interface Clip {
  id: number;
  project_id: number;
  start_time: number;
  end_time: number;
  duration: number;
  hook_score: number;
  virality_score: number;
  retention_score: number;
  emotion_score: number;
  title: string;
  tiktok_caption: string;
  instagram_caption: string;
  youtube_shorts_title: string;
  hashtags: string;
  status: string;
  video_path: string | null;
  thumbnail_path: string | null;
  caption_style: string;
  warnings: string | null;
  subtitle_modifications: string | null;
  music_path: string | null;
  is_silence_removed: boolean;
  is_audio_normalized: boolean;
  is_voice_enhanced: boolean;
}

interface Project {
  id: number;
  name: string;
  source_type: string;
  source_path_or_url: string;
  original_video_path: string | null;
  audio_path: string | null;
  transcript_json_path: string | null;
  status: string;
  created_at: string;
  campaign_id: number | null;
  clips: Clip[];
}

export default function ProjectWorkspace() {
  const params = useParams();
  const projectId = params.id;

  const [project, setProject] = useState<Project | null>(null);
  const [selectedClip, setSelectedClip] = useState<Clip | null>(null);
  
  // Editor states (for selected clip)
  const [editorTitle, setEditorTitle] = useState("");
  const [editorTiktok, setEditorTiktok] = useState("");
  const [editorInsta, setEditorInsta] = useState("");
  const [editorShorts, setEditorShorts] = useState("");
  const [editorTags, setEditorTags] = useState("");
  const [editorStart, setEditorStart] = useState(0);
  const [editorEnd, setEditorEnd] = useState(0);
  const [editorStyle, setEditorStyle] = useState("Alex Hormozi");
  const [editorSubtitles, setEditorSubtitles] = useState("");
  
  const [isVocalEnhance, setIsVocalEnhance] = useState(false);
  const [isNormalize, setIsNormalize] = useState(false);
  const [isBypassCopyright, setIsBypassCopyright] = useState(true);
  
  // App UI state
  const [activeTab, setActiveTab] = useState<"clips" | "edit" | "publish">("clips");
  const [renderMessage, setRenderMessage] = useState("");
  const [isLoading, setIsLoading] = useState(true);

  // Social automation states
  const [channels, setChannels] = useState<any[]>([]);
  const [selectedChannelId, setSelectedChannelId] = useState("");
  const [publishMode, setPublishMode] = useState<"immediate" | "scheduled">("immediate");
  const [scheduledTime, setScheduledTime] = useState("");
  const [publishJobs, setPublishJobs] = useState<any[]>([]);
  const [publishMessage, setPublishMessage] = useState("");

  const loadPublishChannels = async () => {
    try {
      const res = await fetch(`${API_BASE}/channels`);
      if (res.ok) {
        const data = await res.json();
        setChannels(data);
        if (data.length > 0) {
          setSelectedChannelId(data[0].id.toString());
        }
      }
    } catch (e) {
      console.error(e);
    }
  };

  const loadPublishJobs = async (clipId: number) => {
    try {
      const res = await fetch(`${API_BASE}/clips/${clipId}/publish-jobs`);
      if (res.ok) {
        const data = await res.json();
        setPublishJobs(data);
      }
    } catch (e) {
      console.error(e);
    }
  };

  const loadProjectPublishJobs = async () => {
    try {
      const res = await fetch(`${API_BASE}/projects/${projectId}/publish-jobs`);
      if (res.ok) {
        const data = await res.json();
        setPublishJobs(data);
      }
    } catch (e) {
      console.error(e);
    }
  };

  const handleQueueJob = async () => {
    if (!selectedClip || !selectedChannelId) return;
    setPublishMessage("Adding to queue...");
    try {
      const res = await fetch(`${API_BASE}/publish-jobs`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          clip_id: selectedClip.id,
          channel_id: parseInt(selectedChannelId),
          status: publishMode === "scheduled" ? "scheduled" : "queued",
          scheduled_time: publishMode === "scheduled" && scheduledTime ? new Date(scheduledTime).toISOString() : null
        })
      });
      if (res.ok) {
        setPublishMessage("Successfully queued job!");
        loadPublishJobs(selectedClip.id);
      } else {
        const err = await res.json();
        setPublishMessage(`Error: ${err.detail || "Failed to queue job"}`);
      }
    } catch (e) {
      setPublishMessage("Failed to connect to API.");
    }
  };

  const handleCancelJob = async (jobId: number) => {
    try {
      const res = await fetch(`${API_BASE}/publish-jobs/${jobId}`, { method: "DELETE" });
      if (res.ok && selectedClip) {
        loadPublishJobs(selectedClip.id);
      }
    } catch (e) {
      console.error(e);
    }
  };

  const fetchProjectDetails = async () => {
    try {
      const res = await fetch(`${API_BASE}/projects/${projectId}`);
      if (res.ok) {
        const data: Project = await res.json();
        setProject(data);
        
        // Auto select first clip if none is selected
        if (data.clips.length > 0) {
          if (!selectedClip) {
            selectClip(data.clips[0]);
          } else {
            // Update selected clip with fresh DB data (status, paths, warnings)
            const updated = data.clips.find((c) => c.id === selectedClip.id);
            if (updated) {
              setSelectedClip(updated);
            }
          }
        }
      }
    } catch (err) {
      console.error(err);
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    fetchProjectDetails();
    loadPublishChannels();
    
    // Poll project details for rendering statuses
    const interval = setInterval(() => {
      fetchProjectDetails();
      if (activeTab === "publish") {
        loadProjectPublishJobs();
      } else if (selectedClip) {
        loadPublishJobs(selectedClip.id);
      }
    }, 2000);
    return () => clearInterval(interval);
  }, [projectId, selectedClip?.id]);

  const selectClip = (clip: Clip) => {
    setSelectedClip(clip);
    setEditorTitle(clip.title || "");
    setEditorTiktok(clip.tiktok_caption || "");
    setEditorInsta(clip.instagram_caption || "");
    setEditorShorts(clip.youtube_shorts_title || "");
    setEditorTags(clip.hashtags || "");
    setEditorStart(Number(clip.start_time.toFixed(2)));
    setEditorEnd(Number(clip.end_time.toFixed(2)));
    setEditorStyle(clip.caption_style || "Alex Hormozi");
    setIsVocalEnhance(clip.is_voice_enhanced);
    setIsNormalize(clip.is_audio_normalized);
    setIsBypassCopyright(clip.is_copyright_bypass || false);
    
    // Populate raw subtitle modifications if available
    setEditorSubtitles(clip.subtitle_modifications || "Original (Auto-sync active)");
    
    // Fetch social publish jobs for this clip
    loadPublishJobs(clip.id);
  };

  // Convert absolute path to localhost static server url
  const getMediaUrl = (absolutePath: string | null) => {
    if (!absolutePath) return "";
    const parts = absolutePath.split("/");
    if (parts.length >= 3) {
      const filename = parts.pop();
      const folder = parts.pop();
      const projDir = parts.pop();
      return `http://localhost:8000/media/${projDir}/${folder}/${filename}`;
    }
    return absolutePath;
  };

  const handleUpdateMetadata = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedClip) return;

    try {
      const res = await fetch(`${API_BASE}/clips/${selectedClip.id}`, {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          title: editorTitle,
          tiktok_caption: editorTiktok,
          instagram_caption: editorInsta,
          youtube_shorts_title: editorShorts,
          hashtags: editorTags,
          caption_style: editorStyle,
          start_time: Number(editorStart),
          end_time: Number(editorEnd),
          is_voice_enhanced: isVocalEnhance,
          is_audio_normalized: isNormalize,
          is_copyright_bypass: isBypassCopyright
        })
      });

      if (res.ok) {
        setRenderMessage("Clip metadata updated in database!");
        setTimeout(() => setRenderMessage(""), 3000);
        fetchProjectDetails();
      }
    } catch (err) {
      console.error(err);
      setRenderMessage("Error updating metadata");
    }
  };

  const handleTriggerRender = async () => {
    if (!selectedClip) return;

    setRenderMessage("Initializing background render...");
    try {
      // First save changes to DB
      await fetch(`${API_BASE}/clips/${selectedClip.id}`, {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          title: editorTitle,
          tiktok_caption: editorTiktok,
          instagram_caption: editorInsta,
          youtube_shorts_title: editorShorts,
          hashtags: editorTags,
          caption_style: editorStyle,
          start_time: Number(editorStart),
          end_time: Number(editorEnd),
          is_voice_enhanced: isVocalEnhance,
          is_audio_normalized: isNormalize,
          is_copyright_bypass: isBypassCopyright
        })
      });

      // Call render endpoint
      const res = await fetch(`${API_BASE}/clips/${selectedClip.id}/render`, {
        method: "POST"
      });

      if (res.ok) {
        setRenderMessage("Render started! Rendering in background...");
        setTimeout(() => setRenderMessage(""), 4000);
        fetchProjectDetails();
      }
    } catch (err) {
      console.error(err);
      setRenderMessage("Failed to queue render job.");
    }
  };

  if (isLoading) {
    return (
      <div className="flex-1 flex items-center justify-center text-sm font-mono text-muted-foreground">
        Analyzing project data and timelines...
      </div>
    );
  }

  if (!project) {
    return (
      <div className="flex-1 flex flex-col items-center justify-center space-y-4">
        <p className="text-sm text-muted-foreground">Project not found or was deleted.</p>
        <Link href="/" className="px-4 py-2 bg-muted rounded-lg text-xs font-semibold text-white">
          Back to Dashboard
        </Link>
      </div>
    );
  }

  return (
    <div className="flex-1 overflow-y-auto p-8 space-y-8 w-full max-w-7xl mx-auto">
      {/* Top Navigation */}
      <div className="flex justify-between items-center border-b border-border pb-4">
        <div>
          <div className="flex items-center gap-3">
            <h2 className="text-xl font-bold text-white">{project.name}</h2>
            <span
              className={`text-[9px] font-mono font-bold px-2 py-0.5 rounded uppercase ${
                project.status === "completed"
                  ? "bg-emerald-500/15 text-emerald-400"
                  : project.status === "failed"
                  ? "bg-rose-500/15 text-rose-400"
                  : "bg-amber-500/15 text-amber-400 animate-pulse"
              }`}
            >
              {project.status}
            </span>
          </div>
          <p className="text-[10px] text-muted-foreground font-mono mt-0.5 truncate max-w-md">
            Source: {project.source_path_or_url}
          </p>
        </div>

        <Link
          href="/"
          className="px-4 py-2 bg-muted hover:bg-muted/75 border border-border text-xs font-semibold rounded-lg text-white transition-colors"
        >
          ← Dashboard
        </Link>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
        {/* Left Column (Col-span 1) - Preview & Editor Parameters */}
        <div className="space-y-6">
          {/* Mock Mobile 9:16 Video Player Container */}
          <div className="bg-card border border-card-border rounded-xl p-4 flex flex-col items-center">
            <h3 className="text-xs font-bold text-white font-mono uppercase tracking-wider mb-3 w-full text-left">
              Clip Render Preview
            </h3>

            {selectedClip ? (
              <div className="relative aspect-[9/16] w-full max-w-[280px] bg-black rounded-lg overflow-hidden border border-border flex items-center justify-center shadow-lg group">
                {selectedClip.status === "completed" && selectedClip.video_path ? (
                  <video
                    src={getMediaUrl(selectedClip.video_path)}
                    controls
                    className="w-full h-full object-cover"
                    poster={getMediaUrl(selectedClip.thumbnail_path)}
                  />
                ) : selectedClip.status === "rendering" ? (
                  <div className="text-center p-4 space-y-3">
                    <svg className="animate-spin h-8 w-8 text-accent mx-auto" fill="none" viewBox="0 0 24 24">
                      <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"></circle>
                      <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
                    </svg>
                    <p className="text-[11px] font-mono text-accent animate-pulse uppercase tracking-wider">
                      Rendering Clip...
                    </p>
                  </div>
                ) : (
                  <div className="text-center p-4 text-muted-foreground text-xs font-mono">
                    Clip waiting for render...
                  </div>
                )}
              </div>
            ) : (
              <div className="aspect-[9/16] w-full max-w-[280px] bg-black/40 border border-dashed border-border rounded-lg flex items-center justify-center text-xs font-mono text-muted-foreground">
                No clip selected
              </div>
            )}

            {selectedClip && selectedClip.status === "completed" && selectedClip.video_path && (
              <a
                href={getMediaUrl(selectedClip.video_path)}
                download
                className="w-full py-2.5 mt-4 bg-emerald-600 hover:bg-emerald-500 rounded-lg text-xs font-bold uppercase tracking-wider text-white text-center flex items-center justify-center gap-1.5 active:scale-95 transition-all shadow-md shadow-emerald-500/10"
              >
                <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth="2">
                  <path strokeLinecap="round" strokeLinejoin="round" d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-4l-4 4m0 0l-4-4m4 4V4" />
                </svg>
                Download Clip MP4
              </a>
            )}
          </div>

          {/* Timeline & Render Actions Card */}
          {selectedClip && (
            <div className="bg-card border border-card-border rounded-xl p-6 space-y-4">
              <h3 className="text-xs font-bold text-white font-mono uppercase tracking-wider border-b border-border pb-2">
                Timeline & Trim Editor
              </h3>
              
              <div className="grid grid-cols-2 gap-4">
                <div className="space-y-1">
                  <label className="text-[10px] text-muted-foreground font-mono">START TIME (SEC)</label>
                  <input
                    type="number"
                    step="0.01"
                    value={editorStart}
                    onChange={(e) => setEditorStart(Number(e.target.value))}
                    className="w-full bg-input border border-border rounded px-3 py-1.5 text-xs text-white font-mono"
                  />
                </div>
                <div className="space-y-1">
                  <label className="text-[10px] text-muted-foreground font-mono">END TIME (SEC)</label>
                  <input
                    type="number"
                    step="0.01"
                    value={editorEnd}
                    onChange={(e) => setEditorEnd(Number(e.target.value))}
                    className="w-full bg-input border border-border rounded px-3 py-1.5 text-xs text-white font-mono"
                  />
                </div>
              </div>

              <div className="space-y-1.5">
                <label className="text-[10px] text-muted-foreground font-mono">CAPTION STYLE STYLE</label>
                <select
                  value={editorStyle}
                  onChange={(e) => setEditorStyle(e.target.value)}
                  className="w-full bg-input border border-border rounded px-3 py-1.5 text-xs text-white"
                >
                  <option value="Alex Hormozi">Alex Hormozi (Bold, Yellow/Green, Emojis)</option>
                  <option value="Mr Beast">Mr Beast (Big font, border, Green glow)</option>
                  <option value="Minimal">Minimal (Clean bottom captions, Inter)</option>
                  <option value="Podcast">Podcast (Clean block text, active word highlight)</option>
                </select>
              </div>

              {/* Audio Settings */}
              <div className="space-y-2 pt-2 border-t border-border">
                <h4 className="text-[10px] font-bold text-white font-mono uppercase">Audio Processing</h4>
                <div className="flex flex-col gap-2">
                  <label className="flex items-center gap-2 text-xs text-muted-foreground cursor-pointer">
                    <input
                      type="checkbox"
                      checked={isVocalEnhance}
                      onChange={(e) => setIsVocalEnhance(e.target.checked)}
                      className="rounded bg-input border-border text-accent focus:ring-accent"
                    />
                    Enhance Vocal EQ (Clear voice)
                  </label>
                  <label className="flex items-center gap-2 text-xs text-muted-foreground cursor-pointer">
                    <input
                      type="checkbox"
                      checked={isNormalize}
                      onChange={(e) => setIsNormalize(e.target.checked)}
                      className="rounded bg-input border-border text-accent focus:ring-accent"
                    />
                    Normalize Volume (Compress spikes)
                  </label>
                  <label className="flex items-center gap-2 text-xs text-muted-foreground cursor-pointer">
                    <input
                      type="checkbox"
                      checked={isBypassCopyright}
                      onChange={(e) => setIsBypassCopyright(e.target.checked)}
                      className="rounded bg-input border-border text-accent focus:ring-accent"
                    />
                    Audio Signature Modulation (Slight Pitch Shift)
                  </label>
                </div>
              </div>

              {/* Save & Render Trigger */}
              <div className="pt-2">
                <button
                  onClick={handleTriggerRender}
                  disabled={selectedClip.status === "rendering"}
                  className="w-full py-2.5 bg-gradient-to-r from-accent to-accent-blue rounded-lg text-xs font-bold uppercase tracking-wider text-white hover:opacity-90 active:scale-95 transition-all disabled:opacity-50"
                >
                  {selectedClip.status === "rendering" ? "Rendering in progress..." : "Save and Regenerate Clip"}
                </button>
                {renderMessage && (
                  <p className="mt-2 text-[10px] text-center font-mono text-accent animate-pulse">
                    {renderMessage}
                  </p>
                )}
              </div>
            </div>
          )}
        </div>

        {/* Right Column (Col-span 2) - Clips Grid and Edit Fields */}
        <div className="lg:col-span-2 space-y-6">
          {/* Warnings Banner if selected clip violates rules */}
          {selectedClip && selectedClip.warnings && (
            <div className="bg-rose-500/10 border border-rose-500/20 rounded-xl p-4">
              <h4 className="text-xs font-bold text-rose-400 font-mono uppercase flex items-center gap-1.5 mb-1.5">
                <svg className="w-4 h-4 shrink-0" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth="2.5">
                  <path strokeLinecap="round" strokeLinejoin="round" d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
                </svg>
                Campaign Compliance Violation Warnings
              </h4>
              <ul className="list-disc pl-4 text-xs text-rose-300 space-y-1">
                {selectedClip.warnings.split("\n").map((w, idx) => (
                  <li key={idx} className="leading-relaxed">{w}</li>
                ))}
              </ul>
            </div>
          )}

          {/* Tabs */}
          <div className="flex border-b border-border bg-card/50 p-1 rounded-lg">
            <button
              onClick={() => setActiveTab("clips")}
              className={`flex-1 py-2 text-xs font-semibold rounded-md transition-all ${
                activeTab === "clips" ? "bg-card text-white shadow-sm border border-border" : "text-muted-foreground hover:text-white"
              }`}
            >
              All Generated Clips ({project.clips.length})
            </button>
            <button
              onClick={() => setActiveTab("edit")}
              disabled={!selectedClip}
              className={`flex-1 py-2 text-xs font-semibold rounded-md transition-all disabled:opacity-30 ${
                activeTab === "edit" ? "bg-card text-white shadow-sm border border-border" : "text-muted-foreground hover:text-white"
              }`}
            >
              Clip AI Scores & Metadata Editor
            </button>
            <button
              onClick={() => {
                setActiveTab("publish");
                loadProjectPublishJobs();
              }}
              disabled={project.clips.length === 0}
              className={`flex-1 py-2 text-xs font-semibold rounded-md transition-all disabled:opacity-30 ${
                activeTab === "publish" ? "bg-card text-white shadow-sm border border-border" : "text-muted-foreground hover:text-white"
              }`}
            >
              Approve & Publish Queue
            </button>
          </div>

          {/* Tab Contents */}
          {activeTab === "clips" ? (
            <div className="space-y-4">
              {project.clips.length === 0 ? (
                <div className="bg-card border border-card-border rounded-xl p-12 text-center text-muted-foreground">
                  <p className="text-xs">No clips available. Trigger AI clip generation from Dashboard.</p>
                </div>
              ) : (
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  {project.clips.map((clip) => (
                    <div
                      key={clip.id}
                      onClick={() => selectClip(clip)}
                      className={`p-4 rounded-xl border cursor-pointer transition-all flex gap-4 ${
                        selectedClip?.id === clip.id
                          ? "border-accent bg-accent/5 glow-purple"
                          : "border-card-border bg-card hover:bg-muted/50 hover:border-border"
                      }`}
                    >
                      {/* Thumbnail frame mock */}
                      <div className="w-20 aspect-[9/16] bg-black border border-border rounded overflow-hidden shrink-0 flex items-center justify-center relative">
                        {clip.thumbnail_path ? (
                          <img
                            src={getMediaUrl(clip.thumbnail_path)}
                            alt="thumb"
                            className="w-full h-full object-cover"
                          />
                        ) : (
                          <span className="text-[9px] font-mono text-muted-foreground">NO IMAGE</span>
                        )}
                        <span className="absolute bottom-1 right-1 px-1 bg-black/85 rounded text-[8px] font-mono text-white">
                          {clip.duration.toFixed(0)}s
                        </span>
                      </div>

                      {/* Info and Scores */}
                      <div className="flex-1 min-w-0 flex flex-col justify-between">
                        <div>
                          <h4 className="font-bold text-xs text-white truncate hover:text-accent transition-colors">
                            {clip.title || `Clip #${clip.id}`}
                          </h4>
                          <span className="text-[10px] text-muted-foreground font-mono">
                            Time: {clip.start_time.toFixed(1)}s - {clip.end_time.toFixed(1)}s
                          </span>
                        </div>

                        {/* Hook & Virality Scores */}
                        <div className="flex gap-4 border-t border-border/50 pt-2 mt-2">
                          <div className="text-center">
                            <div className="text-[10px] font-bold text-accent font-mono">{clip.hook_score}%</div>
                            <div className="text-[8px] text-muted-foreground font-mono uppercase">Hook</div>
                          </div>
                          <div className="text-center">
                            <div className="text-[10px] font-bold text-accent-blue font-mono">{clip.virality_score}%</div>
                            <div className="text-[8px] text-muted-foreground font-mono uppercase">Virality</div>
                          </div>
                          <div className="text-center">
                            <div className="text-[10px] font-bold text-white font-mono">{clip.retention_score}%</div>
                            <div className="text-[8px] text-muted-foreground font-mono uppercase">Retention</div>
                          </div>
                        </div>

                        {/* Warning tag */}
                        {clip.warnings && (
                          <div className="mt-1.5 text-[8px] font-bold font-mono text-rose-400 bg-rose-500/10 border border-rose-500/20 px-1 py-0.5 rounded w-fit uppercase">
                            Warning: Violation
                          </div>
                        )}
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          ) : (
            selectedClip && (
              <div className="bg-card border border-card-border rounded-xl p-6 space-y-6">
                {/* AI Scores Summary Row */}
                <div className="grid grid-cols-4 gap-4 text-center border-b border-border pb-6">
                  <div>
                    <span className="block text-2xl font-black text-accent">{selectedClip.hook_score}</span>
                    <span className="text-[9px] font-mono text-muted-foreground uppercase">Hook Score</span>
                  </div>
                  <div>
                    <span className="block text-2xl font-black text-accent-blue">{selectedClip.virality_score}</span>
                    <span className="text-[9px] font-mono text-muted-foreground uppercase">Virality Score</span>
                  </div>
                  <div>
                    <span className="block text-2xl font-black text-white">{selectedClip.retention_score}</span>
                    <span className="text-[9px] font-mono text-muted-foreground uppercase">Retention Score</span>
                  </div>
                  <div>
                    <span className="block text-2xl font-black text-white">{selectedClip.emotion_score}</span>
                    <span className="text-[9px] font-mono text-muted-foreground uppercase">Emotion Score</span>
                  </div>
                </div>

                {/* Edit Form */}
                <form onSubmit={handleUpdateMetadata} className="space-y-4">
                  <div className="space-y-1.5">
                    <label className="text-xs text-muted-foreground font-medium">CLIP TITLE</label>
                    <input
                      type="text"
                      value={editorTitle}
                      onChange={(e) => setEditorTitle(e.target.value)}
                      className="w-full bg-input border border-border rounded-lg px-4 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-ring text-white"
                    />
                  </div>

                  <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                    <div className="space-y-1.5">
                      <label className="text-xs text-muted-foreground font-medium">YOUTUBE SHORTS TITLE</label>
                      <input
                        type="text"
                        value={editorShorts}
                        onChange={(e) => setEditorShorts(e.target.value)}
                        className="w-full bg-input border border-border rounded-lg px-4 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-ring text-white"
                      />
                    </div>
                    <div className="space-y-1.5">
                      <label className="text-xs text-muted-foreground font-medium">HASHTAGS</label>
                      <input
                        type="text"
                        value={editorTags}
                        onChange={(e) => setEditorTags(e.target.value)}
                        className="w-full bg-input border border-border rounded-lg px-4 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-ring text-white"
                      />
                    </div>
                  </div>

                  <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                    <div className="space-y-1.5">
                      <label className="text-xs text-muted-foreground font-medium">TIKTOK CAPTION</label>
                      <textarea
                        rows={3}
                        value={editorTiktok}
                        onChange={(e) => setEditorTiktok(e.target.value)}
                        className="w-full bg-input border border-border rounded-lg p-3 text-sm focus:outline-none focus:ring-2 focus:ring-ring text-white resize-none"
                      />
                    </div>
                    <div className="space-y-1.5">
                      <label className="text-xs text-muted-foreground font-medium">INSTAGRAM REELS CAPTION</label>
                      <textarea
                        rows={3}
                        value={editorInsta}
                        onChange={(e) => setEditorInsta(e.target.value)}
                        className="w-full bg-input border border-border rounded-lg p-3 text-sm focus:outline-none focus:ring-2 focus:ring-ring text-white resize-none"
                      />
                    </div>
                  </div>

                  {/* Subtitle JSON word list editor */}
                  <div className="space-y-1.5">
                    <div className="flex justify-between items-center">
                      <label className="text-xs text-muted-foreground font-medium">SUBTITLE WORD SYNCHRONIZATION</label>
                      <span className="text-[9px] font-mono text-muted-foreground">READ-ONLY SYNC FILE</span>
                    </div>
                    <textarea
                      readOnly
                      rows={4}
                      value={editorSubtitles}
                      className="w-full bg-black/40 border border-border rounded-lg p-3 text-[11px] font-mono text-muted-foreground focus:outline-none resize-none"
                    />
                  </div>

                  <div className="flex justify-between items-center pt-2">
                    <span className="text-xs text-emerald-400 font-mono font-semibold">{renderMessage}</span>
                    <button
                      type="submit"
                      className="px-5 py-2 bg-muted hover:bg-muted/75 border border-border rounded-lg text-xs font-bold uppercase tracking-wider text-white shadow-md active:scale-95 transition-all"
                    >
                      Update Database Record
                    </button>
                  </div>
                </form>
              </div>
            )
          )}

          {/* Tab 3: Approve & Publish queue content */}
          {activeTab === "publish" && (
            <div className="space-y-6">
              {/* Job Scheduler Form */}
              {selectedClip && selectedClip.status === "completed" ? (
                <div className="bg-card border border-card-border rounded-xl p-6 space-y-6">
                  <h3 className="text-sm font-bold text-white uppercase tracking-wider font-mono border-b border-border pb-2">
                    Approve & Schedule Clip Posting (Selected: {selectedClip.title})
                  </h3>

                  <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
                    {/* Select Channel */}
                    <div className="space-y-1.5">
                      <label className="text-xs text-muted-foreground font-medium">SELECT CHANNEL</label>
                      {channels.length === 0 ? (
                        <p className="text-xs text-red-400 mt-2">No accounts connected. Connect in Settings.</p>
                      ) : (
                        <select
                          value={selectedChannelId}
                          onChange={(e) => setSelectedChannelId(e.target.value)}
                          className="w-full bg-input border border-border rounded-lg px-4 py-2.5 text-sm text-white"
                        >
                          {channels.map((chan) => (
                            <option key={chan.id} value={chan.id}>
                              {chan.name} ({chan.platform})
                            </option>
                          ))}
                        </select>
                      )}
                    </div>

                    {/* Select Publish Mode */}
                    <div className="space-y-1.5">
                      <label className="text-xs text-muted-foreground font-medium">PUBLISH TIME</label>
                      <select
                        value={publishMode}
                        onChange={(e) => setPublishMode(e.target.value as any)}
                        className="w-full bg-input border border-border rounded-lg px-4 py-2.5 text-sm text-white"
                      >
                        <option value="immediate">Publish Immediately</option>
                        <option value="scheduled">Schedule Post</option>
                      </select>
                    </div>

                    {/* Scheduled Time input */}
                    {publishMode === "scheduled" && (
                      <div className="space-y-1.5">
                        <label className="text-xs text-muted-foreground font-medium">CHOOSE DATE & TIME</label>
                        <input
                          type="datetime-local"
                          value={scheduledTime}
                          onChange={(e) => setScheduledTime(e.target.value)}
                          className="w-full bg-input border border-border rounded-lg px-4 py-2.5 text-sm text-white font-mono"
                        />
                      </div>
                    )}
                  </div>

                  <div className="flex justify-between items-center pt-2">
                    <span className="text-xs text-accent font-mono font-semibold">{publishMessage}</span>
                    <button
                      type="button"
                      onClick={handleQueueJob}
                      disabled={channels.length === 0 || (publishMode === "scheduled" && !scheduledTime)}
                      className="px-6 py-2.5 bg-accent hover:opacity-90 disabled:opacity-30 rounded-lg text-xs font-bold uppercase tracking-wider text-white active:scale-95 transition-all shadow-md"
                    >
                      Approve & Queue Post
                    </button>
                  </div>
                </div>
              ) : (
                <div className="bg-card border border-card-border rounded-xl p-6 text-center text-xs font-mono text-muted-foreground">
                  Select a completed clip from the "All Generated Clips" tab if you want to manually schedule/publish individual clips.
                </div>
              )}

              {/* Publish Jobs Queue Status */}
              <div className="bg-card border border-card-border rounded-xl p-6 space-y-4">
                <h3 className="text-sm font-bold text-white uppercase tracking-wider font-mono border-b border-border pb-2">
                  Publication Queue Status
                </h3>

                {publishJobs.length === 0 ? (
                  <p className="text-xs text-muted-foreground font-mono">No active publish jobs for this project.</p>
                ) : (
                  <div className="space-y-3">
                    {publishJobs.map((job) => {
                      const channel = channels.find((c) => c.id === job.channel_id) || { name: "Channel", platform: "" };
                      const clip = project.clips.find((c) => c.id === job.clip_id);
                      return (
                        <div key={job.id} className="p-4 bg-input border border-border rounded-lg flex flex-col md:flex-row md:items-center md:justify-between gap-4">
                          <div className="space-y-1 text-left">
                            <div className="flex items-center gap-2">
                              <span className="text-[10px] font-bold text-accent uppercase tracking-wider font-mono px-2 py-0.5 bg-accent/15 rounded-md">
                                {channel.platform}
                              </span>
                              <span className="text-sm font-semibold text-white">{channel.name}</span>
                              {clip && (
                                <span className="text-xs text-muted-foreground truncate max-w-[250px]">
                                  • Clip: {clip.title}
                                </span>
                              )}
                            </div>
                            
                            <div className="text-[11px] text-muted-foreground font-mono">
                              Status: <span className={`font-bold capitalize ${
                                job.status === "published" ? "text-emerald-400" :
                                job.status === "failed" ? "text-red-400" :
                                job.status === "publishing" ? "text-amber-400" : "text-blue-400"
                              }`}>{job.status}</span>
                              {job.retry_count > 0 && ` (Retries: ${job.retry_count})`}
                            </div>
                            
                            {job.scheduled_time && job.status === "scheduled" && (
                              <div className="text-[10px] text-muted-foreground font-mono">
                                Scheduled for: {new Date(job.scheduled_time).toLocaleString()}
                              </div>
                            )}

                            {job.error_message && (
                              <p className="text-[10px] text-red-400 font-mono mt-1 max-w-xl break-words">
                                {job.error_message}
                              </p>
                            )}

                            {job.platform_post_url && (
                              <a
                                href={job.platform_post_url}
                                target="_blank"
                                rel="noreferrer"
                                className="inline-flex items-center gap-1 text-[11px] text-emerald-400 hover:underline font-semibold mt-1"
                              >
                                View Post on Platform →
                              </a>
                            )}
                          </div>

                          {job.status === "published" ? (
                            <div className="flex gap-4 border-l border-border pl-4 md:border-l-0 md:pl-0 font-mono">
                              <div className="text-center">
                                <span className="block text-xs font-bold text-white">{job.views}</span>
                                <span className="text-[8px] text-muted-foreground uppercase">Views</span>
                              </div>
                              <div className="text-center">
                                <span className="block text-xs font-bold text-white">{job.likes}</span>
                                <span className="text-[8px] text-muted-foreground uppercase">Likes</span>
                              </div>
                              <div className="text-center">
                                <span className="block text-xs font-bold text-white">{job.comments}</span>
                                <span className="text-[8px] text-muted-foreground uppercase">Comments</span>
                              </div>
                            </div>
                          ) : (
                            <button
                              type="button"
                              onClick={() => handleCancelJob(job.id)}
                              className="text-xs text-red-400 hover:text-red-300 font-semibold px-3 py-1.5 bg-red-500/10 hover:bg-red-500/20 border border-red-500/25 rounded-lg w-fit"
                            >
                              Cancel Job
                            </button>
                          )}
                        </div>
                      );
                    })}
                  </div>
                )}
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
