import cv2
import numpy as np
import json
import os


def preprocess_frame(frame_path):

    # Read image in grayscale
    image = cv2.imread(
        frame_path,
        cv2.IMREAD_GRAYSCALE
    )

    if image is None:
        raise ValueError(f"Cannot read frame: {frame_path}")

    # Resize image
    image = cv2.resize(
        image,
        (320, 180),
        interpolation=cv2.INTER_AREA
    )

    # Reduce minor visual noise
    image = cv2.GaussianBlur(image, (5, 5), 0)

    return image

def calculate_frame_difference(frame1, frame2):

    # Calculate absolute pixel differences
    difference = cv2.absdiff(frame1, frame2)

    # Calculate mean difference
    score = np.mean(difference)

    return float(score)

def filter_frames(frames, threshold=30, max_gap=30):

    if not frames:
        return []

    selected_frames = []

    previous_frame = None
    previous_timestamp = None

    for frame in frames:

        current_frame = preprocess_frame(
            frame["frame_path"]
        )

        current_timestamp = frame["timestamp"]

        # Always retain the first frame
        if previous_frame is None:

            selected_frames.append(frame)

            previous_frame = current_frame
            previous_timestamp = current_timestamp

            continue

        # Calculate visual difference
        score = calculate_frame_difference(
            previous_frame,
            current_frame
        )

        # Calculate elapsed time
        time_gap = current_timestamp - previous_timestamp

        # Visual change OR maximum time gap
        if score >= threshold or time_gap >= max_gap:

            selected_frames.append(frame)

            previous_frame = current_frame
            previous_timestamp = current_timestamp

    # Always retain the final sampled frame
    if selected_frames[-1]["frame_id"] != frames[-1]["frame_id"]:
        selected_frames.append(frames[-1])

    return selected_frames

if __name__ == "__main__":

    video_id = "mit_linear_algebra"

    folder_path = os.path.join("data", video_id)

    frames_path = os.path.join(folder_path, "frames.json")

    with open(frames_path, "r", encoding="utf-8") as file:
        frames = json.load(file)

    # Filter frames
    selected_frames = filter_frames(
        frames,
        threshold=30,
        max_gap=30
    )

    # Calculate reduction
    reduction = (
        (len(frames) - len(selected_frames))
        / len(frames) * 100
    )

    print("Original frames:", len(frames))
    print("Selected frames:", len(selected_frames))
    print("Reduction:", round(reduction, 2), "%")

    # Identify large gaps between selected frames
    print("\nGaps greater than 30 seconds:")

    for i in range(1, len(selected_frames)):

        previous = selected_frames[i - 1]
        current = selected_frames[i]

        gap = current["timestamp"] - previous["timestamp"]

        if gap > 30:
            print(
                previous["timestamp"],
                "->",
                current["timestamp"],
                "| Gap:",
                gap,
                "seconds"
            )

    # Save selected frame metadata
    output_path = os.path.join(
        folder_path,
        "selected_frames.json"
    )

    with open(output_path, "w", encoding="utf-8") as file:
        json.dump(selected_frames, file, indent=4)

    print("\nSelected frames saved successfully.")