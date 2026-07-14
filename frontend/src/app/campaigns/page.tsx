"use client";

import { useState, useEffect } from "react";

const API_BASE = "http://localhost:8000/api";

interface Campaign {
  id: number;
  name: string;
  brief_text?: string;
  required_hashtags?: string;
  required_captions?: string;
  brand_mentions?: string;
  mandatory_text?: string;
  min_duration?: number;
  max_duration?: number;
  created_at: string;
}

export default function CampaignsPage() {
  const [campaigns, setCampaigns] = useState<Campaign[]>([]);
  const [selectedCampaign, setSelectedCampaign] = useState<Campaign | null>(null);
  
  // Form states
  const [name, setName] = useState("");
  const [briefFile, setBriefFile] = useState<File | null>(null);
  
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [statusMessage, setStatusMessage] = useState("");
  const [isLoading, setIsLoading] = useState(true);

  const fetchCampaigns = async () => {
    try {
      const res = await fetch(`${API_BASE}/campaigns`);
      if (res.ok) {
        const data = await res.json();
        setCampaigns(data);
        if (data.length > 0 && !selectedCampaign) {
          setSelectedCampaign(data[0]);
        }
      }
    } catch (err) {
      console.error(err);
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    fetchCampaigns();
  }, []);

  const handleUpload = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!briefFile) return;

    setIsSubmitting(true);
    setStatusMessage("Extracting rules using GPT-4o...");

    try {
      const formData = new FormData();
      formData.append("name", name);
      formData.append("file", briefFile);

      const response = await fetch(`${API_BASE}/campaigns/upload`, {
        method: "POST",
        body: formData
      });

      if (!response.ok) {
        const errData = await response.json();
        throw new Error(errData.detail || "Failed to process campaign brief");
      }

      const campaign = await response.json();
      setName("");
      setBriefFile(null);
      fetchCampaigns();
      setSelectedCampaign(campaign);
      setStatusMessage("Campaign processed and rules stored successfully!");
      setTimeout(() => setStatusMessage(""), 4000);
    } catch (err: any) {
      setStatusMessage(`Error: ${err.message}`);
    } finally {
      setIsSubmitting(false);
    }
  };

  const handleDelete = async (id: number) => {
    if (!confirm("Are you sure you want to delete this campaign brief?")) return;
    try {
      const res = await fetch(`${API_BASE}/campaigns/${id}`, { method: "DELETE" });
      if (res.ok) {
        fetchCampaigns();
        if (selectedCampaign?.id === id) {
          setSelectedCampaign(null);
        }
      }
    } catch (err) {
      console.error(err);
    }
  };

  if (isLoading) {
    return (
      <div className="flex-1 flex items-center justify-center text-sm font-mono text-muted-foreground">
        Loading local campaign briefs...
      </div>
    );
  }

  return (
    <div className="flex-1 overflow-y-auto p-8 space-y-8 max-w-7xl mx-auto w-full">
      <div className="border-b border-border pb-6">
        <h2 className="text-2xl font-bold tracking-tight text-white">Campaign Rules Mode</h2>
        <p className="text-muted-foreground text-sm">
          Upload PDF/Word brief specifications. AI will extract mentions, hashtags, and validate clip conformity.
        </p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
        {/* Left Column - List and Upload Form */}
        <div className="lg:col-col-1 space-y-6">
          {/* Brief Upload Card */}
          <div className="bg-card border border-card-border rounded-xl p-6">
            <h3 className="text-sm font-bold text-white uppercase tracking-wider font-mono mb-4">
              Ingest Brief Document
            </h3>
            
            <form onSubmit={handleUpload} className="space-y-4">
              <div className="space-y-1.5">
                <label className="text-xs text-muted-foreground font-medium">CAMPAIGN NAME (OPTIONAL)</label>
                <input
                  type="text"
                  placeholder="e.g. TikTok Content Rewards 2026"
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  className="w-full bg-input border border-border rounded-lg px-4 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-ring text-white placeholder-muted-foreground"
                />
              </div>

              <div className="space-y-1.5">
                <label className="text-xs text-muted-foreground font-medium">BRIEF FILE (PDF, DOCX, TXT)</label>
                <div className="border border-dashed border-border hover:border-accent/40 rounded-lg p-6 text-center bg-input transition-colors relative flex flex-col items-center justify-center cursor-pointer">
                  <input
                    type="file"
                    accept=".pdf,.docx,.doc,.txt"
                    onChange={(e) => setBriefFile(e.target.files?.[0] || null)}
                    required
                    className="absolute inset-0 opacity-0 cursor-pointer"
                  />
                  <svg className="w-8 h-8 text-muted-foreground mb-1" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth="1.5">
                    <path strokeLinecap="round" strokeLinejoin="round" d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
                  </svg>
                  <span className="text-xs font-semibold text-white">
                    {briefFile ? briefFile.name : "Select brief file"}
                  </span>
                </div>
              </div>

              <button
                type="submit"
                disabled={isSubmitting}
                className="w-full py-2 bg-accent hover:opacity-90 active:scale-95 text-xs font-bold uppercase rounded-lg text-white disabled:opacity-50 flex items-center justify-center gap-2"
              >
                {isSubmitting ? "Extracting..." : "Process Brief with AI"}
              </button>
            </form>
            
            {statusMessage && (
              <p className="mt-2.5 text-[10px] font-mono text-center text-accent">{statusMessage}</p>
            )}
          </div>

          {/* Stored Campaigns */}
          <div className="bg-card border border-card-border rounded-xl p-6">
            <h3 className="text-sm font-bold text-white uppercase tracking-wider font-mono mb-4">
              Stored Campaigns
            </h3>
            {campaigns.length === 0 ? (
              <p className="text-xs text-muted-foreground">No campaign briefs processed yet.</p>
            ) : (
              <div className="space-y-2 max-h-[300px] overflow-y-auto">
                {campaigns.map((c) => (
                  <div
                    key={c.id}
                    onClick={() => setSelectedCampaign(c)}
                    className={`p-3 rounded-lg border text-left cursor-pointer transition-all flex justify-between items-center ${
                      selectedCampaign?.id === c.id
                        ? "border-accent bg-accent/10"
                        : "border-border bg-muted/30 hover:bg-muted/75"
                    }`}
                  >
                    <div>
                      <h4 className="font-semibold text-xs text-white">{c.name}</h4>
                      <span className="text-[9px] text-muted-foreground font-mono">
                        {new Date(c.created_at).toLocaleDateString()}
                      </span>
                    </div>
                    <button
                      onClick={(e) => {
                        e.stopPropagation();
                        handleDelete(c.id);
                      }}
                      className="text-[10px] text-rose-400 hover:text-rose-300 font-semibold px-2 py-1 rounded hover:bg-rose-500/10"
                    >
                      Delete
                    </button>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>

        {/* Right Column (Col-span 2) - Selected Campaign Details */}
        <div className="lg:col-span-2">
          {selectedCampaign ? (
            <div className="bg-card border border-card-border rounded-xl p-6 space-y-6">
              <div className="flex justify-between items-start border-b border-border pb-4">
                <div>
                  <h3 className="text-xl font-bold text-white">{selectedCampaign.name}</h3>
                  <span className="text-[10px] font-mono text-muted-foreground">
                    Rules generated on {new Date(selectedCampaign.created_at).toLocaleString()}
                  </span>
                </div>
              </div>

              {/* Extracted Rules Grid */}
              <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                {/* Brand Mentions */}
                <div className="p-4 bg-muted/20 border border-border rounded-lg space-y-2">
                  <h4 className="text-xs font-bold text-white font-mono uppercase tracking-wider">
                    Brand Mentions
                  </h4>
                  <div className="flex flex-wrap gap-1.5">
                    {selectedCampaign.brand_mentions ? (
                      selectedCampaign.brand_mentions.split(",").map((item, i) => (
                        <span key={i} className="px-2 py-0.5 rounded bg-accent/20 border border-accent/30 text-[10px] text-accent font-semibold">
                          {item.trim()}
                        </span>
                      ))
                    ) : (
                      <span className="text-xs text-muted-foreground font-mono">None specified</span>
                    )}
                  </div>
                </div>

                {/* Required Hashtags */}
                <div className="p-4 bg-muted/20 border border-border rounded-lg space-y-2">
                  <h4 className="text-xs font-bold text-white font-mono uppercase tracking-wider">
                    Required Hashtags
                  </h4>
                  <div className="flex flex-wrap gap-1.5">
                    {selectedCampaign.required_hashtags ? (
                      selectedCampaign.required_hashtags.split(",").map((item, i) => (
                        <span key={i} className="px-2 py-0.5 rounded bg-accent-blue/20 border border-accent-blue/30 text-[10px] text-accent-blue font-semibold">
                          {item.trim()}
                        </span>
                      ))
                    ) : (
                      <span className="text-xs text-muted-foreground font-mono">None specified</span>
                    )}
                  </div>
                </div>

                {/* Mandatory overlay text / phrases */}
                <div className="p-4 bg-muted/20 border border-border rounded-lg space-y-2">
                  <h4 className="text-xs font-bold text-white font-mono uppercase tracking-wider">
                    Mandatory Captions & Overlay Text
                  </h4>
                  <ul className="list-disc pl-4 text-xs text-muted-foreground space-y-1">
                    {selectedCampaign.mandatory_text || selectedCampaign.required_captions ? (
                      `${selectedCampaign.mandatory_text || ""},${selectedCampaign.required_captions || ""}`
                        .split(",")
                        .filter((x) => x.trim())
                        .map((item, i) => <li key={i}>{item.trim()}</li>)
                    ) : (
                      <li className="font-mono text-muted-foreground">None specified</li>
                    )}
                  </ul>
                </div>

                {/* Video Duration Limits */}
                <div className="p-4 bg-muted/20 border border-border rounded-lg space-y-2">
                  <h4 className="text-xs font-bold text-white font-mono uppercase tracking-wider">
                    Duration Requirements
                  </h4>
                  <div className="space-y-1.5 text-xs text-muted-foreground">
                    <div className="flex justify-between">
                      <span>Minimum Duration:</span>
                      <span className="font-mono font-bold text-white">
                        {selectedCampaign.min_duration ? `${selectedCampaign.min_duration}s` : "None"}
                      </span>
                    </div>
                    <div className="flex justify-between">
                      <span>Maximum Duration:</span>
                      <span className="font-mono font-bold text-white">
                        {selectedCampaign.max_duration ? `${selectedCampaign.max_duration}s` : "None"}
                      </span>
                    </div>
                  </div>
                </div>
              </div>

              {/* Full Raw Brief text */}
              {selectedCampaign.brief_text && (
                <div className="space-y-2">
                  <h4 className="text-xs font-bold text-white font-mono uppercase tracking-wider">
                    Original Brief Document Text
                  </h4>
                  <div className="p-4 bg-black/50 border border-border rounded-lg max-h-[250px] overflow-y-auto text-[11px] font-mono text-muted-foreground leading-relaxed whitespace-pre-wrap">
                    {selectedCampaign.brief_text}
                  </div>
                </div>
              )}
            </div>
          ) : (
            <div className="bg-card border border-card-border rounded-xl p-12 text-center text-muted-foreground">
              <svg className="w-12 h-12 mx-auto mb-2 text-border" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
              </svg>
              <h4 className="font-semibold text-white">No active campaign selected</h4>
              <p className="text-xs mt-1">Upload a campaign brief on the left to extract auto-enforcement guidelines.</p>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
