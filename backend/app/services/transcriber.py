import json
import os
from pathlib import Path
from typing import Dict, Any, List
from openai import OpenAI

class VideoTranscriber:
    @staticmethod
    def transcribe_local(audio_path: Path, model_name: str = "base", language: str = None) -> Dict[str, Any]:
        """
        Transcribes the audio file using local Whisper.
        Returns a dict containing segments and word-level timestamps.
        """
        try:
            import whisper
            import whisper.timing
            
            # Monkey patch whisper's dynamic time warping (DTW) implementation to support MPS
            # dtw() calls x.double().cpu().numpy(), but MPS does not support float64 (.double()).
            # Moving the tensor to CPU first prevents this error.
            original_dtw = whisper.timing.dtw
            def patched_dtw(x, *args, **kwargs):
                return original_dtw(x.cpu(), *args, **kwargs)
            whisper.timing.dtw = patched_dtw
        except ImportError:
            raise ImportError("whisper package not installed. Run pip install openai-whisper")
        
        # Load model (can be 'tiny', 'base', 'small', 'medium', 'large')
        import torch
        # Limit CPU thread utilization to 2 threads to prevent laptop lagging
        torch.set_num_threads(2)
        device = "cpu"
        if torch.cuda.is_available():
            device = "cuda"

        print(f"Loading local Whisper model '{model_name}' on device '{device}'...")
        model = whisper.load_model(model_name, device=device)
        
        print(f"Transcribing audio file locally (language={language})...")
        kwargs = {"word_timestamps": True}
        if language and language != "auto":
            kwargs["language"] = language
            
        # Disable fp16 on CPU to prevent PyTorch half-precision unsupported operator crashes
        if device == "cpu":
            kwargs["fp16"] = False
            
        result = model.transcribe(str(audio_path), **kwargs)
        return result

    @staticmethod
    def transcribe_api(audio_path: Path, api_key: str, language: str = None) -> Dict[str, Any]:
        """
        Transcribes the audio file using OpenAI Whisper API.
        Compresses WAV audio to MP3 dynamically if size exceeds 20MB.
        """
        import subprocess
        client = OpenAI(api_key=api_key)
        
        file_size_mb = audio_path.stat().st_size / (1024 * 1024)
        audio_to_send = audio_path
        temp_mp3 = None
        
        if audio_path.suffix.lower() == ".wav" and file_size_mb > 20.0:
            print(f"Audio file is {file_size_mb:.1f}MB (exceeds 20MB limit). Compressing to MP3 to avoid 413 Payload Too Large error...")
            temp_mp3 = audio_path.with_suffix(".mp3")
            cmd = [
                "ffmpeg", "-y",
                "-i", str(audio_path),
                "-codec:a", "libmp3lame",
                "-b:a", "64k",
                "-ac", "1",
                str(temp_mp3)
            ]
            result = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
            if result.returncode == 0:
                audio_to_send = temp_mp3
                print("Audio successfully compressed.")
            else:
                print(f"Warning: Audio compression failed: {result.stderr}. Attempting to send original file.")

        print(f"Transcribing audio file ({audio_to_send.name}) via OpenAI API (language={language})...")
        try:
            with open(audio_to_send, "rb") as audio_file:
                kwargs = {
                    "model": "whisper-1",
                    "file": audio_file,
                    "response_format": "verbose_json",
                    "timestamp_granularities": ["word"]
                }
                if language and language != "auto":
                    kwargs["language"] = language
                response = client.audio.transcriptions.create(**kwargs)
        finally:
            # Clean up temporary mp3 file
            if temp_mp3 and temp_mp3.exists():
                try:
                    os.remove(temp_mp3)
                except Exception:
                    pass
            
        # Standardize the API response to match local Whisper structure
        # verbose_json contains segments and words
        # Let's verify and map it
        result = {
            "text": response.text,
            "segments": []
        }
        
        # Map response segments
        if hasattr(response, "segments"):
            for seg in response.segments:
                segment_dict = {
                    "id": seg.get("id"),
                    "start": seg.get("start"),
                    "end": seg.get("end"),
                    "text": seg.get("text"),
                    "words": []
                }
                result["segments"].append(segment_dict)
                
        # Map response words to their respective segments
        if hasattr(response, "words"):
            words = response.words
            for segment in result["segments"]:
                seg_start = segment["start"]
                seg_end = segment["end"]
                # Filter words that fall into this segment
                seg_words = [
                    {
                        "word": w.get("word"),
                        "start": w.get("start"),
                        "end": w.get("end")
                    }
                    for w in words if w.get("start") >= seg_start and w.get("end") <= seg_end + 0.1
                ]
                segment["words"] = seg_words
                
        return result

    @classmethod
    def transcribe(cls, audio_path: Path, output_json_path: Path, api_key: str = None, use_api: bool = False, model_name: str = "base", language: str = None) -> Path:
        """
        Transcribes audio to JSON file. Selects API or Local depending on settings.
        Falls back to local Whisper if API fails (e.g. key issues or size limits).
        """
        if use_api and api_key:
            try:
                result = cls.transcribe_api(audio_path, api_key, language=language)
            except Exception as e:
                print(f"⚠️ OpenAI API transcription failed: {e}. Falling back to local Whisper transcription...")
                result = cls.transcribe_local(audio_path, model_name, language=language)
        else:
            result = cls.transcribe_local(audio_path, model_name, language=language)

        output_json_path.parent.mkdir(parents=True, exist_ok=True)
        with open(output_json_path, "w", encoding="utf-8") as f:
            json.dump(result, f, indent=2, ensure_ascii=False)

        return output_json_path
