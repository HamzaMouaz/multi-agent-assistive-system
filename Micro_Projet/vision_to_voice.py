#import cv2
#import time
#import os
#from deepface import DeepFace
#from gtts import gTTS
#
## ⏱️ Intervalle entre analyses (secondes)
#ANALYZE_EVERY = 30
#
## 🎥 Ouvrir la caméra
#cap = cv2.VideoCapture(0)
#
#if not cap.isOpened():
#    raise RuntimeError("Impossible d'accéder à la caméra")
#
#last_analysis_time = 0
#
#print("📷 Caméra démarrée (appuie sur 'q' pour quitter)")
#
#while True:
#    ret, frame = cap.read()
#    if not ret:
#        break
#
#    current_time = time.time()
#
#    # 🔍 Analyse toutes les X secondes
#    if current_time - last_analysis_time >= ANALYZE_EVERY:
#        last_analysis_time = current_time
#
#        try:
#            result = DeepFace.analyze(
#                img_path=frame,
#                actions=["age", "gender", "emotion"],
#                enforce_detection=False
#            )
#
#            faces = result if isinstance(result, list) else [result]
#            descriptions = []
#
#            for face in faces:
#                # Genre
#                if isinstance(face["gender"], dict):
#                    gender = max(face["gender"], key=face["gender"].get)
#                else:
#                    gender = face["gender"]
#
#                age = face["age"]
#                emotion = face["dominant_emotion"]
#
#                desc = (
#                    f"{'Un homme' if gender.lower() == 'man' else 'Une femme'}, "
#                    f"environ {age} ans, "
#                    f"semble {emotion}."
#                )
#                descriptions.append(desc)
#
#            if descriptions:
#                final_text = " ".join(descriptions)
#                print("🗣️", final_text)
#
#                tts = gTTS(final_text, lang="fr")
#                tts.save("description.mp3")
#                os.startfile("description.mp3")
#
#        except Exception as e:
#            print("⚠️ Erreur analyse :", e)
#
#    # 👁️ Affichage caméra
#    cv2.imshow("Vision to Voice - Appuyez sur Q pour quitter", frame)
#
#    if cv2.waitKey(1) & 0xFF == ord('q'):
#        break
#
## 🧹 Nettoyage
#cap.release()
#cv2.destroyAllWindows()


#import cv2
#import time
#import os
#from deepface import DeepFace
#from gtts import gTTS
#
## ⏱️ Intervalle entre analyses (secondes)
#ANALYZE_EVERY = 20
#
#AUDIO_FILE = "description.mp3"
#
## 🎥 Ouvrir la caméra
#cap = cv2.VideoCapture(0)
#
#if not cap.isOpened():
#    raise RuntimeError("Impossible d'accéder à la caméra")
#
#last_analysis_time = time.time()
#
#print("📷 Caméra démarrée (appuie sur 'q' pour quitter)")
#
#while True:
#    ret, frame = cap.read()
#    if not ret:
#        break
#
#    current_time = time.time()
#
#    # 🔍 Analyse toutes les X secondes
#    if current_time - last_analysis_time >= ANALYZE_EVERY:
#        last_analysis_time = current_time
#
#        try:
#            result = DeepFace.analyze(
#                img_path=frame,
#                actions=["age", "gender", "emotion"],
#                enforce_detection=False
#            )
#
#            faces = result if isinstance(result, list) else [result]
#            descriptions = []
#
#            for face in faces:
#                # 🎭 Genre
#                if isinstance(face["gender"], dict):
#                    gender = max(face["gender"], key=face["gender"].get)
#                else:
#                    gender = face["gender"]
#
#                age = face["age"]
#
#                # 🎯 Emotion dominante AVEC FILTRAGE
#                emotions = face["emotion"]
#                emotion = max(emotions, key=emotions.get)
#
#                # évite le "fear" abusif
#                if emotion == "fear" and emotions["fear"] < 40:
#                    emotion = "neutral"
#
#                desc = (
#                    f"{'Un homme' if gender.lower() == 'man' else 'Une femme'}, "
#                    f"environ {age} ans, "
#                    f"semble {emotion}."
#                )
#
#                descriptions.append(desc)
#
#            if descriptions:
#                final_text = " ".join(descriptions)
#                print("🗣️", final_text)
#
#                # 🧹 supprimer ancien audio
#                if os.path.exists(AUDIO_FILE):
#                    os.remove(AUDIO_FILE)
#
#                tts = gTTS(final_text, lang="fr")
#                tts.save(AUDIO_FILE)
#
#                # ▶️ lecture
#                os.startfile(AUDIO_FILE)
#
#        except Exception as e:
#            print("⚠️ Erreur analyse :", e)
#
#    # 👁️ Affichage caméra
#    cv2.imshow("Vision to Voice - Appuyez sur Q pour quitter", frame)
#
#    if cv2.waitKey(1) & 0xFF == ord('q'):
#        break
#
## 🧹 Nettoyage
#cap.release()
#cv2.destroyAllWindows()
#


import cv2
import os
import time
from deepface import DeepFace
from gtts import gTTS

AUDIO_FILE = "description.mp3"
VOICE_INTERVAL = 10  # ⏱️ 10 secondes entre deux voix

cap = cv2.VideoCapture(0)
if not cap.isOpened():
    raise RuntimeError("Impossible d'accéder à la caméra")

face_cascade = cv2.CascadeClassifier(
    cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
)

face_present_before = False
last_voice_time = 0  # mémorise la dernière voix

print("📷 Caméra démarrée (Q pour quitter)")

while True:
    ret, frame = cap.read()
    if not ret:
        break

    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    faces = face_cascade.detectMultiScale(gray, 1.3, 5)
    # 🟩 Dessiner les cadres verts autour des visages
    for (x, y, w, h) in faces:
        cv2.rectangle(
            frame,
            (x, y),
            (x + w, y + h),
            (0, 255, 0),  # vert
            2             # épaisseur
        )

    face_present_now = len(faces) > 0
    current_time = time.time()

    # 🎯 NOUVEAU VISAGE + délai respecté
    if (
        face_present_now
        and not face_present_before
        and (current_time - last_voice_time >= VOICE_INTERVAL)
    ):
        try:
            result = DeepFace.analyze(
                img_path=frame,
                actions=["age", "gender", "emotion"],
                enforce_detection=False
            )

            faces_data = result if isinstance(result, list) else [result]
            descriptions = []

            for face in faces_data:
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

                desc = (
                    f"{'Un homme' if gender.lower() == 'man' else 'Une femme'}, "
                    f"environ {age} ans, "
                    f"semble {emotion}."
                )

                descriptions.append(desc)

            if descriptions:
                final_text = " ".join(descriptions)
                print("🗣️", final_text)

                if os.path.exists(AUDIO_FILE):
                    os.remove(AUDIO_FILE)

                tts = gTTS(final_text, lang="fr")
                tts.save(AUDIO_FILE)
                os.startfile(AUDIO_FILE)

                last_voice_time = current_time  # ⏱️ mise à jour

        except Exception as e:
            print("⚠️ Erreur analyse :", e)

    face_present_before = face_present_now

    cv2.imshow("Vision to Voice", frame)
    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()
