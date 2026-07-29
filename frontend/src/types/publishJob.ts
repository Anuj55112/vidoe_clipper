export interface PublishJob {
  id: number;
  clip_id: number;
  channel_id: number;
  status: "draft" | "scheduled" | "queued" | "publishing" | "published" | "failed";
  scheduled_time?: string | null;
  published_time?: string | null;
  platform_post_id?: string | null;
  platform_post_url?: string | null;
  error_message?: string | null;
  retry_count: number;
  views: number;
  likes: number;
  comments: number;
  shares: number;
  retention_data?: string | null;
  created_at: string;
  updated_at?: string | null;
  clip_title?: string | null;
  clip_thumbnail_path?: string | null;
}

export interface PublishJobCreate {
  clip_id: number;
  channel_id: number;
  scheduled_time?: string | null;
}
