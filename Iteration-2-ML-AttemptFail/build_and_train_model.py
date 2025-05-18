import cv2
import mediapipe as mp
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import StratifiedShuffleSplit
from sklearn.metrics import classification_report
import joblib
from collections import Counter
import time


# Configuration
GESTURES = ["palm", "pinching", "fist", "swiping"]
SAMPLES_PER_GESTURE = 5

# Mediapipe setup
mp_hands = mp.solutions.hands
mp_draw = mp.solutions.drawing_utils


def draw_text(frame, text, y=30, color=(255, 255, 255), scale=0.8):
    font = cv2.FONT_HERSHEY_SIMPLEX
    thickness = 2
    (w, h), _ = cv2.getTextSize(text, font, scale, thickness)
    cv2.rectangle(frame, (10, y - 25), (10 + w, y + 10), (0, 0, 0), -1)
    cv2.putText(frame, text, (10, y), font, scale, color, thickness)


def normalize_landmarks(hand_landmarks):
    """Normalize landmarks relative to the wrist position."""
    wrist = hand_landmarks.landmark[0]
    landmarks = []
    for lm in hand_landmarks.landmark:
        landmarks.extend([
            lm.x - wrist.x,
            lm.y - wrist.y,
            lm.z - wrist.z
        ])
    return landmarks


def main():
    hands = mp_hands.Hands(static_image_mode=False, max_num_hands=1, min_detection_confidence=0.7)
    cap = cv2.VideoCapture(0)

    all_data = []
    all_labels = []

    CAPTURE_DURATION = 10  # seconds to capture frames per gesture
    FRAMES_TO_CAPTURE = 200  # approximate frames

    for gesture in GESTURES:
        captured_frames = 0
        recording = False

        while True:
            success, frame = cap.read()
            if not success:
                continue

            frame = cv2.flip(frame, 1)
            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            results = hands.process(rgb)

            key = cv2.waitKey(1) & 0xFF

            if key == ord('q'):
                print("Exiting early...")
                cap.release()
                cv2.destroyAllWindows()
                return

            # Start recording this gesture
            if key == 32 and not recording:
                print(f"▶️ Recording started for gesture '{gesture}'")
                recording = True
                captured_frames = 0

            if recording and results.multi_hand_landmarks:
                hand_landmarks = results.multi_hand_landmarks[0]
                landmarks = normalize_landmarks(hand_landmarks)
                if len(landmarks) == 63:
                    all_data.append(landmarks)
                    all_labels.append(gesture)
                    captured_frames += 1
                    print(f"[{gesture}] Captured {captured_frames}/{FRAMES_TO_CAPTURE}")

            # Draw hand landmarks
            if results.multi_hand_landmarks:
                for hand_landmarks in results.multi_hand_landmarks:
                    mp_draw.draw_landmarks(frame, hand_landmarks, mp_hands.HAND_CONNECTIONS)

            # Draw UI text
            draw_text(frame, f"Gesture: '{gesture}' | Captured: {captured_frames}/{FRAMES_TO_CAPTURE}", y=30)
            if not recording:
                draw_text(frame, "Press SPACE to start recording | Press 'Q' to quit", y=60)
            else:
                draw_text(frame, "Recording in progress...", y=60)

            cv2.imshow("Gesture Capture", frame)

            if recording and captured_frames >= FRAMES_TO_CAPTURE:
                print(f"✅ Finished capturing gesture '{gesture}'")
                break



    print("\n✅ Data capture complete for all gestures.")


    cap.release()
    cv2.destroyAllWindows()


    print("Data samples per gesture:", Counter(all_labels))


    # Train model
    print("Training model...")
    X = np.array(all_data)
    y = np.array(all_labels)


    splitter = StratifiedShuffleSplit(n_splits=1, test_size=0.4, random_state=42)
    for train_idx, test_idx in splitter.split(X, y):
        X_train, X_test = X[train_idx], X[test_idx]
        y_train, y_test = y[train_idx], y[test_idx]

    model = RandomForestClassifier(n_estimators=100, random_state=42)
    model.fit(X_train, y_train)
    y_pred = model.predict(X_test)
    print("Classification Report:")
    print(classification_report(y_test, y_pred))

    # Save model
    joblib.dump(model, "gesture_model.pkl")
    print("Model saved as gesture_model.pkl")


if __name__ == "__main__":
    main()
