import { Clip } from "./clip";
import { QueueItem } from "./health";

export interface Project {
  id: number;
  name: string;
  source_type: "youtube" | "local";
  source_path_or_url: string;
  original_video_path?: string | null;
  audio_path?: string | null;
  transcript_json_path?: string | null;
  status: "pending" | "processing" | "completed" | "failed" | "paused";
  created_at: string;
  campaign_id?: number | null;
  clips?: Clip[];
  queue_items?: QueueItem[];
}

export interface ProjectGenerateRequest {
  campaign_id?: number | null;
}
