import {
  Project,
  Clip,
  Campaign,
  PublishJob,
  PublishJobCreate,
  QueueItem,
  SystemHealth,
  SystemSetting,
  Channel,
  ClipRerenderRequest
} from "@/types";

export const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8000/api";
export const MEDIA_BASE = process.env.NEXT_PUBLIC_MEDIA_URL || "http://127.0.0.1:8000";

export class ApiError extends Error {
  status: number;
  data: any;

  constructor(message: string, status: number, data?: any) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.data = data;
  }
}

async function request<T>(
  endpoint: string,
  options: RequestInit = {},
  timeoutMs: number = 15000
): Promise<T> {
  const controller = new AbortController();
  const id = setTimeout(() => controller.abort(), timeoutMs);

  const config: RequestInit = {
    ...options,
    signal: controller.signal,
    headers: {
      "Content-Type": "application/json",
      ...options.headers,
    },
  };

  if (options.body instanceof FormData) {
    // Let browser set multipart content-type boundary
    delete (config.headers as any)["Content-Type"];
  }

  try {
    const url = endpoint.startsWith("http") ? endpoint : `${API_BASE}${endpoint}`;
    const response = await fetch(url, config);
    clearTimeout(id);

    if (!response.ok) {
      const errorText = await response.text();
      let errorData;
      try {
        errorData = JSON.parse(errorText);
      } catch {
        errorData = { detail: errorText };
      }
      throw new ApiError(
        errorData.detail || `Request failed with status ${response.status}`,
        response.status,
        errorData
      );
    }

    if (response.status === 24) return {} as T;
    const text = await response.text();
    return text ? JSON.parse(text) : ({} as T);
  } catch (err: any) {
    clearTimeout(id);
    if (err.name === "AbortError") {
      throw new ApiError("Request timed out", 408);
    }
    if (err instanceof ApiError) throw err;
    throw new ApiError(err.message || "Network connection error", 500);
  }
}

export const api = {
  // Helper for absolute media URLs
  getMediaUrl: (path?: string | null): string => {
    if (!path) return "";
    if (path.startsWith("http")) return path;
    
    // Convert absolute filesystem paths to static media route
    const match = path.match(/ScrollStopAI\/(.+)$/i);
    if (match && match[1]) {
      return `${MEDIA_BASE}/media/${match[1]}`;
    }
    
    return `${MEDIA_BASE}${path.startsWith("/") ? "" : "/"}${path}`;
  },

  // Health
  getHealth: (): Promise<SystemHealth> => request<SystemHealth>("/health"),

  // Projects
  getProjects: (): Promise<Project[]> => request<Project[]>("/projects"),
  getProject: (id: number): Promise<Project> => request<Project>(`/projects/${id}`),
  createProject: (data: { name: string; source_type: string; source_path_or_url: string; campaign_id?: number | null }): Promise<Project> =>
    request<Project>("/projects", { method: "POST", body: JSON.stringify(data) }),
  uploadVideo: (name: string, file: File): Promise<Project> => {
    const formData = new FormData();
    formData.append("name", name);
    formData.append("file", file);
    return request<Project>("/projects/upload-video", { method: "POST", body: formData }, 60000);
  },
  generateProjectClips: (id: number, campaign_id?: number | null): Promise<QueueItem> =>
    request<QueueItem>(`/projects/${id}/generate`, { method: "POST", body: JSON.stringify({ campaign_id }) }),
  getProjectQueue: (id: number): Promise<QueueItem> => request<QueueItem>(`/projects/${id}/queue`),
  deleteProject: (id: number): Promise<{ status: string }> => request<{ status: string }>(`/projects/${id}`, { method: "DELETE" }),

  // Clips
  getClip: (id: number): Promise<Clip> => request<Clip>(`/clips/${id}`),
  updateClip: (id: number, data: Partial<Clip>): Promise<Clip> =>
    request<Clip>(`/clips/${id}`, { method: "PUT", body: JSON.stringify(data) }),
  rerenderClip: (id: number, req: ClipRerenderRequest): Promise<Clip> =>
    request<Clip>(`/clips/${id}/rerender`, { method: "POST", body: JSON.stringify(req) }),
  generateAICopywriter: (id: number): Promise<{ status: string; clip: Clip }> =>
    request<{ status: string; clip: Clip }>(`/clips/${id}/ai-writer`, { method: "POST" }),

  // Campaigns
  getCampaigns: (): Promise<Campaign[]> => request<Campaign[]>("/campaigns"),
  uploadCampaignBrief: (name: string, file: File): Promise<Campaign> => {
    const formData = new FormData();
    formData.append("name", name);
    formData.append("file", file);
    return request<Campaign>("/campaigns/upload", { method: "POST", body: formData }, 30000);
  },
  deleteCampaign: (id: number): Promise<{ status: string }> => request<{ status: string }>(`/campaigns/${id}`, { method: "DELETE" }),

  // Publish Jobs
  getPublishJobs: (): Promise<PublishJob[]> => request<PublishJob[]>("/publish-jobs"),
  createPublishJob: (data: PublishJobCreate): Promise<PublishJob> =>
    request<PublishJob>("/publish-jobs", { method: "POST", body: JSON.stringify(data) }),
  publishNow: (id: number): Promise<any> => request<any>(`/publish-jobs/${id}/publish-now`, { method: "POST" }),
  rescheduleJob: (id: number, scheduled_time: string): Promise<PublishJob> =>
    request<PublishJob>(`/publish-jobs/${id}/reschedule`, { method: "PUT", body: JSON.stringify({ scheduled_time }) }),
  cancelJob: (id: number): Promise<{ status: string }> => request<{ status: string }>(`/publish-jobs/${id}`, { method: "DELETE" }),
  syncAnalytics: (id: number): Promise<PublishJob> => request<PublishJob>(`/publish-jobs/${id}/sync-analytics`, { method: "POST" }),

  // Channels
  getChannels: (): Promise<Channel[]> => request<Channel[]>("/channels"),
  createChannel: (data: { platform: string; name: string; credentials_json: string }): Promise<Channel> =>
    request<Channel>("/channels", { method: "POST", body: JSON.stringify(data) }),
  deleteChannel: (id: number): Promise<{ status: string }> => request<{ status: string }>(`/channels/${id}`, { method: "DELETE" }),

  // Settings
  getSettings: (): Promise<SystemSetting[]> => request<SystemSetting[]>("/settings"),
  bulkUpdateSettings: (settings: Record<string, string>): Promise<{ status: string; saved: number }> =>
    request<{ status: string; saved: number }>("/settings/bulk", { method: "PUT", body: JSON.stringify(settings) }),
};
