import cv2
import os
import time
from deepface import DeepFace
from gtts import gTTS
from agents.state import AgentState
import threading
import requests
from io import BytesIO
from PIL import Image
import numpy as np
AUDIO_FILE = "emotion_description.mp3"
VOICE_INTERVAL = 10  # sécurité anti-spam audio
local_stop_event = threading.Event()

def emotion_agent(state):
    print("\n--- 🧠 EMOTION AGENT ---")
    idx = state["current_step"]
    # 🔐 Anti-boucle globale (LangGraph)
    if state.get("emotion_checked", False):
        print("✅ Emotion déjà analysée, skip.")
        return {}

    last_voice_time = state.get("last_emotion_voice_time", 0)
    now = time.time()

    if now - last_voice_time < VOICE_INTERVAL:
        print("⏱️ Délai vocal non écoulé, skip.")
        return {}

    # Essayer de capturer depuis le serveur MJPEG sur Windows
    camera_url = "http://172.17.0.1:5001/capture"  # IP par défaut WSL vers Windows
    
    try:
        response = requests.get(camera_url, timeout=5)
        if response.status_code == 200:
            data = response.json()
            # Décoder la frame en base64
            import base64
            frame_data = base64.b64decode(data['frame'])
            frame_array = np.frombuffer(frame_data, dtype=np.uint8)
            frame = cv2.imdecode(frame_array, cv2.IMREAD_COLOR)
            ret = True
            print("✅ Frame capturée depuis le serveur MJPEG")
        else:
            print("⚠️ Serveur MJPEG indisponible, fallback caméra locale")
            cap = cv2.VideoCapture(0)
            if not cap.isOpened():
                return {
                    "emotion_context": "camera_unavailable",
                    "emotion_checked": True
                }
            ret, frame = cap.read()
            cap.release()
    except Exception as e:
        print(f"⚠️ Erreur connexion serveur: {e}, fallback caméra locale")
        cap = cv2.VideoCapture(0)
        if not cap.isOpened():
            return {
                "emotion_context": "camera_unavailable",
                "emotion_checked": True
            }
        ret, frame = cap.read()
        cap.release()

    # Toujours fermer la caméra immédiatement après capture
    cv2.destroyAllWindows()
    local_stop_event.set()
    time.sleep(0.5)

    if not ret:
        return {
            "emotion_context": "no_frame",
            "emotion_checked": True
        }

    try:
        result = DeepFace.analyze(
            img_path=frame,
            actions=["age", "gender", "emotion"],
            enforce_detection=False
        )

        faces = result if isinstance(result, list) else [result]
        descriptions = []
        summaries = []

        for face in faces:
            gender = (
                max(face["gender"], key=face["gender"].get)
                if isinstance(face["gender"], dict)
                else face["gender"]
            )

            age = face["age"]
            emotions = face["emotion"]
            emotion = max(emotions, key=emotions.get)

            if emotion == "fear" and emotions["fear"] < 40:
                emotion = "neutral"

            text = (
                f"{'Un homme' if gender.lower() == 'man' else 'Une femme'}, "
                f"environ {age} ans, "
                f"semble {emotion}."
            )

            descriptions.append(text)
            summaries.append({
                "gender": gender,
                "age": age,
                "emotion": emotion
            })

        if descriptions:
            final_text = " ".join(descriptions)
            print("🗣️ Description :", final_text)

            # 🔊 TTS
            if os.path.exists(AUDIO_FILE):
                os.remove(AUDIO_FILE)

            tts = gTTS(final_text, lang="fr")
            tts.save(AUDIO_FILE)
            os.startfile(AUDIO_FILE)

        return {
            "emotion_context": summaries,
            "emotion_description": final_text,
            "emotion_checked": True,
            "last_emotion_voice_time": now,
            "current_step": idx + 1
        }

    except Exception as e:
        print("⚠️ Emotion error:", e)
        return {
            "emotion_context": "analysis_error",
            "emotion_checked": True,
            
        }


#emotion_agent(state = {
#    "user_goal": input("🗣️ Que voulez-vous faire ? "),
#    "plan": [],
#    "current_step": 0,
#    "event": None,
#    "emotion_checked": False,
#    "reasoner": None,
#    "finished": False,
#    "awaiting_user_input": False
#})