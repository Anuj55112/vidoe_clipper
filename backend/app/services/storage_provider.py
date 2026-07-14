import os
from pathlib import Path
from abc import ABC, abstractmethod
import cloudinary
import cloudinary.uploader

class StorageProvider(ABC):
    @abstractmethod
    def upload(self, file_path: Path) -> str:
        """Uploads file to cloud storage and returns the public secure URL."""
        pass

    @abstractmethod
    def delete(self, public_url: str) -> bool:
        """Deletes file from cloud storage using public URL/ID."""
        pass

class CloudinaryStorage(StorageProvider):
    def __init__(self, cloud_name: str, api_key: str, api_secret: str):
        cloudinary.config(
            cloud_name=cloud_name,
            api_key=api_key,
            api_secret=api_secret,
            secure=True
        )

    def upload(self, file_path: Path) -> str:
        try:
            print(f"Cloudinary: Uploading {file_path.name}...")
            # Upload with resource_type='video'
            res = cloudinary.uploader.upload(
                str(file_path),
                resource_type="video",
                folder="scrollstop_staging"
            )
            secure_url = res.get("secure_url")
            print(f"Cloudinary: Upload success! Staged URL: {secure_url}")
            return secure_url
        except Exception as e:
            raise RuntimeError(f"Cloudinary upload failed: {e}")

    def delete(self, public_url: str) -> bool:
        try:
            # Extract public ID from secure URL
            # Format usually: https://res.cloudinary.com/cloud_name/video/upload/v12345/scrollstop_staging/public_id.mp4
            # We want to extract 'scrollstop_staging/public_id'
            parts = public_url.split("/")
            staging_idx = -1
            for idx, part in enumerate(parts):
                if part == "scrollstop_staging":
                    staging_idx = idx
                    break
            
            if staging_idx != -1:
                filename = parts[-1].split(".")[0] # remove extension
                public_id = "scrollstop_staging/" + filename
                print(f"Cloudinary: Deleting public ID: {public_id}...")
                res = cloudinary.uploader.destroy(public_id, resource_type="video")
                success = res.get("result") == "ok"
                print(f"Cloudinary: Delete result: {res.get('result')}")
                return success
            else:
                # Try simple filename fallback
                public_id = parts[-1].split(".")[0]
                res = cloudinary.uploader.destroy(public_id, resource_type="video")
                return res.get("result") == "ok"
        except Exception as e:
            print(f"Cloudinary deletion failed for {public_url}: {e}")
            return False

class S3Storage(StorageProvider):
    def __init__(self, bucket_name: str, access_key: str, secret_key: str, region_name: str = "us-east-1"):
        import boto3
        self.bucket = bucket_name
        self.s3 = boto3.client(
            "s3",
            aws_access_key_id=access_key,
            aws_secret_access_key=secret_key,
            region_name=region_name
        )

    def upload(self, file_path: Path) -> str:
        try:
            print(f"S3: Uploading {file_path.name} to bucket {self.bucket}...")
            object_name = f"scrollstop_staging/{file_path.name}"
            # Upload file with public read access
            self.s3.upload_file(
                str(file_path), 
                self.bucket, 
                object_name, 
                ExtraArgs={"ACL": "public-read", "ContentType": "video/mp4"}
            )
            # Construct URL
            url = f"https://{self.bucket}.s3.amazonaws.com/{object_name}"
            print(f"S3: Staged URL: {url}")
            return url
        except Exception as e:
            raise RuntimeError(f"S3 upload failed: {e}")

    def delete(self, public_url: str) -> bool:
        try:
            # Extract key from URL
            # Format: https://bucket.s3.amazonaws.com/scrollstop_staging/filename.mp4
            parts = public_url.split(".s3.amazonaws.com/")
            if len(parts) > 1:
                object_name = parts[1]
                print(f"S3: Deleting object {object_name}...")
                self.s3.delete_object(Bucket=self.bucket, Key=object_name)
                return True
            return False
        except Exception as e:
            print(f"S3 deletion failed: {e}")
            return False

class StorageFactory:
    @staticmethod
    def get_provider(config) -> StorageProvider:
        # Check active provider from config
        active = config.get_setting("staging_storage_provider", "cloudinary").lower()
        if active == "s3":
            bucket = config.get_setting("s3_bucket_name", "")
            access = config.get_setting("s3_access_key_id", "")
            secret = config.get_setting("s3_secret_access_key", "")
            region = config.get_setting("s3_region", "us-east-1")
            if not bucket or not access or not secret:
                raise ValueError("AWS S3 credentials not fully configured in settings.")
            return S3Storage(bucket, access, secret, region)
        else:
            # Cloudinary
            cloud_name = config.get_setting("cloudinary_cloud_name", "")
            api_key = config.get_setting("cloudinary_api_key", "")
            api_secret = config.get_setting("cloudinary_api_secret", "")
            if not cloud_name or not api_key or not api_secret:
                raise ValueError("Cloudinary credentials not fully configured in settings.")
            return CloudinaryStorage(cloud_name, api_key, api_secret)
