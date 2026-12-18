import { useState, useRef, useEffect } from 'react'
import { createRoot } from 'react-dom/client'
import { loadLecture, askQuestion, summarize, searchFrames, visualStatus } from './api'
import './style.css'

import type { FormEvent } from 'react'
import type { Lecture, Source, Section, Frame, VisualStatus } from './api'

type Entry = {
  question: string
  answer: string
  time?: number
  sources?: Source[]
  category?: string
}
type AnswerProps = { entry: Entry; jump: (time: number) => void }

const sample: Lecture = { title: 'The geometry of linear equations' }
const examples: [string, string, number][] = [
  [
    'What does each line represent?',
    'Each line shows all the points that satisfy one equation. The teal line represents 2x − y = 3 and the orange line represents −x + 2y = 0.',
    0,
  ],
  [
    'Why is the intersection the solution?',
    'The point (2, 1) lies on both lines, so it satisfies both equations at once. The lines have different slopes, so they meet only once.',
    10,
  ],
  [
    'How can I verify the answer?',
    'Substitute x = 2 and y = 1. The first equation gives 4 − 1 = 3 and the second gives −2 + 2 = 0.',
    20,
  ],
]
function timestamp(value: number) {
  const seconds = Math.floor(value)
  return [Math.floor(seconds / 60), seconds % 60]
    .map((n) => String(n).padStart(2, '0'))
    .join(':')
}

function Answer({ entry, jump }: AnswerProps) {
  const { time, sources = [] } = entry
  const parts = entry.answer.split(
    /(\[Source \d+\](?:\(https?:\/\/[^)]+\))?)/gi,
  )
  const cited = new Set<number>()
  function sourceButton(source: Source) {
    return (
      <button onClick={() => jump(source.start_time)}>
        ▶ Source {source.source_number} · {timestamp(source.start_time)}
      </button>
    )
  }
  return (
    <div className="answer">
      {entry.category && (
        <small className="category">
          {entry.category.replaceAll('_', ' ')}
        </small>
      )}
      {parts.map((part, i) => {
        if (i % 2 === 0) return part
        const number = Number(part.match(/\d+/)?.[0])
        const source = sources.find((s) => s.source_number === number)
        if (!source) return '[Source ' + number + ' unavailable]'
        cited.add(number)
        return <span key={i}>{sourceButton(source)}</span>
      })}
      {sources
        .filter((s) => !cited.has(s.source_number))
        .map((s) => (
          <span key={s.source_number}>{sourceButton(s)}</span>
        ))}
      {sources.some(s => s.frame) && (
        <div className="evidence">
          {sources.map(s => s.frame && (
            <button key={s.source_number} onClick={() => jump(s.frame!.timestamp)}>
              <img src={'/api' + s.frame.image_url} alt="Frame within the cited segment" />
              ▶ {timestamp(s.frame.timestamp)} · Source {s.source_number}
            </button>
          ))}
        </div>
      )}
      {time != null && (
        <button onClick={() => jump(time)}>▶ {timestamp(time)}</button>
      )}
    </div>
  )
}

