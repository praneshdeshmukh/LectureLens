"""Decode local MP4s in a staging directory. Only publish complete indexes."""
from pathlib import Path
from PIL import Image, ImageFilter
import json
import math
import numpy as np
import subprocess

INTERVAL = 5
MAX_SECONDS = 3 * 3600


def media_tool(program, *args):
    try:
        return subprocess.run([program, "-v", "error", "-protocol_whitelist", "file",
                               "-f", "mov", *map(str, args)], check=True,
                              stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                              timeout=3600, stdin=subprocess.DEVNULL).stdout
    except FileNotFoundError as exc:
        raise ValueError("Install FFmpeg and ffprobe or use the Docker build.") from exc
    except (subprocess.CalledProcessError, subprocess.TimeoutExpired) as exc:
        raise ValueError("Cannot decode this MP4. Try a standard H.264 MP4.") from exc


def extract_selected(path, duration_hint):
    video = path / "input.mp4"
    with video.open("rb") as stream:
        if stream.read(12)[4:8] != b"ftyp":
            raise ValueError("Choose an MP4 file with a valid container header.")
    info = json.loads(media_tool("ffprobe", "-select_streams", "v:0", "-show_entries",
                                 "stream=width,height:format=duration", "-of", "json", video))
    streams = info.get("streams", [])
    duration = float(info.get("format", {}).get("duration", 0))
    if not streams or not 0 < duration <= MAX_SECONDS or not math.isfinite(duration):
        raise ValueError("Choose a playable video up to three hours long.")
    if streams[0]["width"] * streams[0]["height"] > 4096*2160:
        raise ValueError("Use a video up to 4K.")
    if duration + max(5, duration_hint * .02) < duration_hint:
        raise ValueError("The file ends before the captions. Choose the same uncut video.")
    frames = path / "frames"
    frames.mkdir()
    media_tool("ffmpeg", "-threads", 2, "-i", video, "-map", "0:v:0", "-an", "-sn",
               "-vf", r"setpts=PTS-STARTPTS,select=gte(t\,selected_n*5),scale=min(768\,iw):-2",
               "-vsync", "vfr", "-frames:v", MAX_SECONDS//INTERVAL, "-q:v", 3,
               "-start_number", 0, frames/"frame_%06d.jpg")
    files = sorted(frames.glob("*.jpg"))
    if not files or (len(files)*INTERVAL + 10 < duration):
        raise ValueError("Video decoding ended early. Try an intact MP4.")
    selected = []
    previous = None
    for i, file in enumerate(files):
        with Image.open(file) as image:
            gray = image.convert("L").resize((320,180)).filter(ImageFilter.GaussianBlur(1))
            sample = np.asarray(gray,dtype=np.float32)
        t = i * INTERVAL
        if (previous is None or i == len(files)-1 or t-selected[-1]["timestamp"] >= 30
                or np.mean(np.abs(sample-previous)) >= 30):
            selected.append({"frame_id":i, "timestamp":t, "frame_path":str(file)})
            previous = sample
        else:
            file.unlink()
    return selected


def build(path, video_id, update):
    import faiss
    from indexing.vector_store import create_index
    chunks = json.loads((path.parent/"chunks.json").read_text(encoding="utf-8"))
    update("Sampling video every 5 seconds", 10)
    frames = extract_selected(path, max(chunk["end_time"] for chunk in chunks))
    (path/"input.mp4").unlink()
    update("Loading CLIP", 35)
    from multimodal.visual_embeddings import generate_visual_embeddings
    batches = []
    for start in range(0,len(frames),8):
        batch = frames[start:start+8]
        batches.append(generate_visual_embeddings(batch))
        n = start+len(batch)
        update(f"Encoding frame {n} of {len(frames)}",35+int(60*n/len(frames)))
    vectors = np.vstack(batches).astype("float32")
    if vectors.shape != (len(frames),512) or not np.isfinite(vectors).all():
        raise ValueError("Unexpected CLIP output. Retry indexing.")
    update("Saving visual index", 98)
    faiss.write_index(create_index(vectors),str(path/"visual_index.faiss"))
    for frame in frames:
        del frame["frame_path"]
        frame["video_id"] = video_id
    (path/"selected_frames.json").write_text(json.dumps(frames),encoding="utf-8")
    return len(frames)
