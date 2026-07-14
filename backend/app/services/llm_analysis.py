import json
from pathlib import Path
from typing import Dict, Any, List, Optional
from app.services.llm_provider import LLMProvider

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
            "You are an elite short-form content editor and social media strategist "
            "who has created hundreds of viral YouTube Shorts, Instagram Reels, and TikToks with over 100M+ cumulative views. "
            "Your goal is to identify and suggest short-form clips (15-60 seconds) that maximize audience retention, "
            "watch time, rewatches, shares, comments, and follows/subscribers."
        )

        user_prompt = f"""
Analyze the transcript of a video and output a list of the best potential short-form clips in JSON format.

Apply these Elite Editing Rules when selecting clips:
1. Hook Optimization (0-3s): Start at the most emotionally intense, surprising, funny, controversial, or valuable moment. Suggest a bold hook text overlay.
2. Eliminate Dead Time: Ensure selected segments represent fast-paced, high-energy pacing with no filler words or awkward silences.
3. Curiosity Loop: Select segments that build anticipation and delay the biggest reveal to keep the viewer watching until the final second.
4. Ending: Suggest clips that finish on a memorable final moment with an engaging caption/question prompt (e.g. 'Agree or disagree?').

Each clip must be a complete coherent segment (usually 15, 20, 30, 45, or 60 seconds).
Ensure the first 3 seconds has a powerful hook and ends clean.

CAMPAIGN BRIEF RULES TO ENFORCE (IF ANY):
{campaign_str}

If Campaign Rules are provided, ensure you adjust clip lengths, suggest titles/captions containing required hashtags/mentions, and flag any issues.

Here is the simplified transcript segments:
{json.dumps(simplified_segments[:500])}

Provide the output strictly as a JSON object with a root key "clips" containing an array of objects.
Each object must have the following structure:
{{
  "start_time": float,
  "end_time": float,
  "hook_score": int (1-100),
  "virality_score": int (1-100),
  "retention_score": int (1-100),
  "emotion_score": int (1-100),
  "title": "String title",
  "tiktok_caption": "Caption containing emojis and hashtags",
  "instagram_caption": "Caption containing emojis and hashtags",
  "youtube_shorts_title": "Short catchy title",
  "hashtags": "#tag1 #tag2",
  "thumbnail_text": "3-4 word punchy text for thumbnail",
  "hook_variations": ["variation 1", "variation 2", "variation 3", "variation 4", "variation 5"],
  "caption_variations": ["variation 1", "variation 2", "variation 3", "variation 4", "variation 5"],
  "title_variations": ["variation 1", "variation 2", "variation 3", "variation 4", "variation 5"],
  "why_selected": "Brief explanation of why this moment will go viral"
}}
"""

        print("Requesting clip selection from LLM...")
        content = llm.generate(prompt=user_prompt, system_prompt=system_prompt, json_mode=True)

        try:
            parsed = json.loads(content)
            clips_list = parsed.get("clips", [])
            print(f"LLM successfully selected {len(clips_list)} clips.")
            return clips_list
        except json.JSONDecodeError as e:
            print(f"Error parsing LLM response: {e}")
            print(content)
            return []
            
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

Provide output strictly as a JSON object with these keys:
- "name": str (name of campaign)
- "required_hashtags": list of strings (include the # symbol)
- "required_captions": list of strings (key phrases)
- "brand_mentions": list of strings
- "mandatory_text": list of strings
- "min_duration": float or null
- "max_duration": float or null
- "platform_restrictions": list of strings
"""

        content = llm.generate(prompt=user_prompt, system_prompt=system_prompt, json_mode=True)
        
        try:
            return json.loads(content)
        except Exception:
            return {
                "name": "Extracted Campaign Rules",
                "required_hashtags": [],
                "required_captions": [],
                "brand_mentions": [],
                "mandatory_text": [],
                "min_duration": None,
                "max_duration": None,
                "platform_restrictions": []
            }
class CampaignValidator:
    @staticmethod
    def validate_clip(clip_data: Dict[str, Any], transcript_text: str, rules: Dict[str, Any]) -> List[str]:
        """
        Validates clip metadata and transcription text against campaign rules.
        Returns a list of warning strings.
        """
        warnings = []
        
        # Duration check
        duration = clip_data.get("duration", 0)
        min_dur = rules.get("min_duration")
        max_dur = rules.get("max_duration")
        if min_dur is not None and duration < min_dur:
            warnings.append(f"Duration ({duration:.1f}s) is shorter than required minimum ({min_dur}s).")
        if max_dur is not None and duration > max_dur:
            warnings.append(f"Duration ({duration:.1f}s) is longer than required maximum ({max_dur}s).")
            
        # Hashtags check
        required_tags = rules.get("required_hashtags") or []
        clip_tags = clip_data.get("hashtags") or ""
        clip_tags_lower = clip_tags.lower()
        for tag in required_tags:
            if tag.lower() not in clip_tags_lower:
                warnings.append(f"Missing mandatory hashtag: {tag}")
                
        # Brand mentions check
        mentions = rules.get("brand_mentions") or []
        text_to_search = (clip_data.get("title") or "") + " " + (clip_data.get("tiktok_caption") or "") + " " + transcript_text
        text_to_search_lower = text_to_search.lower()
        for brand in mentions:
            if brand.lower() not in text_to_search_lower:
                warnings.append(f"Missing brand mention: '{brand}'")
                
        # Mandatory text / caption phrases check
        mandatory = rules.get("mandatory_text") or rules.get("required_captions") or []
        for phr in mandatory:
            if phr.lower() not in text_to_search_lower:
                warnings.append(f"Missing mandatory text or phrase: '{phr}'")
                
        return warnings
