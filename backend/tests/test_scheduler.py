import os
import json
import datetime
from pathlib import Path
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.database import Base
from app import models, crud
from app.config import AppConfig
from app.services.storage_provider import StorageProvider, StorageFactory
from app.services.social_publisher import PlatformPublisher, PublisherFactory
from app.services.scheduler import SocialScheduler

# Mock database setup
SQLALCHEMY_DATABASE_URL = "sqlite:///:memory:"
engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

class MockStorage(StorageProvider):
    def __init__(self):
        self.uploaded_files = []
        self.deleted_urls = []

    def upload(self, file_path: Path) -> str:
        self.uploaded_files.append(file_path)
        return f"https://mockcloud.com/staged/{file_path.name}"

    def delete(self, public_url: str) -> bool:
        self.deleted_urls.append(public_url)
        return True

class MockPublisher(PlatformPublisher):
    def __init__(self, fail=False):
        self.published_jobs = []
        self.fail = fail

    def publish(self, video_path: Path, caption: str, title: str, credentials_json: str) -> dict:
        if self.fail:
            raise RuntimeError("Mock network publishing error")
        self.published_jobs.append({
            "path": video_path,
            "caption": caption,
            "title": title
        })
        return {
            "post_id": "mock_12345",
            "post_url": "https://instagram.com/p/mock_12345"
        }

@pytest.fixture
def db():
    Base.metadata.create_all(bind=engine)
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)

def test_scheduler_successful_publish(db, monkeypatch):
    # Setup mock factories
    mock_storage = MockStorage()
    mock_publisher = MockPublisher()
    
    monkeypatch.setattr(StorageFactory, "get_provider", lambda config: mock_storage)
    monkeypatch.setattr(PublisherFactory, "get_publisher", lambda platform: mock_publisher)

    # Insert settings
    config = AppConfig(db)
    crud.save_setting(db, "max_posts_hour", "5")
    crud.save_setting(db, "max_posts_day", "20")
    crud.save_setting(db, "max_publish_retries", "3")
    crud.save_setting(db, "staging_storage_provider", "cloudinary")

    # Insert channel
    db_channel = models.Channel(
        platform="instagram",
        name="TestInsta",
        credentials_json=json.dumps({"instagram_business_account_id": "123", "access_token": "token"})
    )
    db.add(db_channel)
    
    # Insert project & completed clip
    db_project = models.Project(name="TestProj", source_type="local", source_path_or_url="/tmp/video.mp4")
    db.add(db_project)
    db.commit()

    # Create dummy video file to satisfy check
    dummy_video = Path("/tmp/dummy_clip_9_16.mp4")
    dummy_video.touch()

    db_clip = models.Clip(
        project_id=db_project.id,
        start_time=0.0,
        end_time=10.0,
        duration=10.0,
        status="completed",
        video_path=str(dummy_video),
        instagram_caption="Epic test caption #cool"
    )
    db.add(db_clip)
    db.commit()

    # Create due job
    db_job = models.PublishJob(
        clip_id=db_clip.id,
        channel_id=db_channel.id,
        status="queued"
    )
    db.add(db_job)
    db.commit()

    # Run scheduler process due jobs
    sched = SocialScheduler()
    sched._process_due_jobs(db)

    # Verify db status updates
    db.refresh(db_job)
    assert db_job.status == "published"
    assert db_job.platform_post_id == "mock_12345"
    assert db_job.platform_post_url == "https://instagram.com/p/mock_12345"
    assert db_job.error_message is None
    
    # Verify staging cleanup was called
    assert len(mock_storage.uploaded_files) == 1
    assert len(mock_storage.deleted_urls) == 1
    assert mock_storage.deleted_urls[0] == f"https://mockcloud.com/staged/{dummy_video.name}"

    # Clean up dummy file
    if dummy_video.exists():
        os.remove(dummy_video)

def test_scheduler_rate_limit(db, monkeypatch):
    mock_storage = MockStorage()
    mock_publisher = MockPublisher()
    
    monkeypatch.setattr(StorageFactory, "get_provider", lambda config: mock_storage)
    monkeypatch.setattr(PublisherFactory, "get_publisher", lambda platform: mock_publisher)

    # Insert channel, project, clip
    db_channel = models.Channel(
        platform="instagram",
        name="TestInsta",
        credentials_json=json.dumps({"instagram_business_account_id": "123", "access_token": "token"})
    )
    db.add(db_channel)
    db_project = models.Project(name="TestProj", source_type="local", source_path_or_url="/tmp/video.mp4")
    db.add(db_project)
    db.commit()

    dummy_video = Path("/tmp/dummy_clip_9_16.mp4")
    dummy_video.touch()

    db_clip = models.Clip(
        project_id=db_project.id,
        start_time=0.0,
        end_time=10.0,
        duration=10.0,
        status="completed",
        video_path=str(dummy_video)
    )
    db.add(db_clip)
    db.commit()

    # Set rate limit strictly to 1 post per hour
    crud.save_setting(db, "max_posts_hour", "1")
    crud.save_setting(db, "max_posts_day", "20")

    # Queue two jobs
    job1 = models.PublishJob(clip_id=db_clip.id, channel_id=db_channel.id, status="queued")
    job2 = models.PublishJob(clip_id=db_clip.id, channel_id=db_channel.id, status="queued")
    db.add(job1)
    db.add(job2)
    db.commit()

    # Run scheduler
    sched = SocialScheduler()
    sched._process_due_jobs(db)

    # First job should succeed, second job should be postponed due to rate limits
    db.refresh(job1)
    db.refresh(job2)
    
    assert job1.status == "published"
    assert job2.status == "queued" # remains in queue

    # Clean up dummy file
    if dummy_video.exists():
        os.remove(dummy_video)

def test_auto_publish_hook(db):
    # Setup channel
    db_channel = models.Channel(
        platform="youtube",
        name="TestYT",
        credentials_json=json.dumps({"clientId": "123", "clientSecret": "456", "refreshToken": "abc"})
    )
    db.add(db_channel)
    
    # Setup project & clip
    db_project = models.Project(name="TestProjAuto", source_type="local", source_path_or_url="/tmp/video.mp4")
    db.add(db_project)
    db.commit()
    
    db_clip = models.Clip(
        project_id=db_project.id,
        start_time=0.0,
        end_time=5.0,
        duration=5.0,
        status="completed",
        video_path="/tmp/video.mp4"
    )
    db.add(db_clip)
    db.commit()

    # Simulate queue_manager auto-queuing hook
    config = AppConfig(db)
    crud.save_setting(db, "enable_autopublish_after_render", "true")
    
    auto_publish = config.get_setting("enable_autopublish_after_render", "true").lower() == "true"
    assert auto_publish is True
    
    active_channels = crud.get_channels(db)
    project_clips = crud.get_clips_by_project(db, db_project.id)
    
    for clip in project_clips:
        if clip.status == "completed":
            for channel in active_channels:
                existing = db.query(models.PublishJob).filter(
                    models.PublishJob.clip_id == clip.id,
                    models.PublishJob.channel_id == channel.id
                ).first()
                if not existing:
                    db_job = models.PublishJob(
                        clip_id=clip.id,
                        channel_id=channel.id,
                        status="queued"
                    )
                    db.add(db_job)
    db.commit()

    # Verify that a PublishJob was created
    jobs = db.query(models.PublishJob).filter(models.PublishJob.clip_id == db_clip.id).all()
    assert len(jobs) == 1
    assert jobs[0].channel_id == db_channel.id
    assert jobs[0].status == "queued"

