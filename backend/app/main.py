import os
os.environ["KMP_DUPLICATE_LIB_OK"] = "TRUE"
os.environ["OMP_NUM_THREADS"] = "1"
os.environ["MKL_NUM_THREADS"] = "1"
import shutil
from pathlib import Path
from typing import List, Optional
from fastapi import FastAPI, Depends, HTTPException, BackgroundTasks, UploadFile, File, Form
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session
import json

from app import models, schemas, crud
from app.database import engine, Base, get_db, SessionLocal
from app.config import AppConfig, DEFAULT_OUTPUT_FOLDER
from app.services.queue_manager import worker, job_queue
from app.services.campaign import CampaignManager
from app.services.video_editor import VideoEditor
from app.services.subtitler import SubtitleGenerator
from app.services.face_tracker import FaceTracker
from app.services.llm_provider import LLMFactory
from app.services.scheduler import scheduler

# Initialize database tables
Base.metadata.create_all(bind=engine)

# Start background processing worker
worker.start()
scheduler.start()

app = FastAPI(title="ScrollStop AI API", description="Local backend for ScrollStop AI video clipping tool")

# Configure CORS for local development
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # For local desktop use
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount the media folder so video and thumbnail files are accessible from frontend
# Exposes files at http://localhost:8000/media/Project_Name/...
output_dir = AppConfig().output_folder
output_dir.mkdir(parents=True, exist_ok=True)
app.mount("/media", StaticFiles(directory=str(output_dir)), name="media")

# Settings Endpoints
@app.get("/api/settings", response_model=List[schemas.SettingResponse])
def read_settings(db: Session = Depends(get_db)):
    return crud.get_settings(db)

@app.post("/api/settings", response_model=schemas.SettingResponse)
def create_or_update_setting(setting: schemas.SettingCreate, db: Session = Depends(get_db)):
    # If the key is output_folder, we need to make sure we remount the media directory if the path changes
    db_setting = crud.save_setting(db, key=setting.key, value=setting.value)
    if setting.key == "output_folder":
        # Note: In standard FastAPI we cannot easily remount a route on the fly, 
        # but since it's a local app, we instruct the user that a restart is needed, 
        # or we just create the directory.
        Path(setting.value).mkdir(parents=True, exist_ok=True)
    return db_setting

@app.get("/api/settings/{key}", response_model=schemas.SettingResponse)
def read_setting(key: str, db: Session = Depends(get_db)):
    setting = crud.get_setting(db, key)
    if not setting:
        # Return empty value as fallback instead of 404
        return schemas.SettingResponse(key=key, value="")
    return setting

# Campaign Brief Endpoints
@app.get("/api/campaigns", response_model=List[schemas.CampaignResponse])
def list_campaigns(db: Session = Depends(get_db)):
    return crud.get_campaigns(db)

@app.post("/api/campaigns", response_model=schemas.CampaignResponse)
def create_campaign(campaign: schemas.CampaignCreate, db: Session = Depends(get_db)):
    return crud.create_campaign(db, campaign)

@app.post("/api/campaigns/upload")
def upload_campaign_brief(
    name: str = Form(""),
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    try:
        llm = LLMFactory.create_fallback_provider(db)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"LLM Provider initialization failed: {str(e)}")
        
    # Save uploaded brief file temporarily
    temp_dir = Path.home() / ".gemini" / "antigravity" / "scratch"
    temp_dir.mkdir(parents=True, exist_ok=True)
    temp_path = temp_dir / file.filename
    
    with open(temp_path, "wb") as f:
        f.write(file.file.read())
        
    try:
        campaign = CampaignManager.create_campaign_from_brief(
            name=name,
            brief_file_path=temp_path,
            llm=llm,
            db=db
        )
        return campaign
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to process campaign brief: {str(e)}")
    finally:
        if temp_path.exists():
            os.remove(temp_path)

