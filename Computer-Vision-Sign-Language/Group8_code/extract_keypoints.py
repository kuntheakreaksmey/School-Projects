# extract_keypoints.py
# Processes raw gesture video files from the dataset/ folder.
# For each video: samples 30 evenly-spaced frames, extracts MediaPipe hand
# landmarks, applies wrist-relative normalization and velocity features,
# then saves the resulting arrays to processed_data/ for model training.

import cv2
import numpy as np
import mediapipe as mp
import os
import pickle
import urllib.request
from mediapipe.tasks import python as mp_python
from mediapipe.tasks.python import vision

# Each video is reduced to SEQUENCE_LENGTH frames regardless of its duration,
# matching the fixed-length input expected by the LSTM model.
DATASET_PATH    = "dataset"
SEQUENCE_LENGTH = 30
SAVE_PATH       = "processed_data"
KEYPOINTS       = 252  # 126 position + 126 frame-to-frame velocity

# Download the MediaPipe hand landmark model weights if not already present.
model_path = "hand_landmarker.task"
if not os.path.exists(model_path):
    print("Downloading hand landmarker model...")
    urllib.request.urlretrieve(
        "https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task",
        model_path
    )

base_options = mp_python.BaseOptions(model_asset_path=model_path)
options      = vision.HandLandmarkerOptions(base_options=base_options, num_hands=2)
detector     = vision.HandLandmarker.create_from_options(options)


def normalize_hand(landmarks):
    """Normalize 21 hand landmarks so that finger positions are wrist-relative.

    Landmark 0 (wrist) keeps its absolute frame coordinates so that its
    frame-to-frame delta (velocity) still encodes the hand's global motion
    direction — critical for distinguishing gestures like 'yes' (vertical)
    vs 'no' (horizontal). Landmarks 1-20 are shifted relative to the wrist,
    making them invariant to where the hand sits in the frame.
    """
    pts   = np.array([[l.x, l.y, l.z] for l in landmarks])  # (21, 3)
    wrist = pts[0].copy()
    pts[1:] -= wrist   # landmarks 1-20 become wrist-relative
    return pts.flatten()  # 63 values (wrist abs + 20 relative pts × 3)


def extract_keypoints(frame):
    """Run MediaPipe on a single BGR frame and return a 126-dim keypoint vector.

    Both hands are tracked. If only one hand is visible the second half of
    the vector stays zero. Output: [hand1 (63), hand2 (63)].
    """
    rgb      = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
    result   = detector.detect(mp_image)

    hand1 = np.zeros(63)
    hand2 = np.zeros(63)

    if result.hand_landmarks:
        hand1 = normalize_hand(result.hand_landmarks[0])
        if len(result.hand_landmarks) > 1:
            hand2 = normalize_hand(result.hand_landmarks[1])

    return np.concatenate([hand1, hand2])  # 126 dims


def extract_sequence(video_path):
    """Sample SEQUENCE_LENGTH evenly-spaced frames from a video file.

    Using linspace instead of sequential frames makes the extraction
    resolution-independent — short and long videos both produce 30 frames,
    and the real-time inference mirrors this sampling during prediction.
    """
    cap     = cv2.VideoCapture(video_path)
    total   = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    indices = set(np.linspace(0, total - 1, SEQUENCE_LENGTH, dtype=int))
    frames, i = [], 0
    while cap.isOpened():
        ret, frame = cap.read()
        if not ret:
            break
        if i in indices:
            frames.append(extract_keypoints(frame))
        i += 1
    cap.release()
    return np.array(frames)


def add_velocity(seq):
    """Append frame-to-frame position deltas to the keypoint sequence.

    The delta (velocity) at frame t = seq[t] - seq[t-1]. For t=0 the delta
    is zero (prepend of the first frame). This doubles the feature width from
    126 to 252 and lets the LSTM directly observe motion direction — the key
    cue separating visually similar gestures (e.g. yes vs no).
    """
    delta = np.diff(seq, axis=0, prepend=seq[[0]])  # (T, 126)
    return np.concatenate([seq, delta], axis=-1)     # (T, 252)


def pad_or_truncate(seq, length=30):
    """Ensure the sequence has exactly `length` frames (126 dims each).

    Short videos are zero-padded at the end; long videos are front-truncated.
    Velocity is added after this step so padding doesn't corrupt deltas.
    """
    if len(seq) == 0:
        return np.zeros((length, 126))
    if len(seq) > length:
        return seq[:length]
    padding = np.zeros((length - len(seq), 126))
    return np.vstack((seq, padding))


# ── Main extraction loop ──────────────────────────────────────────────────────
data, labels, label_map = [], [], {}
label_counter = 0

for label in sorted(os.listdir(DATASET_PATH)):
    label_path = os.path.join(DATASET_PATH, label)
    if not os.path.isdir(label_path):
        continue
    if label in ["venv", "venv311", "__pycache__"]:
        continue

    label_map[label] = label_counter
    label_counter += 1

    for video in os.listdir(label_path):
        if not video.lower().endswith((".mov", ".mp4", ".avi")):
            continue
        video_path = os.path.join(label_path, video)
        print("Processing:", video_path)
        seq = extract_sequence(video_path)
        seq = pad_or_truncate(seq, SEQUENCE_LENGTH)  # → (30, 126)
        seq = add_velocity(seq)                       # → (30, 252)
        data.append(seq)
        labels.append(label_map[label])

X = np.array(data)
y = np.array(labels)

os.makedirs(SAVE_PATH, exist_ok=True)
np.save(os.path.join(SAVE_PATH, "X_kp.npy"), X)
np.save(os.path.join(SAVE_PATH, "y_kp.npy"), y)

with open(os.path.join(SAVE_PATH, "label_map.pkl"), "wb") as f:
    pickle.dump(label_map, f)

print("Done! Shape:", X.shape)
print("Labels:", label_map)
