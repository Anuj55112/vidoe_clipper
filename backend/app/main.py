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
import datetime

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

app = FastAPI(title="ScrollStop AI API", description="Local backend for ScrollStop AI video clipping tool")

# Safely start background worker and scheduler singleton threads
worker.start()
scheduler.start()

def validate_startup_configuration():
    db = SessionLocal()
    try:
        ok, msg = LLMFactory.check_llm_availability(db)
        if ok:
            print("✅ Startup Configuration Check: LLM Provider chain is active and healthy.")
        else:
            print(f"⚠️ Startup Configuration Notice: LLM providers status: {msg}")
    except Exception as e:
        print(f"Startup configuration check warning: {e}")
    finally:
        db.close()

validate_startup_configuration()

# Configure CORS for local development
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:8000",
        "http://127.0.0.1:8000",
        "*"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount the media folder so video and thumbnail files are accessible from frontend
# Exposes files at http://localhost:8000/media/Project_Name/...
output_dir = AppConfig().output_folder
output_dir.mkdir(parents=True, exist_ok=True)
app.mount("/media", StaticFiles(directory=str(output_dir)), name="media")

# Health Endpoint
@app.get("/api/health")
def get_system_health(db: Session = Depends(get_db)):
    """Live system health and resource metrics diagnostic endpoint."""
    import shutil
    import subprocess
    import resource
    from sqlalchemy import text
    
    config = AppConfig(db)
    
    # 1. Database connection check
    db_status = "connected"
    try:
        db.execute(text("SELECT 1"))
    except Exception:
        db_status = "error"

    # 2. FFmpeg check
    ffmpeg_status = "installed"
    try:
        res = subprocess.run(["ffmpeg", "-version"], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        if res.returncode != 0:
            ffmpeg_status = "error"
    except Exception:
        ffmpeg_status = "not_found"

    # 3. Hardware acceleration / GPU check
    gpu_status = config.get_setting("hardware_acceleration", "auto")
    import torch
    if torch.cuda.is_available():
        gpu_detail = "CUDA GPU"
    elif hasattr(torch.backends, "mps") and torch.backends.mps.is_available():
        gpu_detail = "Apple Silicon Metal (MPS)"
    else:
        gpu_detail = "CPU Software (libx264)"

    # 4. Queue metrics
    pending_count = db.query(models.QueueItem).filter(models.QueueItem.status == "pending").count()
    processing_count = db.query(models.QueueItem).filter(models.QueueItem.status == "processing").count()

    # 5. Disk usage
    disk = shutil.disk_usage("/")
    disk_total_gb = round(disk.total / (1024 ** 3), 1)
    disk_free_gb = round(disk.free / (1024 ** 3), 1)
    disk_used_pct = round(((disk.total - disk.free) / disk.total) * 100, 1)

    # 6. Memory usage via resource (max RSS in MB)
    rusage = resource.getrusage(resource.RUSAGE_SELF)
    # On macOS, ru_maxrss is in bytes
    rss_mb = round(rusage.ru_maxrss / (1024 * 1024), 1)

    return {
        "status": "online",
        "database": db_status,
        "ffmpeg": ffmpeg_status,
        "gpu": gpu_status,
        "gpu_detail": gpu_detail,
        "whisper_model": config.get_setting("whisper_model", "base"),
        "llm_provider": config.get_setting("llm_provider", "OpenAI"),
        "queue": {
            "pending": pending_count,
            "processing": processing_count,
            "total_active": pending_count + processing_count
        },
        "disk": {
            "total_gb": disk_total_gb,
            "free_gb": disk_free_gb,
            "used_pct": disk_used_pct
        },
        "memory": {
            "rss_mb": rss_mb
        },
        "worker_running": worker.running if hasattr(worker, "running") else True,
        "timestamp": datetime.datetime.utcnow().isoformat()
    }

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

@app.put("/api/settings/bulk")
def bulk_update_settings(settings: dict, db: Session = Depends(get_db)):
    """Save multiple settings in a single atomic transaction."""
    try:
        for key, value in settings.items():
            existing = db.query(models.Setting).filter(models.Setting.key == key).first()
            if existing:
                existing.value = str(value)
            else:
                db.add(models.Setting(key=str(key), value=str(value)))
        db.commit()
        return {"status": "ok", "saved": len(settings)}
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Failed to save settings: {e}")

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

    # Prevent duplicate queue entries
    existing_queue = crud.get_queue_item_by_project(db, id)
    if existing_queue and existing_queue.status in ["pending", "processing"]:
        raise HTTPException(status_code=409, detail=f"Project {id} is already queued or being processed (status: {existing_queue.status})")

    # Create queue item and start process
    queue_item = crud.create_queue_item(db, project_id=id)
    worker.add_project_to_queue(id)
    
    return queue_item

@app.get("/api/projects/{id}/queue", response_model=schemas.QueueItemResponse)
def get_project_queue_status(id: int, db: Session = Depends(get_db)):
    queue_item = crud.get_queue_item_by_project(db, id)
    if not queue_item:
        raise HTTPException(status_code=404, detail="Queue item not found for project")
        
    # Calculate queue position if waiting in the sequential queue
    queue_item.queue_position = None
    if queue_item.status == "paused":
        # Paused tasks are not in the active queue, no position
        queue_item.queue_position = None
    elif queue_item.status == "pending" and queue_item.progress == 100.0:
        processing_count = db.query(models.QueueItem).filter(
            models.QueueItem.status == "processing"
        ).count()
        
        pending_before_count = db.query(models.QueueItem).filter(
            models.QueueItem.status == "pending",
            models.QueueItem.progress == 100.0,
            models.QueueItem.created_at < queue_item.created_at
        ).count()
        
        queue_item.queue_position = processing_count + pending_before_count + 1
    elif queue_item.status == "processing":
        queue_item.queue_position = 1
        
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

@app.post("/api/clips/{id}/audit-retention")
def audit_clip_retention(id: int, db: Session = Depends(get_db)):
    """
    Audits a clip against the 9-point Retention Optimizer check.
    Saves failed rules as warnings in the database, and returns the results.
    """
    from app.services.retention_optimizer import RetentionOptimizer
    clip = crud.get_clip(db, id)
    if not clip:
        raise HTTPException(status_code=404, detail="Clip not found")
        
    audit_results = RetentionOptimizer.audit_clip(db, clip)
    
    failed_rules = audit_results.get("failed_rules", [])
    if failed_rules:
        warnings_str = "\n".join([f"⚠️ Retention Failure: {rule}" for rule in failed_rules])
        suggestions = audit_results.get("suggestions", [])
        if suggestions:
            warnings_str += "\n\n💡 Revisions Suggested:\n" + "\n".join([f"- {s}" for s in suggestions])
    else:
        warnings_str = None
        
    clip.warnings = warnings_str
    db.commit()
    db.refresh(clip)
    
    return {
        "id": clip.id,
        "score": audit_results.get("score", 10.0),
        "passed": audit_results.get("passed", True),
        "failed_rules": failed_rules,
        "suggestions": audit_results.get("suggestions", []),
        "warnings": clip.warnings
    }


@app.post("/api/clips/{id}/predict-distribution")
def predict_clip_distribution_endpoint(id: int, db: Session = Depends(get_db)):
    """
    Runs V3 Distribution Predictor and Euclidean similarity search on Clip.
    """
    from app.services.distribution_predictor import predict_clip_distribution
    prediction = predict_clip_distribution(db, id)
    if not prediction:
        raise HTTPException(status_code=500, detail="Failed to run distribution predictor.")
    return prediction

@app.post("/api/clips/{id}/apply-retention-improvements")
def apply_retention_improvements(id: int, db: Session = Depends(get_db)):
    """
    Leverages the LLM to rewrite and adjust the clip timing parameters 
    (start_time, end_time) and captions automatically based on retention recommendations.
    """
    clip = crud.get_clip(db, id)
    if not clip:
        raise HTTPException(status_code=404, detail="Clip not found")
        
    project = clip.project
    if not project:
        raise HTTPException(status_code=400, detail="Clip has no associated project")
        
    transcript_segments = []
    import os
    if project.transcript_json_path and os.path.exists(project.transcript_json_path):
        try:
            with open(project.transcript_json_path, "r", encoding="utf-8") as f:
                data = json.load(f)
                for s in data.get("segments", []):
                    if s["start"] >= (clip.start_time - 5.0) and s["end"] <= (clip.end_time + 5.0):
                        transcript_segments.append({
                            "start": s["start"],
                            "end": s["end"],
                            "text": s["text"].strip()
                        })
        except Exception as e:
            print(f"Error reading transcript for auto-improvements: {e}")

    try:
        llm = LLMFactory.create_fallback_provider(db)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"LLM Provider initialization failed: {str(e)}")

    system_prompt = (
        "You are an elite automated short-form video editor. "
        "Your task is to refine a clip's start time, end time, title, and social captions "
        "to resolve retention audit warnings."
    )

    user_prompt = f"""
We have a clip with these parameters:
- Title: "{clip.title}"
- Current Start Time: {clip.start_time}s
- Current End Time: {clip.end_time}s
- Current TikTok Caption: "{clip.tiktok_caption}"
- Current Instagram Caption: "{clip.instagram_caption}"
- Current YouTube Shorts Title: "{clip.youtube_shorts_title}"
- Current Warnings/Audit Failures:
"{clip.warnings}"

Here are the transcript segments around this clip's time range:
{json.dumps(transcript_segments)}

Your goal is to output corrected clip parameters that resolve the warnings:
1. Adjust the start_time (float) and end_time (float) to align with a perfect hook and closing beat based on the transcript segment timestamps. For example, if the hook starts at 1.5s, update start_time to 1.5. Keep duration between 20-35s if possible.
2. Rewrite the title, TikTok caption, Instagram caption, and YouTube Shorts title to be highly engaging, incorporating emojis and at least 15 hashtags.

Format the output strictly as a JSON object with these exact keys:
{{
  "start_time": float,
  "end_time": float,
  "title": "optimized title string",
  "tiktok_caption": "optimized tiktok caption",
  "instagram_caption": "optimized instagram caption",
  "youtube_shorts_title": "optimized youtube shorts title",
  "hashtags": "at least 15 viral hashtags separated by spaces"
}}
"""

    try:
        content = llm.generate(prompt=user_prompt, system_prompt=system_prompt, json_mode=True)
        updated_data = json.loads(content)
        
        clip.start_time = updated_data.get("start_time", clip.start_time)
        clip.end_time = updated_data.get("end_time", clip.end_time)
        clip.duration = clip.end_time - clip.start_time
        clip.title = updated_data.get("title", clip.title)
        clip.tiktok_caption = updated_data.get("tiktok_caption", clip.tiktok_caption)
        clip.instagram_caption = updated_data.get("instagram_caption", clip.instagram_caption)
        clip.youtube_shorts_title = updated_data.get("youtube_shorts_title", clip.youtube_shorts_title)
        clip.hashtags = updated_data.get("hashtags", clip.hashtags)
        
        from app.services.retention_optimizer import RetentionOptimizer
        audit_results = RetentionOptimizer.audit_clip(db, clip)
        failed_rules = audit_results.get("failed_rules", [])
        if failed_rules:
            warnings_str = "\n".join([f"⚠️ Retention Failure: {rule}" for rule in failed_rules])
            suggestions = audit_results.get("suggestions", [])
            if suggestions:
                warnings_str += "\n\n💡 Revisions Suggested:\n" + "\n".join([f"- {s}" for s in suggestions])
            clip.warnings = warnings_str
        else:
            clip.warnings = None
            
        db.commit()
        db.refresh(clip)
        
        return {
            "status": "success",
            "clip": {
                "id": clip.id,
                "start_time": clip.start_time,
                "end_time": clip.end_time,
                "title": clip.title,
                "tiktok_caption": clip.tiktok_caption,
                "instagram_caption": clip.instagram_caption,
                "youtube_shorts_title": clip.youtube_shorts_title,
                "hashtags": clip.hashtags,
                "warnings": clip.warnings
            }
        }
    except Exception as e:
        print(f"Error applying retention improvements: {e}")
        detail = str(e)
        if "All LLM providers" in detail:
            detail = "All LLM providers (Gemini, OpenAI) are currently rate-limited or out of quota. Please retry shortly."
        raise HTTPException(status_code=500, detail=detail)

