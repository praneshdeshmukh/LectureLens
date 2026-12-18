"""One local indexing worker. The last successful index stays available on failure."""
import hashlib
import logging
import re
import shutil
import tempfile
from pathlib import Path
from threading import Lock

from fastapi import HTTPException
from starlette.concurrency import run_in_threadpool
from multimodal.visual_pipeline import build

MAX_BYTES = 2 * 1024**3
_worker = Lock()
_states = {}
log = logging.getLogger(__name__)


def visual_folder(video_id):
    root = Path("data")/video_id
    active = root/"active_visual.txt"
    if active.is_file():
        name = active.read_text(encoding="ascii").strip()
        if re.fullmatch(r"visual-[a-f0-9]{64}", name):
            return root/name
    if not (root/"visual_index.faiss").exists() and video_id=="J7DzL2_Na80":
        return Path("data/mit_linear_algebra")
    return root


def status(video_id):
    folder = visual_folder(video_id)
    ready = all((folder/name).is_file() for name in ("visual_index.faiss","selected_frames.json"))
    default = dict(state="ready" if ready else "idle", progress=100 if ready else 0,
                   message="Visual search ready" if ready else "Optional MP4 for visual search")
    return {**_states.get(video_id,default),"available":ready}


def _activate(root, name):
    temp = root/"active_visual.tmp"
    temp.write_text(name,encoding="ascii")
    temp.replace(root/"active_visual.txt")


def _process(video_id, work, name):
    def update(message, progress):
        _states[video_id] = dict(state="processing",message=message,progress=progress)
    try:
        dest = work.parent/name
        if not dest.exists():
            count = build(work,video_id,update)
            work.rename(dest)
            message = f"Visual search ready · {count} frames"
        else:
            message = "Visual search ready · cached"
        _activate(dest.parent,name)
        _states[video_id] = dict(state="ready",message=message,progress=100)
    except Exception as exc:
        log.exception("Video indexing failed")
        message = str(exc) if isinstance(exc,ValueError) else "Visual processing failed. Check disk space, CLIP download and app logs."
        _states[video_id] = dict(state="error",message=message,progress=0)
    finally:
        shutil.rmtree(work,ignore_errors=True)
        _worker.release()


async def receive(video_id, request, tasks):
    root = Path("data")/video_id
    if not (root/"chunks.json").is_file() or not (root/"index.faiss").is_file():
        raise HTTPException(404, "Load this video's captions first.")
    if request.headers.get("content-type","").split(";")[0] != "video/mp4":
        raise HTTPException(415,"Send an MP4 video.")
    length = request.headers.get("content-length","0")
    if not length.isdecimal() or int(length)>MAX_BYTES:
        raise HTTPException(413, "The MP4 limit is 2 GiB.")
    if not _worker.acquire(False):
        raise HTTPException(409,"Another MP4 is being indexed. Wait until it finishes.")
    work = None
    queued = False
    try:
        work = Path(tempfile.mkdtemp(dir=root,prefix=".processing-"))
        _states[video_id] = dict(state="processing",message="Receiving MP4",progress=1)
        digest = hashlib.sha256()
        size = 0
        with (work/"input.mp4").open("wb") as file:
            async for part in request.stream():
                size += len(part)
                if size>MAX_BYTES:
                    raise HTTPException(413,"The MP4 limit is 2 GiB.")
                digest.update(part)
                await run_in_threadpool(file.write,part)
        if not size:
            raise HTTPException(400,"Empty MP4.")
        tasks.add_task(_process,video_id,work,"visual-"+digest.hexdigest())
        queued = True
        return status(video_id)
    finally:
        if not queued:
            if work:
                shutil.rmtree(work,ignore_errors=True)
            _states.pop(video_id,None)
            _worker.release()
