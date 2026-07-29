import cv2
import numpy as np
from pathlib import Path
from typing import List, Tuple, Optional
import os

# Path to YuNet ONNX model
YUNET_MODEL_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), 
                                 "models", "face_detection_yunet_2023mar.onnx")

class FaceTracker:
    @classmethod
    def track_speaker(cls, video_path: Path, start_time: float, end_time: float, sample_fps: int = 5) -> List[Tuple[float, float]]:
        """
        Rock-solid face tracking with LOCK-AND-HOLD strategy:
        
        1. Detect the primary speaker face in the first few frames
        2. LOCK onto that face position and size
        3. Only follow detections that match the locked face (same size, nearby position)
        4. Reject all other detections (hands, gestures, background people)
        5. If a genuinely new face appears, require 8+ consecutive confirmations before jumping
        6. Ultra-heavy EMA smoothing (alpha=0.05) + 12% dead zone + Gaussian post-filter
        """
        cap = cv2.VideoCapture(str(video_path))
        if not cap.isOpened():
            raise RuntimeError(f"Could not open video file: {video_path}")

        fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

        target_w = int(height * (9 / 16))
        if target_w % 2 != 0:
            target_w += 1

        start_frame = int(start_time * fps)
        end_frame = int(end_time * fps)
        cap.set(cv2.CAP_PROP_POS_FRAMES, start_frame)
        sample_interval = max(1, int(fps / sample_fps))

        # ─── Detector Setup ───
        yunet_detector = None
        if os.path.exists(YUNET_MODEL_PATH):
            try:
                yunet_detector = cv2.FaceDetectorYN.create(
                    YUNET_MODEL_PATH, "", (width, height),
                    score_threshold=0.65,   # Higher threshold = fewer false positives
                    nms_threshold=0.3, top_k=5000
                )
                print(f"FaceTracker: Using YuNet DNN detector (high-confidence mode)")
            except Exception as e:
                print(f"FaceTracker: YuNet init failed ({e}), using Haar cascade")

        frontal_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')

        # ─── LOCK-AND-HOLD State ───
        half_target = target_w / 2.0
        locked_x = width / 2.0          # Locked speaker X center
        locked_area = 0.0                # Locked speaker face area (w*h)
        is_locked = False                # Whether we've locked onto a speaker
        smooth_x = width / 2.0          # Current smooth output X

        # Candidate tracking for scene-cut confirmation
        candidate_x = 0.0               # Potential new speaker X
        candidate_count = 0              # How many consecutive frames confirm the candidate
        CONFIRM_THRESHOLD = 8           # Need 8 consecutive frames to accept new speaker

        # ─── Ultra-Stable Parameters ───
        DEAD_ZONE = width * 0.12         # 12% dead zone (~230px on 1920) 
        LOCK_RADIUS = width * 0.15       # Only accept faces within 15% of locked position
        AREA_TOLERANCE = 0.6             # Face must be within 60% size of locked face
        EMA_ALPHA = 0.05                 # Ultra-heavy smoothing
        FAR_THRESHOLD = width * 0.35     # Anything > 35% away is a potential new speaker

        raw_results = []
        timestamps = []
        current_frame = start_frame

        while current_frame < end_frame:
            ret, frame = cap.read()
            if not ret:
                break

            if (current_frame - start_frame) % sample_interval == 0:
                detected_faces = []

                # ─── Face Detection ───
                if yunet_detector is not None:
                    _, faces = yunet_detector.detect(frame)
                    if faces is not None:
                        for f in faces:
                            x, y, w, h = int(f[0]), int(f[1]), int(f[2]), int(f[3])
                            conf = float(f[-1])
                            # Filter: face must be reasonably sized (not a tiny artifact)
                            if w > 30 and h > 30 and (w / h) < 2.0 and (h / w) < 2.5:
                                detected_faces.append((x, y, w, h, conf))

                # Haar fallback only if YuNet found nothing
                if not detected_faces:
                    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
                    if not frontal_cascade.empty():
                        f_faces = frontal_cascade.detectMultiScale(
                            gray, scaleFactor=1.1, minNeighbors=5, minSize=(50, 50)
                        )
                        for (x, y, w, h) in f_faces:
                            detected_faces.append((x, y, w, h, 0.7))

                # ─── LOCK-AND-HOLD Logic ───
                if not is_locked and detected_faces:
                    # First detection: lock onto the largest face
                    best = max(detected_faces, key=lambda f: f[2] * f[3])
                    locked_x = best[0] + best[2] / 2.0
                    locked_area = best[2] * best[3]
                    is_locked = True
                    smooth_x = max(half_target, min(width - half_target, locked_x))

                elif is_locked and detected_faces:
                    # Find the face that best matches our locked speaker
                    matching_face = None
                    best_match_score = -1

                    for face in detected_faces:
                        x, y, w, h, conf = face
                        cx = x + w / 2.0
                        area = w * h
                        dist = abs(cx - locked_x)

                        # Check if this face matches the locked speaker:
                        # 1. Must be within LOCK_RADIUS of locked position
                        # 2. Must be similar size (area ratio within tolerance)
                        area_ratio = min(area, locked_area) / max(area, locked_area) if locked_area > 0 else 0

                        if dist < LOCK_RADIUS and area_ratio > AREA_TOLERANCE:
                            score = conf * area_ratio * (1.0 - dist / LOCK_RADIUS)
                            if score > best_match_score:
                                best_match_score = score
                                matching_face = face

                    if matching_face is not None:
                        # Matched our locked speaker — update lock position gently
                        mx = matching_face[0] + matching_face[2] / 2.0
                        m_area = matching_face[2] * matching_face[3]
                        
                        # Update locked position with heavy damping
                        locked_x = 0.15 * mx + 0.85 * locked_x
                        locked_area = 0.1 * m_area + 0.9 * locked_area
                        
                        # Reset candidate counter since we found our speaker
                        candidate_count = 0

                        # Apply dead zone
                        shift = abs(locked_x - smooth_x)
                        if shift > DEAD_ZONE:
                            # EMA smooth toward locked position
                            clamped = max(half_target, min(width - half_target, locked_x))
                            smooth_x = EMA_ALPHA * clamped + (1.0 - EMA_ALPHA) * smooth_x
                    else:
                        # No matching face found — check if there's a persistent new speaker
                        # (scene cut or speaker change)
                        far_faces = [f for f in detected_faces 
                                     if abs((f[0] + f[2]/2.0) - locked_x) > FAR_THRESHOLD]
                        
                        if far_faces:
                            new_candidate = max(far_faces, key=lambda f: f[2] * f[3] * f[4])
                            new_cx = new_candidate[0] + new_candidate[2] / 2.0
                            
                            if candidate_count == 0:
                                candidate_x = new_cx
                                candidate_count = 1
                            elif abs(new_cx - candidate_x) < LOCK_RADIUS:
                                candidate_count += 1
                                candidate_x = 0.3 * new_cx + 0.7 * candidate_x
                            else:
                                # Different candidate, reset
                                candidate_x = new_cx
                                candidate_count = 1
                            
                            # If confirmed for enough frames, jump to new speaker
                            if candidate_count >= CONFIRM_THRESHOLD:
                                locked_x = candidate_x
                                locked_area = new_candidate[2] * new_candidate[3]
                                smooth_x = max(half_target, min(width - half_target, locked_x))
                                candidate_count = 0
                        else:
                            candidate_count = 0

                # else: no faces detected, hold position (smooth_x stays unchanged)

                # Clamp
                smooth_x = max(half_target, min(width - half_target, smooth_x))

                raw_results.append(smooth_x)
                timestamps.append((current_frame - start_frame) / fps)

            current_frame += 1

        cap.release()

        if not raw_results:
            return []

        # ─── Post-Processing: Gaussian Smoothing ───
        kernel_size = min(21, len(raw_results))
        if kernel_size % 2 == 0:
            kernel_size -= 1
        if kernel_size >= 3:
            smoothed = cv2.GaussianBlur(
                np.array(raw_results, dtype=np.float64).reshape(1, -1),
                (kernel_size, 1), sigmaX=5.0
            ).flatten()
            smoothed = np.clip(smoothed, half_target, width - half_target)
        else:
            smoothed = np.array(raw_results)

        return [(timestamps[i], float(smoothed[i])) for i in range(len(timestamps))]

    @staticmethod
    def get_crop_box_filter(smoothed_coords: List[Tuple[float, float]], width: int, height: int) -> str:
        """
        Generates an FFmpeg crop/pan filter string based on face tracking coordinate path.
        """
        target_w = int(height * (9 / 16))
        if target_w % 2 != 0:
            target_w += 1

        if not smoothed_coords:
            x_crop = int((width - target_w) / 2)
            return f"crop={target_w}:{height}:{x_crop}:0"

        if len(smoothed_coords) > 40:
            indices = np.linspace(0, len(smoothed_coords) - 1, 40, dtype=int)
            smoothed_coords = [smoothed_coords[idx] for idx in indices]

        expr = ""
        for i, (t, x) in enumerate(smoothed_coords):
            x_val = int(x - target_w / 2.0)
            x_val = max(0, min(width - target_w, x_val))
            if i == len(smoothed_coords) - 1:
                expr += f"{x_val}"
            else:
                expr += f"if(lt(t,{t:.2f}),{x_val},"

        expr += ")" * (len(smoothed_coords) - 1)
        return f"crop={target_w}:{height}:'{expr}':0"