@app.post("/api/clips/{id}/generate-viral-captions")
def generate_viral_captions(id: int, db: Session = Depends(get_db)):
    """
    Uses the configured AI model to analyze the clip transcript text 
    and generate 3 different highly engaging viral caption sets (title + description + hashtags).
    """
    import os
    clip = crud.get_clip(db, id)
    if not clip:
        raise HTTPException(status_code=404, detail="Clip not found")
        
    project = clip.project
    if not project:
        raise HTTPException(status_code=400, detail="Clip has no associated project")
        
    transcript_text = ""
    if project.transcript_json_path and os.path.exists(project.transcript_json_path):
        try:
            with open(project.transcript_json_path, "r", encoding="utf-8") as f:
                data = json.load(f)
                segs = []
                for s in data.get("segments", []):
                    if s["start"] >= clip.start_time and s["end"] <= clip.end_time:
                        segs.append(s["text"].strip())
                transcript_text = " ".join(segs)
        except Exception as e:
            print(f"Error reading transcript for clip {id}: {e}")

    if not transcript_text:
        transcript_text = clip.title or "Interactive Short-Form Video"

    try:
        llm = LLMFactory.create_fallback_provider(db)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"LLM Provider initialization failed: {str(e)}")

    system_prompt = (
        "You are an elite viral content editor and expert social copywriter. "
        "Your task is to analyze the spoken transcript of a short-form video and write 3 highly engaging, "
        "retention-optimized caption options that increase views, shares, and follows."
    )

    user_prompt = f"""
Analyze this spoken transcript from a 9:16 short clip:
"{transcript_text}"

Generate exactly 3 viral caption options for TikTok/Instagram/YouTube.
Each caption must contain:
1. A hook-driven Title/Headline (Max 6 words, all uppercase, high curiosity).
2. A description (1-2 punchy lines summarizing the core value/story).
3. Call-To-Action (CTA) (e.g. "Save this for later", "Comment your thoughts", "Follow for daily tips").
4. At least 15 highly relevant popular/trending social media hashtags.

Format the output strictly as a JSON object with a single root key "options" containing an array of 3 objects structured as:
{{
  "options": [
    {{
      "title": "catchy headline",
      "description": "short description with emojis",
      "cta": "engaging call to action",
      "hashtags": "Space-separated string of AT LEAST 15 hashtags (e.g. #hashtag1 #hashtag2 ... #hashtag15)",
      "full_caption": "headline + description + cta + hashtags formatted as a single ready-to-copy post"
    }}
  ]
}}
"""

    content = llm.generate(prompt=user_prompt, system_prompt=system_prompt, json_mode=True)
    try:
        parsed = json.loads(content)
        return parsed
    except Exception as e:
        print(f"Error parsing viral captions JSON: {e}")
        return {
            "options": [
                {
                    "title": clip.title or "Viral Moment",
                    "description": "Check out this crazy moment!",
                    "cta": "Follow for more!",
                    "hashtags": "#viral #shorts",
                    "full_caption": f"🎥 {clip.title}\n\nCheck out this crazy moment!\n\nFollow for more!\n\n#viral #shorts"
                }
            ]
        }

