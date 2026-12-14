from youtube_transcript_api import (
    YouTubeTranscriptApi,
    TranscriptsDisabled,
    NoTranscriptFound,
    VideoUnavailable
)

def load_transcript(video_id):
    try:
        #Fetch transcript
            api = YouTubeTranscriptApi()
            transcript = api.fetch(video_id, languages=["en"])
            # Create list of dictionaries
            snippets=[]
            for snipp in transcript:
                temp = {
                    "video_id" : video_id,
                    "text" : snipp.text,
                    "start_time" : snipp.start,
                    "end_time" : snipp.start + snipp.duration 
                }
                snippets.append(temp)
        
            # Return snippets
            return snippets
    
    except TranscriptsDisabled:
         raise ValueError("Captions are disabled for this video.")

    except NoTranscriptFound:
        raise ValueError("Transcripts for this video is not available.")

    except VideoUnavailable:
         raise ValueError("This video is not available.")