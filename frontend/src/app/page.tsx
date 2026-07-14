"use client";

import { useState, useEffect } from "react";
import Link from "next/link";

const API_BASE = "http://localhost:8000/api";

interface Project {
  id: number;
  name: string;
  source_type: string;
  source_path_or_url: string;
  status: string;
  created_at: string;
  campaign_id?: number;
}

interface Campaign {
  id: number;
  name: string;
}

interface QueueStatus {
  id: number;
  project_id: number;
  status: string;
  progress: number;
  current_step: string;
  error_message?: string;
  updated_at: string;
}

export default function Dashboard() {
  const [activeTab, setActiveTab] = useState<"youtube" | "local">("youtube");
  const [youtubeUrl, setYoutubeUrl] = useState("");
  const [localFile, setLocalFile] = useState<File | null>(null);
  const [projectName, setProjectName] = useState("");
  const [selectedCampaignId, setSelectedCampaignId] = useState<number | "">("");
  
  // App lists
  const [projects, setProjects] = useState<Project[]>([]);
  const [campaigns, setCampaigns] = useState<Campaign[]>([]);
  const [activeQueues, setActiveQueues] = useState<any[]>([]);
  
  // Loading & statuses
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [uploadProgress, setUploadProgress] = useState<number | null>(null);
  const [statusMessage, setStatusMessage] = useState("");
  
  // Fetch initial data
  const fetchData = async () => {
    try {
      const projRes = await fetch(`${API_BASE}/projects`);
      if (projRes.ok) {
        const projData = await projRes.json();
        setProjects(projData);
      }
      
      const campRes = await fetch(`${API_BASE}/campaigns`);
      if (campRes.ok) {
        const campData = await campRes.json();
        setCampaigns(campData);
      }
    } catch (err) {
      console.error("Error fetching data:", err);
    }
  };

  useEffect(() => {
    fetchData();
    // Poll projects and active queue status
    const interval = setInterval(() => {
      fetchData();
      checkActiveQueue();
    }, 2000);
    return () => clearInterval(interval);
  }, []);

  // Check if any project is currently processing and fetch its queue progress
  const checkActiveQueue = async () => {
    try {
      const response = await fetch(`${API_BASE}/projects`);
      if (response.ok) {
        const data = await response.json();
        const actives = data.filter((p: Project) => p.status === "processing" || p.status === "pending");
        
        if (actives.length > 0) {
          const fetchedQueues = [];
          for (const active of actives) {
            const queueRes = await fetch(`${API_BASE}/projects/${active.id}/queue`);
            if (queueRes.ok) {
              const queueData = await queueRes.json();
              fetchedQueues.push(queueData);
            }
          }
          setActiveQueues(fetchedQueues);
          return;
        }
      }
      setActiveQueues([]);
    } catch (err) {
      console.error("Error checking queue:", err);
    }
  };

  const handleYoutubeSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!youtubeUrl.trim()) return;
    
    setIsSubmitting(true);
    setStatusMessage("Creating project...");
    
    try {
      // 1. Create project
      const name = projectName.trim() || `YouTube Clip_${new Date().toLocaleTimeString()}`;
      const createRes = await fetch(`${API_BASE}/projects`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          name: name,
          source_type: "youtube",
          source_path_or_url: youtubeUrl,
          campaign_id: selectedCampaignId ? Number(selectedCampaignId) : null
        })
      });
      
      if (!createRes.ok) throw new Error("Failed to create project");
      const project = await createRes.json();
      
      // 2. Trigger generation
      setStatusMessage("Starting processing job...");
      const genRes = await fetch(`${API_BASE}/projects/${project.id}/generate`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          campaign_id: selectedCampaignId ? Number(selectedCampaignId) : null
        })
      });
      
      if (!genRes.ok) throw new Error("Failed to start generation");
      
      setYoutubeUrl("");
      setProjectName("");
      setSelectedCampaignId("");
      fetchData();
      checkActiveQueue();
      setStatusMessage("");
    } catch (err: any) {
      setStatusMessage(`Error: ${err.message}`);
    } finally {
      setIsSubmitting(false);
    }
  };

  const handleLocalSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!localFile || !projectName.trim()) return;
    
    setIsSubmitting(true);
    setUploadProgress(0);
    setStatusMessage("Uploading local video file...");
    
    try {
      const formData = new FormData();
      formData.append("name", projectName);
      formData.append("file", localFile);
      if (selectedCampaignId) {
        formData.append("campaign_id", String(selectedCampaignId));
      }
      
      // We will perform a fetch upload but since it is local host it is extremely fast.
      const uploadRes = await fetch(`${API_BASE}/projects/upload-video`, {
        method: "POST",
        body: formData
      });
      
      if (!uploadRes.ok) throw new Error("Failed to upload video");
      const project = await uploadRes.json();
      
      // Trigger generation
      setStatusMessage("Starting clip generation pipeline...");
      const genRes = await fetch(`${API_BASE}/projects/${project.id}/generate`, {
        method: "POST",
        headers: { "Content-Type": "application/json" }
      });
      
      if (!genRes.ok) throw new Error("Failed to start generation");
      
      setLocalFile(null);
      setProjectName("");
      setSelectedCampaignId("");
      fetchData();
      checkActiveQueue();
      setStatusMessage("");
    } catch (err: any) {
      setStatusMessage(`Error: ${err.message}`);
    } finally {
      setIsSubmitting(false);
      setUploadProgress(null);
    }
  };

  const handleDeleteProject = async (id: number, e: React.MouseEvent) => {
    e.preventDefault();
    e.stopPropagation();
    if (!confirm("Are you sure you want to delete this project? All exported clips and metadata files will be permanently removed.")) return;
    
    try {
      const res = await fetch(`${API_BASE}/projects/${id}`, { method: "DELETE" });
      if (res.ok) {
        fetchData();
      }
    } catch (err) {
      console.error(err);
    }
  };

  return (
    <div className="flex-1 overflow-y-auto p-8 space-y-8 max-w-7xl mx-auto w-full">
      {/* Top Header */}
      <div className="flex flex-col gap-1 border-b border-border pb-6">
        <h2 className="text-3xl font-extrabold tracking-tight bg-gradient-to-r from-white via-slate-200 to-muted-foreground bg-clip-text text-transparent">
          ScrollStop Dashboard
        </h2>
        <p className="text-muted-foreground text-sm">
          Automate local video cutting, transcription, smart reframing, and compliance briefs.
        </p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
        {/* Left Column (Col-span 2) */}
        <div className="lg:col-span-2 space-y-8">
          {/* Large Ingestion Card */}
          <div className="bg-card border border-card-border rounded-xl p-6 glow-purple">
            <h3 className="text-lg font-semibold mb-4 flex items-center gap-2">
              <span className="w-2.5 h-2.5 rounded-full bg-accent animate-pulse"></span>
              Create New Clipping Project
            </h3>
            
            {/* Tab Header */}
            <div className="flex bg-muted p-1 rounded-lg mb-6 w-fit">
              <button
                onClick={() => setActiveTab("youtube")}
                className={`px-4 py-1.5 rounded-md text-xs font-semibold transition-all duration-200 ${
                  activeTab === "youtube" ? "bg-background text-white shadow-sm" : "text-muted-foreground hover:text-white"
                }`}
              >
                YouTube URL
              </button>
              <button
                onClick={() => setActiveTab("local")}
                className={`px-4 py-1.5 rounded-md text-xs font-semibold transition-all duration-200 ${
                  activeTab === "local" ? "bg-background text-white shadow-sm" : "text-muted-foreground hover:text-white"
                }`}
              >
                Local Video File
              </button>
            </div>

            {/* Ingestion Forms */}
            {activeTab === "youtube" ? (
              <form onSubmit={handleYoutubeSubmit} className="space-y-4">
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  <div className="space-y-1.5">
                    <label className="text-xs text-muted-foreground font-medium">PROJECT NAME (OPTIONAL)</label>
                    <input
                      type="text"
                      placeholder="e.g. Hormozi Podcast Ep. 45"
                      value={projectName}
                      onChange={(e) => setProjectName(e.target.value)}
                      className="w-full bg-input border border-border rounded-lg px-4 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-ring text-white placeholder-muted-foreground"
                    />
                  </div>
                  <div className="space-y-1.5">
                    <label className="text-xs text-muted-foreground font-medium">CAMPAIGN MODE (OPTIONAL)</label>
                    <select
                      value={selectedCampaignId}
                      onChange={(e) => setSelectedCampaignId(e.target.value === "" ? "" : Number(e.target.value))}
                      className="w-full bg-input border border-border rounded-lg px-4 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-ring text-white"
                    >
                      <option value="">None (Standard Auto-Clipping)</option>
                      {campaigns.map((c) => (
                        <option key={c.id} value={c.id}>
                          Campaign: {c.name}
                        </option>
                      ))}
                    </select>
                  </div>
                </div>

                <div className="space-y-1.5">
                  <label className="text-xs text-muted-foreground font-medium">PASTE YOUTUBE VIDEO LINK</label>
                  <input
                    type="url"
                    placeholder="https://www.youtube.com/watch?v=..."
                    value={youtubeUrl}
                    onChange={(e) => setYoutubeUrl(e.target.value)}
                    required
                    className="w-full bg-input border border-border rounded-lg px-4 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-ring text-white placeholder-muted-foreground"
                  />
                </div>

                <button
                  type="submit"
                  disabled={isSubmitting}
                  className="w-full py-3 bg-gradient-to-r from-accent to-accent-blue rounded-lg text-sm font-semibold hover:opacity-90 active:scale-[0.99] transition-all text-white disabled:opacity-50 flex items-center justify-center gap-2"
                >
                  {isSubmitting ? (
                    <>
                      <svg className="animate-spin h-4 w-4 text-white" fill="none" viewBox="0 0 24 24">
                        <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"></circle>
                        <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
                      </svg>
                      {statusMessage || "Processing..."}
                    </>
                  ) : (
                    "Generate Clips (Local Execution)"
                  )}
                </button>
              </form>
            ) : (
              <form onSubmit={handleLocalSubmit} className="space-y-4">
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  <div className="space-y-1.5">
                    <label className="text-xs text-muted-foreground font-medium">PROJECT NAME</label>
                    <input
                      type="text"
                      placeholder="e.g. Client Interview"
                      value={projectName}
                      onChange={(e) => setProjectName(e.target.value)}
                      required
                      className="w-full bg-input border border-border rounded-lg px-4 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-ring text-white placeholder-muted-foreground"
                    />
                  </div>
                  <div className="space-y-1.5">
                    <label className="text-xs text-muted-foreground font-medium">CAMPAIGN BRIEF</label>
                    <select
                      value={selectedCampaignId}
                      onChange={(e) => setSelectedCampaignId(e.target.value === "" ? "" : Number(e.target.value))}
                      className="w-full bg-input border border-border rounded-lg px-4 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-ring text-white"
                    >
                      <option value="">None (Standard Auto-Clipping)</option>
                      {campaigns.map((c) => (
                        <option key={c.id} value={c.id}>
                          Campaign: {c.name}
                        </option>
                      ))}
                    </select>
                  </div>
                </div>

                <div className="space-y-1.5">
                  <label className="text-xs text-muted-foreground font-medium">UPLOAD VIDEO FILE (MP4, MOV)</label>
                  <div className="border border-dashed border-border hover:border-accent/50 rounded-lg p-8 text-center bg-input transition-colors relative flex flex-col items-center justify-center cursor-pointer">
                    <input
                      type="file"
                      accept="video/*"
                      onChange={(e) => setLocalFile(e.target.files?.[0] || null)}
                      required
                      className="absolute inset-0 opacity-0 cursor-pointer"
                    />
                    <svg className="w-10 h-10 text-muted-foreground mb-2" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth="1.5">
                      <path strokeLinecap="round" strokeLinejoin="round" d="M7 16a4 4 0 01-.88-7.903A5 5 0 1115.9 6L16 6a5 5 0 011 9.9M15 13l-3-3m0 0l-3 3m3-3v12" />
                    </svg>
                    <span className="text-sm font-medium text-white">
                      {localFile ? localFile.name : "Select video or drag it here"}
                    </span>
                    <span className="text-xs text-muted-foreground mt-1">
                      {localFile ? `${(localFile.size / (1024 * 1024)).toFixed(1)} MB` : "Files up to 2GB supported locally"}
                    </span>
                  </div>
                </div>

                <button
                  type="submit"
                  disabled={isSubmitting}
                  className="w-full py-3 bg-gradient-to-r from-accent to-accent-blue rounded-lg text-sm font-semibold hover:opacity-90 active:scale-[0.99] transition-all text-white disabled:opacity-50 flex items-center justify-center gap-2"
                >
                  {isSubmitting ? (
                    <>
                      <svg className="animate-spin h-4 w-4 text-white" fill="none" viewBox="0 0 24 24">
                        <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"></circle>
                        <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
                      </svg>
                      {statusMessage || "Uploading..."}
                    </>
                  ) : (
                    "Upload and Generate Clips"
                  )}
                </button>
              </form>
            )}
            
            {statusMessage && !isSubmitting && (
              <p className="mt-3 text-xs text-rose-400 font-mono text-center">{statusMessage}</p>
            )}
          </div>

          {/* Processing Queue Status */}
          {activeQueues.length > 0 && (
            <div className="space-y-6">
              {activeQueues.map((item) => {
                const project = projects.find((p) => p.id === item.project_id) || { name: "Project" };
                return (
                  <div key={item.id} className="bg-card border border-card-border rounded-xl p-6 glow-blue">
                    <div className="flex justify-between items-center mb-4">
                      <h3 className="text-sm font-bold text-white uppercase tracking-wider font-mono">
                        Active Queue: {project.name}
                      </h3>
                      <span className="px-2 py-0.5 rounded text-[10px] font-bold font-mono bg-accent-blue-glow text-accent-blue animate-pulse">
                        {item.status.toUpperCase()}
                      </span>
                    </div>
                    
                    <div className="space-y-4">
                      <div>
                        <div className="flex justify-between text-xs mb-1.5">
                          <span className="text-white font-medium">Step: {item.current_step}</span>
                          <span className="text-muted-foreground font-semibold">{item.progress}%</span>
                        </div>
                        {/* Progress bar container */}
                        <div className="w-full bg-muted rounded-full h-2.5 overflow-hidden">
                          <div
                            className="bg-gradient-to-r from-accent-blue to-accent h-full transition-all duration-500 rounded-full"
                            style={{ width: `${item.progress}%` }}
                          ></div>
                        </div>
                      </div>

                      <div className="p-3 bg-black/40 rounded-lg border border-border">
                        <p className="text-[11px] font-mono text-muted-foreground leading-relaxed">
                          [System Worker] Pipeline executing locally on your CPU/GPU hardware.
                          <br />
                          [Queue ID: {item.id}] Starting downloads, Whisper audio analysis, speaker tracking, and ASS subtitle assembly.
                          {item.error_message && (
                            <span className="block text-rose-400 mt-2">Error: {item.error_message}</span>
                          )}
                        </p>
                      </div>
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </div>

        {/* Right Column (Col-span 1) */}
        <div className="space-y-8">
          {/* Recent Projects List */}
          <div className="bg-card border border-card-border rounded-xl p-6">
            <h3 className="text-sm font-bold text-white uppercase tracking-wider font-mono mb-4">
              Recent Projects
            </h3>
            
            {projects.length === 0 ? (
              <div className="text-center py-8 text-muted-foreground">
                <svg className="w-8 h-8 mx-auto mb-2 text-border" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path strokeLinecap="round" strokeLinejoin="round" d="M7 4v16M17 4v16M3 8h4m10 0h4M3 12h18M3 16h4m10 0h4M4 4h16a2 2 0 012 2v12a2 2 0 01-2 2H4a2 2 0 01-2-2V6a2 2 0 012-2z" />
                </svg>
                <p className="text-xs">No projects created yet.</p>
              </div>
            ) : (
              <div className="space-y-3 max-h-[400px] overflow-y-auto pr-1">
                {projects.map((proj) => (
                  <Link
                    href={`/projects/${proj.id}`}
                    key={proj.id}
                    className="block p-3 rounded-lg border border-border hover:border-accent/40 bg-muted/40 hover:bg-muted/75 transition-all group relative"
                  >
                    <div className="flex justify-between items-start gap-2 mb-1.5">
                      <h4 className="font-semibold text-xs text-white truncate max-w-[150px] group-hover:text-accent transition-colors">
                        {proj.name}
                      </h4>
                      <span
                        className={`text-[9px] font-mono font-bold px-1.5 py-0.5 rounded uppercase ${
                          proj.status === "completed"
                            ? "bg-emerald-500/10 text-emerald-400"
                            : proj.status === "failed"
                            ? "bg-rose-500/10 text-rose-400"
                            : "bg-amber-500/10 text-amber-400 animate-pulse"
                        }`}
                      >
                        {proj.status}
                      </span>
                    </div>

                    <div className="flex justify-between items-center text-[10px] text-muted-foreground">
                      <span className="truncate max-w-[140px] font-mono text-[9px]">
                        {proj.source_type === "youtube" ? "YouTube Link" : "Local File"}
                      </span>
                      
                      <button
                        onClick={(e) => handleDeleteProject(proj.id, e)}
                        className="opacity-0 group-hover:opacity-100 text-rose-400 hover:text-rose-300 font-bold transition-opacity px-1"
                        title="Delete Project"
                      >
                        Delete
                      </button>
                    </div>
                  </Link>
                ))}
              </div>
            )}
          </div>

          {/* Quick Help Card */}
          <div className="bg-muted/30 border border-card-border rounded-xl p-6 font-mono text-[11px] text-muted-foreground leading-relaxed space-y-3">
            <h4 className="font-bold text-white">SCROLLSTOP WORKFLOW:</h4>
            <ol className="list-decimal pl-4 space-y-1">
              <li>Upload a video or paste YouTube URL.</li>
              <li>Wait for audio & transcript.</li>
              <li>AI detects viral hooks & crop windows.</li>
              <li>MediaPipe tracks speaker coordinates.</li>
              <li>FastAPI fires FFmpeg rendering pipeline.</li>
              <li>Check warnings & download mp4s!</li>
            </ol>
            <p className="text-[10px] text-accent/80 border-t border-border pt-3">
              *Runs 100% locally on your macOS environment. No database servers or third-party clouds required.
            </p>
          </div>
        </div>
      </div>
    </div>
  );
}
