import json
import cv2
import threading
import queue
import traceback
from pathlib import Path
from sqlalchemy.orm import Session
from app.database import SessionLocal
from app import crud, models, schemas
from app.config import AppConfig

# Services
from app.services.downloader import VideoDownloader
from app.services.audio import AudioProcessor
from app.services.transcriber import VideoTranscriber
from app.services.scene_detect import SceneDetector
from app.services.llm_analysis import LLMAnalyzer
from app.services.llm_provider import LLMFactory
from app.services.face_tracker import FaceTracker
from app.services.subtitler import SubtitleGenerator
from app.services.video_editor import VideoEditor
from app.services.campaign import CampaignManager

# Thread-safe in-memory task queue
job_queue = queue.Queue()

class ProcessingWorker:
    def __init__(self):
        self.worker_thread = None
        self.running = False

    def start(self):
        self.running = True
        self.worker_thread = threading.Thread(target=self._run_loop, daemon=True)
        self.worker_thread.start()
        print("Background processing worker started.")
        
        # Recover interrupted/pending queue items from DB on startup
        try:
            db = SessionLocal()
            stuck_items = db.query(models.QueueItem).filter(
                models.QueueItem.status.in_(["pending", "processing"])
            ).order_by(models.QueueItem.created_at.asc()).all()
            
            for item in stuck_items:
                if item.status == "processing":
                    item.status = "pending"
                    item.progress = 0.0
                    item.current_step = "Queued for retry (restart)"
                
                print(f"Worker Recovery: Adding project {item.project_id} back to queue.")
                self.add_project_to_queue(item.project_id)
            db.commit()
            db.close()
        except Exception as e:
            print(f"Error during worker recovery: {e}")

    def stop(self):
        self.running = False
        print("Stopping background worker...")

    def add_project_to_queue(self, project_id: int):
        # Prevent duplicate entries in the active job queue
        # Queue doesn't have list-like check easily, but since queue is small, we can check
        # DB queue status beforehand if needed. Here we just put.
        job_queue.put(project_id)
        print(f"Project {project_id} added to processing queue.")

    def _run_loop(self):
        while self.running:
            try:
                # Wait for a job with a timeout so the thread can exit clean
                project_id = job_queue.get(timeout=2.0)
            except queue.Empty:
                continue

            try:
                self._process_project(project_id)
            except Exception as e:
                print(f"Critical error processing project {project_id}: {e}")
                traceback.print_exc()
            finally:
                job_queue.task_done()

    def _process_project(self, project_id: int):
        db: Session = SessionLocal()
        config = AppConfig(db)
        
        try:
            # 1. Update queue status
            crud.update_queue_progress(db, project_id, progress=5.0, current_step="Initializing project", status="processing")
            crud.update_project_status(db, project_id, status="processing")
            
            project = crud.get_project(db, project_id)
            if not project:
                print(f"Error: Project {project_id} not found in database.")
                return

            # Setup directory structure
            # Folder format: /Users/.../Movies/ScrollStopAI/Project_Name_ID
            project_dir = config.output_folder / f"{project.name.replace(' ', '_')}_{project.id}"
            project_dir.mkdir(parents=True, exist_ok=True)
            
            clips_dir = project_dir / "Clips"
            captions_dir = project_dir / "Captions"
            thumbnails_dir = project_dir / "Thumbnails"
            metadata_dir = project_dir / "Metadata"
            exports_dir = project_dir / "Exports"
            
            for d in [clips_dir, captions_dir, thumbnails_dir, metadata_dir, exports_dir]:
                d.mkdir(parents=True, exist_ok=True)

            # 2. Download or copy original video
            print(f"Worker: Starting video ingest for project '{project.name}'")
            crud.update_queue_progress(db, project_id, progress=10.0, current_step="Ingesting video")
            
            # Progress callback helper for download
            def dl_progress(pct):
                # Map download percent 0-100 to overall progress 10-30%
                overall = 10.0 + (pct / 100.0) * 20.0
                crud.update_queue_progress(db, project_id, progress=round(overall, 1), current_step=f"Downloading video ({pct:.0f}%)")

            original_video_path = VideoDownloader.download(
                project.source_path_or_url, 
                project_dir, 
                progress_callback=dl_progress if VideoDownloader.is_youtube_url(project.source_path_or_url) else None
            )
            
            # Update DB with original video path
            crud.update_project_status(db, project_id, status="processing", original_video_path=str(original_video_path))
            
            # 3. Audio Extraction
            print("Worker: Extracting audio...")
            crud.update_queue_progress(db, project_id, progress=35.0, current_step="Extracting audio")
            audio_path = project_dir / "original_audio.wav"
            AudioProcessor.extract_audio(original_video_path, audio_path)
            
            # Voice Enhancement (Normalization + vocal equalization)
            crud.update_queue_progress(db, project_id, progress=40.0, current_step="Enhancing audio voice")
            enhanced_audio_path = project_dir / "enhanced_audio.wav"
            # Normalize and enhance voices
            AudioProcessor.enhance_audio(audio_path, enhanced_audio_path, normalize=True, enhance_voices=True)
            
            crud.update_project_status(db, project_id, status="processing", audio_path=str(enhanced_audio_path))
            
            # 4. Transcription
            print("Worker: Transcribing...")
            crud.update_queue_progress(db, project_id, progress=45.0, current_step="Transcribing audio with Whisper")
            
            openai_key = config.openai_api_key
            use_api = bool(openai_key)  # If API key is present, default to API Whisper for speed & accuracy
            
            transcript_json_path = project_dir / "transcript.json"
            VideoTranscriber.transcribe(
                audio_path=enhanced_audio_path, 
                output_json_path=transcript_json_path,
                api_key=openai_key,
                use_api=use_api,
                model_name=config.whisper_model,
                language=config.transcription_language
            )
            
            crud.update_project_status(db, project_id, status="processing", transcript_json_path=str(transcript_json_path))
            
            # Load transcript content
            with open(transcript_json_path, "r", encoding="utf-8") as f:
                transcript_data = json.load(f)

            # 5. Scene Detection
            print("Worker: Running scene detection...")
            crud.update_queue_progress(db, project_id, progress=60.0, current_step="Detecting visual scenes")
            scenes = SceneDetector.detect_scenes(original_video_path)
            
            # 6. Clip selection via configured LLM
            print("Worker: Analyzing transcript for hooks...")
            crud.update_queue_progress(db, project_id, progress=70.0, current_step="Analyzing clips with AI")
            
            llm = LLMFactory.create_fallback_provider(db)

            campaign_rules = None
            if project.campaign:
                campaign_rules = CampaignManager.get_campaign_rules_dict(project.campaign)

            raw_clips = LLMAnalyzer.analyze_transcript(
                transcript_data=transcript_data,
                llm=llm,
                campaign_rules=campaign_rules
            )

            if not raw_clips:
                raise RuntimeError("AI clip selector returned zero clips. Make sure LLM API keys are valid and video has speech.")

            # Save clips in DB and generate actual media
            total_clips = len(raw_clips)
            print(f"Worker: Rendering {total_clips} clips...")
            
            for idx, raw_clip in enumerate(raw_clips):
                step_pct = 75.0 + (idx / total_clips) * 20.0
                crud.update_queue_progress(
                    db, 
                    project_id, 
                    progress=round(step_pct, 1), 
                    current_step=f"Rendering clip {idx+1}/{total_clips}: {raw_clip['title']}"
                )
                
                # Create clip in database
                clip_schema = schemas.ClipBase(
                    start_time=raw_clip["start_time"],
                    end_time=raw_clip["end_time"],
                    duration=raw_clip["end_time"] - raw_clip["start_time"],
                    hook_score=raw_clip["hook_score"],
                    virality_score=raw_clip["virality_score"],
                    retention_score=raw_clip["retention_score"],
                    emotion_score=raw_clip["emotion_score"],
                    title=raw_clip["title"],
                    tiktok_caption=raw_clip["tiktok_caption"],
                    instagram_caption=raw_clip["instagram_caption"],
                    youtube_shorts_title=raw_clip["youtube_shorts_title"],
                    hashtags=raw_clip["hashtags"],
                    caption_style=config.default_caption_style
                )
                
                # Save to DB
                db_clip = crud.create_clip(db, project_id=project_id, clip=clip_schema)
                
                # Save metadata JSON file
                clip_metadata_path = metadata_dir / f"clip_{db_clip.id}_meta.json"
                with open(clip_metadata_path, "w", encoding="utf-8") as f:
                    json.dump(raw_clip, f, indent=2, ensure_ascii=False)
                
                # Generate ASS subtitle file
                ass_path = captions_dir / f"clip_{db_clip.id}.ass"
                words_list = []
                for seg in transcript_data.get("segments", []):
                    words_list.extend(seg.get("words", []))
                
                SubtitleGenerator.generate_ass(
                    words_list=words_list,
                    output_path=ass_path,
                    style_name=db_clip.caption_style,
                    start_time_offset=db_clip.start_time,
                    end_time_offset=db_clip.end_time
                )

                # Face tracking and Dynamic cropping to 9:16
                # Sample the video and calculate dynamic crop
                smoothed_coords = FaceTracker.track_speaker(
                    video_path=original_video_path,
                    start_time=db_clip.start_time,
                    end_time=db_clip.end_time
                )
                
                # Extract original dimensions
                cap = cv2.VideoCapture(str(original_video_path))
                width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
                height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
                cap.release()
                
                crop_filter = FaceTracker.get_crop_box_filter(smoothed_coords, width, height)
                
                # Output video path
                export_path = exports_dir / f"clip_{db_clip.id}_9_16.mp4"
                
                # Render Clip
                VideoEditor.render_clip(
                    video_path=original_video_path,
                    start_time=db_clip.start_time,
                    end_time=db_clip.end_time,
                    crop_filter=crop_filter,
                    ass_path=ass_path,
                    output_path=export_path,
                    hardware_accel=config.hardware_acceleration,
                    normalize_audio=False, # already normalized original audio if needed
                    voice_enhance=False,
                    bypass_copyright=db_clip.is_copyright_bypass
                )

                # Generate Thumbnail
                thumbnail_path = thumbnails_dir / f"clip_{db_clip.id}_thumb.jpg"
                VideoEditor.extract_thumbnail(
                    video_path=original_video_path,
                    timestamp=db_clip.start_time + 1.5, # take frame at 1.5s into clip
                    output_path=thumbnail_path,
                    text=raw_clip.get("thumbnail_text")
                )

                # Validate Campaign Rules Compliance
                warnings_str = ""
                if project.campaign:
                    clip_text = " ".join([
                        w["word"] for w in words_list 
                        if w["start"] >= db_clip.start_time and w["end"] <= db_clip.end_time
                    ])
                    warnings = CampaignManager.validate_clip_compliance(db_clip, clip_text, project.campaign)
                    if warnings:
                        warnings_str = "\n".join(warnings)
                
                # Update clip record in database
                crud.update_clip_status(
                    db, 
                    clip_id=db_clip.id, 
                    status="completed", 
                    video_path=str(export_path), 
                    thumbnail_path=str(thumbnail_path),
                    warnings=warnings_str
                )

            # 7. Complete Project Processing
            crud.update_queue_progress(db, project_id, progress=100.0, current_step="Completed", status="completed")
            crud.update_project_status(db, project_id, status="completed")
            print(f"Worker: Project '{project.name}' successfully completed.")
            
            # 8. Auto-Queue for publishing if enabled
            auto_publish = config.get_setting("enable_autopublish_after_render", "true").lower() == "true"
            if auto_publish:
                print("Worker: Auto-queuing completed clips for social publication...")
                active_channels = crud.get_channels(db)
                project_clips = crud.get_clips_by_project(db, project_id)
                for clip in project_clips:
                    if clip.status == "completed":
                        for channel in active_channels:
                            if not channel.is_active:
                                continue
                            
                            # Check if job already exists
                            existing = db.query(models.PublishJob).filter(
                                models.PublishJob.clip_id == clip.id,
                                models.PublishJob.channel_id == channel.id
                            ).first()
                            
                            if not existing:
                                print(f"Worker: Auto-queuing clip {clip.id} to channel {channel.name} ({channel.platform})")
                                db_job = models.PublishJob(
                                    clip_id=clip.id,
                                    channel_id=channel.id,
                                    status="queued"
                                )
                                db.add(db_job)
                db.commit()

            
        except Exception as e:
            err_msg = str(e)
            print(f"Worker failed on project {project_id}: {err_msg}")
            traceback.print_exc()
            crud.update_queue_progress(db, project_id, progress=100.0, current_step="Failed", status="failed", error_message=err_msg)
            crud.update_project_status(db, project_id, status="failed")
            
        finally:
            db.close()

# Single background worker instance
worker = ProcessingWorker()