@app.delete("/api/campaigns/{id}")
def delete_campaign(id: int, db: Session = Depends(get_db)):
    success = crud.delete_campaign(db, id)
    if not success:
        raise HTTPException(status_code=404, detail="Campaign not found")
    return {"status": "success", "message": "Campaign deleted"}

# Project Endpoints
@app.get("/api/projects", response_model=List[schemas.ProjectResponse])
def list_projects(db: Session = Depends(get_db)):
    return crud.get_projects(db)

@app.get("/api/projects/{id}", response_model=schemas.ProjectResponse)
def get_project(id: int, db: Session = Depends(get_db)):
    project = crud.get_project(db, id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    return project

@app.post("/api/projects", response_model=schemas.ProjectResponse)
def create_project(project: schemas.ProjectCreate, db: Session = Depends(get_db)):
    # Initialize project record
    return crud.create_project(db, project)

@app.post("/api/projects/upload-video")
def upload_local_video(
    name: str = Form(...),
    campaign_id: Optional[int] = Form(None),
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    """Handles uploading a local video file, saving it and creating a project."""
    config = AppConfig(db)
    
    # Save the file temporarily, then downloader will handle copying it
    temp_dir = Path.home() / ".gemini" / "antigravity" / "scratch"
    temp_dir.mkdir(parents=True, exist_ok=True)
    temp_path = temp_dir / file.filename
    
    with open(temp_path, "wb") as f:
        f.write(file.file.read())
        
    try:
        project_in = schemas.ProjectCreate(
            name=name,
            source_type="local",
            source_path_or_url=str(temp_path),
            campaign_id=campaign_id
        )
        project = crud.create_project(db, project_in)
        
        # We delete the temp file after processing is completed by queue worker
        # But wait, the queue worker copies the file asynchronously.
        # To avoid deleting it before copying, we trigger the processing immediately,
        # or we block briefly to make sure copy is safe.
        # Let's copy it to project output directory synchronously first!
        project_dir = config.output_folder / f"{project.name.replace(' ', '_')}_{project.id}"
        project_dir.mkdir(parents=True, exist_ok=True)
        dest_path = project_dir / f"original_{file.filename}"
        shutil.copy2(temp_path, dest_path)
        
        # Update source path to the copied path inside output folder
        project.source_path_or_url = str(dest_path)
        db.commit()
        db.refresh(project)
        
        return project
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to copy video: {str(e)}")
    finally:
        if temp_path.exists():
            os.remove(temp_path)

@app.post("/api/projects/{id}/generate", response_model=schemas.QueueItemResponse)
def generate_project_clips(id: int, request: schemas.ProjectGenerateRequest = None, db: Session = Depends(get_db)):
    """Triggers background AI clipping process."""
    project = crud.get_project(db, id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
        
    if project.status == "processing":
        raise HTTPException(status_code=400, detail="Project is already processing")

    # Update campaign link if passed
    if request and request.campaign_id is not None:
        project.campaign_id = request.campaign_id if request.campaign_id > 0 else None
        db.commit()

    # Create queue item and start process
    queue_item = crud.create_queue_item(db, project_id=id)
    worker.add_project_to_queue(id)
    
    return queue_item

@app.get("/api/projects/{id}/queue", response_model=schemas.QueueItemResponse)
def get_project_queue_status(id: int, db: Session = Depends(get_db)):
    queue_item = crud.get_queue_item_by_project(db, id)
    if not queue_item:
        raise HTTPException(status_code=404, detail="Queue item not found for project")
    return queue_item

@app.delete("/api/projects/{id}")
def delete_project(id: int, db: Session = Depends(get_db)):
    project = crud.get_project(db, id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
        
    # Delete local files in the project folder
    config = AppConfig(db)
    project_dir = config.output_folder / f"{project.name.replace(' ', '_')}_{project.id}"
    if project_dir.exists():
        shutil.rmtree(project_dir)
        
    crud.delete_project(db, id)
    return {"status": "success", "message": f"Project {id} and files deleted"}

# Clip Endpoints & Editor Action
@app.get("/api/clips/{id}", response_model=schemas.ClipResponse)
def get_clip(id: int, db: Session = Depends(get_db)):
    clip = crud.get_clip(db, id)
    if not clip:
        raise HTTPException(status_code=404, detail="Clip not found")
    return clip

@app.put("/api/clips/{id}", response_model=schemas.ClipResponse)
def update_clip_metadata(id: int, clip_update: schemas.ClipUpdate, db: Session = Depends(get_db)):
    """Updates clip captions, titles, hashtags, or edit parameters in the database."""
    clip = crud.update_clip(db, id, clip_update)
    if not clip:
        raise HTTPException(status_code=404, detail="Clip not found")
    return clip

@app.post("/api/clips/{id}/render")
def regenerate_clip(
    id: int,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    """
    Renders clip (cutting, reframing, caption overlays) based on edited database settings.
    Runs asynchronously using FastAPI BackgroundTasks.
    """
    clip = crud.get_clip(db, id)
    if not clip:
        raise HTTPException(status_code=404, detail="Clip not found")
        
    project = clip.project
    if not project or not project.original_video_path:
        raise HTTPException(status_code=400, detail="Original project video missing, cannot render clip")
        
    # Set status to rendering
    crud.update_clip_status(db, id, status="rendering")
    
    # Task to render asynchronously
    def render_task():
        db_session = SessionLocal()
        try:
            config = AppConfig(db_session)
            clip_model = crud.get_clip(db_session, id)
            project_model = clip_model.project
            
            project_dir = config.output_folder / f"{project_model.name.replace(' ', '_')}_{project_model.id}"
            
            # 1. Re-generate ASS Subtitle file
            ass_path = project_dir / "Captions" / f"clip_{clip_model.id}.ass"
            
            # Read transcription data
            with open(project_model.transcript_json_path, "r", encoding="utf-8") as f:
                transcript_data = json.load(f)
                
            words_list = []
            for seg in transcript_data.get("segments", []):
                words_list.extend(seg.get("words", []))
                
            # Parse subtitle modifications if present
            words_to_use = words_list
            if clip_model.subtitle_modifications:
                try:
                    # Parse modified words
                    words_to_use = json.loads(clip_model.subtitle_modifications)
                except Exception:
                    pass
            
            SubtitleGenerator.generate_ass(
                words_list=words_to_use,
                output_path=ass_path,
                style_name=clip_model.caption_style,
                start_time_offset=clip_model.start_time,
                end_time_offset=clip_model.end_time
            )
            
            # 2. Get face tracking crop filter
            smoothed_coords = FaceTracker.track_speaker(
                video_path=Path(project_model.original_video_path),
                start_time=clip_model.start_time,
                end_time=clip_model.end_time
            )
            
            import cv2
            cap = cv2.VideoCapture(project_model.original_video_path)
            width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
            height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
            cap.release()
            
            crop_filter = FaceTracker.get_crop_box_filter(smoothed_coords, width, height)
            
            # 3. Render Clip Video
            export_path = project_dir / "Exports" / f"clip_{clip_model.id}_9_16.mp4"
            bg_music = Path(clip_model.music_path) if clip_model.music_path else None
            
            VideoEditor.render_clip(
                video_path=Path(project_model.original_video_path),
                start_time=clip_model.start_time,
                end_time=clip_model.end_time,
                crop_filter=crop_filter,
                ass_path=ass_path,
                output_path=export_path,
                hardware_accel=config.hardware_acceleration,
                normalize_audio=clip_model.is_audio_normalized,
                voice_enhance=clip_model.is_voice_enhanced,
                background_music=bg_music,
                bypass_copyright=clip_model.is_copyright_bypass
            )
            
            # 4. Check Campaign Compliance warnings
            warnings_str = ""
            if project_model.campaign:
                clip_text = " ".join([
                    w["word"] for w in words_to_use 
                    if w["start"] >= clip_model.start_time and w["end"] <= clip_model.end_time
                ])
                warnings = CampaignManager.validate_clip_compliance(clip_model, clip_text, project_model.campaign)
                if warnings:
                    warnings_str = "\n".join(warnings)
                    
            # 5. Update Status
            crud.update_clip_status(
                db_session, 
                clip_id=clip_model.id, 
                status="completed", 
                video_path=str(export_path),
                warnings=warnings_str
            )
            print(f"Async Render: Clip {clip_model.id} successfully rendered.")
            
        except Exception as e:
            print(f"Async Render Failed for clip {id}: {e}")
            import traceback
            traceback.print_exc()
            crud.update_clip_status(db_session, clip_id=id, status="failed")
        finally:
            db_session.close()

    background_tasks.add_task(render_task)
    return {"status": "rendering", "message": "Rendering clip in background"}

# Channels Endpoints
@app.get("/api/channels", response_model=List[schemas.ChannelResponse])
def get_channels_endpoint(db: Session = Depends(get_db)):
    return crud.get_channels(db)

@app.post("/api/channels", response_model=schemas.ChannelResponse)
def create_channel_endpoint(channel: schemas.ChannelCreate, db: Session = Depends(get_db)):
    return crud.create_channel(db, channel)

@app.delete("/api/channels/{id}")
def delete_channel_endpoint(id: int, db: Session = Depends(get_db)):
    success = crud.delete_channel(db, id)
    if not success:
        raise HTTPException(status_code=404, detail="Channel not found")
    return {"message": "Channel deleted successfully"}

# PublishJobs Endpoints
@app.get("/api/clips/{clip_id}/publish-jobs", response_model=List[schemas.PublishJobResponse])
def get_clip_publish_jobs_endpoint(clip_id: int, db: Session = Depends(get_db)):
    return crud.get_publish_jobs_by_clip(db, clip_id)

@app.get("/api/publish-jobs", response_model=List[schemas.PublishJobResponse])
def get_all_publish_jobs_endpoint(db: Session = Depends(get_db)):
    return db.query(models.PublishJob).order_by(models.PublishJob.created_at.desc()).all()

@app.get("/api/projects/{project_id}/publish-jobs", response_model=List[schemas.PublishJobResponse])
def get_project_publish_jobs_endpoint(project_id: int, db: Session = Depends(get_db)):
    return db.query(models.PublishJob).join(models.Clip).filter(models.Clip.project_id == project_id).all()


@app.post("/api/publish-jobs", response_model=schemas.PublishJobResponse)
def create_publish_job_endpoint(job: schemas.PublishJobCreate, db: Session = Depends(get_db)):
    # Verify clip exists and is completed (rendered)
    clip = db.query(models.Clip).filter(models.Clip.id == job.clip_id).first()
    if not clip:
        raise HTTPException(status_code=404, detail="Clip not found")
    if clip.status != "completed":
        raise HTTPException(status_code=400, detail="Clip is not fully rendered yet. Please render before publishing.")
    
    # Check if a job already exists for this clip and channel
    existing = db.query(models.PublishJob).filter(
        models.PublishJob.clip_id == job.clip_id,
        models.PublishJob.channel_id == job.channel_id
    ).first()
    if existing:
        # Reset existing job to queued/scheduled
        updated = crud.update_publish_job(
            db, 
            job_id=existing.id, 
            status=job.status, 
            platform_post_id="", 
            platform_post_url="", 
            error_message="", 
            retry_count=0
        )
        if job.scheduled_time:
            existing.scheduled_time = job.scheduled_time
        else:
            existing.scheduled_time = None
        db.commit()
        return updated
        
    return crud.create_publish_job(db, job)

@app.delete("/api/publish-jobs/{id}")
def delete_publish_job_endpoint(id: int, db: Session = Depends(get_db)):
    db_job = crud.get_publish_job(db, id)
    if not db_job:
        raise HTTPException(status_code=404, detail="Publish job not found")
    db.delete(db_job)
    db.commit()
    return {"message": "Publish job cancelled and removed successfully"}


@app.on_event("shutdown")
def shutdown_event():
    worker.stop()
    scheduler.stop()
