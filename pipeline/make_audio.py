"""Narration + beat + word-timed captions for the daily fair value video (lines and voice come from video/src/content.json).

Run with a Python that has edge-tts, numpy and imageio-ffmpeg:
    python pipeline/make_audio.py
Writes video/public/audio.wav and video/src/generated.ts (scene timings + captions).
"""
import asyncio
import json
import math
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

import edge_tts
import imageio_ffmpeg
import numpy as np

HERE = Path(__file__).resolve().parent  # music.py (beat) lives here too
VIDEO = HERE.parent / "video"
SR = 44100
LEVEL = .01  # same lead/tail silence threshold as voice.py

CONTENT = json.loads((VIDEO / "src" / "content.json").read_text(encoding="utf-8"))
VOICE = CONTENT["voice"]
lines = CONTENT["narration"]


async def speak(text: str, mp3: Path) -> list[tuple[str, float, float]]:
    words, audio = [], bytearray()
    async for chunk in edge_tts.Communicate(text, VOICE, rate="+14%", boundary="WordBoundary").stream():
        if chunk["type"] == "audio":
            audio += chunk["data"]
        elif chunk["type"] == "WordBoundary":
            words.append((chunk["text"], chunk["offset"] / 1e7, (chunk["offset"] + chunk["duration"]) / 1e7))
    mp3.write_bytes(audio)
    return words


def decode(mp3: Path) -> np.ndarray:
    wav = mp3.with_suffix(".wav")
    subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-loglevel", "error", "-i", str(mp3), "-ar", str(SR), "-ac", "1", str(wav)], check=True)
    with wave.open(str(wav)) as w:
        return np.frombuffer(w.readframes(w.getnframes()), "<i2").astype(float) / 32768


work = Path(tempfile.mkdtemp())
clips = []
for i, text in enumerate(lines):
    words = asyncio.run(speak(text, work / f"{i}.mp3"))
    x = decode(work / f"{i}.mp3")
    loud = np.nonzero(np.abs(x) > LEVEL)[0]
    lead, tail = loud[0] / SR, (loud[-1] + 1) / SR
    clips.append((x[loud[0]:loud[-1] + 1], words, lead, tail - lead))

# every video is exactly TARGET seconds: scene i gets its speech plus a pause, then spare time is shared out, in half-second steps
TARGET = CONTENT.get("target_seconds", 60.0)  # None (long videos): natural length
half = lambda x: round(x * 2) / 2  # noqa: E731
begins = [.4 if i == 0 else .3 for i in range(len(clips))]
last = len(clips) - 1
roomy = [half(max(8.5 if i == last else 5.0, b + c[3] + (1.6 if i == last else .6))) for i, (b, c) in enumerate(zip(begins, clips))]
tight = [math.ceil(max(6.0 if i == last else 3.5, b + c[3] + (.8 if i == last else .3)) * 2) / 2 for i, (b, c) in enumerate(zip(begins, clips))]
lengths = roomy if TARGET is None or sum(roomy) <= TARGET else tight
if TARGET is not None and sum(lengths) > TARGET:
    print(f"warning: narration needs {sum(lengths)} s, more than {TARGET} s", file=sys.stderr)
elif TARGET is not None:  # long videos (None) keep their natural length
    spare = int((TARGET - sum(lengths)) * 2)  # half-second steps
    for j in range(spare):
        lengths[j % len(lengths)] += .5
scenes, start = [], 0.0
for b, length in zip(begins, lengths):
    scenes.append({"start": start, "duration": length, "speechAt": start + b})
    start += length
total = start

subprocess.run([sys.executable, str(HERE / "music.py"), str(total)], check=True, capture_output=True)
with wave.open(str(HERE / "music.wav")) as w:
    music = np.frombuffer(w.readframes(w.getnframes()), "<i2").astype(float).reshape(-1, 2) / 32768
(HERE / "music.wav").unlink()

voice = np.zeros(len(music))
captions = []
for (clip, words, lead, _), scene in zip(clips, scenes):
    i = int(scene["speechAt"] * SR)
    clip = clip[: len(voice) - i]
    voice[i:i + len(clip)] += clip / max(1e-9, np.abs(clip).max()) * .95
    scene_captions = []
    for n, (word, a, b) in enumerate(words):  # word times are relative to the scene start, as the scene's own <Sequence> sees them
        at = scene["speechAt"] - scene["start"] - lead
        scene_captions.append({"text": (" " if n else "") + word, "startMs": round((at + a) * 1000), "endMs": round((at + b) * 1000),
                               "timestampMs": round((at + (a + b) / 2) * 1000), "confidence": None})
    captions.append(scene_captions)

# duck the beat under the voice (as voice.py does)
def moving_sum(x: np.ndarray, n: int) -> np.ndarray:
    """np.convolve(x, np.ones(n), "same") for whole numbers, by running total: instant instead of minutes per video."""
    total = np.concatenate([[0], np.cumsum(x, dtype=np.int64)])
    end = np.arange(len(x)) + (n - 1) // 2 + 1
    return total[np.minimum(end, len(x))] - total[np.maximum(end - n, 0)]


gate = moving_sum(np.abs(voice) > .005, int(.3 * SR)) > 0
duck = 1 - .65 * moving_sum(gate, int(.15 * SR)) / int(.15 * SR)
mix = music * duck[:, None] * .855 + voice[:, None] * .9
mix = np.clip(mix / max(1.0, np.abs(mix).max() / .95), -1, 1)
(VIDEO / "public").mkdir(exist_ok=True)
with wave.open(str(VIDEO / "public" / "audio.wav"), "wb") as out:
    out.setnchannels(2)
    out.setsampwidth(2)
    out.setframerate(SR)
    out.writeframes((mix * 32767).astype("<i2").tobytes())

(VIDEO / "src" / "generated.ts").write_text(
    "// Generated by pipeline/make_audio.py — scene timings (seconds) and word-timed captions per scene. Re-run the script instead of editing.\n"
    'import type {Caption} from "@remotion/captions";\n\n'
    f"export const TOTAL_SECONDS = {total};\n"
    f"export const SCENES = {json.dumps([{k: s[k] for k in ('start', 'duration')} for s in scenes])};\n"
    f"export const CAPTIONS: Caption[][] = {json.dumps(captions, ensure_ascii=False)};\n",
    encoding="utf-8")
for s, c in zip(scenes, clips):
    print(f"scene {s['start']:5.1f}s +{s['duration']:4.1f}s  speech {c[3]:.2f}s  words {len(c[1])}")
print("total", total)
