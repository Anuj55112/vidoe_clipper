export interface Campaign {
  id: number;
  name: string;
  brief_text?: string | null;
  required_hashtags?: string | null;
  required_captions?: string | null;
  brand_mentions?: string | null;
  mandatory_text?: string | null;
  min_duration?: number | null;
  max_duration?: number | null;
  created_at: string;
}
