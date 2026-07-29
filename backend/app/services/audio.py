import subprocess
import re
import shutil
from pathlib import Path
from typing import List, Tuple

class AudioProcessor:
    @staticmethod
    def extract_audio(video_path: Path, output_audio_path: Path) -> Path:
        """
        Extracts audio from video file to a high-quality WAV file using FFmpeg.
        """
        output_audio_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Command to extract audio
        # -y to overwrite, -vn to disable video, -acodec pcm_s16le 16-bit PCM, -ar 16000 16kHz sampling rate for Whisper
        cmd = [
            "ffmpeg", "-y",
            "-threads", "2",
            "-i", str(video_path),
            "-vn",
            "-acodec", "pcm_s16le",
            "-ar", "16000",
            "-ac", "1",
            str(output_audio_path)
        ]
        
        result = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        if result.returncode != 0:
            raise RuntimeError(f"FFmpeg audio extraction failed: {result.stderr}")
            
        return output_audio_path

    @staticmethod
    def enhance_audio(input_audio_path: Path, output_audio_path: Path, normalize: bool = True, enhance_voices: bool = True) -> Path:
        """
        Enhances audio by normalizing volume and filtering vocal frequencies.
        """
        filters = []
        if enhance_voices:
            # Voice frequency filter: Highpass at 80Hz, Lowpass at 8000Hz, and equalizer adjustments
            filters.append("highpass=f=80")
            filters.append("lowpass=f=8000")
            # Enhance vocal presence (around 2kHz - 4kHz)
            filters.append("equalizer=f=3000:width_type=h:width=2000:g=3")
            
        if normalize:
            # Dynamic range compression / loudness normalization
            filters.append("loudnorm=I=-16:TP=-1.5:LRA=11")

        if not filters:
            # If no enhancements, just copy
            shutil.copy2(input_audio_path, output_audio_path)
            return output_audio_path

        filter_str = ",".join(filters)
        cmd = [
            "ffmpeg", "-y",
            "-threads", "2",
            "-i", str(input_audio_path),
            "-af", filter_str,
            str(output_audio_path)
        ]
        
        result = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        if result.returncode != 0:
            raise RuntimeError(f"FFmpeg audio enhancement failed: {result.stderr}")
            
        return output_audio_path

    @staticmethod
    def detect_silence(audio_path: Path, noise_db: int = -35, duration: float = 0.5) -> List[Tuple[float, float]]:
        """
        Detects silent segments in the audio file using FFmpeg silencedetect.
        Returns a list of tuples (silence_start, silence_end).
        """
        cmd = [
            "ffmpeg",
            "-threads", "2",
            "-i", str(audio_path),
            "-af", f"silencedetect=noise={noise_db}dB:d={duration}",
            "-f", "null",
            "-"
        ]
        
        result = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        stderr = result.stderr
        
        silences = []
        # Find silence_start and silence_end in the stderr logs
        # Example lines:
        # [silencedetect @ 0x7fa2b6704040] silence_start: 12.34
        # [silencedetect @ 0x7fa2b6704040] silence_end: 15.67 | silence_duration: 3.33
        starts = re.findall(r"silence_start: ([\d\.]+)", stderr)
        ends = re.findall(r"silence_end: ([\d\.]+)", stderr)
        
        # Zip them up
        for i in range(min(len(starts), len(ends))):
            silences.append((float(starts[i]), float(ends[i])))
            
        return silences
