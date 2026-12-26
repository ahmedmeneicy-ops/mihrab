import os
import requests
import textwrap
import arabic_reshaper
from bidi.algorithm import get_display
from PIL import Image, ImageDraw, ImageFont
import numpy as np
from moviepy.editor import VideoFileClip, AudioFileClip, ImageClip, CompositeVideoClip, concatenate_audioclips, ColorClip
from moviepy.video.fx.all import loop

VIDEO_WIDTH = 1080
VIDEO_HEIGHT = 1920
FONT_PATH = "Amiri-Regular.ttf"
BG_VIDEO_PATH = "bg.mp4"
FONT_SIZE = 65

def prepare_arabic_text(text, max_chars=28):
    lines = textwrap.wrap(text, width=max_chars)
    reshaped_lines = []
    for line in lines:
        reshaped = arabic_reshaper.reshape(line)
        bidi_text = get_display(reshaped)
        reshaped_lines.append(bidi_text)
    return "\n".join(reshaped_lines)

def create_text_image(text):
    img = Image.new("RGBA", (VIDEO_WIDTH, VIDEO_HEIGHT), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    font = ImageFont.truetype(FONT_PATH, FONT_SIZE)
    
    formatted_text = prepare_arabic_text(text)
    bbox = draw.multiline_textbbox((0, 0), formatted_text, font=font, align="center")
    text_w = bbox[2] - bbox[0]
    text_h = bbox[3] - bbox[1]
    
    x = (VIDEO_WIDTH - text_w) / 2
    y = (VIDEO_HEIGHT - text_h) / 2
    
    draw.multiline_text((x + 4, y + 4), formatted_text, font=font, fill=(0, 0, 0, 180), align="center")
    draw.multiline_text((x, y), formatted_text, font=font, fill=(255, 255, 255, 255), align="center")
    return np.array(img)

def build_quran_video():
    surah = 112       # سورة الإخلاص
    start_ayah = 1    # من آية 1
    end_ayah = 4      # إلى آية 4
    reciter = "ar.alafasy"

    os.makedirs("temp_audio", exist_ok=True)
    audio_clips = []
    text_clips = []
    current_time = 0.0

    print("جاري تحميل الآيات والصوتيات...")
    for ayah in range(start_ayah, end_ayah + 1):
        text_url = f"https://alquran.cloud{surah}:{ayah}/quran-uthmani"
        ayah_text = requests.get(text_url).json()["data"]["text"]

        audio_url = f"https://alquran.cloud{surah}:{ayah}/{reciter}"
        mp3_link = requests.get(audio_url).json()["data"]["audio"]

        mp3_path = f"temp_audio/ayah_{ayah}.mp3"
        with open(mp3_path, "wb") as f:
            f.write(requests.get(mp3_link).content)

        a_clip = AudioFileClip(mp3_path)
        duration = a_clip.duration
        audio_clips.append(a_clip)

        txt_img = create_text_image(ayah_text)
        t_clip = (ImageClip(txt_img)
                  .set_start(current_time)
                  .set_duration(duration)
                  .crossfadein(0.3)
                  .crossfadeout(0.3))
        text_clips.append(t_clip)
        
        current_time += duration
        print(f"تم تجهيز الآية {ayah}")

    print("جاري صناعة الفيديو النهائي...")
    final_audio = concatenate_audioclips(audio_clips)
    total_duration = final_audio.duration

    bg_clip = VideoFileClip(BG_VIDEO_PATH).without_audio()
    if bg_clip.duration < total_duration:
        bg_clip = loop(bg_clip, duration=total_duration)
    else:
        bg_clip = bg_clip.subclip(0, total_duration)

    bg_clip = bg_clip.resize((VIDEO_WIDTH, VIDEO_HEIGHT))
    dark_overlay = ColorClip(size=(VIDEO_WIDTH, VIDEO_HEIGHT), color=(0, 0, 0)).set_opacity(0.45).set_duration(total_duration)

    final_video = CompositeVideoClip([bg_clip, dark_overlay] + text_clips)
    final_video = final_video.set_audio(final_audio)

    output_name = "Test_Video.mp4"
    final_video.write_videofile(output_name, fps=30, codec="libx264", audio_codec="aac")
    print("مبروك! الفيديو جاهز باسم Test_Video.mp4")

if __name__ == "__main__":
    build_quran_video()
