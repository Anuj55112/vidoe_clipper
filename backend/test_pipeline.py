import json
import time
import requests

API_URL = "http://127.0.0.1:8000/api"

def run_test():
    print("=== STARTING END-TO-END PIPELINE TEST ===")
    
    # 1. Create a project using the first YouTube video ever ("Me at the zoo" - 19s long)
    payload = {
        "name": "Me at the Zoo Test",
        "source_type": "youtube",
        "source_path_or_url": "https://www.youtube.com/watch?v=jNQXAC9IVRw",
        "campaign_id": None
    }
    
    print(f"Creating project with payload: {payload}")
    res = requests.post(f"{API_URL}/projects", json=payload)
    if res.status_code != 200:
        print(f"Failed to create project: {res.text}")
        return
        
    project = res.json()
    project_id = project["id"]
    print(f"Project created successfully! ID: {project_id}")
    
    # 2. Trigger generation
    print(f"Triggering clip generation for project {project_id}...")
    res = requests.post(f"{API_URL}/projects/{project_id}/generate")
    if res.status_code != 200:
        print(f"Failed to trigger generation: {res.text}")
        return
        
    print("Generation triggered successfully. Starting status polling...")
    
    # 3. Poll status
    start_time = time.time()
    while True:
        res = requests.get(f"{API_URL}/projects/{project_id}/queue")
        if res.status_code != 200:
            print(f"Failed to fetch queue status: {res.text}")
            break
            
        status_data = res.json()
        status = status_data["status"]
        progress = status_data["progress"]
        step = status_data["current_step"]
        error = status_data.get("error_message")
        
        elapsed = time.time() - start_time
        print(f"[{elapsed:.0f}s elapsed] Status: {status} | Progress: {progress}% | Step: {step}")
        
        if status == "completed":
            print("\n🎉 SUCCESS: Project successfully completed!")
            break
        elif status == "failed":
            print(f"\n❌ FAILED: Project failed with error: {error}")
            break
            
        time.sleep(3)
        
    # 4. Print generated clips
    res = requests.get(f"{API_URL}/projects/{project_id}")
    if res.status_code == 200:
        project_details = res.json()
        clips = project_details.get("clips", [])
        print(f"\nTotal clips generated: {len(clips)}")
        for i, clip in enumerate(clips):
            print(f"\nClip #{i+1}:")
            print(f"  Title: {clip['title']}")
            print(f"  Timings: {clip['start_time']:.1f}s - {clip['end_time']:.1f}s (Duration: {clip['duration']:.1f}s)")
            print(f"  AI Hook Score: {clip['hook_score']}% | Virality: {clip['virality_score']}%")
            print(f"  Captions Style: {clip['caption_style']}")
            print(f"  Video Path: {clip['video_path']}")
            print(f"  Thumbnail Path: {clip['thumbnail_path']}")
            
if __name__ == "__main__":
    run_test()
