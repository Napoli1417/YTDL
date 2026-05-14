import sys
import time
import re
import requests
from requests.exceptions import RequestException

def download_youtube_video(url, fmt, qual):
    is_audio = fmt.lower() == 'mp3'

    if is_audio:
        valid_qualities = ['64kbps', '128kbps', '192kbps', '320kbps']
        qual = qual if qual in valid_qualities else '192kbps'
    else:
        valid_qualities = ['720p', '1080p']
        qual = qual if qual in valid_qualities else '720p'

    payload = {
        "url": url,
        "os": "linux",
        "output": {
            "type": "audio" if is_audio else "video",
            "format": fmt.lower()
        }
    }

    if is_audio:
        payload["audio"] = {"bitrate": qual}
    else:
        payload["output"]["quality"] = qual

    s = requests.Session()
    s.headers.update({"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"})

    try:
        s.get("https://media.ytmp3.gg/")
        resp = s.post("https://hub.ytconvert.org/api/download", json=payload, timeout=30)
        resp.raise_for_status()
        data = resp.json()

        status_url = data.get("statusUrl")
        title = data.get("title", "video")

        if not status_url:
            print("Error: Could not get status URL from the API.")
            return None, None, None

        dl_url = None
        for _ in range(150):
            time.sleep(2)
            r = s.get(status_url, timeout=20)
            r.raise_for_status()
            status = r.json()

            if status.get("status") == "completed":
                dl_url = status.get("downloadUrl")
                break
            if status.get("status") == "failed":
                print("Error: Server failed to prepare the video.")
                return None, None, None

        if not dl_url:
            print("Error: Could not retrieve download link.")
            return None, None, None

        vid_match = re.search(r'(?:v=|youtu\.be/)([a-zA-Z0-9_-]{11})', url)
        vid = vid_match[1] if vid_match else "unknown_vid"

        clean_title = re.sub(r'[^a-zA-Z0-9\-_()\[\]]', '_', title.replace(' ', '_'))
        clean_title = re.sub(r'_+', '_', clean_title).strip('_')[:70] or vid
        clean_title = clean_title.lstrip('-')

        fname = f"{clean_title}_{vid}_{qual}.{fmt.lower()}"

        with open(".download_info", "w", encoding="utf-8") as f:
            f.write(f"{dl_url}\n{fname}\n{title}")

        return fname, title, dl_url

    except RequestException as e:
        print(f"Error during download request: {e}")
        return None, None, None
    except Exception as e:
        print(f"Unexpected error: {e}")
        return None, None, None

if __name__ == "__main__":
    print("--- YouTube Downloader ---")

    input_url = input("Enter YouTube URL: ").strip()
    input_format = input("Enter format (mp4 or mp3): ").strip().lower()

    if input_format == "mp3":
        input_quality = input("Enter audio quality (64kbps, 128kbps, 192kbps, 320kbps) [default: 192kbps]: ").strip() or "192kbps"
    elif input_format == "mp4":
        input_quality = input("Enter video quality (720p, 1080p) [default: 720p]: ").strip() or "720p"
    else:
        print("Invalid format. Use mp4 or mp3.")
        sys.exit(1)

    filename, title, download_url = download_youtube_video(input_url, input_format, input_quality)

    if filename:
        print("\nTitle:", title)
        print("Filename:", filename)
        print("Download URL:", download_url)
    else:
        print("Download failed.")
