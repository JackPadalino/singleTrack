import asyncio
import os
import re
import warnings
from pydub import AudioSegment
from shazamio import Shazam
from yt_dlp import YoutubeDL

# Clear out deprecation warnings
warnings.filterwarnings("ignore", category=DeprecationWarning)

# Target Directory
DOWNLOADS_DIR = os.path.join(os.path.expanduser("~"), "Downloads")

# --- STEP 1: Download the audio raw first ---
def download_target_audio(youtube_url, output_filename="raw_download"):
    print("📥 Downloading video audio stream...")
    ydl_opts = {
        'format': 'bestaudio/best',
        'outtmpl': f'{output_filename}.%(ext)s',
        'postprocessors': [{
            'key': 'FFmpegExtractAudio',
            'preferredcodec': 'mp3',
            'preferredquality': '320', # High quality right from the start
        }],
        'quiet': True
    }
    with YoutubeDL(ydl_opts) as ydl:
        ydl.download([youtube_url])
    return f"{output_filename}.mp3"

# --- STEP 2: Identify the single track using Shazam ---
async def identify_single_track(mp3_path):
    print("🧠 Identifying track via Shazam...")
    shazam = Shazam()
    
    # Load the file and take a 12-second snippet from 10 seconds in (avoids silent intros)
    audio = AudioSegment.from_mp3(mp3_path)
    start_ms = min(10 * 1000, len(audio))
    end_ms = min(start_ms + (12 * 1000), len(audio))
    snippet = audio[start_ms:end_ms]
    
    # Format snippet strictly for Shazam API requirements
    normalized_snippet = snippet.set_channels(1).set_frame_rate(44100).set_sample_width(2)
    
    tmp_filename = "single_track_probe.wav"
    normalized_snippet.export(tmp_filename, format="wav")
    
    track_name = None
    try:
        out = await shazam.recognize(tmp_filename)
        if out.get('track'):
            title = out['track']['title']
            artist = out['track']['subtitle']
            track_name = f"{artist} - {title}"
            print(f"🎵 Shazam Match: {track_name}")
        else:
            print("⚠️ Shazam couldn't identify this track (underground or non-music audio).")
    except Exception as e:
        print(f"❌ Shazam API Error: {e}")
    finally:
        if os.path.exists(tmp_filename):
            os.remove(tmp_filename)
            
    return track_name

# --- Orchestrator ---
async def main():
    # Your single track target link
    video_url = "https://www.youtube.com/watch?v=0sDliUuFelk"
    
    # 1. Download the MP3 file locally
    local_mp3 = download_target_audio(video_url)
    
    if os.path.exists(local_mp3):
        # 2. Ask Shazam what the song actually is
        identified_name = await identify_single_track(local_mp3)
        
        # 3. Handle moving and renaming the file
        if identified_name:
            # Clean illegal characters for the file system
            clean_name = re.sub(r'[\\/*?:"<>|]', "", identified_name)
            final_destination = os.path.join(DOWNLOADS_DIR, f"{clean_name}.mp3")
            
            # Move the downloaded file straight into your Downloads folder with the correct name
            os.rename(local_mp3, final_destination)
            print(f"✨ Successfully saved to Downloads: {clean_name}.mp3")
        else:
            # Fallback if Shazam fails: Move it to downloads using a generic name so you don't lose it
            fallback_destination = os.path.join(DOWNLOADS_DIR, "unidentified_track.mp3")
            os.rename(local_mp3, fallback_destination)
            print("💾 Saved file to Downloads as 'unidentified_track.mp3' since it couldn't be tagged.")
            
if __name__ == "__main__":
    asyncio.run(main())