function App() {
  const [lecture, setLecture] = useState(sample)
  const [url, setUrl] = useState('')
  const [query, setQuery] = useState('')
  const [history, setHistory] = useState<Entry[]>([])
  const [busy, setBusy] = useState('')
  const [error, setError] = useState('')
  const [seek, setSeek] = useState({ time: 0, count: 0 })
  const player = useRef<HTMLVideoElement | HTMLIFrameElement>(null)
  const chat = useRef<HTMLDivElement>(null)
  const [tab, setTab] = useState('Chat')
  const [sections, setSections] = useState<Section[] | null>(null)
  const [frames, setFrames] = useState<Frame[] | null>(null)
  const [visual, setVisual] = useState('')
  const demo = !lecture.id
  const [language, setLanguage] = useState('en')
  const [file, setFile] = useState<File | null>(null)
  const [index, setIndex] = useState<VisualStatus | null>(null)
  const fileInput = useRef<HTMLInputElement>(null)

  useEffect(() => {
    const id = lecture.id
    if (!id || busy === 'Uploading…' || (index && index.state !== 'processing')) return
    let active = true
    const timer = window.setTimeout(async () => {
      try {
        const data = await visualStatus(id)
        if (active) setIndex(data)
      } catch {
        if (active) setIndex({state:'error', available:false, progress:0,
          message:'Could not refresh frame status. Reload this URL to check again.'})
      }
    }, index ? 2000 : 0)
    return () => { active = false; window.clearTimeout(timer) }
  }, [lecture.id, index, busy === 'Uploading…'])

  useEffect(() => {
    if (chat.current) chat.current.scrollTop = chat.current.scrollHeight
  }, [history])

  function switchLecture(next: Lecture) {
    setIndex(null)
    setLecture(next)
    setTab('Chat')
    setSections(null)
    setFrames(null)
    setVisual('')
    setHistory([])
    setQuery('')
    setSeek({ time: 0, count: 0 })
    setError('')
  }

  async function load(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (busy) return
    setError('')
    setBusy('Loading…')
    try {
      const link = new URL(url.trim())
      if (
        !['http:', 'https:'].includes(link.protocol) ||
        ![
          'youtube.com',
          'www.youtube.com',
          'm.youtube.com',
          'youtu.be',
        ].includes(link.hostname)
      ) {
        throw new Error('Enter a YouTube video link.')
      }
      if (file && (!file.name.toLowerCase().endsWith('.mp4') || !file.size || file.size > 2 * 1024 ** 3))
        throw new Error('Select a nonempty MP4 up to 2 GiB.')
      const next = await loadLecture(link.href)
      switchLecture(next)
      if (file && next.id) {
        setBusy('Uploading…')
        setIndex(await visualStatus(next.id, file))
        setFile(null)
        if (fileInput.current) fileInput.current.value = ''
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Request failed.')
    } finally {
      setBusy('')
    }
  }

  function jump(seconds: number) {
    const time = Math.max(0, Math.floor(seconds))
    if (!player.current) return
    if (player.current instanceof HTMLVideoElement) {
      player.current.currentTime = time
      player.current.play().catch(() => setError('Press play to continue.'))
    } else setSeek((old) => ({ time, count: (old.count || 0) + 1 }))
    player.current.scrollIntoView({ block: 'nearest' })
  }

  async function ask(question: string) {
    if (!question || busy) return
    setError('')
    setBusy('Thinking…')
    try {
      let entry: Entry
      if (!lecture.id) {
        const example = examples.find((row) => row[0] === question)
        if (!example)
          throw new Error(
            'Choose a sample question or load a YouTube lecture for live questions.',
          )
        entry = { question, answer: example[1], time: example[2] }
      } else entry = await askQuestion(lecture.id, question, language)
      setHistory((old) => [...old, entry])
      setQuery('')
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Request failed.')
    } finally {
      setBusy('')
    }
  }

  async function runTool() {
    if (!lecture.id || busy) return
    setBusy(tab === 'Summary' ? 'Summarizing…' : 'Searching…')
    setError('')
    try {
      if (tab === 'Summary') {
        const data = await summarize(lecture.id, language)
        setSections(data.sections)
      } else {
        setFrames(null)
        const data = await searchFrames(lecture.id, visual.trim(), language)
        setFrames(data.results)
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Request failed.')
    } finally {
      setBusy('')
    }
  }

  return (
    <main>
      <header>
        <b>
          <i>▶</i> Lecture<span>Lens</span>
        </b>
        {demo ? (
          <small>Sample lecture</small>
        ) : (
          <button
            disabled={!!busy}
            onClick={() => {
              switchLecture(sample)
              setUrl('')
            }}
          >
            Back to sample
          </button>
        )}
      </header>
      <form className="loader" onSubmit={load}>
        <input
          aria-label="YouTube URL"
          type="url"
          placeholder="Paste a YouTube lecture URL"
          required
          value={url}
          onChange={(e) => setUrl(e.target.value)}
          disabled={!!busy}
        />
        <button className="primary" disabled={!!busy}>
          {busy === 'Loading…' || busy === 'Uploading…' ? busy : 'Load lecture'}
        </button>
      </form>
      <div className="settings">
        <label>Questions &amp; answers
          <select disabled={!!busy} value={language} onChange={e => {
            setLanguage(e.target.value)
            setSections(null)
            setFrames(null)
          }}>
            <option value="en">English</option>
            <option value="hi">हिन्दी</option>
            <option value="hinglish">Hinglish</option>
          </select>
        </label>
        <label className="choose">
          <input ref={fileInput} type="file" accept=".mp4,video/mp4"
            disabled={!!busy} onChange={e => setFile(e.target.files?.[0] ?? null)} />
          {file ? file.name : '+ Matching MP4 (optional)'}
        </label>
        {file && <button type="button" disabled={!!busy} onClick={() => {
          setFile(null)
          if (fileInput.current) fileInput.current.value = ''
        }}>Remove</button>}
      </div>
      <p className="hint">For visual search, select an authorized, uncut copy of the same video before loading. Up to 2 GiB and 3 hours.</p>
      {index && index.state !== 'idle' && <div className="status" role="status">
        <span className={index.state}>{index.message}</span>
        {index.state === 'processing' && <progress max={100} value={index.progress} />}
        {index.state === 'error' && index.available && ' Previous frames remain available.'}
      </div>}
      {error && <p role="alert">{error}</p>}
      <section>
        <article>
          {demo ? (
            <video
              ref={(node) => {
                player.current = node
              }}
              controls
              src="/sample.mp4"
              poster="/poster.jpg"
            />
          ) : (
            <iframe
              key={seek.count}
              ref={(node) => {
                player.current = node
              }}
              title={lecture.title}
              src={
                'https://www.youtube-nocookie.com/embed/' +
                lecture.id +
                '?start=' +
                seek.time +
                '&autoplay=1'
              }
              allow="autoplay; fullscreen"
            />
          )}
          <h1>{lecture.title}</h1>
          {lecture.details && <p>{lecture.details}</p>}
          {demo ? (
            <>
              <p>Linear algebra · 30 seconds · Silent animation</p>
              {[
                'Reading the equations',
                'Finding the intersection',
                'Checking the solution',
              ].map((title, i) => (
                <button
                  className="chapter"
                  key={title}
                  onClick={() => jump(i * 10)}
                >
                  <span>▶　{timestamp(i * 10)}</span>
                  {title}
                </button>
              ))}
            </>
          ) : (
            <a
              href={
                'https://www.youtube.com/watch?v=' +
                lecture.id +
                '&t=' +
                seek.time +
                's'
              }
              target="_blank"
              rel="noreferrer"
            >
              Open on YouTube ↗
            </a>
          )}
        </article>
        <aside>
          <header>
            {demo ? (
              <strong>Lecture chat</strong>
            ) : (
              <nav>
                {['Chat', 'Summary', 'Visuals'].map((name) => (
                  <button
                    key={name}
                    disabled={!!busy}
                    aria-pressed={tab === name}
                    onClick={() => {
                      setTab(name)
                      setError('')
                    }}
                  >
                    {name}
                  </button>
                ))}
              </nav>
            )}
            {tab === 'Chat' && (
              <button
                disabled={!history.length || !!busy}
                onClick={() => setHistory([])}
              >
                Clear
              </button>
            )}
          </header>
          {tab === 'Summary' ? (
            <div className="history" aria-live="polite">
              {sections === null ? (
                <>
                  <h2>Lecture summary</h2>
                  <p>
                    Generate timestamped notes for the full lecture. Longer
                    lectures may take a few minutes.
                  </p>
                  <button
                    className="primary"
                    disabled={!!busy}
                    onClick={runTool}
                  >
                    {busy === 'Summarizing…' ? busy : 'Generate summary'}
                  </button>
                </>
              ) : sections.length === 0 ? (
                <p>No sections returned.</p>
              ) : (
                sections.map((s) => (
                  <div className="note" key={s.section_number}>
                    <button onClick={() => jump(s.start_time)}>
                      ▶ Section {s.section_number} · {timestamp(s.start_time)} –{' '}
                      {timestamp(s.end_time)}
                    </button>
                    <p>{s.summary}</p>
                  </div>
                ))
              )}
            </div>
          ) : tab === 'Visuals' ? (
            <>
              <div className="history" aria-live="polite">
                {frames === null && (
                  <>
                    <h2>Find a frame</h2>
                    <p>
                      {index?.available ? 'Describe a diagram or a scene.' :
                        index?.state === 'processing' ? 'Indexing frames. Chat is available while you wait.' :
                        'Select the matching MP4 above and load the lecture to enable visual search.'}
                    </p>
                  </>
                )}
                {frames?.length === 0 && <p>No matching frames found.</p>}
                {frames?.map((f) => (
                  <button
                    className="frame"
                    key={f.frame_id}
                    onClick={() => jump(f.timestamp)}
                  >
                    <img
                      src={'/api/frames/' + lecture.id + '/' + f.frame_id}
                      alt={'Lecture frame at ' + timestamp(f.timestamp)}
                    />
                    <span>▶ {timestamp(f.timestamp)}</span> · Similarity{' '}
                    {f.visual_score.toFixed(3)}
                  </button>
                ))}
              </div>
              <form
                onSubmit={(e) => {
                  e.preventDefault()
                  if (visual.trim() && index?.available) runTool()
                }}
              >
                <input
                  aria-label="Visual query"
                  maxLength={500}
                  disabled={!!busy}
                  placeholder="e.g. Intersecting lines"
                  value={visual}
                  onChange={(e) => setVisual(e.target.value)}
                />
                <button className="primary" disabled={!!busy || !index?.available || !visual.trim()}>
                  {busy === 'Searching…' ? busy : 'Search'}
                </button>
              </form>
            </>
          ) : (
            <>
              <div className="history" ref={chat} aria-live="polite">
                {!history.length && (
                  <>
                    <h2>
                      {demo ? 'Try a question' : 'Ask about this lecture'}
                    </h2>
                    <p>
                      {demo
                        ? 'Sample answers include timestamps. Select one to jump to the explanation.'
                        : 'Click a timestamp in an answer to replay that part of the lecture.'}
                    </p>
                  </>
                )}
                {history.map((entry, i) => (
                  <div key={i}>
                    <div className="question">{entry.question}</div>
                    <Answer entry={entry} jump={jump} />
                  </div>
                ))}
              </div>
              {demo ? (
                <div className="examples">
                  {examples.map(([q]) => (
                    <button key={q} disabled={!!busy} onClick={() => ask(q)}>
                      {q} ↗
                    </button>
                  ))}
                </div>
              ) : (
                <form
                  onSubmit={(e) => {
                    e.preventDefault()
                    ask(query.trim())
                  }}
                >
                  <input
                    aria-label="Question"
                    placeholder="Ask a question…"
                    maxLength={1000}
                    value={query}
                    disabled={!!busy}
                    onChange={(e) => setQuery(e.target.value)}
                  />
                  <button
                    className="primary"
                    disabled={!!busy || !query.trim()}
                  >
                    {busy === 'Thinking…' ? busy : 'Send'}
                  </button>
                </form>
              )}
            </>
          )}
        </aside>
      </section>
    </main>
  )
}
createRoot(document.getElementById('root')!).render(<App />)
