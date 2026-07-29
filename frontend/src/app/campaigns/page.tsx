"use client";

import { useState } from "react";
import { FileText, Upload, Trash2, CheckCircle2, AlertCircle, Hash, Sparkles } from "lucide-react";
import { useCampaigns } from "@/hooks";
import { Campaign } from "@/types";
import { Card, CardHeader, CardTitle, CardDescription, CardContent } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Input } from "@/components/ui/input";

export default function CampaignsPage() {
  const { data: campaigns = [], isLoading, uploadBrief, isUploading, deleteCampaign } = useCampaigns();

  const [selectedCampaign, setSelectedCampaign] = useState<Campaign | null>(null);
  const [name, setName] = useState("");
  const [briefFile, setBriefFile] = useState<File | null>(null);
  const [statusMsg, setStatusMsg] = useState("");

  const activeCampaign = selectedCampaign || (campaigns.length > 0 ? campaigns[0] : null);

  const handleUpload = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!briefFile) return;

    try {
      setStatusMsg("AI extracting campaign compliance rules from brief document...");
      const created = await uploadBrief({ name, file: briefFile });
      setName("");
      setBriefFile(null);
      setSelectedCampaign(created);
      setStatusMsg("Brief ingested & rules stored!");
    } catch (err: any) {
      setStatusMsg(`Brief processing failed: ${err.message}`);
    } finally {
      setTimeout(() => setStatusMsg(""), 5000);
    }
  };

  return (
    <div className="p-6 md:p-10 space-y-8 max-w-7xl mx-auto">
      {/* Header */}
      <div className="border-b border-slate-200 pb-6">
        <h1 className="text-2xl md:text-3xl font-extrabold text-slate-800 tracking-tight flex items-center gap-3">
          <FileText className="w-6 h-6 text-indigo-600" />
          Campaign Brief & Rules Engine
        </h1>
        <p className="text-sm text-slate-500 mt-1 font-sans">
          Upload PDF or Word brand brief specifications. AI automatically extracts required brand mentions, hashtags, and overlay text constraints.
        </p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
        {/* Left Column: Brief Ingest Form & Stored List (1 Col) */}
        <div className="space-y-6">
          {/* Brief Upload Card */}
          <Card className="bg-white border border-slate-200">
            <CardHeader>
              <CardTitle className="text-slate-800">Ingest Brief Document</CardTitle>
              <CardDescription className="text-slate-500">PDF, DOCX, or TXT format.</CardDescription>
            </CardHeader>
            <CardContent>
              <form onSubmit={handleUpload} className="space-y-4">
                <Input
                  label="Campaign Name (Optional)"
                  placeholder="e.g. TikTok Content Rewards 2026"
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                />

                <div className="space-y-1.5">
                  <label className="block text-xs font-mono uppercase tracking-wider text-slate-500">
                    Brief File
                  </label>
                  <div className="border border-dashed border-slate-200 hover:border-indigo-500/50 rounded-xl p-6 text-center bg-slate-50 hover:bg-slate-100/50 transition-all relative flex flex-col items-center justify-center cursor-pointer">
                    <input
                      type="file"
                      accept=".pdf,.docx,.doc,.txt"
                      onChange={(e) => setBriefFile(e.target.files?.[0] || null)}
                      required
                      className="absolute inset-0 opacity-0 cursor-pointer"
                    />
                    <Upload className="w-6 h-6 text-indigo-600 mb-1" />
                    <span className="text-xs font-semibold text-slate-700">
                      {briefFile ? briefFile.name : "Select brief document"}
                    </span>
                  </div>
                </div>

                <Button
                  type="submit"
                  variant="primary"
                  className="w-full"
                  isLoading={isUploading}
                  leftIcon={<Sparkles className="w-4 h-4" />}
                >
                  Extract Compliance Rules
                </Button>

                {statusMsg && <p className="text-xs font-mono text-center text-indigo-600">{statusMsg}</p>}
              </form>
            </CardContent>
          </Card>

          {/* Stored Campaigns */}
          <Card className="bg-white border border-slate-200">
            <CardHeader>
              <CardTitle className="text-slate-800">Stored Campaigns ({campaigns.length})</CardTitle>
            </CardHeader>
            <CardContent className="p-3 space-y-2">
              {isLoading ? (
                <div className="p-4 text-center text-xs font-mono text-slate-400">Loading campaigns...</div>
              ) : campaigns.length === 0 ? (
                <p className="p-4 text-center text-xs font-mono text-slate-400">No campaign briefs stored.</p>
              ) : (
                campaigns.map((c) => (
                  <div
                    key={c.id}
                    onClick={() => setSelectedCampaign(c)}
                    className={`p-3 rounded-xl border text-left cursor-pointer transition-all flex items-center justify-between ${
                      activeCampaign?.id === c.id
                        ? "bg-indigo-50 border-indigo-300 text-indigo-950 shadow-sm"
                        : "bg-slate-50 border-slate-200 hover:bg-slate-100/50 text-slate-700"
                    }`}
                  >
                    <div>
                      <h4 className="font-semibold text-xs text-slate-800">{c.name}</h4>
                      <span className="text-[9px] font-mono text-slate-450">
                        {new Date(c.created_at).toLocaleDateString()}
                      </span>
                    </div>

                    <Button
                      variant="ghost"
                      size="sm"
                      onClick={(e) => {
                        e.stopPropagation();
                        deleteCampaign(c.id);
                      }}
                      className="hover:text-rose-600 p-1"
                    >
                      <Trash2 className="w-3.5 h-3.5" />
                    </Button>
                  </div>
                ))
              )}
            </CardContent>
          </Card>
        </div>

        {/* Right Column: Rule Inspector Matrix (2 Cols) */}
        <div className="lg:col-span-2">
          {activeCampaign ? (
            <Card className="space-y-6 p-6 bg-white border border-slate-200">
              <div className="border-b border-slate-200 pb-4 flex justify-between items-center">
                <div>
                  <h3 className="text-xl font-bold text-slate-800">{activeCampaign.name}</h3>
                  <span className="text-[10px] font-mono text-slate-400">
                    Rules parsed on {new Date(activeCampaign.created_at).toLocaleString()}
                  </span>
                </div>
                <Badge variant="success" size="sm">Rules Active</Badge>
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                {/* Brand Mentions */}
                <div className="p-4 bg-slate-50 border border-slate-200 rounded-xl space-y-2">
                  <h4 className="text-xs font-mono font-bold uppercase tracking-wider text-slate-500">
                    Brand Mentions
                  </h4>
                  <div className="flex flex-wrap gap-1.5">
                    {activeCampaign.brand_mentions ? (
                      activeCampaign.brand_mentions.split(",").map((b, i) => (
                        <Badge key={i} variant="info" size="sm">
                          {b.trim()}
                        </Badge>
                      ))
                    ) : (
                      <span className="text-xs font-mono text-slate-400">None specified</span>
                    )}
                  </div>
                </div>

                {/* Required Hashtags */}
                <div className="p-4 bg-slate-50 border border-slate-200 rounded-xl space-y-2">
                  <h4 className="text-xs font-mono font-bold uppercase tracking-wider text-slate-500">
                    Required Hashtags
                  </h4>
                  <div className="flex flex-wrap gap-1.5">
                    {activeCampaign.required_hashtags ? (
                      activeCampaign.required_hashtags.split(",").map((h, i) => (
                        <Badge key={i} variant="default" size="sm">
                          {h.trim()}
                        </Badge>
                      ))
                    ) : (
                      <span className="text-xs font-mono text-slate-400">None specified</span>
                    )}
                  </div>
                </div>

                {/* Mandatory Overlay Text */}
                <div className="p-4 bg-slate-50 border border-slate-200 rounded-xl space-y-2">
                  <h4 className="text-xs font-mono font-bold uppercase tracking-wider text-slate-500">
                    Mandatory Captions & Overlay Text
                  </h4>
                  <ul className="list-disc pl-4 text-xs text-slate-600 space-y-1">
                    {activeCampaign.mandatory_text || activeCampaign.required_captions ? (
                      `${activeCampaign.mandatory_text || ""},${activeCampaign.required_captions || ""}`
                        .split(",")
                        .filter(Boolean)
                        .map((t, i) => <li key={i}>{t.trim()}</li>)
                    ) : (
                      <li className="font-mono text-slate-400">None specified</li>
                    )}
                  </ul>
                </div>

                {/* Duration */}
                <div className="p-4 bg-slate-50 border border-slate-200 rounded-xl space-y-2">
                  <h4 className="text-xs font-mono font-bold uppercase tracking-wider text-slate-500">
                    Duration Requirements
                  </h4>
                  <div className="text-xs font-mono space-y-1 text-slate-650">
                    <div>Min Duration: <span className="text-slate-800 font-bold">{activeCampaign.min_duration || "None"}s</span></div>
                    <div>Max Duration: <span className="text-slate-800 font-bold">{activeCampaign.max_duration || "None"}s</span></div>
                  </div>
                </div>
              </div>

              {/* Raw Brief Text */}
              {activeCampaign.brief_text && (
                <div className="space-y-2">
                  <h4 className="text-xs font-mono font-bold uppercase tracking-wider text-slate-500">
                    Raw Document Text
                  </h4>
                  <div className="p-4 bg-slate-50 border border-slate-200 rounded-xl text-xs font-mono text-slate-600 max-h-60 overflow-y-auto leading-relaxed whitespace-pre-wrap">
                    {activeCampaign.brief_text}
                  </div>
                </div>
              )}
            </Card>
          ) : (
            <Card className="p-12 text-center text-slate-400 font-mono text-xs bg-white border border-slate-200">
              No active campaign selected. Upload a brief on the left.
            </Card>
          )}
        </div>
      </div>
    </div>
  );
}
