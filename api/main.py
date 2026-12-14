from fastapi import FastAPI
from fastapi import FastAPI, HTTPException

from api.schemas import IngestRequest, IngestResponse
from services.ingestion_service import ingest_video
from api.schemas import AskRequest, AskResponse

from services.qa_service import ask_question
from api.schemas import SummaryRequest, SummaryResponse

from services.summary_service import generate_lecture_summary
from api.schemas import (
    VisualSearchRequest,
    VisualSearchResponse
)

from services.visual_service import (
    search_visuals,
    VIDEO_FOLDERS
)

from fastapi.responses import FileResponse
from fastapi import Path as APIPath
from pathlib import Path


app = FastAPI(
    title="LectureLens API",
    description="AI-powered multimodal lecture assistant",
    version="1.0.0"
)


@app.get("/")
def root():
    return {
        "message": "Welcome to LectureLens API"
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "service": "LectureLens"
    }

@app.post("/ingest", response_model=IngestResponse)
def ingest(request: IngestRequest):

    try:
        result = ingest_video(str(request.url))

        return result

    except ValueError as e:
        raise HTTPException(
            status_code=400,
            detail=str(e)
        )

    except (FileNotFoundError, LookupError) as e:
        raise HTTPException(
            status_code=404,
            detail=str(e)
        )

@app.post("/ask", response_model=AskResponse)
def ask(request: AskRequest):

    try:

        return ask_question(
            request.video_id,
            request.question
        )

    except FileNotFoundError as e:

        raise HTTPException(
            status_code=404,
            detail=str(e)
        )

    except ValueError as e:

        raise HTTPException(
            status_code=400,
            detail=str(e)
        )

@app.post("/summary", response_model=SummaryResponse)
def summary(request: SummaryRequest):

    try:

        return generate_lecture_summary(
            request.video_id
        )

    except FileNotFoundError as e:

        raise HTTPException(
            status_code=404,
            detail=str(e)
        )

    except ValueError as e:

        raise HTTPException(
            status_code=400,
            detail=str(e)
        )
    
@app.post(
    "/visual-search",
    response_model=VisualSearchResponse
)
def visual_search_endpoint(request: VisualSearchRequest):

    try:

        return search_visuals(
            request.video_id,
            request.query,
            request.top_k
        )

    except FileNotFoundError as e:

        raise HTTPException(
            status_code=404,
            detail=str(e)
        )

    except ValueError as e:

        raise HTTPException(
            status_code=400,
            detail=str(e)
        )

@app.get("/frames/{video_id}/{frame_id}")
def get_frame(
    video_id: str = APIPath(
        pattern=r"^[A-Za-z0-9_-]{11}$"
    ),
    frame_id: int = APIPath(ge=0)
):

    folder_id = VIDEO_FOLDERS.get(video_id, video_id)

    frame_path = (
        Path("data")
        / folder_id
        / "frames"
        / f"frame_{frame_id:06d}.jpg"
    )

    if not frame_path.is_file():

        raise HTTPException(
            status_code=404,
            detail="Frame not found."
        )

    return FileResponse(
        path=frame_path,
        media_type="image/jpeg"
    )