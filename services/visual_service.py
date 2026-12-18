import logging
from services.upload_service import visual_folder, status
from ingestion.language_processor import english_query


def _rank(video_id, query, k=None):
    from multimodal.visual_index import load_visual_index
    from multimodal.visual_retriever import visual_search
    folder = visual_folder(video_id)
    index, frames = load_visual_index(str(folder.relative_to("data")))
    return visual_search(query, index, frames, k=k or index.ntotal)


def _format(video_id, frame):
    number = int(frame["frame_id"])
    t = float(frame["timestamp"])
    return {"frame_id":number, "timestamp":t, "visual_score":float(frame["visual_score"]),
            "image_url":f"/frames/{video_id}/{number}",
            "youtube_url":f"https://www.youtube.com/watch?v={video_id}&t={int(t)}s"}


def search_visuals(video_id,query,top_k=3,language="en"):
    if not status(video_id)["available"]:
        raise FileNotFoundError("Add the matching MP4 and wait for indexing.")
    hits = _rank(video_id,english_query(query,language),top_k)
    return {"video_id":video_id,"query":query,"results":[_format(video_id,f) for f in hits]}


def attach_frames(video_id, query, sources):
    if not status(video_id)["available"]:
        return
    try:
        from multimodal.fusion import fuse_results
        aligned = fuse_results(sources,_rank(video_id,query))
        for source,row in zip(sources,aligned):
            if row["visual_frame"] is not None:
                source["frame"] = _format(video_id,row["visual_frame"])
    except Exception:
        logging.getLogger(__name__).exception("Frame lookup failed. Returning text citations.")
