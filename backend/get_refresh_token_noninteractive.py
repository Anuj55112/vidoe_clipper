import sys
import os
import json
import urllib.parse
import urllib.request
from http.server import HTTPServer, BaseHTTPRequestHandler

PORT = 8080
REDIRECT_URI = f"http://localhost:{PORT}/"
CLIENT_ID = os.environ.get("GOOGLE_CLIENT_ID", "")
CLIENT_SECRET = os.environ.get("GOOGLE_CLIENT_SECRET", "")

# Global container for authorization code
auth_code = None

class OAuthCallbackHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        global auth_code
        query = urllib.parse.urlparse(self.path).query
        params = urllib.parse.parse_qs(query)
        
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.end_headers()
        
        if "code" in params:
            auth_code = params["code"][0]
            self.wfile.write(b"<h1>Authorization Successful!</h1><p>You can close this tab and return to the terminal.</p>")
        else:
            self.wfile.write(b"<h1>Waiting...</h1><p>Please log in and authorize the app.</p>")
            
    def log_message(self, format, *args):
        return

def get_tokens(client_id, client_secret, code):
    url = "https://oauth2.googleapis.com/token"
    data = urllib.parse.urlencode({
        "code": code,
        "client_id": client_id,
        "client_secret": client_secret,
        "redirect_uri": REDIRECT_URI,
        "grant_type": "authorization_code"
    }).encode("utf-8")
    
    req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/x-www-form-urlencoded"})
    try:
        with urllib.request.urlopen(req) as res:
            response_data = json.loads(res.read().decode("utf-8"))
            return response_data
    except Exception as e:
        print(f"Error exchanging code: {e}")
        return None

def main():
    print("==================================================")
    print("     GOOGLE OAUTH2 REFRESH TOKEN GENERATOR (NON-INT) ")
    print("==================================================")
    
    scope = "https://www.googleapis.com/auth/youtube.upload https://www.googleapis.com/auth/yt-analytics.readonly"
    params = {
        "client_id": CLIENT_ID,
        "redirect_uri": REDIRECT_URI,
        "response_type": "code",
        "scope": scope,
        "access_type": "offline",
        "prompt": "consent"
    }
    auth_url = "https://accounts.google.com/o/oauth2/v2/auth?" + urllib.parse.urlencode(params)
    
    server = HTTPServer(("localhost", PORT), OAuthCallbackHandler)
    
    print("\nVisit the following URL in your browser to authorize your channel:")
    print(f"\n{auth_url}\n")
    
    print("Waiting for callback on http://localhost:8080/...")
    
    global auth_code
    tokens = None
    while not tokens:
        auth_code = None
        server.handle_request()
        if auth_code:
            print("Authorization code received! Exchanging code for tokens...")
            tokens = get_tokens(CLIENT_ID, CLIENT_SECRET, auth_code)
            if not tokens:
                print("Skipping expired or used code callback. Continuing to wait for a fresh authorization request...\n")
        
    print("\n==================================================")
    print("              OAUTH CREDENTIALS GENERATED         ")
    print("==================================================")
    print(f"Refresh Token: {tokens.get('refresh_token')}")
    print("==================================================")
    print("Copy the Refresh Token above and paste it in Settings.")

if __name__ == "__main__":
    main()
