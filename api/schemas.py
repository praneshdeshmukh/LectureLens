from pydantic import BaseModel, HttpUrl


class IngestRequest(BaseModel):
    url: HttpUrl


class IngestResponse(BaseModel):
    video_id: str
    total_chunks: int
    cached: bool
    message: str

from pydantic import Field


class AskRequest(BaseModel):

    video_id: str = Field(pattern=r"^[A-Za-z0-9_-]{11}$")

    question: str = Field(
        min_length=1,
        max_length=1000
    )


class SourceResponse(BaseModel):

    source_number: int
    start_time: float
    end_time: float
    url: str


class AskResponse(BaseModel):

    video_id: str
    question: str
    category: str
    answer: str
    sources: list[SourceResponse]

class SummaryRequest(BaseModel):

    video_id: str = Field(
        pattern=r"^[A-Za-z0-9_-]{11}$"
    )


class SectionResponse(BaseModel):

    section_number: int
    start_time: float
    end_time: float
    summary: str
    url: str


class SummaryResponse(BaseModel):

    video_id: str
    total_sections: int
    sections: list[SectionResponse]

class VisualSearchRequest(BaseModel):

    video_id: str = Field(
        pattern=r"^[A-Za-z0-9_-]{11}$"
    )

    query: str = Field(
        min_length=1,
        max_length=500
    )

    top_k: int = Field(
        default=3,
        ge=1,
        le=10
    )


class VisualFrameResponse(BaseModel):

    frame_id: int
    timestamp: float
    visual_score: float
    image_url: str
    youtube_url: str


class VisualSearchResponse(BaseModel):

    video_id: str
    query: str
    results: list[VisualFrameResponse]