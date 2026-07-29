export interface Channel {
  id: number;
  platform: "instagram" | "youtube" | string;
  name: string;
  credentials_json: string;
  is_active: boolean;
  created_at: string;
}

export interface QueueItem {
  id: number;
  project_id: number;
  status: "pending" | "processing" | "completed" | "failed" | "paused";
  progress: number;
  current_step?: string | null;
  error_message?: string | null;
  created_at: string;
  updated_at: string;
  queue_position?: number | null;
}

export interface SystemHealth {
  status: string;
  database: string;
  ffmpeg: string;
  gpu: string;
  gpu_detail: string;
  whisper_model: string;
  llm_provider: string;
  queue: {
    pending: number;
    processing: number;
    total_active: number;
  };
  disk: {
    total_gb: number;
    free_gb: number;
    used_pct: number;
  };
  memory: {
    rss_mb: number;
  };
  worker_running: boolean;
  timestamp: string;
}

export interface SystemSetting {
  key: string;
  value: string;
}

export type SettingsDict = Record<string, string>;
