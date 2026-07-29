import json
import datetime
from typing import Dict, Any, Optional
from googleapiclient.discovery import build
from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request

def fetch_youtube_video_analytics(credentials_json: str, video_id: str, publish_date: Optional[datetime.datetime]) -> Optional[Dict[str, Any]]:
    """
    Fetches basic metrics and audience retention curve data for a YouTube Video from the YouTube Analytics API.
    """
    try:
        creds_dict = json.loads(credentials_json)
        client_id = creds_dict.get("client_id") or creds_dict.get("clientId")
        client_secret = creds_dict.get("client_secret") or creds_dict.get("clientSecret")
        refresh_token = creds_dict.get("refresh_token") or creds_dict.get("refreshToken")

        if not client_id or not client_secret or not refresh_token:
            print("YouTube Analytics: Client ID, Secret, or Refresh Token missing from credentials.")
            return None

        # 1. Authorize OAuth Credentials
        creds = Credentials(
            token=None,
            refresh_token=refresh_token,
            token_uri="https://oauth2.googleapis.com/token",
            client_id=client_id,
            client_secret=client_secret
        )
        
        # Refresh access token
        creds.refresh(Request())

        # 2. Build YouTube Analytics API Service
        youtube_analytics = build("youtubeAnalytics", "v2", credentials=creds)

        # 3. Define Date Range
        # Start date: Video publish date (default to 7 days ago if not provided)
        if publish_date:
            # Shift back 1 day to catch timezone overlaps
            start_date_obj = publish_date.date() - datetime.timedelta(days=1)
        else:
            start_date_obj = datetime.date.today() - datetime.timedelta(days=7)
            
        start_date = start_date_obj.strftime("%Y-%m-%d")
        end_date = datetime.date.today().strftime("%Y-%m-%d")

        print(f"YouTube Analytics: Querying stats for video {video_id} from {start_date} to {end_date}...")

        # 4. Fetch basic video stats
        response = youtube_analytics.reports().query(
            ids="channel==MINE",
            startDate=start_date,
            endDate=end_date,
            metrics="views,likes,comments,shares,averageViewDuration,averageViewPercentage",
            dimensions="video",
            filters=f"video=={video_id}"
        ).execute()

        headers = [h["name"] for h in response.get("columnHeaders", [])]
        rows = response.get("rows", [])

        stats = {
            "views": 0,
            "likes": 0,
            "comments": 0,
            "shares": 0,
            "averageViewDuration": 0.0,
            "averageViewPercentage": 0.0,
            "retention_curve": []
        }

        if rows:
            row_dict = dict(zip(headers, rows[0]))
            stats["views"] = int(row_dict.get("views", 0))
            stats["likes"] = int(row_dict.get("likes", 0))
            stats["comments"] = int(row_dict.get("comments", 0))
            stats["shares"] = int(row_dict.get("shares", 0))
            stats["averageViewDuration"] = float(row_dict.get("averageViewDuration", 0.0))
            stats["averageViewPercentage"] = float(row_dict.get("averageViewPercentage", 0.0))

        # 5. Fetch frame-by-frame audience watch percentage (retention curve)
        try:
            retention_response = youtube_analytics.reports().query(
                ids="channel==MINE",
                startDate=start_date,
                endDate=end_date,
                metrics="audienceWatchPercentage",
                dimensions="elapsedVideoTimeRatio",
                filters=f"video=={video_id}"
            ).execute()

            retention_headers = [h["name"] for h in retention_response.get("columnHeaders", [])]
            retention_rows = retention_response.get("rows", [])

            retention_points = []
            if retention_rows:
                for r in retention_rows:
                    r_dict = dict(zip(retention_headers, r))
                    retention_points.append({
                        "ratio": float(r_dict.get("elapsedVideoTimeRatio", 0.0)),
                        "percentage": float(r_dict.get("audienceWatchPercentage", 0.0))
                    })
                # Sort by elapsed ratio to ensure chronological ordering
                retention_points.sort(key=lambda x: x["ratio"])
                stats["retention_curve"] = retention_points
        except Exception as re:
            print(f"YouTube Analytics: Skipping retention curve query due to error: {re}")

        return stats

    except Exception as e:
        print(f"YouTube Analytics Error: {e}")
        return None
