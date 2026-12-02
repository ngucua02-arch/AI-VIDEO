import asyncio
import json
import os
import subprocess
import edge_tts

FFMPEG = subprocess.check_output(
    ["python", "-c", "import imageio_ffmpeg; print(imageio_ffmpeg.get_ffmpeg_exe())"],
    text=True
).strip()

CLIPS = [
    {
        "id": "vo_1",
        "voice": "zh-CN-YunxiNeural",
        "rate": "+8%",
        "pitch": "-5Hz",
        "text": "我花一千二收了台二手电脑。刚连上网，卖家就给我转了五百块，让我千万别点开桌面的压缩包。"
    },
    {
        "id": "vo_2",
        "voice": "zh-CN-YunxiNeural",
        "rate": "+6%",
        "pitch": "-5Hz",
        "text": "越不让看，越有问题。我让AI翻了下本机缓存。"
    },
    {
        "id": "victim_raw",
        "voice": "zh-CN-XiaoyiNeural",
        "rate": "+18%",
        "pitch": "+8Hz",
        "text": "别碰我手机！我已经发给朋友了！你干什么！"
    },
    {
        "id": "vo_3",
        "voice": "zh-CN-YunxiNeural",
        "rate": "+2%",
        "pitch": "-6Hz",
        "text": "听完这四秒，我手心全是汗。"
    },
    {
        "id": "vo_4",
        "voice": "zh-CN-YunxiNeural",
        "rate": "+6%",
        "pitch": "-5Hz",
        "text": "四月十九号凌晨，失踪的林晚，和这台电脑原来的主人，是同一个人。"
    },
    {
        "id": "vo_5",
        "voice": "zh-CN-YunxiNeural",
        "rate": "+0%",
        "pitch": "-6Hz",
        "text": "离线解压，他不可能知道。"
    }
]

async def main():
    os.makedirs("voices", exist_ok=True)
    meta = {}
    for c in CLIPS:
        mp3 = os.path.join("voices", f"{c['id']}.mp3")
        wav = os.path.join("voices", f"{c['id']}.wav")
        comm = edge_tts.Communicate(c["text"], c["voice"], rate=c["rate"], pitch=c["pitch"])
        await comm.save(mp3)
        subprocess.run(
            [FFMPEG, "-y", "-i", mp3, "-ar", "48000", "-ac", "1", wav],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True
        )
        # Check duration
        import scipy.io.wavfile as wavfile
        sr, data = wavfile.read(wav)
        dur = len(data) / sr
        meta[c["id"]] = {"wav": wav, "duration": round(dur, 3), "text": c["text"]}
        print(f"Generated {c['id']}: {dur:.2f}s - {c['text']}")
    with open("voices/meta.json", "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=2)

if __name__ == "__main__":
    asyncio.run(main())
