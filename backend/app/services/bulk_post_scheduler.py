import datetime
from sqlalchemy.orm import Session
from app.database import SessionLocal
from app import models
import os
from pathlib import Path

def main():
    db = SessionLocal()
    try:
        # Get all channels
        channels = db.query(models.Channel).all()
        if not channels:
            print("No active channels configured. Configure a channel first!")
            return
            
        print(f"Found {len(channels)} active channel(s).")
        
        # Get all clips with valid rendered video paths
        clips = db.query(models.Clip).filter(
            models.Clip.video_path != None,
            models.Clip.video_path != ""
        ).all()
        
        # Filter for only clips whose files actually exist
        valid_clips = []
        for clip in clips:
            if Path(clip.video_path).exists():
                valid_clips.append(clip)
                
        if not valid_clips:
            print("No rendered clip video files found on disk yet.")
            return
            
        print(f"Found {len(valid_clips)} valid rendered clip(s) on disk.")
        
        now = datetime.datetime.utcnow()
        scheduled_count = 0
        
        for channel in channels:
            # Sort valid clips by project_id and id to schedule sequentially
            sorted_clips = sorted(valid_clips, key=lambda c: (c.project_id, c.id))
            
            # Keep track of scheduling offset for this channel
            # Gap of 5 minutes
            offset_minutes = 0
            
            for clip in sorted_clips:
                # Check if this clip already has a job for this channel
                existing_job = db.query(models.PublishJob).filter(
                    models.PublishJob.clip_id == clip.id,
                    models.PublishJob.channel_id == channel.id
                ).first()
                
                # If already published or currently publishing/queued, skip
                if existing_job and existing_job.status in ["published", "publishing", "queued"]:
                    print(f"Clip {clip.id} already processed or active on channel {channel.name} ({existing_job.status}). Skipping.")
                    continue
                
                target_time = now + datetime.timedelta(minutes=offset_minutes)
                
                if existing_job:
                    # Update existing draft/failed/scheduled job to new scheduled time
                    existing_job.status = "scheduled"
                    existing_job.scheduled_time = target_time
                    existing_job.error_message = None
                    existing_job.retry_count = 0
                    print(f"Rescheduled existing job {existing_job.id} for Clip {clip.id} on channel {channel.name} to {target_time}.")
                else:
                    # Create new schedule job
                    new_job = models.PublishJob(
                        clip_id=clip.id,
                        channel_id=channel.id,
                        status="scheduled",
                        scheduled_time=target_time
                    )
                    db.add(new_job)
                    print(f"Scheduled new job for Clip {clip.id} on channel {channel.name} to {target_time}.")
                
                offset_minutes += 5
                scheduled_count += 1
                
        db.commit()
        print(f"Successfully scheduled {scheduled_count} publishing job(s) at 5-minute intervals!")
    except Exception as e:
        print(f"Error during bulk scheduling: {e}")
        db.rollback()
    finally:
        db.close()

if __name__ == "__main__":
    main()
