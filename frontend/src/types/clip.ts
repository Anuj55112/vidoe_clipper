export interface SubtitleWord {
  word: string;
  start: number;
  end: number;
}

export interface Clip {
  id: number;
  project_id: number;
  start_time: number;
  end_time: number;
  duration: number;
  hook_score: number;
  virality_score: number;
  retention_score: number;
  emotion_score: number;
  title?: string | null;
  tiktok_caption?: string | null;
  instagram_caption?: string | null;
  youtube_shorts_title?: string | null;
  hashtags?: string | null;
  status: "pending" | "rendering" | "completed" | "failed" | "paused";
  video_path?: string | null;
  thumbnail_path?: string | null;
  caption_style: "Alex Hormozi" | "Mr Beast" | "Minimal" | "Podcast";
  warnings?: string | null;
  subtitle_modifications?: string | null;
  music_path?: string | null;
  is_silence_removed: boolean;
  is_audio_normalized: boolean;
  is_voice_enhanced: boolean;
  is_copyright_bypass: boolean;
  prediction_json?: string | null;
  feature_vector_json?: string | null;
}

export interface ClipRerenderRequest {
  start_time?: number;
  end_time?: number;
  caption_style?: string;
  voice_enhance?: boolean;
  normalize_audio?: boolean;
  bypass_copyright?: boolean;
}
