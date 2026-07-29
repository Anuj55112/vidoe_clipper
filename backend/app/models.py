import datetime
from sqlalchemy import Column, Integer, String, Float, Text, DateTime, ForeignKey, Boolean
from sqlalchemy.orm import relationship
from app.database import Base

class Setting(Base):
    __tablename__ = "settings"

    key = Column(String, primary_key=True, index=True)
    value = Column(String, nullable=False)

class Campaign(Base):
    __tablename__ = "campaigns"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    name = Column(String, nullable=False)
    brief_text = Column(Text, nullable=True)
    required_hashtags = Column(Text, nullable=True)  # Comma separated
    required_captions = Column(Text, nullable=True)  # Comma separated phrases
    brand_mentions = Column(Text, nullable=True)     # Comma separated
    mandatory_text = Column(Text, nullable=True)     # Comma separated
    max_duration = Column(Float, nullable=True)
    min_duration = Column(Float, nullable=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    projects = relationship("Project", back_populates="campaign")

class Project(Base):
    __tablename__ = "projects"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    name = Column(String, nullable=False)
    source_type = Column(String, nullable=False)  # 'youtube' or 'local'
    source_path_or_url = Column(String, nullable=False)
    original_video_path = Column(String, nullable=True)
    audio_path = Column(String, nullable=True)
    transcript_json_path = Column(String, nullable=True)
    status = Column(String, default="pending")  # 'pending', 'processing', 'completed', 'failed', 'paused'
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    
    campaign_id = Column(Integer, ForeignKey("campaigns.id"), nullable=True)
    campaign = relationship("Campaign", back_populates="projects")
    
    clips = relationship("Clip", back_populates="project", cascade="all, delete-orphan")
    queue_items = relationship("QueueItem", back_populates="project", cascade="all, delete-orphan")

class Clip(Base):
    __tablename__ = "clips"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False)
    start_time = Column(Float, nullable=False)
    end_time = Column(Float, nullable=False)
    duration = Column(Float, nullable=False)
    hook_score = Column(Integer, default=0)
    virality_score = Column(Integer, default=0)
    retention_score = Column(Integer, default=0)
    emotion_score = Column(Integer, default=0)
    title = Column(String, nullable=True)
    tiktok_caption = Column(Text, nullable=True)
    instagram_caption = Column(Text, nullable=True)
    youtube_shorts_title = Column(String, nullable=True)
    hashtags = Column(Text, nullable=True)
    status = Column(String, default="pending")  # 'pending', 'rendering', 'completed', 'failed', 'paused'
    video_path = Column(String, nullable=True)    # Path to final 9:16 export
    thumbnail_path = Column(String, nullable=True)
    caption_style = Column(String, default="Alex Hormozi")
    warnings = Column(Text, nullable=True)        # Campaign validation violations/warnings
    
    # Track extra variables like custom subtitles adjustments, custom music, voice enhancement
    subtitle_modifications = Column(Text, nullable=True) # JSON representation of adjusted words/times
    music_path = Column(String, nullable=True)
    is_silence_removed = Column(Boolean, default=False)
    is_audio_normalized = Column(Boolean, default=False)
    is_voice_enhanced = Column(Boolean, default=False)
    is_copyright_bypass = Column(Boolean, default=True)

    prediction_json = Column(Text, nullable=True)
    feature_vector_json = Column(Text, nullable=True)

    project = relationship("Project", back_populates="clips")

class QueueItem(Base):
    __tablename__ = "queue_items"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False)
    status = Column(String, default="pending")  # 'pending', 'processing', 'completed', 'failed'
    progress = Column(Float, default=0.0)
    current_step = Column(String, nullable=True) # 'Downloading', 'Transcribing', 'Scene Detection', etc.
    error_message = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow)

    project = relationship("Project", back_populates="queue_items")

class Channel(Base):
    __tablename__ = "channels"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    platform = Column(String, nullable=False) # 'instagram', 'youtube'
    name = Column(String, nullable=False) # e.g. "TechClips"
    credentials_json = Column(Text, nullable=False) # JSON containing tokens
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    publish_jobs = relationship("PublishJob", back_populates="channel", cascade="all, delete-orphan")

class PublishJob(Base):
    __tablename__ = "publish_jobs"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    clip_id = Column(Integer, ForeignKey("clips.id"), nullable=False)
    channel_id = Column(Integer, ForeignKey("channels.id"), nullable=False)
    status = Column(String, default="draft") # 'draft', 'scheduled', 'queued', 'publishing', 'published', 'failed'
    scheduled_time = Column(DateTime, nullable=True)
    published_time = Column(DateTime, nullable=True)
    platform_post_id = Column(String, nullable=True)
    platform_post_url = Column(String, nullable=True)
    error_message = Column(Text, nullable=True)
    retry_count = Column(Integer, default=0)
    
    # Analytics
    views = Column(Integer, default=0)
    likes = Column(Integer, default=0)
    comments = Column(Integer, default=0)
    shares = Column(Integer, default=0)
    retention_data = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow)

    clip = relationship("Clip")
    channel = relationship("Channel", back_populates="publish_jobs")

