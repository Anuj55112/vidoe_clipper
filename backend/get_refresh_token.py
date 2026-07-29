import sys
import os
import json
import urllib.parse
import urllib.request
import webbrowser
from http.server import HTTPServer, BaseHTTPRequestHandler

# Port to listen on
PORT = 8080
REDIRECT_URI = f"http://localhost:{PORT}/"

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
            self.wfile.write(b"<h1>Authorization Failed</h1><p>Could not extract code parameter.</p>")
            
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
        print(f"\nError exchanging code: {e}")
        return None

def main():
    print("==================================================")
    print("        GOOGLE OAUTH2 REFRESH TOKEN GENERATOR     ")
    print("==================================================")
    
    # Pre-populate with existing credentials if available in database or env
    default_client_id = os.environ.get("GOOGLE_CLIENT_ID", "")
    default_client_secret = os.environ.get("GOOGLE_CLIENT_SECRET", "")
    
    client_id = input(f"Enter Google Client ID [{default_client_id}]: ").strip() or default_client_id
    client_secret = input(f"Enter Google Client Secret [{default_client_secret}]: ").strip() or default_client_secret
    
    if not client_id or not client_secret:
        print("Error: Both Client ID and Client Secret are required.")
        sys.exit(1)
        
    scope = "https://www.googleapis.com/auth/youtube.upload"
    params = {
        "client_id": client_id,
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
    while not auth_code:
        server.handle_request()
    
    if not auth_code:
        print("Failed to obtain authorization code.")
        sys.exit(1)
        
    print("\nAuthorization code received! Exchanging code for tokens...")
    tokens = get_tokens(client_id, client_secret, auth_code)
    
    if tokens:
        print("\n==================================================")
        print("              OAUTH CREDENTIALS GENERATED         ")
        print("==================================================")
        print(f"Refresh Token: {tokens.get('refresh_token')}")
        print("==================================================")
        print("Copy the Refresh Token above and paste it in Settings.")
    else:
        print("\nFailed to exchange code. Please ensure:")
        print("1. Your redirect URI 'http://localhost:8080/' is authorized in your GCP credentials settings.")
        print("2. The Client ID and Client Secret are correct.")

if __name__ == "__main__":
    main()
