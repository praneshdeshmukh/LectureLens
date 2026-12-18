from typing import Annotated, Literal
from pydantic import BaseModel, HttpUrl, Field

VideoID = Annotated[str,Field(pattern=r"^[A-Za-z0-9_-]{11}$")]
Language = Literal["en","hi","hinglish"]


class IngestRequest(BaseModel):
    url: HttpUrl


class IngestResponse(BaseModel):
    video_id: VideoID
    total_chunks: int
    cached: bool
    message: str


class SummaryRequest(BaseModel):
    video_id: VideoID
    language: Language = "en"


class AskRequest(SummaryRequest):
    question: str = Field(min_length=1,max_length=1000)


class VisualSearchRequest(SummaryRequest):
    query: str = Field(min_length=1,max_length=500)
    top_k: int = Field(default=3,ge=1,le=10)


class VisualFrameResponse(BaseModel):
    frame_id: int
    timestamp: float
    visual_score: float
    image_url: str
    youtube_url: str


class SourceResponse(BaseModel):
    source_number: int
    start_time: float
    end_time: float
    url: str
    frame: VisualFrameResponse | None = None


class AskResponse(BaseModel):
    video_id: VideoID
    question: str
    category: str
    answer: str
    sources: list[SourceResponse]


class SectionResponse(BaseModel):
    section_number: int
    start_time: float
    end_time: float
    summary: str
    url: str


class SummaryResponse(BaseModel):
    video_id: VideoID
    total_sections: int
    sections: list[SectionResponse]


class VisualSearchResponse(BaseModel):
    video_id: VideoID
    query: str
    results: list[VisualFrameResponse]


class VisualStatus(BaseModel):
    state: Literal["idle","processing","ready","error"]
    progress: int
    message: str
    available: bool
