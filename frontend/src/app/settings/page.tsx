"use client";

import { useState, useEffect, useRef } from "react";
import { Settings, Cpu, HardDrive, Share2, Key, Sliders, CheckCircle2, ShieldCheck, Zap } from "lucide-react";
import { useSettings, useChannels } from "@/hooks";
import { Card, CardHeader, CardTitle, CardDescription, CardContent, CardFooter } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Badge } from "@/components/ui/badge";

export default function SettingsPage() {
  const { settings, isLoading, saveSettings, isSaving } = useSettings();
  const { channels = [], createChannel, deleteChannel } = useChannels();

  const [activeSubTab, setActiveSubTab] = useState<"global" | "credentials" | "audio" | "storage" | "publishing">("global");
  const [formState, setFormState] = useState<Record<string, string>>({});
  const [statusMsg, setStatusMsg] = useState("");

  // New channel state
  const [newChannel, setNewChannel] = useState({ platform: "instagram", name: "" });
  const [instaCreds, setInstaCreds] = useState({ accessToken: "", instagramBusinessAccountId: "" });
  const [ytCreds, setYtCreds] = useState({ clientId: "", clientSecret: "", refreshToken: "" });

  const isInitializedRef = useRef(false);

  useEffect(() => {
    if (!isInitializedRef.current && settings && Object.keys(settings).length > 0) {
      isInitializedRef.current = true;
      setFormState({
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
        enable_autopublish_after_render: "true",
        max_clips_per_project: "5",
        min_virality_score: "85.0",
        only_best_viral_clips: "true",
        ...settings,
      });
    }
  }, [settings]);

  const handleChange = (key: string, value: string) => {
    setFormState((prev) => ({ ...prev, [key]: value }));
  };

  const handleSaveAll = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      setStatusMsg("Saving system configurations...");
      await saveSettings(formState);
      setStatusMsg("All configurations saved successfully!");
    } catch (err: any) {
      setStatusMsg(`Save failed: ${err.message}`);
    } finally {
      setTimeout(() => setStatusMsg(""), 4000);
    }
  };

  const handleAddChannel = async (e: React.FormEvent) => {
    e.preventDefault();
    const credsObj = newChannel.platform === "instagram" ? instaCreds : ytCreds;
    try {
      await createChannel({
        platform: newChannel.platform,
        name: newChannel.name,
        credentials_json: JSON.stringify(credsObj),
      });
      setNewChannel({ platform: "instagram", name: "" });
      setInstaCreds({ accessToken: "", instagramBusinessAccountId: "" });
      setYtCreds({ clientId: "", clientSecret: "", refreshToken: "" });
      setStatusMsg("Social channel connected!");
    } catch (err: any) {
      setStatusMsg(`Channel error: ${err.message}`);
    } finally {
      setTimeout(() => setStatusMsg(""), 4000);
    }
  };

  if (isLoading) {
    return (
      <div className="flex items-center justify-center h-full text-xs font-mono text-slate-400">
        Loading system configurations...
      </div>
    );
  }

  return (
    <div className="p-6 md:p-10 space-y-8 max-w-5xl mx-auto">
      {/* Header */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 border-b border-slate-200 pb-6">
        <div>
          <h1 className="text-2xl md:text-3xl font-extrabold text-slate-800 tracking-tight flex items-center gap-3">
            <Settings className="w-6 h-6 text-indigo-600" />
            System Settings & Integrations
          </h1>
          <p className="text-sm text-slate-500 mt-1 font-sans">
            Configure AI models, Whisper transcription engines, GPU hardware acceleration, and social media channels.
          </p>
        </div>

        {statusMsg && <span className="text-xs font-mono text-indigo-600 animate-pulse">{statusMsg}</span>}
      </div>

      {/* Settings Sub-Tab Navigation */}
      <div className="flex border-b border-slate-200 bg-slate-50 p-1 rounded-xl">
        {[
          { id: "global", label: "Global AI Preferences", icon: Cpu },
          { id: "credentials", label: "AI Credentials", icon: Key },
          { id: "audio", label: "Whisper & Media", icon: Sliders },
          { id: "storage", label: "Local Storage", icon: HardDrive },
          { id: "publishing", label: "Social Accounts", icon: Share2 },
        ].map((tab) => {
          const Icon = tab.icon;
          const isActive = activeSubTab === tab.id;
          return (
            <button
              key={tab.id}
              onClick={() => setActiveSubTab(tab.id as any)}
              className={`flex-1 py-2.5 text-xs font-mono font-medium rounded-lg transition-all flex items-center justify-center gap-2 ${
                isActive
                  ? "bg-indigo-600 text-white shadow-md"
                  : "text-slate-500 hover:text-slate-800 hover:bg-slate-100/50"
              }`}
            >
              <Icon className="w-3.5 h-3.5" />
              <span className="hidden sm:inline">{tab.label}</span>
            </button>
          );
        })}
      </div>

      {/* Main Settings Form */}
      <form onSubmit={handleSaveAll} className="space-y-6">
        {/* TAB 1: Global AI Preferences */}
        {activeSubTab === "global" && (
          <Card className="bg-white border border-slate-200">
            <CardHeader>
              <CardTitle className="text-slate-800">Global AI Preferences</CardTitle>
              <CardDescription className="text-slate-500">Select primary LLM provider and automatic fallback chain order.</CardDescription>
            </CardHeader>
            <CardContent className="space-y-6">
              <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                <div className="space-y-1.5">
                  <label className="block text-xs font-mono uppercase tracking-wider text-slate-550">
                    Primary LLM Provider
                  </label>
                  <select
                    value={formState.llm_provider || "OpenAI"}
                    onChange={(e) => handleChange("llm_provider", e.target.value)}
                    className="w-full bg-slate-50 border border-slate-200 text-slate-800 rounded-lg p-2.5 text-sm"
                  >
                    <option value="OpenAI">OpenAI (GPT-4o)</option>
                    <option value="Gemini">Google Gemini (Gemini 2.5 Flash)</option>
                    <option value="Ollama">Ollama (Offline Local Models)</option>
                    <option value="OpenRouter">OpenRouter (Proxy Endpoint)</option>
                  </select>
                </div>

                <div className="space-y-1.5">
                  <label className="block text-xs font-mono uppercase tracking-wider text-slate-555">
                    LLM Temperature ({formState.llm_temperature || "0.5"})
                  </label>
                  <input
                    type="range"
                    min="0"
                    max="1"
                    step="0.1"
                    value={formState.llm_temperature || "0.5"}
                    onChange={(e) => handleChange("llm_temperature", e.target.value)}
                    className="w-full accent-indigo-600 mt-2"
                  />
                </div>
              </div>

              <Input
                label="Automatic Fallback Chain Order"
                value={formState.fallback_chain || "Gemini,OpenAI,Ollama"}
                onChange={(e) => handleChange("fallback_chain", e.target.value)}
              />

              <div className="grid grid-cols-1 md:grid-cols-3 gap-6 pt-4 border-t border-slate-100">
                <div className="space-y-1.5">
                  <Input
                    label="Max Clips per Project"
                    type="number"
                    min="1"
                    max="50"
                    value={formState.max_clips_per_project || "5"}
                    onChange={(e) => handleChange("max_clips_per_project", e.target.value)}
                  />
                </div>

                <div className="space-y-1.5">
                  <Input
                    label="Min Virality Score Threshold"
                    type="text"
                    value={formState.min_virality_score || "85.0"}
                    onChange={(e) => handleChange("min_virality_score", e.target.value)}
                  />
                </div>

                <div className="space-y-1.5 flex flex-col justify-end pb-3">
                  <label className="flex items-center gap-2.5 text-xs font-mono font-medium uppercase tracking-wider text-slate-500 select-none cursor-pointer">
                    <input
                      type="checkbox"
                      checked={formState.only_best_viral_clips === "true"}
                      onChange={(e) => handleChange("only_best_viral_clips", e.target.checked ? "true" : "false")}
                      className="rounded border-slate-300 text-indigo-600 focus:ring-indigo-500 w-4 h-4"
                    />
                    Only Best Viral Clips
                  </label>
                </div>
              </div>
            </CardContent>
          </Card>
        )}

        {/* TAB 2: AI Credentials */}
        {activeSubTab === "credentials" && (
          <div className="space-y-6">
            <Card className="bg-white border border-slate-200">
              <CardHeader>
                <CardTitle className="text-slate-800">OpenAI Settings</CardTitle>
              </CardHeader>
              <CardContent className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <Input
                  label="OpenAI API Key"
                  type="password"
                  value={formState.openai_api_key || ""}
                  onChange={(e) => handleChange("openai_api_key", e.target.value)}
                  placeholder="sk-proj-..."
                />
                <Input
                  label="OpenAI Model"
                  value={formState.openai_model || "gpt-4o"}
                  onChange={(e) => handleChange("openai_model", e.target.value)}
                />
              </CardContent>
            </Card>

            <Card className="bg-white border border-slate-200">
              <CardHeader>
                <CardTitle className="text-slate-800">Google Gemini Settings</CardTitle>
              </CardHeader>
              <CardContent className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <Input
                  label="Gemini API Key"
                  type="password"
                  value={formState.gemini_api_key || ""}
                  onChange={(e) => handleChange("gemini_api_key", e.target.value)}
                  placeholder="AIzaSy..."
                />
                <Input
                  label="Gemini Model"
                  value={formState.gemini_model || "gemini-2.5-flash"}
                  onChange={(e) => handleChange("gemini_model", e.target.value)}
                />
              </CardContent>
            </Card>

            <Card className="bg-white border border-slate-200">
              <CardHeader>
                <CardTitle className="text-slate-800">Ollama Local Settings</CardTitle>
              </CardHeader>
              <CardContent className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <Input
                  label="Ollama Base URL"
                  value={formState.ollama_base_url || "http://localhost:11434/v1"}
                  onChange={(e) => handleChange("ollama_base_url", e.target.value)}
                />
                <Input
                  label="Ollama Model Name"
                  value={formState.ollama_model || "qwen2.5:7b"}
                  onChange={(e) => handleChange("ollama_model", e.target.value)}
                />
              </CardContent>
            </Card>
          </div>
        )}

        {/* TAB 3: Whisper & Media */}
        {activeSubTab === "audio" && (
          <Card className="bg-white border border-slate-200">
            <CardHeader>
              <CardTitle className="text-slate-800">Whisper & Video Presets</CardTitle>
            </CardHeader>
            <CardContent className="grid grid-cols-1 md:grid-cols-2 gap-6">
              <div className="space-y-1.5">
                <label className="block text-xs font-mono uppercase tracking-wider text-slate-550">
                  Whisper Model Size
                </label>
                <select
                  value={formState.whisper_model || "base"}
                  onChange={(e) => handleChange("whisper_model", e.target.value)}
                  className="w-full bg-slate-50 border border-slate-200 text-slate-800 rounded-lg p-2.5 text-sm"
                >
                  <option value="tiny">Tiny (Fastest)</option>
                  <option value="base">Base (Recommended)</option>
                  <option value="small">Small (High Accuracy)</option>
                  <option value="medium">Medium</option>
                  <option value="large">Large (Highest Precision)</option>
                </select>
              </div>

              <div className="space-y-1.5">
                <label className="block text-xs font-mono uppercase tracking-wider text-slate-550">
                  Hardware Acceleration
                </label>
                <select
                  value={formState.hardware_acceleration || "auto"}
                  onChange={(e) => handleChange("hardware_acceleration", e.target.value)}
                  className="w-full bg-slate-50 border border-slate-200 text-slate-800 rounded-lg p-2.5 text-sm"
                >
                  <option value="auto">Auto-detect Hardware</option>
                  <option value="gpu">Apple Silicon Metal (Videotoolbox)</option>
                  <option value="cpu">Software CPU Only (libx264)</option>
                </select>
              </div>
            </CardContent>
          </Card>
        )}

        {/* Save Bar */}
        <div className="flex justify-end pt-4 border-t border-slate-200">
          <Button type="submit" variant="primary" isLoading={isSaving} leftIcon={<CheckCircle2 className="w-4 h-4" />}>
            Save All Settings
          </Button>
        </div>
      </form>
    </div>
  );
}
