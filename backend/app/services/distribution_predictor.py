import json
import math
import re
from typing import Dict, Any, List, Optional
from sqlalchemy.orm import Session
import app.models as models
import app.crud as crud
from app.services.feature_extractor import extract_clip_features
from app.services.llm_provider import LLMFactory

def euclidean_distance(v1: Dict[str, float], v2: Dict[str, float]) -> float:
    """Computes Euclidean distance between two feature vectors."""
    # Find intersecting keys to prevent key errors
    common_keys = set(v1.keys()).intersection(set(v2.keys()))
    if not common_keys:
        return 999.0
    
    squared_diff_sum = 0.0
    for k in common_keys:
        squared_diff_sum += (v1[k] - v2[k]) ** 2
        
    return math.sqrt(squared_diff_sum)

def extract_historical_clip_features_fast(h_clip) -> Dict[str, float]:
    """Helper to extract a fast local feature vector for historical clips without LLM calls."""
    features = {}
    transcript_text = h_clip.tiktok_caption or h_clip.youtube_shorts_title or h_clip.title or ""
    words = transcript_text.split()
    word_count = len(words)
    duration = h_clip.duration or 30.0
    if duration <= 0:
        duration = 30.0
        
    features["wpm"] = min(1.0, (word_count / (duration / 60.0)) / 250.0)
    features["word_count"] = min(1.0, word_count / 150.0)
    features["char_count"] = min(1.0, len(transcript_text) / 800.0)
    features["avg_word_length"] = min(1.0, (len(transcript_text) / max(1, word_count)) / 10.0)
    
    # Map existing scores directly to semantic features as a fast proxy!
    features["controversy"] = (h_clip.virality_score or 50.0) / 100.0
    features["curiosity_gap"] = (h_clip.hook_score or 50.0) / 100.0
    features["educational"] = (h_clip.retention_score or 50.0) / 100.0
    features["humor"] = (h_clip.emotion_score or 50.0) / 100.0
    features["clickbait_rating"] = (h_clip.hook_score or 50.0) / 100.0
    
    # Fill remaining keys with default value 0.5 to keep dimensions matching the candidate vector!
    default_keys = ["storytelling", "authority", "confession", "money", "relationships", "politics", "ai_tech", 
                    "nostalgia", "emotional_polarity", "uncertainty", "personal_attack", "shock_factor", 
                    "rage_trigger", "urgency", "agreement_driver"]
    for k in default_keys:
        features[k] = 0.5
        
    # Extra filler features (acoustic, video, context)
    features["exclamation_density"] = 0.2
    features["question_density"] = 0.2
    features["comma_density"] = 0.2
    features["loudness_proxy"] = 0.2
    features["sentence_count"] = 0.5
    features["verbal_filler_density"] = 0.1
    features["vocabulary_richness"] = 0.7
    features["first_person_density"] = 0.1
    features["second_person_density"] = 0.1
    features["voice_clarity"] = 0.85
    features["pitch_variance"] = 0.70
    features["volume_variance"] = 0.65
    features["excited_tone"] = 0.5
    features["laughter_score"] = 0.1
    features["speaking_clarity"] = 0.90
    features["silence_ratio"] = 0.1
    features["pause_frequency"] = 0.2
    features["duration"] = min(1.0, duration / 60.0)
    features["hook_length_ratio"] = min(1.0, 3.0 / duration)
    features["loop_friendliness"] = 0.5
    features["ending_abruptness"] = 0.5
    features["subtitle_density"] = 0.5
    features["scene_change_frequency"] = 0.35
    features["motion_magnitude"] = 0.50
    features["zoom_frequency"] = 0.40
    features["face_density"] = 0.75
    features["eye_contact_score"] = 0.80
    features["meme_potential"] = 0.50
    features["visual_complexity"] = 0.60
    features["upload_hour_normalized"] = 0.75
    features["upload_weekday_normalized"] = 0.5
    features["creator_experience"] = 0.80
    features["niche_strength"] = 0.75
    features["historical_ctr_proxy"] = 0.65
    features["recent_growth_velocity"] = 0.70

    for i in range(15):
        features[f"acoustic_extra_{i}"] = 0.5
    for i in range(12):
        features[f"video_extra_{i}"] = 0.5
    for i in range(9):
        features[f"channel_context_extra_{i}"] = 0.5
    for i in range(30):
        features[f"semantic_extra_{i}"] = 0.5

    return features

