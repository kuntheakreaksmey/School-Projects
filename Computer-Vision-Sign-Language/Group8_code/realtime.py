# realtime.py
# Real-time KSL gesture recognition using webcam input.
# Uses a three-state finite state machine (FSM):
#   IDLE      → waiting for a hand to appear in frame
#   RECORDING → collecting keypoint frames while hand is visible
#   RESULT    → displaying the predicted gesture label for 2 seconds
#
# Prediction is triggered automatically when the hand leaves frame for
# NO_HAND_FRAMES_TO_PREDICT consecutive frames.

import cv2
import numpy as np
import mediapipe as mp
import pickle
import os
import urllib.request
from tensorflow.keras.models import load_model
from mediapipe.tasks import python as mp_python
from mediapipe.tasks.python import vision

# ── Configuration ─────────────────────────────────────────────────────────────
SEQUENCE_LENGTH            = 30    # frames per gesture (must match training)
CONFIDENCE_THRESHOLD       = 0.5   # minimum softmax score to accept a prediction
MODEL_PATH                 = "ksl_model_lstm.h5"
ENCODER_PATH               = "processed_data/label_encoder_lstm.pkl"
KEYPOINTS                  = 252   # 126 position + 126 velocity
RAW_KP                     = 126   # raw keypoints stored per frame (pre-velocity)
RESULT_DISPLAY_FRAMES      = 60    # ~2 seconds at 30 fps
NO_HAND_FRAMES_TO_PREDICT  = 10    # frames without hand before triggering predict

# Download MediaPipe hand landmark weights if not present.
model_path = "hand_landmarker.task"
if not os.path.exists(model_path):
    print("Downloading hand landmarker model...")
    urllib.request.urlretrieve(
        "https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task",
        model_path
    )

print("Loading model...")
model = load_model(MODEL_PATH)
print("Model input shape:", model.input_shape)

with open(ENCODER_PATH, "rb") as f:
    le = pickle.load(f)
print("Classes:", le.classes_)

base_options = mp_python.BaseOptions(model_asset_path=model_path)
options      = vision.HandLandmarkerOptions(base_options=base_options, num_hands=2)
detector     = vision.HandLandmarker.create_from_options(options)


def normalize_hand(landmarks):
    """Normalize landmarks relative to the wrist (landmark 0).

    Wrist stays absolute so its velocity captures global motion direction.
    Landmarks 1-20 become position-invariant hand shape descriptors.
    Must match the normalization applied in extract_keypoints.py.
    """
    pts   = np.array([[l.x, l.y, l.z] for l in landmarks])  # (21, 3)
    wrist = pts[0].copy()
    pts[1:] -= wrist
    return pts.flatten()  # 63 dims


