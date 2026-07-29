# 🎬 Clip Me Daddy - Local Video Clipping & Social Automation Studio

Clip Me Daddy is a premium, locally run video ingestion, editing, and scheduling studio. It cuts long videos/podcasts into viral 9:16 vertical clips (Shorts/Reels), tracks active speaker faces, renders animated styled captions (Hormozi style), bypasses copyright flags via custom pitch shifting, and publishes them automatically to social channels.

---

## 🚀 Quick Start Guide

### Prerequisites
Make sure you have **Python 3.10+**, **Node.js 18+**, and **FFmpeg** installed.

On macOS, install FFmpeg via Homebrew:
```bash
brew install ffmpeg
```

### Run the App
Simply execute the startup script from the root directory. It will automatically build the backend virtual environment, install dependencies, and start both servers:
```bash
./run.sh
```
* **Frontend Dashboard**: [http://localhost:3000](http://localhost:3000)
* **Backend API Server**: [http://127.0.0.1:8000](http://127.0.0.1:8000)

---

## 🔑 Connecting Your APIs

All API keys and OAuth tokens are stored **strictly locally** inside your SQLite database (`clipmedaddy.db`). No secrets are ever uploaded to external servers.

### 1. OpenAI / Gemini API Keys
1. Get your API keys:
   * **Gemini API Key**: Get it from Google AI Studio.
   * **OpenAI API Key**: Get it from the OpenAI Developer Platform.
2. Open the Clip Me Daddy Studio in your browser and go to the **Settings** page (`http://localhost:3000/settings`).
3. Paste your keys under the **API Configurations** tab and click **Save**.

---

## 📺 How to Connect Your YouTube Channel

To publish YouTube Shorts directly from the dashboard, you must register your own OAuth client on the Google Cloud Console.

### Step 1: Create a Google Cloud Project
1. Go to the [Google Cloud Console](https://console.cloud.google.com/).
2. Click **Select a Project** -> **New Project** and name it (e.g., `Clip Me Daddy`).

### Step 2: Enable the YouTube Data API v3
1. In the console's search bar, search for **YouTube Data API v3**.
2. Click on the API and click **Enable**.

### Step 3: Configure the OAuth Consent Screen
1. Go to **APIs & Services** -> **OAuth Consent Screen**.
2. Choose **External** and click **Create**.
3. Fill in the App Name (e.g., `Clip Me Daddy Ingest`) and your email.
4. Keep clicking **Save and Continue** until you reach the **Test Users** step.
5. **IMPORTANT**: Add the Google account (email address) of the YouTube channel you want to post videos to as a **Test User**. Save your changes.

### Step 4: Create Credentials (OAuth Client ID)
1. Go to **APIs & Services** -> **Credentials**.
2. Click **+ Create Credentials** -> **OAuth Client ID**.
3. Select **Desktop Application** as the Application Type, name it, and click **Create**.
4. Copy your **Client ID** and **Client Secret** (keep them secure!).

### Step 5: Generate a Refresh Token
Run the OAuth helper script included in the backend repository to authorize your channel:
```bash
cd backend
# Activate the virtual environment
source venv/bin/activate

# Run the token generator (replace credentials with your copied keys)
python app/services/get_youtube_token.py <YOUR_CLIENT_ID> <YOUR_CLIENT_SECRET>
```
1. This will open a browser window requesting access.
2. Select your target YouTube channel Google Account.
3. Click through the Google warnings (since this is your private developer app, it's completely safe) and click **Allow**.
4. Go back to your terminal. It will print a **Refresh Token**. Copy this token.

### Step 6: Connect the Channel in Clip Me Daddy Dashboard
1. Go to the Clip Me Daddy dashboard Settings page (`http://localhost:3000/settings`).
2. Navigate to the **Channels** tab.
3. Click **Add Channel** -> Select **YouTube**.
4. Input:
   * **Name**: Any friendly name for your channel.
   * **Client ID**
   * **Client Secret**
   * **Refresh Token** (copied from the terminal)
5. Click **Save**. Your channel is now connected and ready to post!

---

## ⚙️ Background Processing Thread Settings
Clip Me Daddy is optimized to run smoothly in the background without causing lagging on host machines (tested on Apple Silicon M3 processors):
* **Thread safety limits**: Whisper local GPU offloading is reverted to CPU and locked to a maximum of **2 CPU threads** (`torch.set_num_threads(2)`).
* **FFmpeg rendering limits**: Video clipping, pitch shifting, EQ filtering, and scene detections are throttled to a maximum of **2 threads** (`-threads 2`).
This keeps your laptop completely responsive while rendering clips in the background!
