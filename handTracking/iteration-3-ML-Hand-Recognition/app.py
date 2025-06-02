# pip install opencv-python numpy mediapipe pyautogui

import cv2 as cv
import numpy as np
import mediapipe as mp
from model import GestureIdentifier
import csv
import itertools

# User interface controll libs
import pyautogui

# Load keypoint classifier and labels
classifier = GestureIdentifier()
with open('model/gesture_identifier/gesture_labels.csv', encoding='utf-8-sig') as f:
    
    labels = [row[0] for row in csv.reader(f)]


# MediaPipe Hands
mp_hands = mp.solutions.hands
hands = mp_hands.Hands(max_num_hands=1, min_detection_confidence=0.7, min_tracking_confidence=0.5)
mp_drawing = mp.solutions.drawing_utils


# Convert landmarks to normalized flat list for the nerual network
def preprocess_landmarks(landmarks, image_shape):
    image_width, image_height = image_shape[1], image_shape[0]
    landmark_list = [[int(lm.x * image_width), int(lm.y * image_height)] for lm in landmarks.landmark]

    # Convert to relative coordinates
    base_x, base_y = landmark_list[0]
    relative = [[x - base_x, y - base_y] for x, y in landmark_list]

    # Flatten and normalize
    flattened = list(itertools.chain.from_iterable(relative))
    max_val = max(list(map(abs, flattened))) or 1
    normalized = [n / max_val for n in flattened]

    return normalized


def draw_gesture_info(image, hand_landmarks, image_shape, gesture_name):
    image_width, image_height = image_shape[1], image_shape[0]
    xs = [int(lm.x * image_width) for lm in hand_landmarks.landmark]
    ys = [int(lm.y * image_height) for lm in hand_landmarks.landmark]
    x_min, x_max = min(xs), max(xs)
    y_min, y_max = min(ys), max(ys)

    # Draw bounding box
    cv.rectangle(image, (x_min, y_min), (x_max, y_max), (0, 255, 0), 2)

    # Draw text above bounding box
    text_pos = (x_min, y_min - 10 if y_min - 10 > 10 else y_min + 20)
    cv.putText(image, gesture_name, text_pos, cv.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)

    # Return centre of bounding box for dynamic gesture processing
    centre_x = (x_min + x_max) // 2
    centre_y = (y_min + y_max) // 2
    return (centre_x, centre_y)


def draw_gesture_confidences(image, labels, confidence_values, top_left=(10, 30), line_height=25):
    sorted_items = sorted(zip(labels, confidence_values), key=lambda x: x[1], reverse=True)
    for i, (label, confidence) in enumerate(sorted_items):
        text = f"{label}: {confidence:.2f}"
        position = (top_left[0], top_left[1] + i * line_height)
        cv.putText(image, text, position, cv.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)

# Helper for pinch gap calculations
def getPinchGap(thumb_tip, index_tip, image_shape):
    image_width, image_height = image_shape[1], image_shape[0]
    x1, y1 = int(thumb_tip.x * image_width), int(thumb_tip.y * image_height)
    x2, y2 = int(index_tip.x * image_width), int(index_tip.y * image_height)
    return np.linalg.norm(np.array([x2 - x1, y2 - y1]))



# Start camera
cap = cv.VideoCapture(0)

prev_fist_y = None
prev_fist_x = None
prev_pinch_gap = None
yScrollFactor = 0.1
xScrollFactor = 0.1


# Main loop
while True:
    ret, frame = cap.read()
    if not ret:
        break

    frame = cv.flip(frame, 1)
    debug_image = frame.copy()
    image_rgb = cv.cvtColor(frame, cv.COLOR_BGR2RGB)
    results = hands.process(image_rgb)

    if results.multi_hand_landmarks:
        for hand_landmarks in results.multi_hand_landmarks:
            preprocessed = preprocess_landmarks(hand_landmarks, frame.shape)
            confidence = classifier.predict_confidence(preprocessed)
            gesture_id = classifier(preprocessed)
            gesture_name = labels[gesture_id]

            # Display box, landmarks and gesture text, get gesture coords for dynamic gesture processing
            mp_drawing.draw_landmarks(debug_image, hand_landmarks, mp_hands.HAND_CONNECTIONS)
            coordinates = draw_gesture_info(debug_image, hand_landmarks, frame.shape, gesture_name)
            draw_gesture_confidences(debug_image, labels, confidence)


            # Case catch for gestures and movement

            # Close 'ed fist for scrolling
            if gesture_name == "Fist":
                if prev_fist_y is not None:
                    delta_y = coordinates[1] - prev_fist_y

                    if delta_y < -10:  # Moved up
                        pyautogui.scroll(delta_y * yScrollFactor)
                        print("Fist moved up — now scrolling down")

                    elif delta_y > 10:  # Moved down
                        pyautogui.scroll(delta_y * yScrollFactor)
                        print("Fist moved down — now scrolling up")
                
                if prev_fist_x is not None:
                    delta_x = coordinates[0] - prev_fist_x

                    if delta_x < -10:  # Moved left
                        pyautogui.hscroll(delta_x * xScrollFactor)
                        print("Fist moved left — now scrolling left")

                    elif delta_x > 10:  # Moved right
                        pyautogui.hscroll(delta_x * xScrollFactor)
                        print("Fist moved right — now scrolling right")

                prev_fist_y = coordinates[1]  # Update for next frame (y)
                prev_fist_x = coordinates[0]  # Update for next frame (x)
            else:
                prev_fist_y = None  # Reset when no fist
                prev_fist_x = None


            # Pinch catch for zooming
            if gesture_name == "Pinch":

                thumb_tip = hand_landmarks.landmark[4]
                index_tip = hand_landmarks.landmark[8]
                pinch_gap = getPinchGap(thumb_tip, index_tip, frame.shape)
                print(pinch_gap)

                if prev_pinch_gap is not None:
                    delta = pinch_gap - prev_pinch_gap

                    if delta < -50:  # Pinch (fingers moved together)
                        pyautogui.hotkey('command', '-')
                        print("Pinched, zooming out")

                    elif delta > 50:  # Reverse Pinch (fingers moved appart)
                        pyautogui.hotkey('command', '+')
                        print("Pinched, zooming in")

                    

                    
                prev_pinch_gap = pinch_gap
            else:
                prev_pinch_gap = None  # Reset when not pinching




    cv.imshow('Gesture Recognition', debug_image)
    if cv.waitKey(1) == 27:  # ESC to quit
        break

cap.release()
cv.destroyAllWindows()
