from app.database import SessionLocal
from app import models

def main():
    db = SessionLocal()
    try:
        # Reset project 14
        project14 = db.query(models.Project).filter(models.Project.id == 14).first()
        if project14:
            project14.status = "pending"
        
        queue14 = db.query(models.QueueItem).filter(models.QueueItem.project_id == 14).first()
        if queue14:
            queue14.status = "pending"
            queue14.progress = 0.0
            queue14.current_step = "Reset for retry"
            queue14.error_message = None

        # Reset project 15
        project15 = db.query(models.Project).filter(models.Project.id == 15).first()
        if project15:
            project15.status = "pending"
        
        queue15 = db.query(models.QueueItem).filter(models.QueueItem.project_id == 15).first()
        if queue15:
            queue15.status = "pending"
            queue15.progress = 0.0
            queue15.current_step = "Reset for retry"
            queue15.error_message = None

        db.commit()
        print("Successfully reset projects 14 and 15 to pending!")
    except Exception as e:
        print(f"Error resetting: {e}")
        db.rollback()
    finally:
        db.close()

if __name__ == "__main__":
    main()
