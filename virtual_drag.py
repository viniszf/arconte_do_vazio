import cv2
import mediapipe as mp
import math

# Initialize MediaPipe Hands and OpenCV
mp_hands = mp.solutions.hands
hands = mp_hands.Hands(min_detection_confidence=0.8, min_tracking_confidence=0.5)
mp_draw = mp.solutions.drawing_utils

# Start webcam capture
cap = cv2.VideoCapture(0)
cap.set(3, 1280) # Set width
cap.set(4, 720)  # Set height

# Create a draggable rectangle object
# [x_pos, y_pos, width, height]
rect_pos = [200, 200, 150, 150] 
# A flag to check if we are currently dragging the rectangle
is_dragging = False

while True:
    # Read a frame from the webcam
    success, img = cap.read()
    if not success:
        break
    
    # Flip the image horizontally for a mirror-like effect
    img = cv2.flip(img, 1)
    
    # Convert the image to RGB
    img_rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
    
    # Process the image to find hand landmarks
    results = hands.process(img_rgb)
    
    # Default color for the rectangle
    rect_color = (255, 0, 0) # Blue

    if results.multi_hand_landmarks:
        # We only focus on the first hand detected
        hand_landmarks = results.multi_hand_landmarks[0]
        
        # Get coordinates for index finger tip (landmark 8) and thumb tip (landmark 4)
        # The coordinates are normalized, so we multiply by window dimensions
        h, w, _ = img.shape
        index_finger_tip = hand_landmarks.landmark[mp_hands.HandLandmark.INDEX_FINGER_TIP]
        thumb_tip = hand_landmarks.landmark[mp_hands.HandLandmark.THUMB_TIP]
        
        ix, iy = int(index_finger_tip.x * w), int(index_finger_tip.y * h)
        tx, ty = int(thumb_tip.x * w), int(thumb_tip.y * h)
        
        # Calculate the distance between index finger and thumb
        distance = math.hypot(ix - tx, iy - ty)
        
        # Get the rectangle's boundaries
        rx, ry, rw, rh = rect_pos
        
        # --- The Core Drag-and-Drop Logic ---
        # 1. Check if the index finger is over the rectangle
        if rx < ix < rx + rw and ry < iy < ry + rh:
            # 2. If finger is over and pinch gesture is made (small distance)
            if distance < 50:
                is_dragging = True
                rect_color = (0, 255, 0) # Green when dragging

        # 3. If not pinching, stop dragging
        if distance > 60:
            is_dragging = False

        # 4. If dragging, update the rectangle's position
        if is_dragging:
            # Update position to center the rectangle on the index finger
            rect_pos[0] = ix - rw // 2
            rect_pos[1] = iy - rh // 2
            
        # Draw circles and line for visual feedback
        cv2.circle(img, (ix, iy), 15, (255, 0, 255), cv2.FILLED) # Pink circle on index
        cv2.circle(img, (tx, ty), 15, (255, 0, 255), cv2.FILLED) # Pink circle on thumb
        cv2.line(img, (ix, iy), (tx, ty), (255, 0, 255), 3)

    # Draw the draggable rectangle on the main image
    rx, ry, rw, rh = rect_pos
    cv2.rectangle(img, (rx, ry), (rx + rw, ry + rh), rect_color, cv2.FILLED)
    
    # Display the final image
    cv2.imshow("Virtual Drag and Drop - Press 'q' to quit", img)
    
    # Break the loop if 'q' is pressed
    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

# Release resources
cap.release()
cv2.destroyAllWindows()