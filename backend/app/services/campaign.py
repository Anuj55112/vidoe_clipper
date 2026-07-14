import os
from pathlib import Path
from typing import Dict, Any, List, Optional
from pypdf import PdfReader
from docx import Document
from app.services.llm_analysis import LLMAnalyzer, CampaignValidator
from app.services.llm_provider import LLMProvider
from sqlalchemy.orm import Session
from app import models, schemas

class CampaignManager:
    @staticmethod
    def extract_text_from_file(file_path: Path) -> str:
        """
        Extracts raw text from a PDF, DOCX, or TXT file.
        """
        suffix = file_path.suffix.lower()
        if suffix == ".txt":
            with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                return f.read()
                
        elif suffix == ".pdf":
            reader = PdfReader(str(file_path))
            text = ""
            for page in reader.pages:
                text += page.extract_text() or ""
            return text
            
        elif suffix in [".docx", ".doc"]:
            doc = Document(str(file_path))
            text = []
            for para in doc.paragraphs:
                text.append(para.text)
            return "\n".join(text)
            
        else:
            raise ValueError(f"Unsupported file format: {suffix}")

    @classmethod
    def create_campaign_from_brief(cls, name: str, brief_file_path: Path, llm: LLMProvider, db: Session) -> models.Campaign:
        """
        Reads brief file, uses configured LLM to extract campaign rules, and stores in the DB.
        """
        raw_text = cls.extract_text_from_file(brief_file_path)
        
        # Parse brief text to campaign rules
        extracted_rules = LLMAnalyzer.extract_campaign_rules(raw_text, llm)
        
        # Create campaign schema
        # Map lists of strings back to comma-separated text strings for DB storage
        campaign_in = schemas.CampaignCreate(
            name=name or extracted_rules.get("name", "New Campaign"),
            brief_text=raw_text,
            required_hashtags=",".join(extracted_rules.get("required_hashtags", [])),
            required_captions=",".join(extracted_rules.get("required_captions", [])),
            brand_mentions=",".join(extracted_rules.get("brand_mentions", [])),
            mandatory_text=",".join(extracted_rules.get("mandatory_text", [])),
            min_duration=extracted_rules.get("min_duration"),
            max_duration=extracted_rules.get("max_duration")
        )
        
        db_campaign = models.Campaign(
            name=campaign_in.name,
            brief_text=campaign_in.brief_text,
            required_hashtags=campaign_in.required_hashtags,
            required_captions=campaign_in.required_captions,
            brand_mentions=campaign_in.brand_mentions,
            mandatory_text=campaign_in.mandatory_text,
            min_duration=campaign_in.min_duration,
            max_duration=campaign_in.max_duration
        )
        db.add(db_campaign)
        db.commit()
        db.refresh(db_campaign)
        return db_campaign

    @staticmethod
    def get_campaign_rules_dict(campaign: models.Campaign) -> Dict[str, Any]:
        """Converts Campaign DB object to rules dictionary expected by validator/LLM."""
        def split_csv(val: Optional[str]) -> List[str]:
            if not val:
                return []
            return [x.strip() for x in val.split(",") if x.strip()]

        return {
            "name": campaign.name,
            "required_hashtags": split_csv(campaign.required_hashtags),
            "required_captions": split_csv(campaign.required_captions),
            "brand_mentions": split_csv(campaign.brand_mentions),
            "mandatory_text": split_csv(campaign.mandatory_text),
            "min_duration": campaign.min_duration,
            "max_duration": campaign.max_duration
        }

    @classmethod
    def validate_clip_compliance(cls, clip: models.Clip, transcript_text: str, campaign: models.Campaign) -> List[str]:
        """
        Validates a clip against the campaign brief.
        """
        rules = cls.get_campaign_rules_dict(campaign)
        clip_data = {
            "duration": clip.duration,
            "hashtags": clip.hashtags,
            "title": clip.title,
            "tiktok_caption": clip.tiktok_caption,
            "instagram_caption": clip.instagram_caption,
            "youtube_shorts_title": clip.youtube_shorts_title
        }
        return CampaignValidator.validate_clip(clip_data, transcript_text, rules)
