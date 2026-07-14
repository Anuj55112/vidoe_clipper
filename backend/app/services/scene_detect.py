from pathlib import Path
from typing import List, Tuple
from scenedetect import SceneManager, open_video, ContentDetector

class SceneDetector:
    @staticmethod
    def detect_scenes(video_path: Path, threshold: float = 27.0, min_scene_len: int = 15) -> List[Tuple[float, float]]:
        """
        Detects scene boundaries in a video using ContentDetector.
        Returns a list of tuples containing (start_time_seconds, end_time_seconds).
        """
        print(f"Detecting scenes in video: {video_path}...")
        video = open_video(str(video_path))
        scene_manager = SceneManager()
        # threshold: lower values make detector more sensitive, higher values make it less sensitive.
        # min_scene_len: minimum duration of a scene in frames
        scene_manager.add_detector(ContentDetector(threshold=threshold, min_scene_len=min_scene_len))
        
        scene_manager.detect_scenes(video=video)
        scene_list = scene_manager.get_scene_list()
        
        scenes = []
        for scene in scene_list:
            start_sec = scene[0].get_seconds()
            end_sec = scene[1].get_seconds()
            scenes.append((start_sec, end_sec))
            
        print(f"Detected {len(scenes)} scenes.")
        # If no scenes detected, return full video as one scene
        if not scenes:
            from moviepy import VideoFileClip
            clip = VideoFileClip(str(video_path))
            duration = clip.duration
            clip.close()
            scenes = [(0.0, duration)]
            
        return scenes
