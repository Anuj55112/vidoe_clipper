import os
import json
import time
import requests
from pathlib import Path
from abc import ABC, abstractmethod
from typing import Dict, Any

# Google API imports for YouTube
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload
from google.auth.transport.requests import Request

class PlatformPublisher(ABC):
    @abstractmethod
    def publish(self, video_path: Path, caption: str, title: str, credentials_json: str) -> Dict[str, Any]:
        """
        Publishes the video clip to the specific social media platform.
        Returns a dict containing: {"post_id": str, "post_url": str}
        """
        pass

class InstagramPublisher(PlatformPublisher):
    def publish(self, video_path: Path, caption: str, title: str, credentials_json: str) -> Dict[str, Any]:
        try:
            creds = json.loads(credentials_json)
            access_token = creds.get("access_token") or creds.get("accessToken")
            ig_business_id = creds.get("instagram_business_account_id") or creds.get("instagramBusinessAccountId")
            video_url = creds.get("staged_video_url") # Provided by storage staging wrapper
            
            if not access_token or not ig_business_id:
                raise ValueError("Instagram business account ID or Access Token is missing from credentials.")
            if not video_url:
                raise ValueError("Instagram publishing requires a public staged video URL, but none was provided.")

            # 1. Create Reels Container
            print(f"Instagram: Creating media container for business ID {ig_business_id}...")
            url = f"https://graph.facebook.com/v19.0/{ig_business_id}/media"
            payload = {
                "media_type": "REELS",
                "video_url": video_url,
                "caption": caption,
                "access_token": access_token
            }
            res = requests.post(url, data=payload)
            if res.status_code != 200:
                raise RuntimeError(f"Meta container creation failed: {res.text}")
            
            creation_id = res.json().get("id")
            print(f"Instagram: Container created successfully. ID: {creation_id}. Starting status polling...")

            # 2. Poll Container Status until FINISHED
            status_url = f"https://graph.facebook.com/v19.0/{creation_id}"
            params = {
                "fields": "status_code,error_message",
                "access_token": access_token
            }
            
            max_attempts = 30
            for attempt in range(max_attempts):
                time.sleep(3)
                status_res = requests.get(status_url, params=params)
                if status_res.status_code != 200:
                    print(f"Warning: Failed to poll container status: {status_res.text}")
                    continue
                
                status_data = status_res.json()
                status = status_data.get("status_code")
                print(f"Instagram: Poll attempt {attempt+1}/{max_attempts}. Status: {status}")
                
                if status == "FINISHED":
                    break
                elif status == "ERROR":
                    err = status_data.get("error_message", "Unknown Meta media processing error.")
                    raise RuntimeError(f"Meta video processing failed: {err}")
            else:
                raise TimeoutError("Meta took too long to finish processing the staged video.")

            # 3. Publish Container
            print(f"Instagram: Publishing container {creation_id}...")
            publish_url = f"https://graph.facebook.com/v19.0/{ig_business_id}/media_publish"
            publish_payload = {
                "creation_id": creation_id,
                "access_token": access_token
            }
            pub_res = requests.post(publish_url, data=publish_payload)
            if pub_res.status_code != 200:
                raise RuntimeError(f"Meta publishing failed: {pub_res.text}")
            
            post_id = pub_res.json().get("id")
            print(f"Instagram: Published successfully! Post ID: {post_id}")

            # 4. Fetch permalink
            permalink_url = f"https://www.instagram.com/reel/{post_id}/" # Default fallback
            try:
                info_url = f"https://graph.facebook.com/v19.0/{post_id}"
                info_params = {"fields": "permalink", "access_token": access_token}
                info_res = requests.get(info_url, params=info_params)
                if info_res.status_code == 200:
                    permalink_url = info_res.json().get("permalink", permalink_url)
            except Exception as e:
                print(f"Warning: Could not fetch post permalink: {e}")

            return {
                "post_id": post_id,
                "post_url": permalink_url
            }
        except Exception as e:
            raise RuntimeError(f"Instagram Reels publish failed: {e}")

class YouTubePublisher(PlatformPublisher):
    def publish(self, video_path: Path, caption: str, title: str, credentials_json: str) -> Dict[str, Any]:
        try:
            creds_dict = json.loads(credentials_json)
            client_id = creds_dict.get("client_id") or creds_dict.get("clientId")
            client_secret = creds_dict.get("client_secret") or creds_dict.get("clientSecret")
            refresh_token = creds_dict.get("refresh_token") or creds_dict.get("refreshToken")

            if not client_id or not client_secret or not refresh_token:
                raise ValueError("YouTube OAuth Client ID, Secret, or Refresh Token missing from credentials.")

            # 1. Authorize OAuth Credentials
            creds = Credentials(
                token=None,
                refresh_token=refresh_token,
                token_uri="https://oauth2.googleapis.com/token",
                client_id=client_id,
                client_secret=client_secret
            )
            
            # Refresh token to generate active access token
            creds.refresh(Request())
            
            # 2. Build YouTube Service with custom timeout to prevent socket read timeouts
            import httplib2
            import google_auth_httplib2
            http = httplib2.Http(timeout=240) # 4 minutes timeout per chunk/request
            http.follow_redirects = False
            authorized_http = google_auth_httplib2.AuthorizedHttp(creds, http=http)
            authorized_http.follow_redirects = False
            youtube = build("youtube", "v3", http=authorized_http)

            # 3. Create Video Metadata
            # YouTube Shorts uses standard video upload.
            # Adding #Shorts to title and uploading in 9:16 aspect ratio triggers short format.
            youtube_title = title[:90] # Max title length
            if "#Shorts" not in youtube_title:
                youtube_title += " #Shorts"

            body = {
                "snippet": {
                    "title": youtube_title,
                    "description": caption,
                    "tags": ["Shorts", "AI", "Viral"],
                    "categoryId": "22" # People & Blogs
                },
                "status": {
                    "privacyStatus": "public" # public, private, unlisted
                }
            }

            # 4. Upload Media Chunk-by-Chunk
            print(f"YouTube: Initializing chunked upload for {video_path.name}...")
            media = MediaFileUpload(
                str(video_path),
                mimetype="video/mp4",
                chunksize=1024*1024,
                resumable=True
            )

            request = youtube.videos().insert(
                part="snippet,status",
                body=body,
                media_body=media
            )

            response = None
            while response is None:
                status, response = request.next_chunk()
                if status:
                    print(f"YouTube: Uploaded progress: {int(status.progress() * 100)}%")

            video_id = response.get("id")
            post_url = f"https://www.youtube.com/shorts/{video_id}"
            print(f"YouTube: Published successfully! Video ID: {video_id}. URL: {post_url}")

            return {
                "post_id": video_id,
                "post_url": post_url
            }
        except Exception as e:
            raise RuntimeError(f"YouTube Shorts publish failed: {e}")

class PublisherFactory:
    @staticmethod
    def get_publisher(platform: str) -> PlatformPublisher:
        plat = platform.lower()
        if plat == "instagram":
            return InstagramPublisher()
        elif plat == "youtube":
            return YouTubePublisher()
        else:
            raise ValueError(f"Social publisher not implemented for platform: {platform}")
