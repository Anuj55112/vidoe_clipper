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
        self.downloading_projects = set()      # Track currently downloading project IDs
        self.downloading_lock = threading.Lock()
        self.processing_queue = queue.Queue()  # Thread-safe queue for downloaded projects ready to render

    def start(self):
        self.running = True
        self.worker_thread = threading.Thread(target=self._run_loop, daemon=True)
        self.worker_thread.start()
        print("Background processing worker started.")
        
        # Recover interrupted/pending/paused queue items from DB on startup
        try:
            import datetime
            db = SessionLocal()
            today_utc = datetime.datetime.utcnow().date()
            
            # Pending/processing items, and paused items from yesterday or earlier
            stuck_items = db.query(models.QueueItem).filter(
                (models.QueueItem.status.in_(["pending", "processing"])) |
                ((models.QueueItem.status == "paused") & (models.QueueItem.updated_at < datetime.datetime.combine(today_utc, datetime.time.min)))
            ).order_by(models.QueueItem.created_at.asc()).all()
            
            for item in stuck_items:
                if item.status == "processing":
                    # Was mid-process when server stopped — restart from beginning
                    item.status = "pending"
                    item.progress = 0.0
                    item.current_step = "Queued for retry (restart)"
                    db.commit()
                    print(f"Worker Recovery: Re-queuing project {item.project_id} for download.")
                    self.add_project_to_queue(item.project_id)
                    
                elif item.status == "paused":
                    # Rate-limited tasks that were paused — resume directly into processing queue
                    item.status = "pending"
                    item.progress = 100.0
                    item.current_step = "Download complete. Queued for AI processing."
                    db.commit()
                    print(f"Worker Recovery: Resuming rate-limited project {item.project_id}.")
                    
                elif item.status == "pending" and item.progress == 100.0:
                    # Already downloaded, waiting to be processed
                    print(f"Worker Recovery: Downloaded project {item.project_id} ready in queue.")
                    
                elif item.status == "pending":
                    # Partially downloaded or not started — re-download
                    item.progress = 0.0
                    item.current_step = "Queued for retry (restart)"
                    db.commit()
                    print(f"Worker Recovery: Re-queuing project {item.project_id} for download.")
                    self.add_project_to_queue(item.project_id)
                    
            db.close()
        except Exception as e:
            print(f"Error during worker recovery: {e}")

    def stop(self):
        self.running = False
        print("Stopping background worker...")

    def calculate_next_free_slot(self, db: Session, channel_id: int):
        """Calculates next available fixed time slot (9am, 1pm, 7:30pm, 10:30pm) with less than 5 videos."""
        import datetime
        now = datetime.datetime.now()
        
        # Fixed slot hours (9:00 AM, 1:00 PM, 7:30 PM, 10:30 PM)
        slot_hours = [(9, 0), (13, 0), (19, 30), (22, 30)]
        
        # Start checking from today
        check_date = now.date()
        
        # Look ahead up to 90 days to find a slot with < 5 videos
        for day_offset in range(90):
            current_check_date = check_date + datetime.timedelta(days=day_offset)
            
            for hour, minute in slot_hours:
                # Construct slot datetime
                slot_dt = datetime.datetime.combine(current_check_date, datetime.time(hour, minute))
                
                # If slot is in the past, skip it
                if slot_dt <= now:
                    continue
                    
                # Query scheduled jobs count in this slot range (+/- 2 minutes)
                start_range = slot_dt - datetime.timedelta(minutes=2)
                end_range = slot_dt + datetime.timedelta(minutes=2)
                
                scheduled_count = db.query(models.PublishJob).filter(
                    models.PublishJob.channel_id == channel_id,
                    models.PublishJob.status == "scheduled",
                    models.PublishJob.scheduled_time >= start_range,
                    models.PublishJob.scheduled_time <= end_range
                ).count()
                
                if scheduled_count < 3:
                    return slot_dt
                    
        # Fallback rollover
        return now + datetime.timedelta(days=1)

    def _resume_paused_tasks_if_next_day(self):
        import datetime
        db: Session = SessionLocal()
        try:
            config = AppConfig(db)
            pause_until_str = config.pause_until_time
            if pause_until_str:
                try:
                    pause_until_dt = datetime.datetime.fromisoformat(pause_until_str)
                    if datetime.datetime.utcnow() < pause_until_dt:
                        # System is currently paused by user until pause_until_dt
                        return
                except Exception:
                    pass

            today_utc = datetime.datetime.utcnow().date()
            paused_items = db.query(models.QueueItem).filter(
                models.QueueItem.status == "paused"
            ).all()
            
            for item in paused_items:
                if item.updated_at.date() < today_utc:
                    print(f"Worker: Resuming project {item.project_id} paused on {item.updated_at.date()}")
                    
                    item.status = "pending"
                    item.progress = 100.0
                    item.current_step = "Resuming paused task from yesterday..."
                    item.error_message = None
                    
                    proj = db.query(models.Project).filter(models.Project.id == item.project_id).first()
                    if proj:
                        proj.status = "processing"
                        
                    db.commit()
        except Exception as e:
            print(f"Error resuming paused tasks: {e}")
        finally:
            db.close()

    def add_project_to_queue(self, project_id: int):
        with self.downloading_lock:
            if project_id in self.downloading_projects:
                print(f"Project {project_id} is already in the download queue.")
                return
            self.downloading_projects.add(project_id)
            
        print(f"Worker: Queued Project {project_id} for concurrent download.")
        # Start download in a parallel thread immediately!
        threading.Thread(target=self._run_download, args=(project_id,), daemon=True).start()

    def _run_download(self, project_id: int):
        db: Session = SessionLocal()
        config = AppConfig(db)
        try:
            crud.update_queue_progress(db, project_id, progress=5.0, current_step="Initializing download", status="pending")
            crud.update_project_status(db, project_id, status="processing")
            
            project = db.query(models.Project).filter(models.Project.id == project_id).first()
            if not project:
                print(f"Error: Project {project_id} not found in database.")
                with self.downloading_lock:
                    self.downloading_projects.discard(project_id)
                return

            project_dir = config.output_folder / f"{project.name.replace(' ', '_')}_{project.id}"
            project_dir.mkdir(parents=True, exist_ok=True)
            
            # Progress callback helper for download
            def dl_progress(pct):
                overall = 10.0 + (pct / 100.0) * 80.0
                crud.update_queue_progress(db, project_id, progress=round(overall, 1), current_step=f"Downloading video ({pct:.0f}%)")

            print(f"Worker Download: Starting video ingest for project '{project.name}'")
            original_video_path = VideoDownloader.download(
                project.source_path_or_url, 
                project_dir, 
                progress_callback=dl_progress if VideoDownloader.is_youtube_url(project.source_path_or_url) else None
            )
            
            # Update path in DB and queue for sequential processing
            crud.update_project_status(db, project_id, status="processing", original_video_path=str(original_video_path))
            crud.update_queue_progress(db, project_id, progress=100.0, current_step="Download complete. Queued for AI processing.", status="pending")
            
            print(f"Worker Download: Project {project_id} download complete. Added to sequential processing queue.")
            
        except Exception as e:
            err_msg = str(e)
            print(f"Worker Download failed on project {project_id}: {err_msg}")
            traceback.print_exc()
            crud.update_queue_progress(db, project_id, progress=100.0, current_step="Download Failed", status="failed", error_message=err_msg)
            crud.update_project_status(db, project_id, status="failed")
            with self.downloading_lock:
                self.downloading_projects.discard(project_id)
        finally:
            db.close()

    def _recover_stuck_processing_tasks(self):
        """Detect queue items stuck in 'processing' or stuck in downloading ('pending' with progress 0..100) and recover them."""
        import datetime
        db: Session = SessionLocal()
        try:
            cutoff = datetime.datetime.utcnow() - datetime.timedelta(minutes=20)
            
            # 1. Recover items stuck in 'processing' status
            stuck = db.query(models.QueueItem).filter(
                models.QueueItem.status == "processing",
                models.QueueItem.updated_at < cutoff
            ).all()
            for item in stuck:
                print(f"Worker Heartbeat: Project {item.project_id} stuck in 'processing' since {item.updated_at}. Requeueing.")
                item.status = "pending"
                item.progress = 0.0
                item.current_step = "Requeued after worker crash detection"
                item.error_message = None
                proj = db.query(models.Project).filter(models.Project.id == item.project_id).first()
                if proj:
                    proj.status = "processing"
                db.commit()
                with self.downloading_lock:
                    self.downloading_projects.discard(item.project_id)
                self.add_project_to_queue(item.project_id)

            # 2. Recover items stuck in downloading phase (pending status with progress between 0% and 100%)
            stuck_downloading = db.query(models.QueueItem).filter(
                models.QueueItem.status == "pending",
                models.QueueItem.progress > 0.0,
                models.QueueItem.progress < 100.0,
                models.QueueItem.updated_at < cutoff
            ).all()
            for item in stuck_downloading:
                print(f"Worker Heartbeat: Project {item.project_id} download stuck at {item.progress}% since {item.updated_at}. Restarting download.")
                item.progress = 0.0
                item.current_step = "Requeued download after crash detection"
                item.error_message = None
                db.commit()
                with self.downloading_lock:
                    self.downloading_projects.discard(item.project_id)
                self.add_project_to_queue(item.project_id)
        except Exception as e:
            print(f"Worker Heartbeat error: {e}")
        finally:
            db.close()

    def _run_loop(self):
        import time
        last_pause_check = 0
        last_heartbeat = 0
        
        while self.running:
            # Check for paused tasks to resume next day
            now_ts = time.time()
            if now_ts - last_pause_check >= 60.0:
                last_pause_check = now_ts
                try:
                    self._resume_paused_tasks_if_next_day()
                except Exception as check_err:
                    print(f"Error checking paused tasks: {check_err}")

            if now_ts - last_heartbeat >= 300.0:
                last_heartbeat = now_ts
                try:
                    self._recover_stuck_processing_tasks()
                except Exception as hb_err:
                    print(f"Error in heartbeat check: {hb_err}")
                    
            # Check database for next project to process
            db: Session = SessionLocal()
            project_id = None
            try:
                # 0. Check if user requested system-wide pause until a specific time
                config = AppConfig(db)
                pause_until_str = config.pause_until_time
                if pause_until_str:
                    try:
                        pause_until_dt = datetime.datetime.fromisoformat(pause_until_str)
                        if datetime.datetime.utcnow() < pause_until_dt:
                            time.sleep(10.0)
                            continue
                    except Exception:
                        pass
                # 1. Check if any project is CURRENTLY being processed (CPU/GPU bound)
                active_processing = db.query(models.QueueItem).filter(
                    models.QueueItem.status == "processing"
                ).first()

                if active_processing:
                    # System worker is currently busy processing active_processing.project_id!
                    # Do not start another project; wait for active_processing to finish completely!
                    time.sleep(2.0)
                    continue

                # 2. Pick the OLDEST downloaded project waiting in queue (FIFO order by created_at)
                next_item = db.query(models.QueueItem).filter(
                    models.QueueItem.status == "pending",
                    models.QueueItem.progress == 100.0
                ).order_by(models.QueueItem.created_at.asc()).first()

                if not next_item:
                    # No downloaded projects waiting to process
                    time.sleep(2.0)
                    continue

                # 3. Pre-Flight Rate Limit Guard: Verify LLM API is available BEFORE starting video processing!
                from app.services.llm_provider import LLMFactory
                llm_ok, probe_msg = LLMFactory.check_llm_availability(db)
                if not llm_ok:
                    print(f"Worker Pre-Flight Guard: All LLM API keys are rate-limited or out of quota. Postponing video processing for project {next_item.project_id} until API key quota resets.")
                    time.sleep(30.0)  # Sleep 30s before re-probing API keys
                    continue

                project_id = next_item.project_id
            finally:
                db.close()

            # Execute processing strictly for this single project from start to finish
            try:
                print(f"Worker Processing Loop: Starting AI pipeline for project {project_id} (FIFO Queue)")
                self._process_project_after_download(project_id)
            except Exception as e:
                print(f"Critical error processing project {project_id}: {e}")
                traceback.print_exc()
            finally:
                with self.downloading_lock:
                    self.downloading_projects.discard(project_id)

    def _process_project_after_download(self, project_id: int):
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

            # 2. Retrieve already downloaded original video path from DB
            original_video_path = project.original_video_path
            if not original_video_path or not Path(original_video_path).exists():
                raise FileNotFoundError(f"Original video file not found or downloaded: {original_video_path}")

            # 3. Audio Extraction
            audio_path = project_dir / "original_audio.wav"
            if not audio_path.exists() or audio_path.stat().st_size == 0:
                print("Worker: Extracting audio...")
                crud.update_queue_progress(db, project_id, progress=35.0, current_step="Extracting audio")
                AudioProcessor.extract_audio(Path(original_video_path), audio_path)
            else:
                print(f"Worker: Reusing existing audio file at {audio_path}")
            
            # Voice Enhancement (Normalization + vocal equalization)
            enhanced_audio_path = project_dir / "enhanced_audio.wav"
            if not enhanced_audio_path.exists() or enhanced_audio_path.stat().st_size == 0:
                print("Worker: Enhancing audio voice...")
                crud.update_queue_progress(db, project_id, progress=40.0, current_step="Enhancing audio voice")
                AudioProcessor.enhance_audio(audio_path, enhanced_audio_path, normalize=True, enhance_voices=True)
            else:
                print(f"Worker: Reusing existing enhanced audio file at {enhanced_audio_path}")
            
            crud.update_project_status(db, project_id, status="processing", audio_path=str(enhanced_audio_path))
            
            # 4. Transcription
            transcript_json_path = project_dir / "transcript.json"
            if not transcript_json_path.exists() or transcript_json_path.stat().st_size == 0:
                print("Worker: Transcribing...")
                crud.update_queue_progress(db, project_id, progress=45.0, current_step="Transcribing audio with Whisper")
                openai_key = config.openai_api_key
                use_api = bool(openai_key)  # If API key is present, default to API Whisper for speed & accuracy
                VideoTranscriber.transcribe(
                    audio_path=enhanced_audio_path, 
                    output_json_path=transcript_json_path,
                    api_key=openai_key,
                    use_api=use_api,
                    model_name=config.whisper_model,
                    language=config.transcription_language
                )
            else:
                print(f"Worker: Reusing existing transcript file at {transcript_json_path}")
            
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

            # Extract words list for ASS subtitles and free transcript_data memory (MB9 Memory Release)
            all_words_list = []
            for seg in transcript_data.get("segments", []):
                all_words_list.extend(seg.get("words", []))
            del transcript_data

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
                
                # Auto Retention Optimizer Audit during ingestion
                try:
                    from app.services.retention_optimizer import RetentionOptimizer
                    audit_results = RetentionOptimizer.audit_clip(db, db_clip)
                    failed_rules = audit_results.get("failed_rules", [])
                    if failed_rules:
                        warnings_str = "\n".join([f"⚠️ Retention Failure: {rule}" for rule in failed_rules])
                        suggestions = audit_results.get("suggestions", [])
                        if suggestions:
                            warnings_str += "\n\n💡 Revisions Suggested:\n" + "\n".join([f"- {s}" for s in suggestions])
                        db_clip.warnings = warnings_str
                        db.commit()
                except Exception as audit_err:
                    print(f"Error auditing clip retention during ingestion: {audit_err}")
                
                # Save metadata JSON file
                clip_metadata_path = metadata_dir / f"clip_{db_clip.id}_meta.json"
                with open(clip_metadata_path, "w", encoding="utf-8") as f:
                    json.dump(raw_clip, f, indent=2, ensure_ascii=False)
                
                # Generate ASS subtitle file
                ass_path = captions_dir / f"clip_{db_clip.id}.ass"
                words_list = all_words_list
                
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
                                schedule_time = self.calculate_next_free_slot(db, channel.id)
                                db_job = models.PublishJob(
                                    clip_id=clip.id,
                                    channel_id=channel.id,
                                    status="scheduled",
                                    scheduled_time=schedule_time
                                )
                                db.add(db_job)
                                db.commit()

            # Clean up intermediate audio files to free up disk space (MB3 File Cleanup)
            try:
                if audio_path.exists():
                    audio_path.unlink()
                if enhanced_audio_path.exists():
                    enhanced_audio_path.unlink()
                print(f"Worker: Intermediate audio files cleaned up for project {project_id}.")
            except Exception as clean_err:
                print(f"Worker file cleanup warning for project {project_id}: {clean_err}")

            
        except Exception as e:
            err_msg = str(e)
            print(f"Worker failed on project {project_id}: {err_msg}")
            traceback.print_exc()
            
            # Check if this error is due to a rate limit or token quota limit
            err_lower = err_msg.lower()
            is_rate_limit = any(x in err_lower for x in [
                "429", "too many requests", "resourceexhausted", 
                "resource exhausted", "rate limit", "ratelimit", 
                "quota exceeded", "token limit", "token quota"
            ])
            
            if is_rate_limit:
                print(f"Worker: LLM Rate limit detected for project {project_id}. Pausing task until tomorrow.")
                crud.update_queue_progress(
                    db, 
                    project_id, 
                    progress=70.0,  # Keep it at the AI analysis step
                    current_step="Paused: LLM Rate Limit reached. Resuming automatically tomorrow.", 
                    status="paused", 
                    error_message=err_msg
                )
                crud.update_project_status(db, project_id, status="paused")
            else:
                crud.update_queue_progress(db, project_id, progress=100.0, current_step="Failed", status="failed", error_message=err_msg)
                crud.update_project_status(db, project_id, status="failed")
            
        finally:
            db.close()

# Single background worker instance
worker = ProcessingWorker()
