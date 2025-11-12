import cv2
import mediapipe as mp
import requests
import threading

from flask import Flask, render_template, request

# ======================
# ESP8266 Configuration
# ======================
ESP_IP = "http://10.201.126.56"   # Replace with your ESP IP
LED_URL = f"{ESP_IP}/led"

# ======================
# Flask App
# ======================
app = Flask(__name__)

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/led')
def led_control():
    led_id = request.args.get('id')
    state = request.args.get('state')
    try:
        requests.get(LED_URL, params={'id': led_id, 'state': state}, timeout=0.3)
        return f"LED {led_id} turned {state}"
    except:
        return "ESP unreachable"

def run_flask():
    app.run(host="0.0.0.0", port=5000, debug=False, use_reloader=False)

# ======================
# MediaPipe Hand Setup
# ======================
mp_hands = mp.solutions.hands
mp_draw = mp.solutions.drawing_utils
hands = mp_hands.Hands(max_num_hands=1, min_detection_confidence=0.7, min_tracking_confidence=0.7)

prev_states = [0, 0, 0, 0, 0]

def send_command(led_id, state):
    try:
        requests.get(LED_URL, params={"id": led_id, "state": state}, timeout=0.3)
    except:
        pass

# ======================
# Gesture Detection Loop
# ======================
def gesture_loop():
    global prev_states
    cap = cv2.VideoCapture(0)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
    cap.set(cv2.CAP_PROP_FPS, 30)

    while True:
        success, img = cap.read()
        if not success:
            break

        img = cv2.flip(img, 1)  # mirror view for natural movement
        img_rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
        results = hands.process(img_rgb)

        finger_states = [0, 0, 0, 0, 0]  # Thumb, Index, Middle, Ring, Pinky

        if results.multi_hand_landmarks:
            for handLms in results.multi_hand_landmarks:
                mp_draw.draw_landmarks(img, handLms, mp_hands.HAND_CONNECTIONS)
                lmList = []
                for id, lm in enumerate(handLms.landmark):
                    h, w, c = img.shape
                    lmList.append((int(lm.x * w), int(lm.y * h)))

                # Detect each finger open/closed
                # Thumb → compare x positions (for right-hand mirrored view)
                if lmList[4][0] > lmList[3][0]:
                    finger_states[0] = 1  # thumb open

                # Other fingers → compare y positions
                tips = [8, 12, 16, 20]
                for i, tip in enumerate(tips):
                    if lmList[tip][1] < lmList[tip - 2][1]:
                        finger_states[i + 1] = 1  # finger open

        # Show finger status on screen
        for i, state in enumerate(finger_states):
            cv2.putText(img, f'{["Thumb", "Index", "Middle", "Ring", "Pinky"][i]}: {"Up" if state else "Down"}',
                        (10, 50 + i * 30), cv2.FONT_HERSHEY_SIMPLEX, 0.8,
                        (0, 255, 0) if state else (0, 0, 255), 2)

        # Send LED updates only when state changes
        for i in range(5):
            if finger_states[i] != prev_states[i]:
                send_command(i, "on" if finger_states[i] else "off")
                prev_states[i] = finger_states[i]

        cv2.imshow("Mirror Gesture Control (Thumb→LED0 ... Pinky→LED4)", img)

        if cv2.waitKey(1) & 0xFF == 27:  # ESC key to exit
            break

    cap.release()
    cv2.destroyAllWindows()

# ======================
# Run Flask + Gesture Together
# ======================
if __name__ == "__main__":
    threading.Thread(target=run_flask, daemon=True).start()
    gesture_loop()
