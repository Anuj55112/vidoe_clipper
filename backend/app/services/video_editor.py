import subprocess
import os
from pathlib import Path
from typing import List, Tuple, Dict, Optional

class VideoEditor:
    @staticmethod
    def escape_ffmpeg_path(path: str) -> str:
        """Escapes file path for FFmpeg filter complex (e.g. subtitles path)."""
        # On Unix systems (like macOS), we replace backslashes and escape colons
        escaped = path.replace("\\", "/").replace(":", "\\:")
        # Wrap in single quotes to handle spaces
        return f"'{escaped}'"

    @classmethod
    def extract_thumbnail(cls, video_path: Path, timestamp: float, output_path: Path, text: str = None) -> Path:
        """
        Extracts a frame at timestamp and saves as PNG/JPG thumbnail.
        Optionally overlays title text using FFmpeg drawtext.
        """
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Base extraction command
        cmd = [
            "ffmpeg", "-y",
            "-ss", str(timestamp),
            "-i", str(video_path),
            "-vframes", "1",
            "-q:v", "2"
        ]
        
        if text:
            # Add drawtext filter to draw thumbnail hook title
            # Montserrat/Impact or Arial is standard
            safe_text = text.replace('\\', '\\\\').replace("'", "\\\'").replace(':', '\\:').replace('%', '\\%')
            drawtext_filter = (
                f"drawtext=text='{safe_text}':fontcolor=white:fontsize=48:"
                f"box=1:boxcolor=black@0.6:boxborderw=10:x=(w-text_w)/2:y=(h-text_h)/2"
            )
            cmd.extend(["-vf", drawtext_filter])
            
        cmd.append(str(output_path))
        
        result = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        if result.returncode != 0:
            print(f"Thumbnail extraction failed: {result.stderr}")
            # Fallback to basic extraction without text if drawing text failed (e.g., missing font)
            if text:
                return cls.extract_thumbnail(video_path, timestamp, output_path, text=None)
            raise RuntimeError(f"FFmpeg thumbnail failed: {result.stderr}")
            
        return output_path

    @classmethod
    def render_clip(
        cls,
        video_path: Path,
        start_time: float,
        end_time: float,
        crop_filter: str,
        ass_path: Optional[Path],
        output_path: Path,
        hardware_accel: str = "auto",
        normalize_audio: bool = False,
        voice_enhance: bool = False,
        background_music: Optional[Path] = None,
        bypass_copyright: bool = False,
        progress_callback=None
    ) -> Path:
        """
        Cuts, reframes (9:16 crop), burns subtitles, enhances audio, overlays music,
        and encodes video using FFmpeg.
        """
        output_path.parent.mkdir(parents=True, exist_ok=True)
        duration = end_time - start_time
        
        # Build Filter Complex
        # 1. Video filtering (cropping + subtitles)
        video_filters = [crop_filter]
        if ass_path and ass_path.exists():
            escaped_ass = cls.escape_ffmpeg_path(str(ass_path))
            video_filters.append(f"subtitles={escaped_ass}")
            
        vf_str = ",".join(video_filters)
        
        # 2. Audio filtering (normalization + vocal EQ + background music mixing)
        audio_filters = []
        if voice_enhance:
            audio_filters.append("highpass=f=80,lowpass=f=8000,equalizer=f=3000:width_type=h:width=2000:g=3")
            
        if normalize_audio:
            audio_filters.append("loudnorm=I=-16:TP=-1.5:LRA=11")

        if bypass_copyright:
            # Shift pitch by 1.5% using native FFmpeg filters (imperceptible pitch shift, but changes fingerprint)
            audio_filters.append("asetrate=44100*1.015,atempo=0.98522,aresample=44100")
            
        af_str = ",".join(audio_filters) if audio_filters else "copy"

        # Determine Video Encoder
        # Use macOS hardware acceleration (h264_videotoolbox) if requested
        video_codec = "libx264"
        if hardware_accel in ["auto", "gpu"]:
            # Quick check if videotoolbox works, otherwise fallback
            video_codec = "h264_videotoolbox"

        # Construct FFmpeg Command
        cmd = [
            "ffmpeg", "-y",
            "-threads", "2",
            "-ss", f"{start_time:.3f}",
            "-t", f"{duration:.3f}",
            "-i", str(video_path)
        ]
        
        # Handle Background Music Overlay if provided
        if background_music and background_music.exists():
            cmd.extend(["-i", str(background_music)])
            
            # Mix main audio (0:a) and music (1:a)
            # volume=0.15 makes the music quiet behind the voice
            if af_str == "copy":
                filter_complex = f"[0:a]volume=1.0[v];[1:a]volume=0.15[m];[v][m]amix=inputs=2:duration=first[aout]"
            else:
                filter_complex = f"[0:a]{af_str}[v];[1:a]volume=0.15[m];[v][m]amix=inputs=2:duration=first[aout]"
                
            cmd.extend([
                "-filter_complex", f"[0:v]{vf_str}[vout];{filter_complex}",
                "-map", "[vout]",
                "-map", "[aout]"
            ])
        else:
            cmd.extend([
                "-vf", vf_str
            ])
            if af_str != "copy":
                cmd.extend(["-af", af_str])
            else:
                cmd.extend(["-acodec", "aac"]) # Render audio to AAC

        # Encoding settings
        cmd.extend([
            "-c:v", video_codec,
            "-pix_fmt", "yuv420p"
        ])
        
        if video_codec == "libx264":
            cmd.extend(["-preset", "veryfast", "-crf", "17"])
        else:
            # h264_videotoolbox uses bitrate instead of CRF: increase to 20 Mbps for high visual quality and larger size
            cmd.extend(["-b:v", "20000k"])
            
        cmd.append(str(output_path))
        
        print(f"Running FFmpeg clip rendering command: {' '.join(cmd)}")
        
        # Execute FFmpeg command
        result = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        
        if result.returncode != 0:
            print(f"Primary FFmpeg rendering failed: {result.stderr}")
            # Fallback if videotoolbox failed
            if video_codec == "h264_videotoolbox":
                print("GPU rendering failed, falling back to CPU encoder (libx264)...")
                return cls.render_clip(
                    video_path=video_path,
                    start_time=start_time,
                    end_time=end_time,
                    crop_filter=crop_filter,
                    ass_path=ass_path,
                    output_path=output_path,
                    hardware_accel="cpu",
                    normalize_audio=normalize_audio,
                    voice_enhance=voice_enhance,
                    background_music=background_music,
                    bypass_copyright=bypass_copyright,
                    progress_callback=progress_callback
                )
            raise RuntimeError(f"FFmpeg render failed: {result.stderr}")
            
        return output_path
