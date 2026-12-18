from fastapi import FastAPI, BackgroundTasks, HTTPException, Request, Path
from fastapi.responses import FileResponse, JSONResponse
from api.schemas import (AskRequest, AskResponse, IngestRequest, IngestResponse,
    SummaryRequest, SummaryResponse, VisualSearchRequest, VisualSearchResponse,
    VisualStatus, VideoID)
from services.ingestion_service import ingest_video
from services.qa_service import ask_question
from services.summary_service import generate_lecture_summary
from services.visual_service import search_visuals
from services.upload_service import receive, status, visual_folder
from utils.llm_provider import ProviderError

app = FastAPI(title="LectureLens API", version="2.0.0")


@app.exception_handler(ProviderError)
async def provider_error(request, exc):
    return JSONResponse({"detail": str(exc)}, status_code=502)


@app.exception_handler(FileNotFoundError)
async def missing(request, exc):
    return JSONResponse({"detail": "Lecture or visual index unavailable. Load the lecture first."}, status_code=404)


@app.exception_handler(ValueError)
async def invalid(request, exc):
    return JSONResponse({"detail": str(exc)}, status_code=400)


@app.get("/")
def root():
    return {"message": "Welcome to LectureLens API"}


@app.get("/health")
def health_check():
    return {"status":"healthy","service":"LectureLens"}


@app.post("/ingest", response_model=IngestResponse)
def ingest(request: IngestRequest):
    return ingest_video(str(request.url))


@app.post("/ask", response_model=AskResponse)
def ask(request: AskRequest):
    return ask_question(request.video_id, request.question, request.language)


@app.post("/summary", response_model=SummaryResponse)
def summary(request: SummaryRequest):
    return generate_lecture_summary(request.video_id, request.language)


@app.post("/visual-search", response_model=VisualSearchResponse)
def visual_search_endpoint(request: VisualSearchRequest):
    return search_visuals(request.video_id, request.query, request.top_k, request.language)


@app.post("/visual-index/{video_id}", response_model=VisualStatus, status_code=202)
async def upload(video_id: VideoID, request: Request, background_tasks: BackgroundTasks):
    """Send the matching video as the raw video/mp4 request body."""
    return await receive(video_id, request, background_tasks)


@app.get("/visual-index/{video_id}", response_model=VisualStatus)
def progress(video_id: VideoID):
    return status(video_id)


@app.get("/frames/{video_id}/{frame_id}")
def get_frame(video_id: VideoID, frame_id: int = Path(ge=0)):
    path = visual_folder(video_id)/"frames"/f"frame_{frame_id:06d}.jpg"
    if not path.is_file():
        raise HTTPException(404,"Frame not found.")
    return FileResponse(path,media_type="image/jpeg",headers={"Cache-Control":"no-store"})
