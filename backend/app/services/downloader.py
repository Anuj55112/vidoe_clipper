import os
import shutil
from pathlib import Path
import yt_dlp

class VideoDownloader:
    @staticmethod
    def is_youtube_url(url: str) -> bool:
        return any(x in url for x in ["youtube.com", "youtu.be", "y2u.be"])

    @classmethod
    def download(cls, url_or_path: str, output_dir: Path, progress_callback=None) -> Path:
        """
        Downloads a YouTube video or copies a local file to the project's folder.
        Returns the absolute path to the video file.
        """
        output_dir.mkdir(parents=True, exist_ok=True)

        if not cls.is_youtube_url(url_or_path):
            # It's a local file path
            src_path = Path(url_or_path)
            if not src_path.exists():
                raise FileNotFoundError(f"Local video file not found: {url_or_path}")
            
            dest_path = output_dir / f"original_{src_path.name}"
            # Copy local file to output_dir
            shutil.copy2(src_path, dest_path)
            return dest_path

        # It's a YouTube URL
        ydl_opts = {
            'format': 'bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best',
            'outtmpl': str(output_dir / 'original_video.%(ext)s'),
            'merge_output_format': 'mp4',
            'noplaylist': True,
            'extractor_args': {
                'youtube': {
                    'player_client': ['android', 'web'],
                }
            },
            'retries': 10,
            'fragment_retries': 10,
            'http_chunk_size': 10485760, # 10MB chunks to prevent HTTP 403 throttling
        }

        # Hook to monitor download progress
        if progress_callback:
            def hook(d):
                if d['status'] == 'downloading':
                    # Parse progress percentage
                    total_bytes = d.get('total_bytes') or d.get('total_bytes_estimate') or 0
                    downloaded_bytes = d.get('downloaded_bytes') or 0
                    if total_bytes > 0:
                        pct = (downloaded_bytes / total_bytes) * 100
                        progress_callback(pct)
            ydl_opts['progress_hooks'] = [hook]

        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url_or_path, download=True)
            filename = ydl.prepare_filename(info)
            # Ensure extension matches merged output format if it was merged
            filename_path = Path(filename)
            if not filename_path.exists():
                # If yt-dlp merged it to mp4, filename extension might still reflect the info dict
                merged_path = filename_path.with_suffix('.mp4')
                if merged_path.exists():
                    return merged_path
            return filename_path
