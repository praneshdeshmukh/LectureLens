import cv2
import os
import json


def extract_frames(video_id, interval=5):

    if interval <= 0:
        raise ValueError("Interval must be positive.")

    # Construct paths
    folder_path = os.path.join("data", video_id)

    video_path = os.path.join(folder_path, "video.mp4")

    frames_folder = os.path.join(folder_path, "frames")

    # Create frames directory
    os.makedirs(frames_folder, exist_ok=True)

    # Open video
    cap = cv2.VideoCapture(video_path)

    if not cap.isOpened():
        cap.release()
        raise ValueError("Could not open video.")

    frames = []

    timestamp = 0
    frame_id = 0

    try:

        while True:

            # Move to the required timestamp
            cap.set(cv2.CAP_PROP_POS_MSEC, timestamp * 1000)

            # Read frame
            success, frame = cap.read()

            if not success:
                break

            # Create frame filename
            filename = f"frame_{frame_id:06d}.jpg"

            frame_path = os.path.join(
                frames_folder,
                filename
            )

            # Save frame
            saved = cv2.imwrite(frame_path, frame)

            if not saved:
                raise IOError("Could not save frame.")

            # Store metadata
            frame_data = {
                "video_id": video_id,
                "frame_id": frame_id,
                "timestamp": timestamp,
                "frame_path": frame_path
            }

            frames.append(frame_data)

            # Move to next timestamp
            timestamp += interval
            frame_id += 1

    finally:
        cap.release()

    if not frames:
        raise ValueError("No frames were extracted.")

    # Save metadata
    metadata_path = os.path.join(
        folder_path,
        "frames.json"
    )

    with open(metadata_path, "w", encoding="utf-8") as file:
        json.dump(frames, file, indent=4)

    return frames

if __name__ == "__main__":

    video_id = "mit_linear_algebra"

    frames = extract_frames(video_id, interval=5)

    print("Total frames:", len(frames))

    print("First frame:", frames[0])

    print("Last frame:", frames[-1])