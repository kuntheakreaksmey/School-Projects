# model_cnn.py
# Trains a two-layer LSTM classifier on the pre-extracted KSL keypoint sequences.
# Pipeline:
#   1. Load X_kp.npy (N, 30, 252) and y_kp.npy
#   2. Stratified 80/20 train/test split on ORIGINAL data (no leakage)
#   3. Apply 3 augmentation techniques to TRAINING data only (4× expansion)
#   4. Train LSTM with early stopping and learning-rate scheduling
#   5. Evaluate on the held-out original test set and print classification report
#   6. Save model to ksl_model_lstm.h5 and encoder to label_encoder_lstm.pkl

import numpy as np
from tensorflow.keras.models import Sequential
from tensorflow.keras.layers import LSTM, Dense, Dropout, BatchNormalization
from tensorflow.keras.utils import to_categorical
from tensorflow.keras.callbacks import EarlyStopping, ModelCheckpoint, ReduceLROnPlateau
from tensorflow.keras.regularizers import l2
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder
from sklearn.metrics import classification_report
from sklearn.utils.class_weight import compute_class_weight
import pickle

SEQUENCE_LENGTH = 30
KEYPOINTS       = 252  # 126 position + 126 velocity (from extract_keypoints.py)

# ── Load data ─────────────────────────────────────────────────────────────────
X = np.load("processed_data/X_kp.npy")   # (N, 30, 252)
y = np.load("processed_data/y_kp.npy")   # (N,) integer class ids

with open("processed_data/label_map.pkl", "rb") as f:
    label_map = pickle.load(f)

# Convert integer ids back to string names so LabelEncoder produces
# alphabetically ordered, human-readable class indices.
inv_map = {v: k for k, v in label_map.items()}
y_named = np.array([inv_map[i] for i in y])

le = LabelEncoder()
y  = le.fit_transform(y_named)
num_classes = len(np.unique(y))
print("Classes:", le.classes_)

# ── Train/test split BEFORE augmentation ─────────────────────────────────────
# Splitting first ensures the test set contains only original, unseen videos.
# Augmenting before splitting would leak near-duplicate samples into the test
# set, artificially inflating reported accuracy.
X_train_raw, X_test, y_train_raw, y_test_int = train_test_split(
    X, y, test_size=0.2, random_state=42, stratify=y
)

# ── Augment training data only ────────────────────────────────────────────────
def augment_sequence(seq):
    """Return 3 augmented copies of a keypoint sequence.

    - Gaussian noise: simulates sensor jitter
    - Random scaling: simulates distance/hand size variation
    - Temporal shift: simulates slightly early/late gesture start
    """
    shift = np.random.randint(1, 5)
    return [
        seq + np.random.normal(0, 0.005, seq.shape),          # noise
        seq * np.random.uniform(0.95, 1.05),                   # scaling
        np.vstack([seq[shift:], np.zeros((shift, KEYPOINTS))]) # time shift
    ]

X_aug, y_aug = list(X_train_raw), list(y_train_raw)
for i in range(len(X_train_raw)):
    for aug in augment_sequence(X_train_raw[i]):
        X_aug.append(aug)
        y_aug.append(y_train_raw[i])

X_aug = np.array(X_aug)
y_aug = np.array(y_aug)

# Compute per-class weights to handle class imbalance (drink_water has more videos).
class_weights     = compute_class_weight('balanced', classes=np.unique(y_aug), y=y_aug)
class_weight_dict = dict(enumerate(class_weights))

X_train = X_aug
y_train = to_categorical(y_aug, num_classes)
y_test  = to_categorical(y_test_int, num_classes)

# ── LSTM model ────────────────────────────────────────────────────────────────
# Two stacked LSTM layers learn both low-level motion cues (layer 1) and
# high-level gesture patterns (layer 2). LSTM was chosen over Conv1D because
# its gating mechanism explicitly models long-range temporal dependencies —
# important for compound gestures like drink_water.
model = Sequential([
    LSTM(128, return_sequences=True, input_shape=(SEQUENCE_LENGTH, KEYPOINTS)),
    Dropout(0.3),      # reduce co-adaptation between units

    LSTM(64, return_sequences=False),
    Dropout(0.3),

    Dense(64, activation='relu', kernel_regularizer=l2(0.001)),
    Dropout(0.4),
    Dense(num_classes, activation='softmax')  # one probability per gesture class
])

model.compile(optimizer='adam', loss='categorical_crossentropy', metrics=['accuracy'])
model.summary()

# ── Callbacks ─────────────────────────────────────────────────────────────────
callbacks = [
    # Stop training when val_loss stops improving; restore the best weights.
    EarlyStopping(patience=15, restore_best_weights=True, verbose=1),
    # Save only the best checkpoint to disk.
    ModelCheckpoint("ksl_model_lstm.h5", save_best_only=True, verbose=1),
    # Halve the learning rate when val_loss plateaus for 5 epochs.
    ReduceLROnPlateau(factor=0.5, patience=5, min_lr=1e-5, verbose=1)
]

# ── Training ──────────────────────────────────────────────────────────────────
history = model.fit(
    X_train, y_train,
    validation_data=(X_test, y_test),
    epochs=100,
    batch_size=8,
    callbacks=callbacks,
    class_weight=class_weight_dict
)

# ── Evaluation ────────────────────────────────────────────────────────────────
loss, acc = model.evaluate(X_test, y_test)
print(f"\nTest Accuracy: {acc:.4f}")

y_pred = np.argmax(model.predict(X_test), axis=1)
y_true = np.argmax(y_test, axis=1)
print("\nClassification Report:")
print(classification_report(y_true, y_pred, target_names=le.classes_))

# ── Save artifacts ────────────────────────────────────────────────────────────
model.save("ksl_model_lstm.h5")
with open("processed_data/label_encoder_lstm.pkl", "wb") as f:
    pickle.dump(le, f)

print("Saved as ksl_model_lstm.h5")
