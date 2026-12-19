import numpy as np
from tensorflow.keras.models import Sequential
from tensorflow.keras.layers import LSTM, Dense, Dropout, BatchNormalization
from tensorflow.keras.utils import to_categorical
from tensorflow.keras.callbacks import EarlyStopping, ModelCheckpoint, ReduceLROnPlateau
from tensorflow.keras.regularizers import l2
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder
from sklearn.metrics import classification_report
import pickle

SEQUENCE_LENGTH = 30
KEYPOINTS = 126  # 2 hands x 63

X = np.load("processed_data/X_kp.npy")
y = np.load("processed_data/y_kp.npy")

with open("processed_data/label_map.pkl", "rb") as f:
    label_map = pickle.load(f)

inv_map = {v: k for k, v in label_map.items()}
y_named = np.array([inv_map[i] for i in y])

le = LabelEncoder()
y = le.fit_transform(y_named)
num_classes = len(np.unique(y))

print("Classes:", le.classes_)
print("Num classes:", num_classes)
print("X shape:", X.shape)
print("Samples per class:")
for i, cls in enumerate(le.classes_):
    print(f"  {cls}: {np.sum(y == i)}")


def augment_sequence(seq):
    augmented = []
    noise = seq + np.random.normal(0, 0.005, seq.shape)
    augmented.append(noise)
    scale = seq * np.random.uniform(0.95, 1.05)
    augmented.append(scale)
    shift = np.random.randint(1, 5)
    shifted = np.vstack([seq[shift:], np.zeros((shift, KEYPOINTS))])
    augmented.append(shifted)
    return augmented


print("\nAugmenting data...")
X_aug, y_aug = list(X), list(y)
for i in range(len(X)):
    for aug in augment_sequence(X[i]):
        X_aug.append(aug)
        y_aug.append(y[i])

X_aug = np.array(X_aug)
y_aug = np.array(y_aug)
print(f"Dataset size after augmentation: {len(X_aug)} (was {len(X)})")

y_cat = to_categorical(y_aug, num_classes)

X_train, X_test, y_train, y_test = train_test_split(
    X_aug, y_cat, test_size=0.2, random_state=42, stratify=y_aug
)

print("Train samples:", X_train.shape[0])
print("Test samples:", X_test.shape[0])

model = Sequential([
    LSTM(64, return_sequences=True, input_shape=(SEQUENCE_LENGTH, KEYPOINTS),
         kernel_regularizer=l2(0.001)),
    BatchNormalization(),
    Dropout(0.4),
    LSTM(32, kernel_regularizer=l2(0.001)),
    BatchNormalization(),
    Dropout(0.4),
    Dense(32, activation='relu', kernel_regularizer=l2(0.001)),
    Dropout(0.3),
    Dense(num_classes, activation='softmax')
])

model.compile(optimizer='adam', loss='categorical_crossentropy', metrics=['accuracy'])
model.summary()

callbacks = [
    EarlyStopping(patience=15, restore_best_weights=True, verbose=1),
    ModelCheckpoint("ksl_model_kp.h5", save_best_only=True, verbose=1),
    ReduceLROnPlateau(factor=0.5, patience=5, min_lr=1e-5, verbose=1)
]

history = model.fit(
    X_train, y_train,
    validation_data=(X_test, y_test),
    epochs=100,
    batch_size=8,
    callbacks=callbacks
)

loss, acc = model.evaluate(X_test, y_test)
print(f"\nTest Accuracy: {acc:.4f}")

y_pred = np.argmax(model.predict(X_test), axis=1)
y_true = np.argmax(y_test, axis=1)

print("\nClassification Report:")
print(classification_report(y_true, y_pred, target_names=le.classes_))

model.save("ksl_model_kp.h5")

with open("processed_data/label_encoder_kp.pkl", "wb") as f:
    pickle.dump(le, f)

print("\nDone. Model saved as ksl_model_kp.h5")