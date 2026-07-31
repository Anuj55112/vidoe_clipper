import json
import re
from pathlib import Path
from typing import Dict, Any, List, Optional
from app.services.llm_provider import LLMProvider

def _clean_and_parse_json(content: str) -> dict:
    if not content:
        raise ValueError("Empty LLM response")
    c = content.strip()
    if c.startswith("```"):
        c = re.sub(r"^```(?:json)?\s*", "", c, flags=re.IGNORECASE)
        c = re.sub(r"\s*```$", "", c)
    c = c.strip()
    try:
        return json.loads(c)
    except Exception:
        # Fix trailing commas before closing braces
        fixed = re.sub(r",\s*([\]}])", r"\1", c)
        try:
            return json.loads(fixed)
        except Exception:
            # Fallback regex extraction of JSON object
            match = re.search(r"\{.*\}", c, re.DOTALL)
            if match:
                extracted = match.group(0)
                try:
                    return json.loads(extracted)
                except Exception:
                    fixed_ext = re.sub(r",\s*([\]}])", r"\1", extracted)
                    return json.loads(fixed_ext)
            raise

class LLMAnalyzer:
    @staticmethod
    def analyze_transcript(
        transcript_data: Dict[str, Any],
        llm: LLMProvider,
        campaign_rules: Optional[Dict[str, Any]] = None
    ) -> List[Dict[str, Any]]:
        """
        Sends the simplified transcript and optional campaign rules to the configured LLM provider
        to identify viral moments, score them, and output clip boundaries and metadata.
        """
        # Simplify transcript to save tokens
        simplified_segments = []
        for seg in transcript_data.get("segments", []):
            simplified_segments.append({
                "start": round(seg["start"], 2),
                "end": round(seg["end"], 2),
                "text": seg["text"].strip()
            })

        # Format campaign rules string if present
        campaign_str = "None"
        if campaign_rules:
            campaign_str = json.dumps(campaign_rules, indent=2)

        system_prompt = (
            "You are a world-class viral content strategist and short-form video editor "
            "who has generated over 500M+ views across YouTube Shorts, Instagram Reels, and TikTok. "
            "BE RUTHLESSLY SELECTIVE. Do NOT pick mediocre, boring, or average conversational moments. "
            "Reject greetings, small talk, filler words, and slow introductions. "
            "Only select moments with EXTREME viral potential: immediate high-curiosity hooks, "
            "intense emotional reactions, hilarious punchlines, controversial assertions, or mind-blowing insights."
        )

        chunk_size = 35
        chunks = [simplified_segments[i:i + chunk_size] for i in range(0, len(simplified_segments), chunk_size)]
        
        all_clips = []
        total_segments = len(simplified_segments)

        for chunk_idx, chunk_data in enumerate(chunks):
            print(f"Requesting clip selection from LLM for chunk {chunk_idx+1}/{len(chunks)} ({len(chunk_data)} segments)...")
            
            user_prompt = f"""
Analyze the following timestamped video transcript chunk and identify 3-5 high-potential short-form video clips (30 to 60 seconds each).

RULES:
1. "start_time" and "end_time" MUST match timestamps present in the provided transcript segments.
2. Clip duration MUST be between 30 and 60 seconds (ideal: 35-50s). DO NOT select short clips under 30 seconds.
3. Scores (hook_score, virality_score, retention_score, emotion_score) MUST be integers from 1 to 100 based on viral potential.
4. "hashtags" MUST be a string with AT LEAST 15 highly relevant hashtags (space separated). You MUST include specific hashtags containing the names of the people/speakers, key entities, and specific topics/controversies discussed in the clip, in addition to general viral hashtags (e.g., #shorts #reels). Both the captions and titles MUST also explicitly mention the key names and core subject matter of the clip.
5. "tiktok_caption" and "instagram_caption" MUST be professional, copywriter-grade descriptions based on the actual spoken content of the clip. They MUST include a hook line, a summary of the core story, emojis, a strong Call-To-Action (e.g., "Comment your thoughts!", "Share this with a friend!"), and the 15+ hashtags.
6. "title" and "youtube_shorts_title" MUST be hook-driven, high-curiosity headlines (all uppercase, maximum 6 words) naming the key subject or person of the clip.
7. "why_selected" MUST contain a detailed explanation AND an 'AI Self-Evaluation Scorecard' assessing the clip from 1-10 in 10 categories: Hook Strength, Curiosity, Story Flow, Visual Energy, Caption Readability, Audio Quality, Emotional Impact, Information Density, Completion Potential, and Share Potential, including a 1-sentence explanation for each score.

CAMPAIGN RULES (If specified, you MUST strictly follow duration, hashtags, and caption rules):
{campaign_str}

TRANSCRIPT CHUNK:
{json.dumps(chunk_data)}

Provide the output strictly as a JSON object with a root key "clips" containing an array of objects.
Follow this EXACT valid JSON structure with NO comments, NO markdown text outside the JSON, and double-quoted strings:
{{
  "clips": [
    {{
      "start_time": 12.5,
      "end_time": 45.0,
      "hook_score": 95,
      "virality_score": 92,
      "retention_score": 88,
      "emotion_score": 90,
      "title": "Unbelievable Moment",
      "tiktok_caption": "Check this out #viral #fyp",
      "instagram_caption": "Unbelievable moment #reels #viral",
      "youtube_shorts_title": "Unbelievable Moment #shorts",
      "hashtags": "#viral #trending #fyp #shorts #reels #explore #foryou #india #news #mindblowing #mustwatch #daily #content #video",
      "thumbnail_text": "MUST WATCH THIS",
      "hook_variations": ["var 1", "var 2", "var 3", "var 4", "var 5"],
      "caption_variations": ["var 1", "var 2", "var 3", "var 4", "var 5"],
      "title_variations": ["var 1", "var 2", "var 3", "var 4", "var 5"],
      "why_selected": "High curiosity hook and intense emotional payoff."
    }}
  ]
}}
"""
            content = llm.generate(prompt=user_prompt, system_prompt=system_prompt, json_mode=True)
            try:
                parsed = _clean_and_parse_json(content)
                clips_list = parsed.get("clips", [])
                print(f"LLM successfully selected {len(clips_list)} clips from chunk {chunk_idx+1}.")
                all_clips.extend(clips_list)
            except Exception as e:
                print(f"Warning: Primary JSON parse failed for chunk {chunk_idx+1}: {e}. Retrying with strict JSON prompt...")
                try:
                    retry_prompt = user_prompt + "\n\nCRITICAL: Fix JSON formatting. Return ONLY valid JSON with no markdown formatting or unescaped quotes."
                    content_retry = llm.generate(prompt=retry_prompt, system_prompt=system_prompt, json_mode=True)
                    parsed = _clean_and_parse_json(content_retry)
                    clips_list = parsed.get("clips", [])
                    print(f"LLM retry successfully selected {len(clips_list)} clips from chunk {chunk_idx+1}.")
                    all_clips.extend(clips_list)
                except Exception as retry_err:
                    print(f"Error parsing LLM response for chunk {chunk_idx+1} on retry: {retry_err}")
                
        # De-duplicate clips based on temporal overlap (> 40% intersection over duration)
        deduplicated = []
        for c in all_clips:
            # Enforce minimum clip duration (at least 30-45 seconds)
            start_t = float(c["start_time"])
            end_t = float(c["end_time"])
            duration = end_t - start_t
            
            if duration < 30.0:
                needed = 35.0 - duration
                expand_before = needed / 2.0
                expand_after = needed / 2.0
                
                new_start = max(0.0, round(start_t - expand_before, 2))
                new_end = round(end_t + expand_after, 2)
                
                c["start_time"] = new_start
                c["end_time"] = new_end
                print(f"LLM Analyzer: Auto-expanded clip '{c.get('title')}' from {round(duration, 1)}s to {round(new_end - new_start, 1)}s [{new_start}s - {new_end}s]")

            is_dup = False
            for existing in deduplicated:
                overlap_start = max(c["start_time"], existing["start_time"])
                overlap_end = min(c["end_time"], existing["end_time"])
                if overlap_end > overlap_start:
                    overlap_duration = overlap_end - overlap_start
                    c_dur = c["end_time"] - c["start_time"]
                    e_dur = existing["end_time"] - existing["start_time"]
                    if c_dur > 0 and e_dur > 0 and overlap_duration / min(c_dur, e_dur) > 0.4:
                        is_dup = True
                        if (c.get("virality_score", 0) + c.get("hook_score", 0)) > (existing.get("virality_score", 0) + existing.get("hook_score", 0)):
                            existing.update(c)
                        break
            if not is_dup:
                deduplicated.append(c)

        # Calculate combined viral power index: 0.45 * virality + 0.35 * hook + 0.20 * emotion
        def get_viral_power(c):
            v = float(c.get("virality_score", 50))
            h = float(c.get("hook_score", 50))
            e = float(c.get("emotion_score", 50))
            return round(0.45 * v + 0.35 * h + 0.20 * e, 1)

        deduplicated.sort(key=get_viral_power, reverse=True)
        
        # Quality Filtering Engine: Filter out low-potential clips if configured
        from app.config import AppConfig
        config = AppConfig()
        
        if config.only_best_viral_clips and deduplicated:
            min_score = config.min_virality_score
            max_limit = config.max_clips_per_project
            
            # Select clips passing the high viral threshold
            high_quality_clips = [c for c in deduplicated if get_viral_power(c) >= min_score]
            
            # Guarantee at least top 1 best clip if none passed threshold
            if not high_quality_clips:
                high_quality_clips = deduplicated[:1]
                
            final_clips = high_quality_clips[:max_limit]
            print(f"Viral Filter Engine: Selected top {len(final_clips)} high-potential clips (Threshold >={min_score}, Max={max_limit}).")
        else:
            max_clips_to_return = max(3, min(6, len(deduplicated)))
            final_clips = deduplicated[:max_clips_to_return]
            
        print(f"Final high-potential viral clip count: {len(final_clips)} (extracted from {total_segments} segments)")
        return final_clips
            
    @staticmethod
    def extract_campaign_rules(brief_text: str, llm: LLMProvider) -> Dict[str, Any]:
        """
        Uses configured LLM to parse a campaign brief text and extract strict rules.
        """
        system_prompt = "You are an AI assistant that extracts marketing requirements and constraints from campaign briefs."
        user_prompt = f"""
Parse the following campaign brief and extract the strict rules for content creation:
- Required hashtags
- Required captions/phrases
- Brand mentions
- Mandatory text overlays
- Video duration requirements (min/max duration)
- Platform restrictions

Brief Text:
{brief_text}

Output JSON format:
{{
  "required_hashtags": ["#tag1", "#tag2"],
  "required_phrases": ["phrase 1"],
  "brand_mentions": ["@brand"],
  "mandatory_text": "Text overlay",
  "min_duration": float,
  "max_duration": float,
  "platforms": ["instagram", "youtube"]
}}
"""
        content = llm.generate(prompt=user_prompt, system_prompt=system_prompt, json_mode=True)
        try:
            return _clean_and_parse_json(content)
        except Exception:
            return {}

class CampaignValidator:
    @staticmethod
    def validate_clip_compliance(clip_text: str, campaign_rules: Dict[str, Any]) -> List[str]:
        warnings = []
        if not campaign_rules:
            return warnings
        
        required_phrases = campaign_rules.get("required_phrases", [])
        for phrase in required_phrases:
            if phrase.lower() not in clip_text.lower():
                warnings.append(f"Missing required campaign phrase: '{phrase}'")

        brand_mentions = campaign_rules.get("brand_mentions", [])
        for brand in brand_mentions:
            if brand.lower() not in clip_text.lower():
                warnings.append(f"Missing brand mention: '{brand}'")

        return warnings
