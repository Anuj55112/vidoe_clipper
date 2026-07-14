import cv2
import numpy as np
from pathlib import Path
from typing import List, Tuple, Dict

class FaceTracker:
    @classmethod
    def track_speaker(cls, video_path: Path, start_time: float, end_time: float, sample_fps: int = 5) -> List[Tuple[float, float]]:
        """
        Samples the video from start_time to end_time, runs MediaPipe Face Detection,
        and returns a list of (timestamp, smoothed_x_center) coordinates.
        Uses a moving average filter to smooth camera panning.
        """
        cap = cv2.VideoCapture(str(video_path))
        if not cap.isOpened():
            raise RuntimeError(f"Could not open video file: {video_path}")

        fps = cap.get(cv2.CAP_PROP_FPS)
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        
        # Calculate target crop width for 9:16
        target_w = int(height * (9 / 16))
        # Ensure target_w is even
        if target_w % 2 != 0:
            target_w += 1
            
        start_frame = int(start_time * fps)
        end_frame = int(end_time * fps)
        
        cap.set(cv2.CAP_PROP_POS_FRAMES, start_frame)
        
        # Sample interval in frames
        sample_interval = max(1, int(fps / sample_fps))
        
        raw_centers = []
        timestamps = []
        
        current_frame = start_frame
        last_x = width / 2  # Default to center
        
        # Initialize OpenCV Haar Cascade Face Detector (bundled with opencv-python)
        face_cascade_path = cv2.data.haarcascades + 'haarcascade_frontalface_default.xml'
        face_cascade = cv2.CascadeClassifier(face_cascade_path)
        
        while current_frame < end_frame:
            ret, frame = cap.read()
            if not ret:
                break
                
            if (current_frame - start_frame) % sample_interval == 0:
                x_center = last_x
                if not face_cascade.empty():
                    # Run face detection on grayscale frame
                    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
                    faces = face_cascade.detectMultiScale(gray, scaleFactor=1.2, minNeighbors=3, minSize=(30, 30))
                    
                    if len(faces) > 0:
                        # Take the first detected face (usually primary speaker)
                        (x_box, y_box, w_box, h_box) = faces[0]
                        x_center = x_box + (w_box / 2)
                        
                        # Apply limits to ensure the crop box doesn't go out of bounds
                        half_target = target_w / 2
                        if x_center - half_target < 0:
                            x_center = half_target
                        elif x_center + half_target > width:
                            x_center = width - half_target
                            
                        last_x = x_center
                        
                raw_centers.append(x_center)
                timestamps.append((current_frame - start_frame) / fps)
                
            current_frame += 1
                
        cap.release()
        
        if not raw_centers:
            return []
            
        # Smooth coordinates using a moving average window
        # For sample_fps = 5, window size = 5 corresponds to 1 second smoothing window
        window_size = 5
        smoothed_centers = []
        for i in range(len(raw_centers)):
            start_idx = max(0, i - window_size // 2)
            end_idx = min(len(raw_centers), i + window_size // 2 + 1)
            avg = np.mean(raw_centers[start_idx:end_idx])
            smoothed_centers.append((timestamps[i], float(avg)))
            
        return smoothed_centers
        
    @staticmethod
    def get_crop_box_filter(smoothed_coords: List[Tuple[float, float]], width: int, height: int) -> str:
        """
        Generates an FFmpeg crop/pan filter string based on face tracking coordinate path.
        If coords list is empty, returns a standard static center crop.
        """
        target_w = int(height * (9 / 16))
        # Ensure target_w is even
        if target_w % 2 != 0:
            target_w += 1
            
        if not smoothed_coords:
            # Fallback to static center crop
            x_crop = int((width - target_w) / 2)
            return f"crop={target_w}:{height}:{x_crop}:0"
            
        # We need to construct a dynamic crop filter using FFmpeg expressions.
        # FFmpeg crop syntax: crop=w:h:x:y
        # We can construct a nested 'if' expression or a keyframe interpolation logic,
        # but since we have discrete coordinates, we can map them to timestamp conditions.
        # Format: x='if(lt(t, t1), x1, if(lt(t, t2), x2, ... xN))'
        # To avoid extremely long strings for long clips, we can approximate the coordinates
        # using linear interpolation or discrete steps every 0.5 seconds.
        # Let's generate a step function:
        expr = ""
        for i, (t, x) in enumerate(smoothed_coords):
            x_val = int(x - target_w / 2)
            # Ensure it fits
            x_val = max(0, min(width - target_w, x_val))
            if i == len(smoothed_coords) - 1:
                expr += f"{x_val}"
            else:
                expr += f"if(lt(t,{t:.2f}),{x_val},"
                
        # Close all parentheses
        expr += ")" * (len(smoothed_coords) - 1)
        
        # If the expression is too long, we might hit command line limits.
        # Let's simplify by sampling less frequently if length is > 40 coords
        if len(smoothed_coords) > 40:
            # Downsample to exactly 40 points using numpy linspace to avoid recursion limits
            indices = np.linspace(0, len(smoothed_coords) - 1, 40, dtype=int)
            subsampled = [smoothed_coords[idx] for idx in indices]
            # Call recursively once with the guaranteed smaller list (size 40)
            return FaceTracker.get_crop_box_filter(subsampled, width, height)
            
        return f"crop={target_w}:{height}:'{expr}':0"
