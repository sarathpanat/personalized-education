import pandas as pd
import requests
from bs4 import BeautifulSoup
import yt_dlp
from youtube_transcript_api import YouTubeTranscriptApi
import re
from collections import Counter
import string


# -------------------------
# Utility Functions
# -------------------------

def get_youtube_id(url):
    match = re.search(r"(?:v=|\/)([0-9A-Za-z_-]{11}).*", url)
    return match.group(1) if match else None


def get_video_metadata(url):
    ydl_opts = {'quiet': True, 'skip_download': True}
    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=False)
        title = info.get("title", "Unknown Title")
        duration_seconds = info.get("duration", 0)
        return title, round(duration_seconds / 60)
    except Exception as e:
        print("Metadata error:", e)
        return "Unknown Title", 0


# -------------------------
# Transcript Handling
# -------------------------
import yt_dlp
import whisper
import os

model = whisper.load_model("base")  # small | medium | large


def generate_description_from_audio(video_url):
    import glob
    temp_prefix = "temp_audio"
    expected_mp3 = f"{temp_prefix}.mp3"

    # 1️⃣ Download audio only. Use a template with extension so yt-dlp can
    # post-process correctly (it will create temp_audio.<ext> then convert to mp3).
    ydl_opts = {
        'format': 'bestaudio/best',
        'outtmpl': temp_prefix + '.%(ext)s',
        'quiet': True,
        'postprocessors': [{
            'key': 'FFmpegExtractAudio',
            'preferredcodec': 'mp3',
        }],
    }

    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            ydl.download([video_url])
    except Exception as e:
        print(f"yt_dlp download failed: {e}")
        return ""

    # find the produced mp3 (postprocessor should create temp_audio.mp3)
    audio_path = None
    if os.path.exists(expected_mp3):
        audio_path = expected_mp3
    else:
        # try to find any file that starts with the prefix
        candidates = glob.glob(temp_prefix + '.*')
        # prefer mp3 if present
        for c in candidates:
            if c.endswith('.mp3'):
                audio_path = c
                break
        if not audio_path and candidates:
            # pick first candidate
            audio_path = candidates[0]

    if not audio_path or not os.path.exists(audio_path):
        print(f"No audio file produced by yt-dlp. Checked for: {expected_mp3} and candidates: {glob.glob(temp_prefix + '.*')}")
        return ""

    # 2️⃣ Transcribe with Whisper
    try:
        result = model.transcribe(audio_path)
        transcript = result.get("text", "")
    except Exception as e:
        print(f"Whisper transcription failed: {e}")
        transcript = ""

    # 3️⃣ Cleanup all temp files with the prefix
    try:
        for f in glob.glob(temp_prefix + '.*'):
            try:
                os.remove(f)
            except Exception:
                pass
    except Exception:
        pass

    return transcript

def summarize_text(text, sentence_count=10):
    sentences = text.split(".")
    summary = ". ".join([s.strip() for s in sentences if s.strip()][:sentence_count])
    if summary and not summary.endswith("."):
        summary += "."
    return summary


# -------------------------
# Tag Extraction
# -------------------------

def extract_tags(text, top_n=5):
    text = text.translate(str.maketrans('', '', string.punctuation)).lower()
    words = text.split()

    stopwords = {
        'the','and','to','of','a','in','is','it','for','on','that','with',
        'as','at','by','an','be','are','from','this','or','was','but','not'
    }

    filtered = [w for w in words if w not in stopwords and len(w) > 3]
    most_common = [w for w, _ in Counter(filtered).most_common(top_n)]
    return most_common


# -------------------------
# Web Page Handling
# -------------------------

def get_page_text(url):
    try:
        resp = requests.get(url, timeout=10)
        soup = BeautifulSoup(resp.text, "html.parser")

        for tag in soup(["script", "style"]):
            tag.decompose()

        title = soup.title.string.strip() if soup.title else "Unknown Title"
        text = soup.get_text(separator=" ", strip=True)
        text = re.sub(r"\s+", " ", text)

        return title, text

    except Exception as e:
        print("Page fetch error:", e)
        return "Unknown Title", ""


def estimate_duration(text):
    words = len(text.split())
    return max(1, words // 200)


# -------------------------
# Main
# -------------------------

def main():
    df = pd.read_csv("data/data.csv")
    enriched = []

    for idx, row in df.iterrows():
        url = row['uri']
        fmt = row.get('format', '')
        difficulty = row.get('difficulty', '')

        entry = {
            "id": idx + 1,
            "url": url,
            "difficulty": difficulty.capitalize() if isinstance(difficulty, str) else difficulty,
            "format": fmt,
            "tags": []
        }

        if fmt == "video":
            yt_id = get_youtube_id(url)
            title, duration = get_video_metadata(url)

            description = generate_description_from_audio(url) if yt_id else ""
            tags = extract_tags(description)

            entry.update({
                "title": title,
                "description": description,
                "duration_minutes": duration,
                "tags": tags
            })

        else:
            title, text = get_page_text(url)
            entry.update({
                "title": title,
                "description": text,
                "duration_minutes": estimate_duration(text),
                "tags": extract_tags(text)
            })

        enriched.append(entry)

    pd.DataFrame(enriched).to_csv("data/enriched_data.csv", index=False)
    print("Done. enriched_data.csv created.")


if __name__ == "__main__":
    main()