@app.post("/api/clips/{id}/ai-writer")
def generate_ai_writer_copy(id: int, db: Session = Depends(get_db)):
    """
    Uses the configured AI model to analyze the clip transcript text,
    generates viral copy, updates the clip record in the DB, and returns it.
    """
    import os
    clip = crud.get_clip(db, id)
    if not clip:
        raise HTTPException(status_code=404, detail="Clip not found")
        
    project = clip.project
    if not project:
        raise HTTPException(status_code=400, detail="Clip has no associated project")
        
    transcript_text = ""
    if project.transcript_json_path and os.path.exists(project.transcript_json_path):
        try:
            with open(project.transcript_json_path, "r", encoding="utf-8") as f:
                data = json.load(f)
                segs = []
                for s in data.get("segments", []):
                    if s["start"] >= clip.start_time and s["end"] <= clip.end_time:
                        segs.append(s["text"].strip())
                transcript_text = " ".join(segs)
        except Exception as e:
            print(f"Error reading transcript for clip {id}: {e}")

    if not transcript_text:
        transcript_text = clip.title or "Interactive Short-Form Video"

    try:
        llm = LLMFactory.create_fallback_provider(db)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"LLM Provider initialization failed: {str(e)}")

    system_prompt = (
        "You are an elite viral content editor and expert social copywriter. "
        "Your task is to analyze the spoken transcript of a short-form video and write a highly engaging, "
        "retention-optimized caption that increases views, shares, and follows."
    )

    user_prompt = f"""
Analyze this spoken transcript from a 9:16 short clip:
"{transcript_text}"

Generate a single best viral caption choice for TikTok/Instagram/YouTube.
The caption must contain:
1. A hook-driven Title/Headline (Max 6 words, all uppercase, high curiosity).
2. A description (1-2 punchy lines summarizing the core value/story).
3. Call-To-Action (CTA) (e.g. "Save this for later", "Comment your thoughts", "Follow for daily tips").
4. At least 15 highly relevant popular/trending social media hashtags.

Format the output strictly as a JSON object structured as:
{{
  "title": "catchy headline",
  "description": "short description with emojis",
  "cta": "engaging call to action",
  "hashtags": "Space-separated string of AT LEAST 15 hashtags (e.g. #hashtag1 #hashtag2 ... #hashtag15)"
}}
"""

    content = llm.generate(prompt=user_prompt, system_prompt=system_prompt, json_mode=True)
    try:
        parsed = json.loads(content)
        # Update the clip in the database
        clip.title = parsed.get("title", clip.title)
        clip.youtube_shorts_title = parsed.get("title", clip.youtube_shorts_title)
        
        desc = parsed.get("description", "")
        cta = parsed.get("cta", "")
        full_caption = desc
        if cta:
            full_caption += "\n\n" + cta
            
        clip.tiktok_caption = full_caption
        clip.instagram_caption = full_caption
        clip.hashtags = parsed.get("hashtags", clip.hashtags)
        
        db.commit()
        db.refresh(clip)
        
        return {"status": "ok", "clip": clip}
    except Exception as e:
        print(f"Error parsing viral captions JSON: {e}")
        # Fallback update
        clip.title = clip.title or "Viral Moment"
        clip.tiktok_caption = "Check out this crazy moment!\n\nFollow for more!"
        clip.instagram_caption = "Check out this crazy moment!\n\nFollow for more!"
        clip.hashtags = "#viral #shorts"
        db.commit()
        db.refresh(clip)
        return {"status": "ok", "clip": clip}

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
    jobs = db.query(models.PublishJob).order_by(models.PublishJob.created_at.desc()).all()
    for job in jobs:
        if job.clip:
            job.clip_title = job.clip.title
            job.clip_thumbnail_path = job.clip.thumbnail_path
            job.clip_project_id = job.clip.project_id
            job.virality_score = job.clip.virality_score
            job.hook_score = job.clip.hook_score
            job.retention_score = job.clip.retention_score
            job.emotion_score = job.clip.emotion_score
    return jobs

