"use client";

import { useState, useEffect } from "react";

const API_BASE = "http://localhost:8000/api";

interface Setting {
  key: string;
  value: string;
}

export default function SettingsPage() {
  const [settings, setSettings] = useState<Record<string, string>>({
    openai_api_key: "",
    openai_model: "gpt-4o",
    gemini_api_key: "",
    gemini_model: "gemini-2.5-flash",
    ollama_base_url: "http://localhost:11434/v1",
    ollama_model: "qwen2.5:7b",
    openrouter_api_key: "",
    openrouter_model: "google/gemini-2.5-flash",
    llm_provider: "OpenAI",
    llm_temperature: "0.5",
    fallback_chain: "Gemini,OpenAI,Ollama",
    output_folder: "",
    default_clip_length: "30",
    default_caption_style: "Alex Hormozi",
    default_export_quality: "1080p",
    hardware_acceleration: "auto",
    whisper_model: "base",
    transcription_language: "auto",
    staging_storage_provider: "cloudinary",
    cloudinary_cloud_name: "",
    cloudinary_api_key: "",
    cloudinary_api_secret: "",
    s3_bucket_name: "",
    s3_access_key_id: "",
    s3_secret_access_key: "",
    s3_region: "us-east-1",
    max_posts_hour: "5",
    max_posts_day: "20",
    max_publish_retries: "3",
    enable_autopublish_after_render: "true"
  });

  const [activeSubTab, setActiveSubTab] = useState<"global" | "credentials" | "storage" | "publishing">("global");
  const [isLoading, setIsLoading] = useState(true);
  const [saveStatus, setSaveStatus] = useState("");

  const [channels, setChannels] = useState<any[]>([]);
  const [newChannel, setNewChannel] = useState({ platform: "instagram", name: "" });
  const [instaCreds, setInstaCreds] = useState({ accessToken: "", instagramBusinessAccountId: "" });
  const [ytCreds, setYtCreds] = useState({ clientId: "", clientSecret: "", refreshToken: "" });

  const loadChannels = async () => {
    try {
      const res = await fetch(`${API_BASE}/channels`);
      if (res.ok) {
        const data = await res.json();
        setChannels(data);
      }
    } catch (e) {
      console.error(e);
    }
  };

  const handleAddChannel = async (e: React.FormEvent) => {
    e.preventDefault();
    const credsObj = newChannel.platform === "instagram" ? instaCreds : ytCreds;
    try {
      const res = await fetch(`${API_BASE}/channels`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          platform: newChannel.platform,
          name: newChannel.name,
          credentials_json: JSON.stringify(credsObj)
        })
      });
      if (res.ok) {
        setNewChannel({ platform: "instagram", name: "" });
        setInstaCreds({ accessToken: "", instagramBusinessAccountId: "" });
        setYtCreds({ clientId: "", clientSecret: "", refreshToken: "" });
        loadChannels();
      }
    } catch (err) {
      console.error(err);
    }
  };

  const handleDeleteChannel = async (id: number) => {
    try {
      const res = await fetch(`${API_BASE}/channels/${id}`, { method: "DELETE" });
      if (res.ok) {
        loadChannels();
      }
    } catch (err) {
      console.error(err);
    }
  };

  const loadSettings = async () => {
    try {
      const response = await fetch(`${API_BASE}/settings`);
      if (response.ok) {
        const data: Setting[] = await response.json();
        setSettings((prev) => {
          const mapped = { ...prev };
          data.forEach((s) => {
            mapped[s.key] = s.value;
          });
          return mapped;
        });
      }
      await loadChannels();
    } catch (e) {
      console.error(e);
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    loadSettings();
  }, []);

  const handleChange = (key: string, value: string) => {
    setSettings((prev) => ({
      ...prev,
      [key]: value
    }));
  };

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaveStatus("Saving configurations to local DB...");
    try {
      for (const [key, value] of Object.entries(settings)) {
        await fetch(`${API_BASE}/settings`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ key, value })
        });
      }
      setSaveStatus("All settings saved successfully!");
      setTimeout(() => setSaveStatus(""), 3000);
    } catch (err) {
      console.error(err);
      setSaveStatus("Error saving settings to SQLite database.");
    }
  };

  if (isLoading) {
    return (
      <div className="flex-1 flex items-center justify-center text-sm font-mono text-muted-foreground">
        Loading local configurations...
      </div>
    );
  }

  return (
    <div className="flex-1 overflow-y-auto p-8 space-y-8 max-w-4xl mx-auto w-full">
      <div className="border-b border-border pb-6 flex justify-between items-end">
        <div>
          <h2 className="text-2xl font-bold tracking-tight text-white">System Settings</h2>
          <p className="text-muted-foreground text-sm">
            Configure local directories, AI providers, temperatures, models, and fallback paths.
          </p>
        </div>
      </div>

      {/* Sub Tabs for Settings Categories */}
      <div className="flex border-b border-border bg-card/40 p-1 rounded-lg">
        <button
          onClick={() => setActiveSubTab("global")}
          className={`flex-1 py-2 text-xs font-semibold rounded-md transition-all ${
            activeSubTab === "global" ? "bg-card text-white shadow-sm border border-border" : "text-muted-foreground hover:text-white"
          }`}
        >
          Global AI Preferences
        </button>
        <button
          onClick={() => setActiveSubTab("credentials")}
          className={`flex-1 py-2 text-xs font-semibold rounded-md transition-all ${
            activeSubTab === "credentials" ? "bg-card text-white shadow-sm border border-border" : "text-muted-foreground hover:text-white"
          }`}
        >
          AI Provider Credentials
        </button>
        <button
          onClick={() => setActiveSubTab("storage")}
          className={`flex-1 py-2 text-xs font-semibold rounded-md transition-all ${
            activeSubTab === "storage" ? "bg-card text-white shadow-sm border border-border" : "text-muted-foreground hover:text-white"
          }`}
        >
          Storage & Media Presets
        </button>
        <button
          onClick={() => setActiveSubTab("publishing")}
          className={`flex-1 py-2 text-xs font-semibold rounded-md transition-all ${
            activeSubTab === "publishing" ? "bg-card text-white shadow-sm border border-border" : "text-muted-foreground hover:text-white"
          }`}
        >
          Auto-Publish Integrations
        </button>
      </div>

      <form onSubmit={handleSave} className="space-y-6">
        {/* TAB 1: Global AI Preferences */}
        {activeSubTab === "global" && (
          <div className="bg-card border border-card-border rounded-xl p-6 space-y-6">
            <h3 className="text-sm font-bold text-white uppercase tracking-wider font-mono border-b border-border pb-2">
              Global AI Preferences
            </h3>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
              <div className="space-y-1.5">
                <label className="text-xs text-muted-foreground font-medium">PRIMARY LLM PROVIDER</label>
                <select
                  value={settings.llm_provider}
                  onChange={(e) => handleChange("llm_provider", e.target.value)}
                  className="w-full bg-input border border-border rounded-lg px-4 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-ring text-white"
                >
                  <option value="OpenAI">OpenAI (Premium hooks, high quality)</option>
                  <option value="Gemini">Google Gemini (Fast, cheap, huge context)</option>
                  <option value="Ollama">Ollama (100% Free, local offline models)</option>
                  <option value="OpenRouter">OpenRouter (Unified proxy endpoint)</option>
                </select>
              </div>

              <div className="space-y-1.5">
                <label className="text-xs text-muted-foreground font-medium">LLM TEMPERATURE</label>
                <div className="flex items-center gap-4">
                  <input
                    type="range"
                    min="0"
                    max="1"
                    step="0.1"
                    value={settings.llm_temperature}
                    onChange={(e) => handleChange("llm_temperature", e.target.value)}
                    className="flex-1 accent-accent"
                  />
                  <span className="text-sm font-mono font-bold text-white w-8 text-right">
                    {settings.llm_temperature}
                  </span>
                </div>
              </div>
            </div>

            <div className="space-y-1.5">
              <label className="text-xs text-muted-foreground font-medium">AUTOMATIC FALLBACK CHAIN ORDER (COMMA-SEPARATED)</label>
              <input
                type="text"
                placeholder="Gemini,OpenAI,Ollama"
                value={settings.fallback_chain}
                onChange={(e) => handleChange("fallback_chain", e.target.value)}
                className="w-full bg-input border border-border rounded-lg px-4 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-ring text-white font-mono"
              />
              <p className="text-[10px] text-muted-foreground leading-relaxed">
                If the primary provider encounters network issues, timeout limits, or validation errors, the system will automatically fall back in this order.
              </p>
            </div>
          </div>
        )}

        {/* TAB 2: Credentials & Models */}
        {activeSubTab === "credentials" && (
          <div className="space-y-6">
            {/* OpenAI Configuration */}
            <div className="bg-card border border-card-border rounded-xl p-6 space-y-4">
              <h3 className="text-xs font-bold text-white uppercase tracking-wider font-mono border-b border-border pb-1.5 flex justify-between items-center">
                <span>1. OpenAI config</span>
                <span className="text-[9px] text-muted-foreground">PROVIDER: OpenAI</span>
              </h3>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <div className="space-y-1.5">
                  <label className="text-xs text-muted-foreground font-medium">OPENAI API KEY</label>
                  <input
                    type="password"
                    placeholder="sk-proj-..."
                    value={settings.openai_api_key}
                    onChange={(e) => handleChange("openai_api_key", e.target.value)}
                    className="w-full bg-input border border-border rounded-lg px-4 py-2.5 text-sm focus:outline-none text-white font-mono"
                  />
                </div>
                <div className="space-y-1.5">
                  <label className="text-xs text-muted-foreground font-medium">OPENAI MODEL</label>
                  <input
                    type="text"
                    value={settings.openai_model}
                    onChange={(e) => handleChange("openai_model", e.target.value)}
                    className="w-full bg-input border border-border rounded-lg px-4 py-2.5 text-sm focus:outline-none text-white font-mono"
                  />
                </div>
              </div>
            </div>

            {/* Google Gemini Configuration */}
            <div className="bg-card border border-card-border rounded-xl p-6 space-y-4">
              <h3 className="text-xs font-bold text-white uppercase tracking-wider font-mono border-b border-border pb-1.5 flex justify-between items-center">
                <span>2. Google Gemini config</span>
                <span className="text-[9px] text-accent font-semibold font-mono">EXCELLENT PODCAST SCORER</span>
              </h3>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <div className="space-y-1.5">
                  <label className="text-xs text-muted-foreground font-medium">GEMINI API KEY</label>
                  <input
                    type="password"
                    placeholder="AIzaSy..."
                    value={settings.gemini_api_key}
                    onChange={(e) => handleChange("gemini_api_key", e.target.value)}
                    className="w-full bg-input border border-border rounded-lg px-4 py-2.5 text-sm focus:outline-none text-white font-mono"
                  />
                </div>
                <div className="space-y-1.5">
                  <label className="text-xs text-muted-foreground font-medium">GEMINI MODEL</label>
                  <input
                    type="text"
                    value={settings.gemini_model}
                    onChange={(e) => handleChange("gemini_model", e.target.value)}
                    className="w-full bg-input border border-border rounded-lg px-4 py-2.5 text-sm focus:outline-none text-white font-mono"
                  />
                </div>
              </div>
            </div>

            {/* Ollama local Configuration */}
            <div className="bg-card border border-card-border rounded-xl p-6 space-y-4">
              <h3 className="text-xs font-bold text-white uppercase tracking-wider font-mono border-b border-border pb-1.5 flex justify-between items-center">
                <span>3. Ollama config (Local Offline)</span>
                <span className="text-[9px] text-muted-foreground">PROVIDER: Ollama</span>
              </h3>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <div className="space-y-1.5">
                  <label className="text-xs text-muted-foreground font-medium">OLLAMA BASE URL</label>
                  <input
                    type="text"
                    value={settings.ollama_base_url}
                    onChange={(e) => handleChange("ollama_base_url", e.target.value)}
                    className="w-full bg-input border border-border rounded-lg px-4 py-2.5 text-sm focus:outline-none text-white font-mono"
                  />
                </div>
                <div className="space-y-1.5">
                  <label className="text-xs text-muted-foreground font-medium">OLLAMA MODEL NAME</label>
                  <input
                    type="text"
                    value={settings.ollama_model}
                    onChange={(e) => handleChange("ollama_model", e.target.value)}
                    className="w-full bg-input border border-border rounded-lg px-4 py-2.5 text-sm focus:outline-none text-white font-mono"
                  />
                </div>
              </div>
            </div>

            {/* OpenRouter Configuration */}
            <div className="bg-card border border-card-border rounded-xl p-6 space-y-4">
              <h3 className="text-xs font-bold text-white uppercase tracking-wider font-mono border-b border-border pb-1.5 flex justify-between items-center">
                <span>4. OpenRouter config (Proxy API)</span>
                <span className="text-[9px] text-muted-foreground">PROVIDER: OpenRouter</span>
              </h3>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <div className="space-y-1.5">
                  <label className="text-xs text-muted-foreground font-medium">OPENROUTER API KEY</label>
                  <input
                    type="password"
                    placeholder="sk-or-v1-..."
                    value={settings.openrouter_api_key}
                    onChange={(e) => handleChange("openrouter_api_key", e.target.value)}
                    className="w-full bg-input border border-border rounded-lg px-4 py-2.5 text-sm focus:outline-none text-white font-mono"
                  />
                </div>
                <div className="space-y-1.5">
                  <label className="text-xs text-muted-foreground font-medium">OPENROUTER MODEL NAME</label>
                  <input
                    type="text"
                    value={settings.openrouter_model}
                    onChange={(e) => handleChange("openrouter_model", e.target.value)}
                    className="w-full bg-input border border-border rounded-lg px-4 py-2.5 text-sm focus:outline-none text-white font-mono"
                  />
                </div>
              </div>
            </div>
          </div>
        )}

        {/* TAB 3: Storage & Local Media Preferences */}
        {activeSubTab === "storage" && (
          <div className="space-y-6">
            <div className="bg-card border border-card-border rounded-xl p-6 space-y-4">
              <h3 className="text-sm font-bold text-white uppercase tracking-wider font-mono border-b border-border pb-2">
                Storage Directories
              </h3>
              <div className="space-y-1.5">
                <label className="text-xs text-muted-foreground font-medium">OUTPUT PROJECT DIRECTORY</label>
                <input
                  type="text"
                  placeholder="/Users/username/Movies/ScrollStopAI"
                  value={settings.output_folder}
                  onChange={(e) => handleChange("output_folder", e.target.value)}
                  className="w-full bg-input border border-border rounded-lg px-4 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-ring text-white font-mono"
                />
                <p className="text-[10px] text-muted-foreground leading-relaxed">
                  Absolute path on your local filesystem. Generated video clips, transcription JSON files, subtitle ASS files, and thumbnails will be saved here.
                </p>
              </div>
            </div>

            <div className="bg-card border border-card-border rounded-xl p-6 space-y-6">
              <h3 className="text-sm font-bold text-white uppercase tracking-wider font-mono border-b border-border pb-2">
                Processing & Media Presets
              </h3>
              
              <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                <div className="space-y-1.5">
                  <label className="text-xs text-muted-foreground font-medium">WHISPER TRANSCRIPTION MODEL</label>
                  <select
                    value={settings.whisper_model}
                    onChange={(e) => handleChange("whisper_model", e.target.value)}
                    className="w-full bg-input border border-border rounded-lg px-4 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-ring text-white"
                  >
                    <option value="tiny">Tiny (Fastest, lowest accuracy)</option>
                    <option value="base">Base (Recommended balance)</option>
                    <option value="small">Small (Better accuracy)</option>
                    <option value="medium">Medium (High accuracy)</option>
                    <option value="large">Large (Highest local accuracy, slow)</option>
                  </select>
                  <p className="text-[10px] text-muted-foreground">Local models will be downloaded automatically on first run.</p>
                </div>

                <div className="space-y-1.5">
                  <label className="text-xs text-muted-foreground font-medium">HARDWARE ACCELERATION</label>
                  <select
                    value={settings.hardware_acceleration}
                    onChange={(e) => handleChange("hardware_acceleration", e.target.value)}
                    className="w-full bg-input border border-border rounded-lg px-4 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-ring text-white"
                  >
                    <option value="auto">Auto-detect (System preference)</option>
                    <option value="gpu">Metal / Apple Silicon GPU (Videotoolbox)</option>
                    <option value="cpu">Software / CPU Only (libx264)</option>
                  </select>
                  <p className="text-[10px] text-muted-foreground">Select GPU to utilize Apple Silicon GPU processing for fast clip rendering.</p>
                </div>

                <div className="space-y-1.5">
                  <label className="text-xs text-muted-foreground font-medium">DEFAULT CAPTION STYLE</label>
                  <select
                    value={settings.default_caption_style}
                    onChange={(e) => handleChange("default_caption_style", e.target.value)}
                    className="w-full bg-input border border-border rounded-lg px-4 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-ring text-white"
                  >
                    <option value="Alex Hormozi">Alex Hormozi (Bold, Yellow highlights, Emojis)</option>
                    <option value="Mr Beast">Mr Beast (Big green text, Scale animation, Heavy stroke)</option>
                    <option value="Minimal">Minimal (Subtle Bottom Captions, White Helvetica)</option>
                    <option value="Podcast">Podcast (Yellow Highlights, clean grey text)</option>
                  </select>
                </div>

                <div className="space-y-1.5">
                  <label className="text-xs text-muted-foreground font-medium">DEFAULT CLIP TARGET LENGTH</label>
                  <select
                    value={settings.default_clip_length}
                    onChange={(e) => handleChange("default_clip_length", e.target.value)}
                    className="w-full bg-input border border-border rounded-lg px-4 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-ring text-white"
                  >
                    <option value="15">15 Seconds (TikTok / Stories)</option>
                    <option value="20">20 Seconds</option>
                    <option value="30">30 Seconds</option>
                    <option value="45">45 Seconds</option>
                    <option value="60">60 Seconds (YouTube Shorts / Reels)</option>
                  </select>
                </div>

                <div className="space-y-1.5">
                  <label className="text-xs text-muted-foreground font-medium">WHISPER TRANSCRIPTION LANGUAGE</label>
                  <select
                    value={settings.transcription_language || "auto"}
                    onChange={(e) => handleChange("transcription_language", e.target.value)}
                    className="w-full bg-input border border-border rounded-lg px-4 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-ring text-white"
                  >
                    <option value="auto">Auto-detect Language</option>
                    <option value="en">Force English</option>
                    <option value="hi">Force Hindi (Devanagari script)</option>
                    <option value="ur">Force Urdu (Perso-Arabic script)</option>
                  </select>
                  <p className="text-[10px] text-muted-foreground">Force transcription language (e.g. choose Hindi for clean Devanagari captions).</p>
                </div>
              </div>
            </div>
          </div>
        )}

        {/* TAB 4: Auto-Publish Integrations */}
        {activeSubTab === "publishing" && (
          <div className="space-y-6">
            {/* Storage Staging Configuration */}
            <div className="bg-card border border-card-border rounded-xl p-6 space-y-6">
              <h3 className="text-sm font-bold text-white uppercase tracking-wider font-mono border-b border-border pb-2">
                Staging Cloud Storage Settings
              </h3>
              <p className="text-xs text-muted-foreground">
                Instagram Reels requires a public video URL to download and ingest. Staging storage uploads the clip temporarily and cleans it up after publishing.
              </p>

              <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                <div className="space-y-1.5">
                  <label className="text-xs text-muted-foreground font-medium">STAGING PROVIDER</label>
                  <select
                    value={settings.staging_storage_provider || "cloudinary"}
                    onChange={(e) => handleChange("staging_storage_provider", e.target.value)}
                    className="w-full bg-input border border-border rounded-lg px-4 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-ring text-white"
                  >
                    <option value="cloudinary">Cloudinary (Recommended, Simple)</option>
                    <option value="s3">AWS S3 / S3-Compatible Buckets</option>
                  </select>
                </div>

                {settings.staging_storage_provider === "cloudinary" ? (
                  <>
                    <div className="space-y-1.5">
                      <label className="text-xs text-muted-foreground font-medium">CLOUDINARY CLOUD NAME</label>
                      <input
                        type="text"
                        value={settings.cloudinary_cloud_name || ""}
                        onChange={(e) => handleChange("cloudinary_cloud_name", e.target.value)}
                        className="w-full bg-input border border-border rounded-lg px-4 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-ring text-white"
                        placeholder="e.g. dxyabc123"
                      />
                    </div>
                    <div className="space-y-1.5">
                      <label className="text-xs text-muted-foreground font-medium">CLOUDINARY API KEY</label>
                      <input
                        type="text"
                        value={settings.cloudinary_api_key || ""}
                        onChange={(e) => handleChange("cloudinary_api_key", e.target.value)}
                        className="w-full bg-input border border-border rounded-lg px-4 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-ring text-white"
                      />
                    </div>
                    <div className="space-y-1.5">
                      <label className="text-xs text-muted-foreground font-medium">CLOUDINARY API SECRET</label>
                      <input
                        type="password"
                        value={settings.cloudinary_api_secret || ""}
                        onChange={(e) => handleChange("cloudinary_api_secret", e.target.value)}
                        className="w-full bg-input border border-border rounded-lg px-4 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-ring text-white"
                      />
                    </div>
                  </>
                ) : (
                  <>
                    <div className="space-y-1.5">
                      <label className="text-xs text-muted-foreground font-medium">S3 BUCKET NAME</label>
                      <input
                        type="text"
                        value={settings.s3_bucket_name || ""}
                        onChange={(e) => handleChange("s3_bucket_name", e.target.value)}
                        className="w-full bg-input border border-border rounded-lg px-4 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-ring text-white"
                      />
                    </div>
                    <div className="space-y-1.5">
                      <label className="text-xs text-muted-foreground font-medium">S3 REGION</label>
                      <input
                        type="text"
                        value={settings.s3_region || "us-east-1"}
                        onChange={(e) => handleChange("s3_region", e.target.value)}
                        className="w-full bg-input border border-border rounded-lg px-4 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-ring text-white"
                      />
                    </div>
                    <div className="space-y-1.5">
                      <label className="text-xs text-muted-foreground font-medium">AWS ACCESS KEY ID</label>
                      <input
                        type="text"
                        value={settings.s3_access_key_id || ""}
                        onChange={(e) => handleChange("s3_access_key_id", e.target.value)}
                        className="w-full bg-input border border-border rounded-lg px-4 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-ring text-white"
                      />
                    </div>
                    <div className="space-y-1.5">
                      <label className="text-xs text-muted-foreground font-medium">AWS SECRET ACCESS KEY</label>
                      <input
                        type="password"
                        value={settings.s3_secret_access_key || ""}
                        onChange={(e) => handleChange("s3_secret_access_key", e.target.value)}
                        className="w-full bg-input border border-border rounded-lg px-4 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-ring text-white"
                      />
                    </div>
                  </>
                )}
              </div>
            </div>

            {/* Scheduler Limits */}
            <div className="bg-card border border-card-border rounded-xl p-6 space-y-6">
              <h3 className="text-sm font-bold text-white uppercase tracking-wider font-mono border-b border-border pb-2">
                Scheduler & Rate Limits
              </h3>
              <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
                <div className="space-y-1.5">
                  <label className="text-xs text-muted-foreground font-medium">MAX POSTS PER HOUR</label>
                  <input
                    type="number"
                    value={settings.max_posts_hour || "5"}
                    onChange={(e) => handleChange("max_posts_hour", e.target.value)}
                    className="w-full bg-input border border-border rounded-lg px-4 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-ring text-white"
                  />
                </div>
                <div className="space-y-1.5">
                  <label className="text-xs text-muted-foreground font-medium">MAX POSTS PER DAY</label>
                  <input
                    type="number"
                    value={settings.max_posts_day || "20"}
                    onChange={(e) => handleChange("max_posts_day", e.target.value)}
                    className="w-full bg-input border border-border rounded-lg px-4 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-ring text-white"
                  />
                </div>
                <div className="space-y-1.5">
                  <label className="text-xs text-muted-foreground font-medium">MAX UPLOAD RETRIES</label>
                  <input
                    type="number"
                    value={settings.max_publish_retries || "3"}
                    onChange={(e) => handleChange("max_publish_retries", e.target.value)}
                    className="w-full bg-input border border-border rounded-lg px-4 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-ring text-white"
                  />
                </div>
                <div className="space-y-1.5 col-span-1 md:col-span-3 pt-2 border-t border-border">
                  <label className="flex items-center gap-2 text-xs text-muted-foreground cursor-pointer">
                    <input
                      type="checkbox"
                      checked={settings.enable_autopublish_after_render === "true"}
                      onChange={(e) => handleChange("enable_autopublish_after_render", e.target.checked ? "true" : "false")}
                      className="rounded bg-input border-border text-accent focus:ring-accent"
                    />
                    Auto-Queue All Clips for Posting Immediately After Rendering Completes
                  </label>
                </div>
              </div>
            </div>

            {/* Channels / Accounts Manager */}
            <div className="bg-card border border-card-border rounded-xl p-6 space-y-6">
              <h3 className="text-sm font-bold text-white uppercase tracking-wider font-mono border-b border-border pb-2">
                Configured Channel Accounts
              </h3>

              {/* List Channels */}
              {channels.length === 0 ? (
                <p className="text-sm text-muted-foreground font-mono">No channel accounts configured yet.</p>
              ) : (
                <div className="space-y-3">
                  {channels.map((chan) => (
                    <div key={chan.id} className="flex items-center justify-between p-3.5 bg-input border border-border rounded-lg">
                      <div>
                        <span className="text-[10px] font-bold text-accent uppercase tracking-wider font-mono px-2 py-0.5 bg-accent/15 rounded-md mr-3">
                          {chan.platform}
                        </span>
                        <span className="text-sm font-semibold text-white">{chan.name}</span>
                      </div>
                      <button
                        type="button"
                        onClick={() => handleDeleteChannel(chan.id)}
                        className="text-xs text-red-400 hover:text-red-300 font-semibold transition-all px-3 py-1.5 bg-red-500/10 hover:bg-red-500/20 border border-red-500/25 rounded-lg"
                      >
                        Disconnect
                      </button>
                    </div>
                  ))}
                </div>
              )}

              {/* Add Channel Form */}
              <div className="border-t border-border pt-6 space-y-4">
                <h4 className="text-xs font-bold text-white uppercase tracking-wider font-mono">Connect New Account</h4>
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  <div className="space-y-1.5">
                    <label className="text-xs text-muted-foreground font-medium">PLATFORM</label>
                    <select
                      value={newChannel.platform}
                      onChange={(e) => setNewChannel((prev) => ({ ...prev, platform: e.target.value }))}
                      className="w-full bg-input border border-border rounded-lg px-4 py-2.5 text-sm focus:outline-none"
                    >
                      <option value="instagram">Instagram Reels</option>
                      <option value="youtube">YouTube Shorts</option>
                    </select>
                  </div>
                  <div className="space-y-1.5">
                    <label className="text-xs text-muted-foreground font-medium">ACCOUNT DISPLAY NAME</label>
                    <input
                      type="text"
                      value={newChannel.name}
                      onChange={(e) => setNewChannel((prev) => ({ ...prev, name: e.target.value }))}
                      className="w-full bg-input border border-border rounded-lg px-4 py-2.5 text-sm focus:outline-none"
                      placeholder="e.g. ScrollStopTech"
                    />
                  </div>
                </div>

                {newChannel.platform === "instagram" ? (
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                    <div className="space-y-1.5">
                      <label className="text-xs text-muted-foreground font-medium">META LONG-LIVED ACCESS TOKEN</label>
                      <input
                        type="password"
                        value={instaCreds.accessToken}
                        onChange={(e) => setInstaCreds((prev) => ({ ...prev, accessToken: e.target.value }))}
                        className="w-full bg-input border border-border rounded-lg px-4 py-2.5 text-sm focus:outline-none"
                      />
                    </div>
                    <div className="space-y-1.5">
                      <label className="text-xs text-muted-foreground font-medium">INSTAGRAM BUSINESS ACCOUNT ID</label>
                      <input
                        type="text"
                        value={instaCreds.instagramBusinessAccountId}
                        onChange={(e) => setInstaCreds((prev) => ({ ...prev, instagramBusinessAccountId: e.target.value }))}
                        className="w-full bg-input border border-border rounded-lg px-4 py-2.5 text-sm focus:outline-none"
                      />
                    </div>
                  </div>
                ) : (
                  <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                    <div className="space-y-1.5">
                      <label className="text-xs text-muted-foreground font-medium">GOOGLE CLIENT ID</label>
                      <input
                        type="text"
                        value={ytCreds.clientId}
                        onChange={(e) => setYtCreds((prev) => ({ ...prev, clientId: e.target.value }))}
                        className="w-full bg-input border border-border rounded-lg px-4 py-2.5 text-sm focus:outline-none"
                      />
                    </div>
                    <div className="space-y-1.5">
                      <label className="text-xs text-muted-foreground font-medium">GOOGLE CLIENT SECRET</label>
                      <input
                        type="password"
                        value={ytCreds.clientSecret}
                        onChange={(e) => setYtCreds((prev) => ({ ...prev, clientSecret: e.target.value }))}
                        className="w-full bg-input border border-border rounded-lg px-4 py-2.5 text-sm focus:outline-none"
                      />
                    </div>
                    <div className="space-y-1.5">
                      <label className="text-xs text-muted-foreground font-medium">OAUTH REFRESH TOKEN</label>
                      <input
                        type="password"
                        value={ytCreds.refreshToken}
                        onChange={(e) => setYtCreds((prev) => ({ ...prev, refreshToken: e.target.value }))}
                        className="w-full bg-input border border-border rounded-lg px-4 py-2.5 text-sm focus:outline-none"
                      />
                    </div>
                  </div>
                )}

                <button
                  type="button"
                  onClick={handleAddChannel}
                  disabled={!newChannel.name}
                  className="px-5 py-2.5 bg-accent hover:opacity-90 disabled:opacity-50 text-xs font-semibold text-white rounded-lg active:scale-95 transition-all"
                >
                  Connect Account
                </button>
              </div>
            </div>
          </div>
        )}


        {/* Actions */}
        <div className="flex items-center justify-between border-t border-border pt-4">
          <span className="text-xs font-mono text-emerald-400 font-semibold">{saveStatus}</span>
          <button
            type="submit"
            className="px-6 py-2.5 bg-accent hover:opacity-90 rounded-lg text-sm font-semibold text-white shadow-md active:scale-95 transition-all"
          >
            Save All Configurations
          </button>
        </div>
      </form>
    </div>
  );
}
