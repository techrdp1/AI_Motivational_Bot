import os
import random
import time
import requests
import psutil
from moviepy.editor import *
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request
import pickle

# --------------------------
# CONFIGURATION
# --------------------------
TELEGRAM_BOT_TOKEN = "8443932495:AAGwIg9fIZMkt14Bc2NYPb58SI89qlKKDaY"
TELEGRAM_CHAT_ID = "-1003119121255"
SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]
VIDEOS_FOLDER = "generated_videos"
MUSIC_FOLDER = "background_music"
QUOTES_FILE = "quotes.txt"

UPLOADS_PER_DAY = 3
MIN_LENGTH = 180  # 3 minutes
MAX_LENGTH = 300  # 5 minutes
RANDOM_DELAY_RANGE = (2 * 60 * 60, 6 * 60 * 60)  # 2–6 hours random interval

# --------------------------
# YOUTUBE AUTHENTICATION
# --------------------------
def get_youtube_service():
    creds = None
    if os.path.exists("token.pickle"):
        with open("token.pickle", "rb") as token:
            creds = pickle.load(token)
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file("client_secret.json", SCOPES)
            creds = flow.run_local_server(port=0)
        with open("token.pickle", "wb") as token:
            pickle.dump(creds, token)
    return build("youtube", "v3", credentials=creds)

# --------------------------
# TELEGRAM UTILITIES
# --------------------------
def send_telegram_message(message):
    requests.post(
        f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage",
        data={"chat_id": TELEGRAM_CHAT_ID, "text": message, "parse_mode": "Markdown"}
    )

def send_video_notification(title, duration, link, thumb_url):
    message = (
        f"🎬 *{title}*\n"
        f"🕒 Duration: {duration}\n"
        f"🔗 [Watch on YouTube]({link})\n"
        f"📸 Thumbnail: {thumb_url}"
    )
    send_telegram_message(message)

# --------------------------
# SYSTEM UTILITIES
# --------------------------
def get_server_stats_text():
    cpu = psutil.cpu_percent()
    mem = psutil.virtual_memory().percent
    disk = psutil.disk_usage("/").percent
    return f"⚙️ CPU: {cpu}% | 💾 RAM: {mem}% | 📀 Disk: {disk}%"

def get_ping():
    start = time.time()
    requests.get("https://www.google.com")
    end = time.time()
    ping_ms = round((end - start) * 1000)
    return f"🏓 Ping: {ping_ms} ms"

def cleanup_temp_folders():
    for folder in [VIDEOS_FOLDER, "background_cache", "thumbnails"]:
        if os.path.exists(folder):
            for f in os.listdir(folder):
                os.remove(os.path.join(folder, f))
    return "🧹 Temporary files cleared."

def optimize_memory():
    return "⚡ Memory optimization simulated (CPU-only)."

# --------------------------
# VIDEO GENERATION
# --------------------------
def generate_video(quote):
    os.makedirs(VIDEOS_FOLDER, exist_ok=True)

    clip_duration = random.randint(MIN_LENGTH, MAX_LENGTH)
    bg_colors = [(10, 10, 30), (20, 30, 60), (40, 60, 100)]
    bg_clips = []

    # Multiple background transitions
    for color in bg_colors:
        bg = ColorClip(size=(1280, 720), color=color, duration=clip_duration/len(bg_colors))
        bg_clips.append(bg)

    background = concatenate_videoclips(bg_clips, method="compose")

    txt = TextClip(quote, fontsize=60, color='white', size=(1000, None), method='caption')
    txt = txt.set_position("center").set_duration(clip_duration)

    # Subscribe outro
    outro = TextClip("Subscribe for More Motivation ❤️", fontsize=45, color='yellow')
    outro = outro.set_position("center").set_duration(5)

    final_video = concatenate_videoclips([background, outro])

    video_path = os.path.join(VIDEOS_FOLDER, f"motivational_{int(time.time())}.mp4")
    final_video.write_videofile(video_path, fps=24, codec="libx264", audio=False, verbose=False, logger=None)

    return video_path, f"{clip_duration//60}:{clip_duration%60:02d}"

# --------------------------
# UPLOAD TO YOUTUBE
# --------------------------
def upload_to_youtube(youtube, video_path, title, description):
    send_telegram_message("📤 Uploading video... Please wait.")
    request_body = {
        "snippet": {"title": title, "description": description, "categoryId": "22"},
        "status": {"privacyStatus": "public"}
    }
    media = MediaFileUpload(video_path, resumable=True)
    upload_request = youtube.videos().insert(part="snippet,status", body=request_body, media_body=media)
    response = None
    while response is None:
        _, response = upload_request.next_chunk()
    video_id = response.get("id")
    return f"https://www.youtube.com/watch?v={video_id}"

# --------------------------
# MAIN AUTOMATION LOOP
# --------------------------
def main():
    youtube = get_youtube_service()
    send_telegram_message("🤖 AI Motivational Bot started successfully!")

    while True:
        for _ in range(UPLOADS_PER_DAY):
            quote = random.choice(open(QUOTES_FILE, "r", encoding="utf-8").read().splitlines())
            send_telegram_message("🎥 Generating new motivational video...")
            video_path, duration = generate_video(quote)
            title = f"Motivation: {quote[:50]}..."
            link = upload_to_youtube(youtube, video_path, quote)
            send_video_notification(title, duration, link, "https://img.youtube.com/vi/default.jpg")
            os.remove(video_path)

            delay = random.randint(*RANDOM_DELAY_RANGE)
            send_telegram_message(f"⏱ Next upload in {delay // 3600}h {delay % 3600 // 60}m.")
            time.sleep(delay)

# --------------------------
# TELEGRAM COMMAND HANDLER
# --------------------------
def handle_telegram_commands():
    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/getUpdates"
    updates = requests.get(url).json()
    for item in updates.get("result", []):
        msg = item.get("message", {})
        text = msg.get("text", "")
        chat_id = msg.get("chat", {}).get("id")
        update_id = item.get("update_id")
        response = None

        if text == "/ping": response = get_ping()
        elif text == "/stats": response = get_server_stats_text()
        elif text == "/cleanup": response = cleanup_temp_folders()
        elif text == "/optimize": response = optimize_memory()
        elif text == "/help":
            response = (
                "🤖 *Available Commands:*\n"
                "/ping - Check bot latency\n"
                "/stats - Show system stats\n"
                "/cleanup - Clear temporary files\n"
                "/optimize - Free up memory\n"
                "/help - Show this help message"
            )

        if response:
            requests.post(
                f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage",
                data={"chat_id": chat_id, "text": response, "parse_mode": "Markdown"}
            )
        requests.get(f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/getUpdates?offset={update_id+1}")

# --------------------------
# ENTRY POINT
# --------------------------
if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        send_telegram_message("🛑 Bot stopped manually.")