@app.get("/api/projects/{project_id}/publish-jobs", response_model=List[schemas.PublishJobResponse])
def get_project_publish_jobs_endpoint(project_id: int, db: Session = Depends(get_db)):
    jobs = db.query(models.PublishJob).join(models.Clip).filter(models.Clip.project_id == project_id).all()
    for job in jobs:
        if job.clip:
            job.clip_title = job.clip.title
            job.clip_thumbnail_path = job.clip.thumbnail_path
            job.clip_project_id = job.clip.project_id
            job.virality_score = job.clip.virality_score
            job.hook_score = job.clip.hook_score
            job.retention_score = job.clip.retention_score
            job.emotion_score = job.clip.emotion_score
    return jobs

@app.post("/api/publish-jobs/{id}/publish-now")
def publish_job_now_endpoint(id: int, db: Session = Depends(get_db)):
    """Triggers immediate posting of a publish job to the destination social channel."""
    job = db.query(models.PublishJob).filter(models.PublishJob.id == id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Publish job not found")
        
    if job.status == "published":
        raise HTTPException(status_code=400, detail="Job has already been published.")
        
    config = AppConfig(db)
    from app.services.scheduler import SocialScheduler
    scheduler = SocialScheduler()
    
    # Set job status to queued and clear past error
    job.status = "queued"
    job.error_message = None
    job.scheduled_time = datetime.datetime.now()
    db.commit()
    
    try:
        scheduler._publish_job(db, job, config)
        db.refresh(job)
        return {
            "status": "success",
            "message": "Job published successfully!",
            "post_url": job.platform_post_url,
            "job_status": job.status
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Publishing failed: {e}")

@app.put("/api/publish-jobs/{id}/reschedule")
def reschedule_publish_job_endpoint(id: int, payload: dict, db: Session = Depends(get_db)):
    """Reschedules a publish job for a custom date and time."""
    job = db.query(models.PublishJob).filter(models.PublishJob.id == id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Publish job not found")
        
    scheduled_time_str = payload.get("scheduled_time")
    if not scheduled_time_str:
        raise HTTPException(status_code=400, detail="scheduled_time is required.")
        
    try:
        new_time = datetime.datetime.fromisoformat(scheduled_time_str.replace("Z", "+00:00"))
        job.scheduled_time = new_time
        job.status = "scheduled"
        job.error_message = None
        db.commit()
        db.refresh(job)
        return {
            "status": "success",
            "message": f"Job rescheduled for {new_time}",
            "job": {
                "id": job.id,
                "status": job.status,
                "scheduled_time": job.scheduled_time.isoformat()
            }
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Invalid date format: {e}")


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
        if existing.status == "published":
            raise HTTPException(status_code=400, detail="This clip has already been successfully published to this channel.")
            
        # Reset existing draft/failed job to scheduled
        target_status = job.status
        target_time = job.scheduled_time
        if target_status == "queued" or (target_status == "scheduled" and not target_time):
            target_status = "scheduled"
            target_time = worker.calculate_next_free_slot(db, job.channel_id)
            
        updated = crud.update_publish_job(
            db, 
            job_id=existing.id, 
            status=target_status, 
            platform_post_id="", 
            platform_post_url="", 
            error_message="", 
            retry_count=0
        )
        existing.scheduled_time = target_time
        db.commit()
        return updated
        
    # Auto-schedule override for new jobs
    if job.status == "queued" or (job.status == "scheduled" and not job.scheduled_time):
        job.status = "scheduled"
        job.scheduled_time = worker.calculate_next_free_slot(db, job.channel_id)
        
    return crud.create_publish_job(db, job)

@app.delete("/api/publish-jobs/{id}")
def delete_publish_job_endpoint(id: int, db: Session = Depends(get_db)):
    db_job = crud.get_publish_job(db, id)
    if not db_job:
        raise HTTPException(status_code=404, detail="Publish job not found")
    db.delete(db_job)
    db.commit()
    return {"message": "Publish job cancelled and removed successfully"}


@app.post("/api/publish-jobs/{id}/sync-analytics", response_model=schemas.PublishJobResponse)
def sync_publish_job_analytics_endpoint(id: int, db: Session = Depends(get_db)):
    import json
    db_job = crud.get_publish_job(db, id)
    if not db_job:
        raise HTTPException(status_code=404, detail="Publish job not found")
    if db_job.status != "published":
        raise HTTPException(status_code=400, detail="Analytics can only be synced for published videos.")
    if not db_job.platform_post_id:
        raise HTTPException(status_code=400, detail="No YouTube video ID found for this job.")
        
    # Get channel credentials
    channel = db_job.channel
    if not channel or channel.platform != "youtube":
        raise HTTPException(status_code=400, detail="Analytics syncing is currently only supported for YouTube channels.")
        
    from app.services.youtube_analytics import fetch_youtube_video_analytics
    
    stats = fetch_youtube_video_analytics(
        credentials_json=channel.credentials_json,
        video_id=db_job.platform_post_id,
        publish_date=db_job.published_time
    )
    
    if stats is None:
        raise HTTPException(status_code=500, detail="Failed to retrieve analytics from YouTube API.")
        
    # Update job in database
    retention_json = json.dumps(stats.get("retention_curve", []))
    updated_job = crud.update_publish_job_analytics(
        db=db,
        job_id=db_job.id,
        views=stats.get("views", 0),
        likes=stats.get("likes", 0),
        comments=stats.get("comments", 0),
        shares=stats.get("shares", 0),
        retention_data=retention_json
    )
    
    return updated_job
