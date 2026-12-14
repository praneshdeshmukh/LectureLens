export type Lecture = { id?: string; title: string; details?: string }
type IngestResponse = {
  video_id: string
  total_chunks: number
  cached: boolean
  message: string
}
export type Source = {
  source_number: number
  start_time: number
  end_time: number
  url: string
}
type AskResponse = {
  video_id: string
  question: string
  category: string
  answer: string
  sources: Source[]
}
export type Section = {
  section_number: number
  start_time: number
  end_time: number
  summary: string
  url: string
}
type SummaryResponse = {
  video_id: string
  total_sections: number
  sections: Section[]
}
export type Frame = {
  frame_id: number
  timestamp: number
  visual_score: number
  image_url: string
  youtube_url: string
}
type VisualResponse = { video_id: string; query: string; results: Frame[] }

async function post<T>(
  path: string,
  body: Record<string, string | number>,
): Promise<T> {
  const response = await fetch('/api' + path, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  })
  const data = await response.json().catch(() => null)
  if (!response.ok || !data) {
    const detail = data?.detail
    if (path === '/visual-search' && response.status === 404)
      throw new Error(
        'Visual search is unavailable for this lecture. Choose a lecture with indexed frames.',
      )
    throw new Error(
      typeof detail === 'string'
        ? detail
        : detail?.[0]?.msg || 'Check FastAPI on port 8000 and try again.',
    )
  }
  if (body.video_id && data.video_id !== body.video_id)
    throw new Error('Unexpected lecture in response.')
  return data
}

export async function loadLecture(url: string): Promise<Lecture> {
  const data = await post<IngestResponse>('/ingest', { url })
  if (!/^[\w-]{11}$/.test(data.video_id || ''))
    throw new Error('Invalid video ID from /ingest.')
  return {
    id: data.video_id,
    title: 'YouTube lecture',
    details: [
      data.video_id,
      data.total_chunks + ' chunks',
      data.cached ? 'Loaded from cache' : 'Newly indexed',
    ].join(' · '),
  }
}
export function askQuestion(video_id: string, question: string) {
  return post<AskResponse>('/ask', { video_id, question })
}
export function summarize(video_id: string) {
  return post<SummaryResponse>('/summary', { video_id })
}
export function searchFrames(video_id: string, query: string) {
  return post<VisualResponse>('/visual-search', { video_id, query, top_k: 3 })
}
