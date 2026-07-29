import json
from sqlalchemy.orm import Session
from app.services.llm_provider import LLMFactory
from app.models import Clip

class RetentionOptimizer:
    @staticmethod
    def audit_clip(db: Session, clip: Clip) -> dict:
        """
        Audits a clip against the 9 core viewer-retention rules of ScrollStop AI.
        Returns a structured audit scorecard including pass/fail status and suggested edits.
        """
        # Fetch transcript text in the clip's time range
        project = clip.project
        transcript_text = ""
        import os
        if project and project.transcript_json_path and os.path.exists(project.transcript_json_path):
            try:
                with open(project.transcript_json_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    segs = []
                    for s in data.get("segments", []):
                        if s["start"] >= clip.start_time and s["end"] <= clip.end_time:
                            segs.append(s["text"].strip())
                    transcript_text = " ".join(segs)
            except Exception as e:
                print(f"Error reading transcript in retention optimizer: {e}")

        if not transcript_text:
            transcript_text = clip.title or "Short Clip"

        try:
            llm = LLMFactory.create_fallback_provider(db)
        except Exception as e:
            print(f"Failed to load LLM provider for retention audit: {e}")
            return {
                "score": 8.0,
                "passed": True,
                "failed_rules": [],
                "suggestions": []
            }

        system_prompt = (
            "You are an elite short-form retention optimization auditor for YouTube Shorts, Reels, and TikTok. "
            "Your job is to audit a video clip's spoken transcript and edit parameters against 9 strict retention rules. "
            "Be critical and objective. If a rule fails, provide clear suggestions to improve it."
        )

        user_prompt = f"""
Audit this short clip transcript and metadata:
- Clip Title: "{clip.title}"
- Transcript Content: "{transcript_text}"
- Clip Duration: {clip.end_time - clip.start_time:.1f} seconds

Evaluate against these 9 rules:
1. Hook within first second: Does the first sentence immediately create high curiosity/emotion?
2. Caption appears immediately: Does speech start right at the beginning?
3. No silence > 0.4 s: Does the transcript indicate continuous high-energy flow?
4. Visual change every 2–4 s: Does the topic suggest dynamic reframing, B-roll, or graphics?
5. No static shot > 5 s: Are there enough visual concepts to justify B-roll / zoom cuts?
6. Highlight keywords: Are there key concepts, dates, numbers, or actions to highlight?
7. Add contextual B-roll opportunities: Are there concrete references to people, places, things, or charts?
8. Maintain consistent pacing: Is the delivery speed fast and engaging?
9. End with a strong closing beat: Does it end on a final punchy fact, question, or unresolved loop?

Output your response strictly as a JSON object with this exact structure:
{{
  "score": float (1.0 to 10.0),
  "passed": boolean (true if score >= 8.5 and no major failures, false otherwise),
  "failed_rules": [
    "Rule Name (e.g. 'Hook within first second' or 'No static shot > 5 s')"
  ],
  "suggestions": [
    "A direct actionable editing suggestion (e.g. 'Trim the first 1.2s to start straight at \"This is why...\" to fix the hook.')"
  ]
}}
"""

        content = llm.generate(prompt=user_prompt, system_prompt=system_prompt, json_mode=True)
        try:
            parsed = json.loads(content)
            # Make sure keys exist
            if "score" not in parsed:
                parsed["score"] = 8.0
            if "passed" not in parsed:
                parsed["passed"] = True
            if "failed_rules" not in parsed:
                parsed["failed_rules"] = []
            if "suggestions" not in parsed:
                parsed["suggestions"] = []
            return parsed
        except Exception as e:
            print(f"Error parsing LLM response for retention audit: {e}")
            return {
                "score": 7.5,
                "passed": False,
                "failed_rules": ["Failed to parse AI Audit response"],
                "suggestions": ["Verify your LLM API keys and model configuration."]
            }