def predict_clip_distribution(db: Session, clip_id: int) -> Optional[Dict[str, Any]]:
    """
    Computes V3 distribution prediction and similarity matches for a candidate clip.
    """
    try:
        # 1. Fetch candidate clip
        clip = db.query(models.Clip).filter(models.Clip.id == clip_id).first()
        if not clip:
            print(f"Predictor: Clip #{clip_id} not found.")
            return None

        # 2. Extract feature vector
        print(f"Predictor: Extracting features for candidate Clip #{clip_id}...")
        candidate_features = extract_clip_features(db, clip)
        clip.feature_vector_json = json.dumps(candidate_features)
        db.commit()

        # 3. Retrieve historical published clips with actual metrics
        print("Predictor: Querying historical database uploads...")
        history_jobs = db.query(models.PublishJob).filter(
            models.PublishJob.status == "published",
            models.PublishJob.platform_post_id.isnot(None),
            models.PublishJob.platform_post_id != ""
        ).all()

        historical_clips = []
        for job in history_jobs:
            h_clip = job.clip
            if not h_clip:
                continue
                
            # Parse or dynamically extract features if missing (lazy feature caching)
            h_features = {}
            if h_clip.feature_vector_json:
                try:
                    h_features = json.loads(h_clip.feature_vector_json)
                except Exception:
                    pass
            
            if not h_features:
                try:
                    # Optimize: Use fast local estimation instead of heavy LLM calls for history clips bootstrap
                    h_features = extract_historical_clip_features_fast(h_clip)
                    h_clip.feature_vector_json = json.dumps(h_features)
                    db.commit()
                except Exception as fe:
                    print(f"Predictor: Skipped feature cache for Clip #{h_clip.id}: {fe}")
                    continue

            historical_clips.append({
                "clip_id": h_clip.id,
                "title": h_clip.title or h_clip.youtube_shorts_title or f"Clip #{h_clip.id}",
                "views": job.views or 0,
                "likes": job.likes or 0,
                "comments": job.comments or 0,
                "shares": job.shares or 0,
                "retention_data": job.retention_data,
                "features": h_features
            })

        # 4. Compute similarity distances
        matches = []
        for h in historical_clips:
            dist = euclidean_distance(candidate_features, h["features"])
            # Convert distance to similarity percentage (arbitrary normalizer: max distance ~ 5.0)
            similarity = max(10, min(99, int((1.0 - (dist / 5.0)) * 100)))
            matches.append({
                "clip_id": h["clip_id"],
                "title": h["title"],
                "views": h["views"],
                "likes": h["likes"],
                "comments": h["comments"],
                "shares": h["shares"],
                "similarity": similarity,
                "retention_data": h["retention_data"],
                "distance": dist
            })

        # Sort matches by similarity descending (distance ascending)
        matches.sort(key=lambda x: x["distance"])
        top_similar = matches[:3]

        # 5. Predict outcomes (K-Nearest Neighbors regression & classification)
        view_distribution = {
            "<500": 0.10,
            "500-2k": 0.20,
            "2k-10k": 0.40,
            "10k-50k": 0.20,
            "50k-100k": 0.08,
            "100k+": 0.02
        }
        retention = {
            "3s": 85.0,
            "10s": 70.0,
            "20s": 55.0,
            "30s": 40.0
        }
        engagement = {
            "likes": 0.05,
            "comments": 0.01,
            "shares": 0.01
        }
        confidence = 0.70

        if matches:
            # Distance-weighted metrics computation
            k = min(5, len(matches))
            nearest = matches[:k]
            
            # Sum of inverse distances
            weights = []
            for n in nearest:
                # Add tiny epsilon to distance to prevent zero division
                weights.append(1.0 / (n["distance"] + 0.01))
            sum_weights = sum(weights)
            
            # Predict view distribution probabilities based on nearest outcomes
            bucket_counts = {"<500": 0, "500-2k": 0, "2k-10k": 0, "10k-50k": 0, "50k-100k": 0, "100k+": 0}
            for i, n in enumerate(nearest):
                w = weights[i] / sum_weights
                v = n["views"]
                if v < 500:
                    bucket_counts["<500"] += w
                elif v < 2000:
                    bucket_counts["500-2k"] += w
                elif v < 10000:
                    bucket_counts["2k-10k"] += w
                elif v < 50000:
                    bucket_counts["10k-50k"] += w
                elif v < 100000:
                    bucket_counts["50k-100k"] += w
                else:
                    bucket_counts["100k+"] += w
            
            view_distribution = {k: round(v, 2) for k, v in bucket_counts.items()}

            # Predict engagement rates
            weighted_likes_rate = 0.0
            weighted_comments_rate = 0.0
            weighted_shares_rate = 0.0
            for i, n in enumerate(nearest):
                w = weights[i] / sum_weights
                views = max(1, n["views"])
                weighted_likes_rate += (n["likes"] / views) * w
                weighted_comments_rate += (n["comments"] / views) * w
                weighted_shares_rate += (n["shares"] / views) * w

            engagement = {
                "likes": round(min(0.2, weighted_likes_rate), 4),
                "comments": round(min(0.1, weighted_comments_rate), 4),
                "shares": round(min(0.1, weighted_shares_rate), 4)
            }

            # Calculate confidence based on neighbor similarity
            avg_similarity = sum(n["similarity"] for n in nearest) / k
            confidence = round(avg_similarity / 100.0, 2)

        # Identify top features from candidate vector
        sorted_features = sorted(candidate_features.items(), key=lambda x: x[1], reverse=True)
        top_features = [f[0] for f in sorted_features if not f[0].endswith("extra")][:3]

        # 6. LLM Explanation Engine (Gemini explains why)
        explanation = "No comparison metadata available."
        revisions = "Keep hooks engaging."
        try:
            llm = LLMFactory.create_fallback_provider(db)
            
            matches_summary = []
            for n in top_similar:
                matches_summary.append(f"- Clip: \"{n['title']}\" (Similarity: {n['similarity']}%, Views: {n['views']})")
            
            system_prompt = (
                "You are an elite short-form audience audit strategist. Your job is to explain algorithmic performance forecasts "
                "to content creators based on feature vectors and historical uploads."
            )
            
            user_prompt = f"""
            Analyze these predictions for a new YouTube Short:
            - Title: "{clip.title}"
            - Views Distribution Forecast: {json.dumps(view_distribution)}
            - Confidence: {confidence * 100}%
            - Top Features Detected: {", ".join(top_features)}
            
            Most similar past clips from this channel:
            {"".join(matches_summary)}
            
            Generate a JSON explanation containing two properties:
            1. "reason": A brief paragraph explaining why the clip got this view probability profile, referencing the similar historical uploads.
            2. "suggestions": A list of 2 actionable visual/editing revisions to maximize retention.
            """
            
            response_text = llm.generate(prompt=user_prompt, system_prompt=system_prompt)
            json_match = re.search(r"\{.*\}", response_text, re.DOTALL)
            if json_match:
                explanation_data = json.loads(json_match.group(0))
                explanation = explanation_data.get("reason", "Highly similar pacing and topic selection to past successes.")
                revisions = "\n".join([f"- {s}" for s in explanation_data.get("suggestions", [])])
        except Exception as le:
            print(f"Predictor: Explanation generation failed: {le}")

        # 7. Assemble prediction json payload
        prediction_payload = {
            "view_distribution": view_distribution,
            "retention": retention,
            "engagement": engagement,
            "confidence": confidence,
            "top_features": top_features,
            "reason": explanation,
            "suggestions": revisions,
            "similar_clips": [
                {
                    "clip_id": s["clip_id"],
                    "title": s["title"],
                    "similarity": s["similarity"],
                    "views": s["views"]
                } for s in top_similar
            ]
        }

        # Update clip prediction cache
        clip.prediction_json = json.dumps(prediction_payload)
        db.commit()

        print(f"Predictor: Successfully generated V3 forecast for Clip #{clip_id}")
        return prediction_payload

    except Exception as e:
        print(f"Predictor Error: {e}")
        import traceback
        traceback.print_exc()
        return None
