from sqlalchemy.orm import Session
from app import models, schemas

# Setting CRUD
def get_setting(db: Session, key: str):
    return db.query(models.Setting).filter(models.Setting.key == key).first()

def get_settings(db: Session):
    return db.query(models.Setting).all()

def save_setting(db: Session, key: str, value: str):
    setting = db.query(models.Setting).filter(models.Setting.key == key).first()
    if setting:
        setting.value = value
    else:
        setting = models.Setting(key=key, value=value)
        db.add(setting)
    db.commit()
    db.refresh(setting)
    return setting

# Campaign CRUD
def get_campaign(db: Session, campaign_id: int):
    return db.query(models.Campaign).filter(models.Campaign.id == campaign_id).first()

def get_campaigns(db: Session):
    return db.query(models.Campaign).order_by(models.Campaign.id.desc()).all()

def create_campaign(db: Session, campaign: schemas.CampaignCreate):
    db_campaign = models.Campaign(**campaign.dict())
    db.add(db_campaign)
    db.commit()
    db.refresh(db_campaign)
    return db_campaign

def delete_campaign(db: Session, campaign_id: int):
    db_campaign = get_campaign(db, campaign_id)
    if db_campaign:
        db.delete(db_campaign)
        db.commit()
        return True
    return False

# Project CRUD
def get_project(db: Session, project_id: int):
    return db.query(models.Project).filter(models.Project.id == project_id).first()

def get_projects(db: Session):
    return db.query(models.Project).order_by(models.Project.id.desc()).all()

def create_project(db: Session, project: schemas.ProjectCreate):
    db_project = models.Project(**project.dict())
    db.add(db_project)
    db.commit()
    db.refresh(db_project)
    return db_project

def update_project_status(db: Session, project_id: int, status: str, original_video_path: str = None, audio_path: str = None, transcript_json_path: str = None):
    project = get_project(db, project_id)
    if project:
        project.status = status
        if original_video_path:
            project.original_video_path = original_video_path
        if audio_path:
            project.audio_path = audio_path
        if transcript_json_path:
            project.transcript_json_path = transcript_json_path
        db.commit()
        db.refresh(project)
    return project

def delete_project(db: Session, project_id: int):
    db_project = get_project(db, project_id)
    if db_project:
        db.delete(db_project)
        db.commit()
        return True
    return False

# Clip CRUD
def get_clip(db: Session, clip_id: int):
    return db.query(models.Clip).filter(models.Clip.id == clip_id).first()

def get_clips_by_project(db: Session, project_id: int):
    return db.query(models.Clip).filter(models.Clip.project_id == project_id).all()

def create_clip(db: Session, project_id: int, clip: schemas.ClipBase):
    db_clip = models.Clip(project_id=project_id, **clip.dict())
    db.add(db_clip)
    db.commit()
    db.refresh(db_clip)
    return db_clip

def update_clip(db: Session, clip_id: int, clip_update: schemas.ClipUpdate):
    db_clip = get_clip(db, clip_id)
    if db_clip:
        update_data = clip_update.dict(exclude_unset=True)
        for key, value in update_data.items():
            setattr(db_clip, key, value)
        db.commit()
        db.refresh(db_clip)
    return db_clip

def update_clip_status(db: Session, clip_id: int, status: str, video_path: str = None, thumbnail_path: str = None, warnings: str = None):
    clip = get_clip(db, clip_id)
    if clip:
        clip.status = status
        if video_path:
            clip.video_path = video_path
        if thumbnail_path:
            clip.thumbnail_path = thumbnail_path
        if warnings is not None:
            clip.warnings = warnings
        db.commit()
        db.refresh(clip)
    return clip

# QueueItem CRUD
def get_queue_item_by_project(db: Session, project_id: int):
    return db.query(models.QueueItem).filter(models.QueueItem.project_id == project_id).first()

def create_queue_item(db: Session, project_id: int):
    existing = get_queue_item_by_project(db, project_id)
    if existing:
        existing.status = "pending"
        existing.progress = 0.0
        existing.current_step = "Created"
        existing.error_message = None
        db.commit()
        db.refresh(existing)
        return existing
    db_item = models.QueueItem(project_id=project_id, status="pending", progress=0.0, current_step="Created")
    db.add(db_item)
    db.commit()
    db.refresh(db_item)
    return db_item

def update_queue_progress(db: Session, project_id: int, progress: float, current_step: str = None, status: str = None, error_message: str = None):
    item = get_queue_item_by_project(db, project_id)
    if item:
        item.progress = progress
        if current_step:
            item.current_step = current_step
        if status:
            item.status = status
        if error_message is not None:
            item.error_message = error_message
        db.commit()
        db.refresh(item)
    return item

# Channel CRUD
def get_channel(db: Session, channel_id: int):
    return db.query(models.Channel).filter(models.Channel.id == channel_id).first()

def get_channels(db: Session):
    return db.query(models.Channel).all()

def create_channel(db: Session, channel: schemas.ChannelCreate):
    db_channel = models.Channel(**channel.dict())
    db.add(db_channel)
    db.commit()
    db.refresh(db_channel)
    return db_channel

def delete_channel(db: Session, channel_id: int):
    db_channel = get_channel(db, channel_id)
    if db_channel:
        db.delete(db_channel)
        db.commit()
        return True
    return False

# PublishJob CRUD
def get_publish_job(db: Session, job_id: int):
    return db.query(models.PublishJob).filter(models.PublishJob.id == job_id).first()

def get_publish_jobs_by_clip(db: Session, clip_id: int):
    return db.query(models.PublishJob).filter(models.PublishJob.clip_id == clip_id).all()

def get_pending_or_scheduled_jobs(db: Session):
    import datetime
    now = datetime.datetime.now()
    # return jobs that are queued or scheduled and due
    return db.query(models.PublishJob).filter(
        (models.PublishJob.status == "queued") |
        ((models.PublishJob.status == "scheduled") & (models.PublishJob.scheduled_time <= now))
    ).all()

def create_publish_job(db: Session, job: schemas.PublishJobCreate):
    db_job = models.PublishJob(**job.dict())
    db.add(db_job)
    db.commit()
    db.refresh(db_job)
    return db_job

def update_publish_job(db: Session, job_id: int, status: str, platform_post_id: str = None, platform_post_url: str = None, error_message: str = None, retry_count: int = None):
    job = get_publish_job(db, job_id)
    if job:
        job.status = status
        if platform_post_id is not None:
            job.platform_post_id = platform_post_id
        if platform_post_url is not None:
            job.platform_post_url = platform_post_url
        if error_message is not None:
            job.error_message = error_message
        if retry_count is not None:
            job.retry_count = retry_count
        if status == "published":
            import datetime
            job.published_time = datetime.datetime.now()
        db.commit()
        db.refresh(job)
    return job

def update_publish_job_analytics(db: Session, job_id: int, views: int, likes: int, comments: int, shares: int = 0, retention_data: str = None):
    job = get_publish_job(db, job_id)
    if job:
        job.views = views
        job.likes = likes
        job.comments = comments
        if shares is not None:
            job.shares = shares
        if retention_data is not None:
            job.retention_data = retention_data
        db.commit()
        db.refresh(job)
    return job

