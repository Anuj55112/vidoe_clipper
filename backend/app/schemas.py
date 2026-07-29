from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime

# Setting Schemas
class SettingBase(BaseModel):
    key: str
    value: str

class SettingCreate(SettingBase):
    pass

class SettingResponse(SettingBase):
    class Config:
        from_attributes = True

# Campaign Schemas
class CampaignBase(BaseModel):
    name: str
    brief_text: Optional[str] = None
    required_hashtags: Optional[str] = None
    required_captions: Optional[str] = None
    brand_mentions: Optional[str] = None
    mandatory_text: Optional[str] = None
    max_duration: Optional[float] = None
    min_duration: Optional[float] = None

class CampaignCreate(CampaignBase):
    pass

class CampaignResponse(CampaignBase):
    id: int
    created_at: datetime

    class Config:
        from_attributes = True

# Clip Schemas
class ClipBase(BaseModel):
    start_time: float
    end_time: float
    duration: float
    hook_score: int
    virality_score: int
    retention_score: int
    emotion_score: int
    title: Optional[str] = None
    tiktok_caption: Optional[str] = None
    instagram_caption: Optional[str] = None
    youtube_shorts_title: Optional[str] = None
    hashtags: Optional[str] = None
    caption_style: Optional[str] = "Alex Hormozi"
    is_copyright_bypass: Optional[bool] = True

class ClipUpdate(BaseModel):
    title: Optional[str] = None
    tiktok_caption: Optional[str] = None
    instagram_caption: Optional[str] = None
    youtube_shorts_title: Optional[str] = None
    hashtags: Optional[str] = None
    caption_style: Optional[str] = None
    start_time: Optional[float] = None
    end_time: Optional[float] = None
    subtitle_modifications: Optional[str] = None
    music_path: Optional[str] = None
    is_silence_removed: Optional[bool] = None
    is_audio_normalized: Optional[bool] = None
    is_voice_enhanced: Optional[bool] = None
    is_copyright_bypass: Optional[bool] = None

class ClipResponse(ClipBase):
    id: int
    project_id: int
    status: str
    video_path: Optional[str] = None
    thumbnail_path: Optional[str] = None
    warnings: Optional[str] = None
    subtitle_modifications: Optional[str] = None
    music_path: Optional[str] = None
    is_silence_removed: bool
    is_audio_normalized: bool
    is_voice_enhanced: bool
    is_copyright_bypass: bool
    prediction_json: Optional[str] = None
    feature_vector_json: Optional[str] = None

    class Config:
        from_attributes = True

# Queue Item Schema
class QueueItemResponse(BaseModel):
    id: int
    project_id: int
    status: str
    progress: float
    current_step: Optional[str] = None
    error_message: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    queue_position: Optional[int] = None

    class Config:
        from_attributes = True

# Project Schemas
class ProjectBase(BaseModel):
    name: str
    source_type: str
    source_path_or_url: str
    campaign_id: Optional[int] = None

class ProjectCreate(ProjectBase):
    pass

class ProjectResponse(ProjectBase):
    id: int
    original_video_path: Optional[str] = None
    audio_path: Optional[str] = None
    transcript_json_path: Optional[str] = None
    status: str
    created_at: datetime
    clips: List[ClipResponse] = []
    queue_items: List[QueueItemResponse] = []

    class Config:
        from_attributes = True

# Request schema for running project generation
class ProjectGenerateRequest(BaseModel):
    campaign_id: Optional[int] = None

# Channel Schemas
class ChannelBase(BaseModel):
    platform: str
    name: str
    is_active: Optional[bool] = True

class ChannelCreate(ChannelBase):
    credentials_json: str

class ChannelResponse(ChannelBase):
    id: int
    created_at: datetime

    class Config:
        from_attributes = True

# PublishJob Schemas
class PublishJobBase(BaseModel):
    clip_id: int
    channel_id: int
    status: Optional[str] = "draft"
    scheduled_time: Optional[datetime] = None

class PublishJobCreate(PublishJobBase):
    pass

class PublishJobResponse(PublishJobBase):
    id: int
    published_time: Optional[datetime] = None
    platform_post_id: Optional[str] = None
    platform_post_url: Optional[str] = None
    error_message: Optional[str] = None
    retry_count: int
    views: int
    likes: int
    comments: int
    shares: int
    retention_data: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    clip_title: Optional[str] = None
    clip_thumbnail_path: Optional[str] = None
    clip_project_id: Optional[int] = None
    virality_score: Optional[int] = None
    hook_score: Optional[int] = None
    retention_score: Optional[int] = None
    emotion_score: Optional[int] = None

    class Config:
        from_attributes = True

