import os
import sys
from google_auth_oauthlib.flow import InstalledAppFlow

def main():
    if len(sys.argv) < 3:
        print("Usage: python get_youtube_token.py <client_id> <client_secret>")
        sys.exit(1)
        
    client_id = sys.argv[1]
    client_secret = sys.argv[2]
    
    client_config = {
        "installed": {
            "client_id": client_id,
            "client_secret": client_secret,
            "auth_uri": "https://accounts.google.com/o/oauth2/auth",
            "token_uri": "https://oauth2.googleapis.com/token",
        }
    }
    
    scopes = ["https://www.googleapis.com/auth/youtube.upload"]
    
    flow = InstalledAppFlow.from_client_config(client_config, scopes=scopes)
    credentials = flow.run_local_server(port=8080, prompt="consent", access_type="offline")
    
    print("\n" + "="*50)
    print("SUCCESS! COPY AND PASTE THIS REFRESH TOKEN:")
    print("="*50)
    print(credentials.refresh_token)
    print("="*50)

if __name__ == "__main__":
    main()
