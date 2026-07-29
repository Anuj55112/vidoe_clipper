import sys
from app.database import SessionLocal
from app.models import PublishJob

def main():
    print("=== RETRYING FAILED UPLOADS ===")
    db = SessionLocal()
    try:
        # Fetch all failed publishing jobs
        failed_jobs = db.query(PublishJob).filter(PublishJob.status == "failed").all()
        
        if not failed_jobs:
            print("No failed publishing jobs found in the database.")
            return

        print(f"Found {len(failed_jobs)} failed upload jobs. Resetting them to 'queued'...")
        
        for job in failed_jobs:
            print(f"Resetting Job ID {job.id} (Clip ID: {job.clip_id}, Channel ID: {job.channel_id})...")
            job.status = "queued"
            job.retry_count = 0
            job.error_message = None
            
        db.commit()
        print("\n🎉 SUCCESS: All failed jobs have been set to 'queued'! The social scheduler will process them shortly.")
        
    except Exception as e:
        print(f"Error resetting jobs: {e}")
        db.rollback()
    finally:
        db.close()

if __name__ == "__main__":
    main()
