import cv2
import mediapipe as mp
import numpy as np
import joblib

model = joblib.load("gesture_model.pkl")
mp_hands = mp.solutions.hands
mp_draw = mp.solutions.drawing_utils

# Get gesture classes from model
GESTURE_CLASSES = model.classes_

def preprocess_landmarks(hand_landmarks):
    wrist = hand_landmarks.landmark[0]
    landmarks = []
    for lm in hand_landmarks.landmark:
        landmarks.extend([lm.x - wrist.x, lm.y - wrist.y, lm.z - wrist.z])
    return np.array(landmarks).reshape(1, -1)

def draw_confidences(frame, probs, x=10, y_start=30, line_height=20):
    for i, (gesture, prob) in enumerate(zip(GESTURE_CLASSES, probs.flatten())):
        text = f"{gesture}: {prob:.2f}"
        cv2.putText(frame, text, (x, y_start + i * line_height), cv2.FONT_HERSHEY_SIMPLEX,
                    0.6, (255, 255, 255), 2, cv2.LINE_AA)

def main():
    hands = mp_hands.Hands(static_image_mode=False, max_num_hands=1, min_detection_confidence=0.7)
    cap = cv2.VideoCapture(0)

    while True:+
        success, frame = cap.read()
        if not success:
            continue

        frame = cv2.flip(frame, 1)
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = hands.process(rgb)

        if results.multi_hand_landmarks:
            hand_landmarks = results.multi_hand_landmarks[0]
            mp_draw.draw_landmarks(frame, hand_landmarks, mp_hands.HAND_CONNECTIONS)

            features = preprocess_landmarks(hand_landmarks)
            probs = model.predict_proba(features)
            predicted_gesture = GESTURE_CLASSES[np.argmax(probs)]

            # Display predicted gesture (largest prob)
            cv2.putText(frame, f"Predicted: {predicted_gesture}", (10, 20),
                        cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2, cv2.LINE_AA)
            # Display all probabilities
            draw_confidences(frame, probs, x=10, y_start=50)

        cv2.imshow("Gesture Recognition", frame)
        key = cv2.waitKey(1) & 0xFF
        if key == ord('q'):
            break

    cap.release()
    cv2.destroyAllWindows()

if __name__ == "__main__":
    main()