def extract_keypoints(frame):
    """Extract a 126-dim normalized keypoint vector from a single webcam frame.

    Returns zeros for any hand not detected, ensuring a fixed-size output
    regardless of how many hands are in frame.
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


def draw_landmarks(frame, keypoints):
    """Overlay hand landmark dots on the frame for visual feedback."""
    h, w = frame.shape[:2]
    for hand_kp in [keypoints[:63], keypoints[63:]]:
        if np.any(hand_kp):
            pts = hand_kp.reshape(21, 3)
            for pt in pts:
                cx, cy = int(pt[0] * w), int(pt[1] * h)
                cv2.circle(frame, (cx, cy), 4, (0, 255, 150), -1)


def predict_gesture(sequence):
    """Run the LSTM on a recorded keypoint sequence and return (label, confidence).

    Frames are evenly re-sampled from the full recorded sequence using linspace,
    mirroring how training videos were sampled in extract_keypoints.py. This
    ensures compound gestures (e.g. drink_water) are not cut off even when the
    recording is longer than SEQUENCE_LENGTH frames.

    Velocity features are computed here on the final 30-frame sequence so they
    are consistent with the training pipeline.
    """
    if len(sequence) == 0:
        return None, 0.0

    seq = list(sequence)

    if len(seq) < SEQUENCE_LENGTH:
        # Pad with zero frames at the end (hand not visible = no motion)
        padding = [np.zeros(RAW_KP)] * (SEQUENCE_LENGTH - len(seq))
        seq = seq + padding
    else:
        # Evenly sample 30 frames across the full gesture duration
        indices = np.linspace(0, len(seq) - 1, SEQUENCE_LENGTH, dtype=int)
        seq = [seq[i] for i in indices]

    seq_arr = np.array(seq)                                       # (30, 126)
    delta   = np.diff(seq_arr, axis=0, prepend=seq_arr[[0]])      # (30, 126)
    seq_arr = np.concatenate([seq_arr, delta], axis=-1)           # (30, 252)
    X       = np.expand_dims(seq_arr, axis=0)                     # (1, 30, 252)

    probs      = model.predict(X, verbose=0)[0]
    pred_idx   = np.argmax(probs)
    confidence = probs[pred_idx]
    label      = le.inverse_transform([pred_idx])[0]
    return label, confidence


# ── FSM state constants ───────────────────────────────────────────────────────
STATE_IDLE      = "idle"
STATE_RECORDING = "recording"
STATE_RESULT    = "result"

# ── Runtime state ─────────────────────────────────────────────────────────────
state              = STATE_IDLE
sequence           = []       # accumulates RAW_KP-dim keypoints each recording frame
current_prediction = ""
current_confidence = 0.0
result_timer       = 0
no_hand_counter    = 0

cap = cv2.VideoCapture(0)
print("Ready. Perform a gesture — prediction triggers when you move your hand away.")
print("Press R to reset manually. Press Q to quit.")

while cap.isOpened():
    ret, frame = cap.read()
    if not ret:
        break

    frame = cv2.flip(frame, 1)   # mirror so left/right feels natural
    h, w  = frame.shape[:2]

    keypoints    = extract_keypoints(frame)
    hand_detected = np.any(keypoints)
    draw_landmarks(frame, keypoints)

    # ── FSM transitions ───────────────────────────────────────────────────────

    if state == STATE_IDLE:
        if hand_detected:
            state           = STATE_RECORDING
            sequence        = [keypoints]
            no_hand_counter = 0

    elif state == STATE_RECORDING:
        if hand_detected:
            sequence.append(keypoints)
            no_hand_counter = 0
        else:
            # Count consecutive missing frames; append zeros to preserve timing.
            no_hand_counter += 1
            sequence.append(np.zeros(RAW_KP))
            if no_hand_counter >= NO_HAND_FRAMES_TO_PREDICT:
                # Hand has left frame — run inference on what was recorded.
                label, confidence = predict_gesture(sequence)
                if label and confidence >= CONFIDENCE_THRESHOLD:
                    current_prediction = label
                    current_confidence = confidence
                else:
                    current_prediction = "uncertain"
                    current_confidence = confidence
                print(f"Predicted: {current_prediction} ({current_confidence:.0%})")
                state        = STATE_RESULT
                result_timer = RESULT_DISPLAY_FRAMES
                sequence     = []
                no_hand_counter = 0

    elif state == STATE_RESULT:
        result_timer -= 1
        if result_timer <= 0:
            # Return to idle after display window expires.
            state              = STATE_IDLE
            current_prediction = ""
            current_confidence = 0.0

    # ── UI rendering ──────────────────────────────────────────────────────────

    cv2.rectangle(frame, (0, h - 90), (w, h), (0, 0, 0), -1)  # bottom bar

    if state == STATE_IDLE:
        cv2.putText(frame, "Show your hand gesture...", (15, h - 40),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.85, (180, 180, 180), 2)
        cv2.putText(frame, "Waiting", (15, h - 15),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (100, 100, 100), 1)

    elif state == STATE_RECORDING:
        cv2.circle(frame, (w - 30, 30), 12, (0, 0, 255), -1)  # red record dot
        cv2.putText(frame, "Recording...", (w - 140, 35),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 255), 1)
        bar_w = int((min(len(sequence), SEQUENCE_LENGTH) / SEQUENCE_LENGTH) * (w - 30))
        cv2.rectangle(frame, (15, h - 88), (15 + bar_w, h - 80), (0, 100, 255), -1)
        cv2.putText(frame, f"Frames: {len(sequence)}", (15, h - 40),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.75, (0, 150, 255), 2)
        cv2.putText(frame, "Move hand away to predict", (15, h - 15),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (100, 100, 100), 1)

    elif state == STATE_RESULT:
        color = (0, 255, 150) if current_prediction != "uncertain" else (0, 165, 255)
        cv2.putText(frame, f"{current_prediction}  ({current_confidence:.0%})", (15, h - 40),
                    cv2.FONT_HERSHEY_SIMPLEX, 1.3, color, 2)
        bar_w = int((result_timer / RESULT_DISPLAY_FRAMES) * (w - 30))
        cv2.rectangle(frame, (15, h - 88), (15 + bar_w, h - 80), color, -1)
        cv2.putText(frame, "Next gesture when bar clears", (15, h - 15),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (100, 100, 100), 1)

    # Hand presence indicators (top-right corner dots: L = left, R = right)
    h1_detected = np.any(keypoints[:63])
    h2_detected = np.any(keypoints[63:])
    cv2.circle(frame, (w - 45, 20), 8, (0, 255, 0) if h1_detected else (60, 60, 60), -1)
    cv2.circle(frame, (w - 20, 20), 8, (0, 255, 0) if h2_detected else (60, 60, 60), -1)
    cv2.putText(frame, "L  R", (w - 52, 40),
                cv2.FONT_HERSHEY_SIMPLEX, 0.4, (150, 150, 150), 1)

    cv2.imshow("KSL Translator", frame)

    key = cv2.waitKey(1) & 0xFF
    if key == ord('q'):
        break
    elif key == ord('r'):
        # Manual reset — clears any in-progress recording.
        state              = STATE_IDLE
        sequence           = []
        current_prediction = ""
        current_confidence = 0.0
        print("Reset.")

cap.release()
cv2.destroyAllWindows()
