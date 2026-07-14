'use client';

import React, { useState, useEffect } from 'react';
import Link from 'next/link';

interface PublishJob {
  id: number;
  clip_id: number;
  channel_id: number;
  status: string;
  scheduled_time: string | null;
  published_time: string | null;
  platform_post_id: string | null;
  platform_post_url: string | null;
  error_message: string | null;
  retry_count: number;
  views: number;
  likes: number;
  comments: number;
  created_at: string;
}

interface Clip {
  id: number;
  project_id: number;
  title: string;
}

interface Project {
  id: number;
  name: string;
}

interface Channel {
  id: number;
  name: string;
  platform: string;
}

const API_BASE = 'http://127.0.0.1:8000/api';

export default function PostsPage() {
  const [jobs, setJobs] = useState<PublishJob[]>([]);
  const [clips, setClips] = useState<Record<number, Clip>>({});
  const [projects, setProjects] = useState<Record<number, Project>>({});
  const [channels, setChannels] = useState<Record<number, Channel>>({});
  const [isLoading, setIsLoading] = useState(true);

  const fetchData = async () => {
    try {
      const jobsRes = await fetch(`${API_BASE}/publish-jobs`);
      const channelsRes = await fetch(`${API_BASE}/channels`);
      const projectsRes = await fetch(`${API_BASE}/projects`);

      if (jobsRes.ok && channelsRes.ok && projectsRes.ok) {
        const jobsData: PublishJob[] = await jobsRes.json();
        const channelsData: Channel[] = await channelsRes.json();
        const projectsData: Project[] = await projectsRes.json();

        // Map channels
        const channelMap: Record<number, Channel> = {};
        channelsData.forEach(c => { channelMap[c.id] = c; });
        setChannels(channelMap);

        // Map projects
        const projectMap: Record<number, Project> = {};
        projectsData.forEach(p => { projectMap[p.id] = p; });
        setProjects(projectMap);

        // Fetch clip details for all jobs
        const clipMap: Record<number, Clip> = {};
        for (const job of jobsData) {
          if (!clipMap[job.clip_id]) {
            const clipRes = await fetch(`${API_BASE}/clips/${job.clip_id}`);
            if (clipRes.ok) {
              const clipData: Clip = await clipRes.json();
              clipMap[job.clip_id] = clipData;
            }
          }
        }
        setClips(clipMap);
        setJobs(jobsData);
      }
    } catch (err) {
      console.error('Error fetching publishing status data:', err);
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    fetchData();
    const interval = setInterval(fetchData, 8000); // refresh every 8s
    return () => clearInterval(interval);
  }, []);

  const handleCancelJob = async (jobId: number) => {
    if (!confirm('Are you sure you want to cancel and delete this scheduled post?')) return;
    try {
      const res = await fetch(`${API_BASE}/publish-jobs/${jobId}`, {
        method: 'DELETE',
      });
      if (res.ok) {
        setJobs(prev => prev.filter(j => j.id !== jobId));
      } else {
        alert('Failed to cancel the post job.');
      }
    } catch (err) {
      console.error(err);
    }
  };

  const getStatusBadge = (status: string) => {
    switch (status.toLowerCase()) {
      case 'published':
        return <span className="px-2 py-0.5 rounded text-[10px] font-bold font-mono bg-emerald-500/10 text-emerald-400 border border-emerald-500/20">PUBLISHED</span>;
      case 'publishing':
        return <span className="px-2 py-0.5 rounded text-[10px] font-bold font-mono bg-amber-500/10 text-amber-400 border border-amber-500/20 animate-pulse">POSTING</span>;
      case 'scheduled':
        return <span className="px-2 py-0.5 rounded text-[10px] font-bold font-mono bg-blue-500/10 text-blue-400 border border-blue-500/20">SCHEDULED</span>;
      case 'queued':
        return <span className="px-2 py-0.5 rounded text-[10px] font-bold font-mono bg-purple-500/10 text-purple-400 border border-purple-500/20 animate-pulse">QUEUED</span>;
      case 'failed':
        return <span className="px-2 py-0.5 rounded text-[10px] font-bold font-mono bg-rose-500/10 text-rose-400 border border-rose-500/20">FAILED</span>;
      default:
        return <span className="px-2 py-0.5 rounded text-[10px] font-bold font-mono bg-muted text-muted-foreground">DRAFT</span>;
    }
  };

  return (
    <div className="flex-1 flex flex-col h-full bg-background overflow-y-auto p-8 animate-fade-in">
      <div className="max-w-7xl mx-auto w-full space-y-8">
        <div className="flex justify-between items-center border-b border-border pb-5">
          <div>
            <h2 className="text-2xl font-bold text-white tracking-tight">Social Post Status</h2>
            <p className="text-sm text-muted-foreground mt-1">
              Monitor the upload queue, scheduled calendar slots, and active post metrics.
            </p>
          </div>
          <button 
            onClick={fetchData}
            className="px-4 py-2 bg-card hover:bg-muted text-white rounded-lg text-xs font-mono transition-colors border border-border"
          >
            REFRESH
          </button>
        </div>

        {isLoading ? (
          <div className="flex justify-center py-20">
            <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-accent"></div>
          </div>
        ) : jobs.length === 0 ? (
          <div className="bg-card border border-border rounded-xl p-12 text-center text-muted-foreground">
            <svg className="w-12 h-12 mx-auto mb-4 text-border" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" d="M12 19l9 2-9-18-9 18 9-2zm0 0v-8" />
            </svg>
            <p className="text-sm">No publishing jobs have been scheduled or queued yet.</p>
            <p className="text-xs mt-1 text-muted-foreground/60">Generate clips and schedule them from your project dashboard.</p>
          </div>
        ) : (
          <div className="bg-card border border-border rounded-xl overflow-hidden shadow-xl">
            <table className="w-full text-left border-collapse">
              <thead>
                <tr className="border-b border-border bg-muted/40 font-mono text-[10px] uppercase text-muted-foreground tracking-wider">
                  <th className="px-6 py-4">Clip Info</th>
                  <th className="px-6 py-4">Channel</th>
                  <th className="px-6 py-4">Schedule Time</th>
                  <th className="px-6 py-4">Status</th>
                  <th className="px-6 py-4 text-right">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border/60 text-sm">
                {jobs.map((job) => {
                  const clip = clips[job.clip_id];
                  const project = clip ? projects[clip.project_id] : null;
                  const channel = channels[job.channel_id];
                  
                  return (
                    <tr key={job.id} className="hover:bg-muted/10 transition-colors">
                      {/* Clip Name */}
                      <td className="px-6 py-4">
                        <div className="font-semibold text-white">
                          {clip ? clip.title : `Clip #${job.clip_id}`}
                        </div>
                        {project && (
                          <div className="text-xs text-muted-foreground mt-0.5">
                            Project: <Link href={`/projects/${project.id}`} className="hover:text-accent-blue underline">{project.name}</Link>
                          </div>
                        )}
                      </td>

                      {/* Channel */}
                      <td className="px-6 py-4 font-mono text-xs">
                        {channel ? (
                          <div className="flex flex-col">
                            <span className="text-white font-medium">{channel.name}</span>
                            <span className="text-[10px] text-muted-foreground uppercase">{channel.platform}</span>
                          </div>
                        ) : (
                          <span className="text-muted-foreground">Unknown Channel</span>
                        )}
                      </td>

                      {/* Schedule/Publish Time */}
                      <td className="px-6 py-4 font-mono text-xs text-muted-foreground">
                        {job.status === 'published' && job.published_time ? (
                          <div className="flex flex-col text-emerald-400">
                            <span>Published At:</span>
                            <span>{new Date(job.published_time + 'Z').toLocaleString()}</span>
                          </div>
                        ) : job.scheduled_time ? (
                          new Date(job.scheduled_time + 'Z').toLocaleString()
                        ) : (
                          'Immediate'
                        )}
                      </td>

                      {/* Status & Error */}
                      <td className="px-6 py-4">
                        <div className="flex flex-col items-start gap-1">
                          {getStatusBadge(job.status)}
                          {job.error_message && (
                            <span className="text-[10px] text-rose-400 font-mono max-w-[250px] truncate" title={job.error_message}>
                              Err: {job.error_message}
                            </span>
                          )}
                        </div>
                      </td>

                      {/* Actions */}
                      <td className="px-6 py-4 text-right">
                        {job.status === 'published' && job.platform_post_url ? (
                          <a
                            href={job.platform_post_url}
                            target="_blank"
                            rel="noopener noreferrer"
                            className="inline-flex items-center gap-1.5 px-3 py-1.5 bg-accent-blue/15 hover:bg-accent-blue/25 text-accent-blue text-xs font-semibold rounded-md border border-accent-blue/20 transition-colors"
                          >
                            View Post
                            <svg className="w-3.5 h-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M10 6H6a2 2 0 00-2 2v10a2 2 0 002 2h10a2 2 0 002-2v-4M14 4h6m0 0v6m0-6L10 14" />
                            </svg>
                          </a>
                        ) : ['scheduled', 'failed', 'draft'].includes(job.status.toLowerCase()) ? (
                          <button
                            onClick={() => handleCancelJob(job.id)}
                            className="px-3 py-1.5 bg-rose-500/10 hover:bg-rose-500/20 text-rose-400 border border-rose-500/20 text-xs font-semibold rounded-md transition-colors"
                          >
                            Cancel
                          </button>
                        ) : (
                          <span className="text-xs text-muted-foreground">-</span>
                        )}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
