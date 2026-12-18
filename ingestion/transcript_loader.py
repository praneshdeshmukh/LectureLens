from youtube_transcript_api import YouTubeTranscriptApi, TranscriptsDisabled, NoTranscriptFound, VideoUnavailable


def select_track(tracks):
    # Prefer native English captions, including regional language codes.
    for lang in ("en", "hi"):
        candidates = [t for t in tracks if t.language_code.lower().split("-")[0] == lang]
        if candidates:
            return min(candidates, key=lambda t: t.is_generated)
    raise ValueError("Choose a video with English or Hindi captions.")


def load_transcript(video_id):
    try:
        track = select_track(list(YouTubeTranscriptApi().list(video_id)))
        source = track.language_code
        language = source.split("-")[0].lower()
        rows = None
        if language != "en" and track.is_translatable:
            try:
                rows = list(track.translate("en").fetch())
                if rows:
                    language = "en"
            except Exception:
                # Some tracks advertise translation but reject it when fetched.
                rows = None
        rows = rows or list(track.fetch())
        return [{"video_id": video_id, "text": s.text.strip(), "start_time": s.start,
                 "end_time": s.start+s.duration, "source_language": source,
                 "language": language} for s in rows if s.text.strip()]
    except (TranscriptsDisabled, NoTranscriptFound, VideoUnavailable) as exc:
        raise ValueError("No accessible English or Hindi captions for this video.") from exc
    except ValueError:
        raise
    except Exception as exc:
        raise ValueError("YouTube could not serve captions. Check the link and connection, then retry.") from exc
