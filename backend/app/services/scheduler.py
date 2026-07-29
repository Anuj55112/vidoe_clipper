import os
import json
import time
import datetime
import threading
import traceback
from pathlib import Path
from sqlalchemy.orm import Session
from app.database import SessionLocal
from app import crud, models
from app.config import AppConfig
from app.services.storage_provider import StorageFactory
from app.services.social_publisher import PublisherFactory

class SocialScheduler:
    def __init__(self):
        self._thread = None
        self._stop_event = threading.Event()
        self._last_analytics_sync = 0

    def start(self):
        if self._thread is not None and self._thread.is_alive():
            return
        self._stop_event.clear()
        self._thread = threading.Thread(target=self._run_loop, daemon=True, name="SocialScheduler")
        self._thread.start()
        print("Scheduler: Social post scheduler started.")

    def stop(self):
        self._stop_event.set()
        if self._thread:
            self._thread.join(timeout=5.0)
        print("Scheduler: Social post scheduler stopped.")

    def _run_loop(self):
        self._last_stuck_check = 0
        while not self._stop_event.is_set():
            db = SessionLocal()
            try:
                self._process_due_jobs(db)
                
                now_ts = time.time()
                
                # Periodically sync analytics in a non-blocking background thread every 1 hour
                if now_ts - self._last_analytics_sync >= 3600:
                    self._last_analytics_sync = now_ts
                    import threading
                    threading.Thread(target=self._run_analytics_sync_safe, daemon=True).start()
                    
                # Recover publish jobs stuck in 'publishing' for >30 min (server restart mid-upload)
                if now_ts - self._last_stuck_check >= 1800:
                    self._last_stuck_check = now_ts
                    self._recover_stuck_publishing_jobs(db)
                    
            except Exception as e:
                print(f"Scheduler Error in loop: {e}")
                traceback.print_exc()
            finally:
                db.close()
                
            # Sleep 15 seconds or stop early
            for _ in range(15):
                if self._stop_event.is_set():
                    break
                time.sleep(1)

    def _run_analytics_sync_safe(self):
        db = SessionLocal()
        try:
            self._sync_published_jobs_analytics(db)
        except Exception as e:
            print(f"Error in background analytics sync: {e}")
        finally:
            db.close()

    def _recover_stuck_publishing_jobs(self, db: Session, max_minutes: int = 30):
        """Reset publish jobs stuck in 'publishing' (caused by server restart mid-upload)."""
        import datetime
        cutoff = datetime.datetime.now() - datetime.timedelta(minutes=max_minutes)
        stuck = db.query(models.PublishJob).filter(
            models.PublishJob.status == "publishing",
            models.PublishJob.updated_at < cutoff
        ).all()
        if stuck:
            for job in stuck:
                print(f"Scheduler Recovery: Job {job.id} stuck in 'publishing' since {job.updated_at}. Resetting to 'queued'.")
                job.status = "queued"
                job.error_message = "Auto-reset: was stuck in publishing state (server restart mid-upload)"
            db.commit()

    def _process_due_jobs(self, db: Session):
        config = AppConfig(db)
        
        # 1. Fetch due jobs (queued OR scheduled and due)
        jobs = crud.get_pending_or_scheduled_jobs(db)
        if not jobs:
            return

        # Fetch limits from settings (default to 40/hour, 200/day to support high volume)
        max_hour = int(config.get_setting("max_posts_hour", "40"))
        max_day = int(config.get_setting("max_posts_day", "200"))
        
        now = datetime.datetime.utcnow()
        hour_ago = now - datetime.timedelta(hours=1)
        day_ago = now - datetime.timedelta(days=1)
        
        published_last_hour = db.query(models.PublishJob).filter(
            models.PublishJob.status == "published",
            models.PublishJob.published_time >= hour_ago
        ).count()
        
        published_last_day = db.query(models.PublishJob).filter(
            models.PublishJob.status == "published",
            models.PublishJob.published_time >= day_ago
        ).count()

        for job in jobs:
            # Re-evaluate limits before each post
            if published_last_hour >= max_hour:
                print(f"Scheduler: Post rate limit exceeded ({published_last_hour}/{max_hour} per hour). Postponing job {job.id}.")
                continue
            if published_last_day >= max_day:
                print(f"Scheduler: Post rate limit exceeded ({published_last_day}/{max_day} per day). Postponing job {job.id}.")
                continue

            # Check if this job is cooling down from a previous retry
            # Exponential backoff: retry 1 min, 5 min, 15 min, 30 min after updated_at
            if job.retry_count > 0:
                backoff_minutes = [1, 5, 15, 30]
                backoff_idx = min(job.retry_count - 1, len(backoff_minutes) - 1)
                delay = datetime.timedelta(minutes=backoff_minutes[backoff_idx])
                if job.updated_at and (datetime.datetime.utcnow() - job.updated_at) < delay:
                    # Skip for now, cooling down
                    continue

            # Process publishing
            self._publish_job(db, job, config)
            
            # Increment counts for limit checks
            published_last_hour += 1
            published_last_day += 1

    def _publish_job(self, db: Session, job: models.PublishJob, config: AppConfig):
        print(f"Scheduler: Executing publish job {job.id} (clip_id={job.clip_id}, channel_id={job.channel_id})...")
        
        # Idempotency Guard: If post_id and post_url exist, job already uploaded successfully
        if job.platform_post_id and job.platform_post_url:
            print(f"Scheduler Idempotency: Job {job.id} was already uploaded to platform ({job.platform_post_url}). Completing job.")
            crud.update_publish_job(db, job_id=job.id, status="published", error_message=None)
            return

        crud.update_publish_job(db, job_id=job.id, status="publishing", error_message="")
        
        staged_url = None
        storage = None
        
        try:
            clip = job.clip
            channel = job.channel
            
            if not clip or not clip.video_path:
                raise ValueError("Job has no valid rendered video path associated with the clip.")
            
            video_path = Path(clip.video_path)
            if not video_path.exists():
                raise FileNotFoundError(f"Clip video file not found at: {video_path}")

            # 1. Staging if Instagram (requires public URL)
            creds = json.loads(channel.credentials_json)
            if channel.platform.lower() == "instagram":
                # Get storage factory
                storage = StorageFactory.get_provider(config)
                staged_url = storage.upload(video_path)
                creds["staged_video_url"] = staged_url
                
            # 2. Call Publisher
            publisher = PublisherFactory.get_publisher(channel.platform)
            
            # Gather captions/titles
            caption = clip.instagram_caption or clip.tiktok_caption or ""
            # Append hashtags if present
            if clip.hashtags:
                caption += f"\n\n{clip.hashtags}"
                
            title = clip.youtube_shorts_title or clip.title or "ScrollStop AI Short"
            
            result = publisher.publish(
                video_path=video_path,
                caption=caption,
                title=title,
                credentials_json=json.dumps(creds)
            )
            
            # 3. Clean up staging storage
            if storage and staged_url:
                try:
                    storage.delete(staged_url)
                except Exception as del_err:
                    print(f"Warning: Failed to clean up staged file: {del_err}")

            # 4. Mark job as completed
            crud.update_publish_job(
                db, 
                job_id=job.id, 
                status="published", 
                platform_post_id=result.get("post_id"),
                platform_post_url=result.get("post_url"),
                error_message=None
            )
            print(f"Scheduler: Successfully published job {job.id} to {channel.platform}!")
            
        except Exception as e:
            err_msg = str(e)
            print(f"Scheduler: Error publishing job {job.id}: {err_msg}")
            traceback.print_exc()
            
            # Clean up staging storage if it was uploaded
            if storage and staged_url:
                try:
                    storage.delete(staged_url)
                except Exception:
                    pass
            
            max_retries = int(config.get_setting("max_publish_retries", "3"))
            next_retry = job.retry_count + 1
            
            if next_retry < max_retries:
                # Retry later
                crud.update_publish_job(
                    db,
                    job_id=job.id,
                    status="queued", # set back to queued to retry
                    error_message=f"Attempt {next_retry} failed: {err_msg}",
                    retry_count=next_retry
                )
            else:
                # Mark as permanently failed
                crud.update_publish_job(
                    db,
                    job_id=job.id,
                    status="failed",
                    error_message=f"Failed after {next_retry} attempts: {err_msg}",
                    retry_count=next_retry
                )

    def _sync_published_jobs_analytics(self, db: Session):
        print("Scheduler: Starting background YouTube Analytics sync...")
        import datetime
        from app.services.youtube_analytics import fetch_youtube_video_analytics
        
        # Sync jobs published in the last 14 days
        cutoff = datetime.datetime.now() - datetime.timedelta(days=14)
        jobs = db.query(models.PublishJob).filter(
            models.PublishJob.status == "published",
            models.PublishJob.published_time >= cutoff
        ).all()
        
        for job in jobs:
            channel = job.channel
            if not channel or channel.platform != "youtube" or not job.platform_post_id:
                continue
                
            try:
                stats = fetch_youtube_video_analytics(
                    credentials_json=channel.credentials_json,
                    video_id=job.platform_post_id,
                    publish_date=job.published_time
                )
                if stats:
                    import json
                    retention_json = json.dumps(stats.get("retention_curve", []))
                    crud.update_publish_job_analytics(
                        db=db,
                        job_id=job.id,
                        views=stats.get("views", 0),
                        likes=stats.get("likes", 0),
                        comments=stats.get("comments", 0),
                        shares=stats.get("shares", 0),
                        retention_data=retention_json
                    )
                    print(f"Scheduler: Successfully synced analytics for job {job.id} (views: {stats['views']})")
            except Exception as e:
                print(f"Scheduler: Error syncing analytics for job {job.id}: {e}")

# Single scheduler instance
scheduler = SocialScheduler()
