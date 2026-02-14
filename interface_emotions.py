import cv2
import threading
import time
import os
import tkinter as tk
from PIL import Image, ImageTk
from deepface import DeepFace
from gtts import gTTS

AUDIO_FILE = "emotion.mp3"

# 🇫🇷 Traduction émotions
EMOTION_FR = {
    "happy": "heureux",
    "sad": "triste",
    "angry": "en colère",
    "fear": "apeuré",
    "surprise": "surpris",
    "neutral": "neutre",
    "disgust": "dégoûté"
}
# =====================
# 🎥 Camera Handler
# =====================
class EmotionApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Vision to Emotion")
        self.root.geometry("900x700")

        # Camera
        self.cap = cv2.VideoCapture(0)
        if not self.cap.isOpened():
            raise RuntimeError("Impossible d'accéder à la caméra")

        self.current_frame = None
        self.analyzing = False

        # UI
        self.video_label = tk.Label(root)
        self.video_label.pack(pady=10)

        self.result_label = tk.Label(
            root,
            text="Clique sur le bouton pour détecter l'émotion",
            font=("Arial", 14)
        )
        self.result_label.pack(pady=10)

        self.detect_btn = tk.Button(
            root,
            text="🎭 Détecter émotion",
            font=("Arial", 14),
            command=self.start_emotion_detection
        )
        self.detect_btn.pack(pady=10)

        self.quit_btn = tk.Button(
            root,
            text="❌ Quitter",
            font=("Arial", 12),
            command=self.close
        )
        self.quit_btn.pack(pady=10)

        self.update_camera()

    # =====================
    # 🎥 Camera loop
    # =====================
    def update_camera(self):
        ret, frame = self.cap.read()
        if ret:
            self.current_frame = frame.copy()

            frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            img = Image.fromarray(frame_rgb)
            imgtk = ImageTk.PhotoImage(image=img)

            self.video_label.imgtk = imgtk
            self.video_label.configure(image=imgtk)

        self.root.after(10, self.update_camera)

    # =====================
    # 🎭 Emotion detection
    # =====================
    def start_emotion_detection(self):
        if self.analyzing:
            return

        self.analyzing = True
        self.result_label.config(text="Analyse en cours...")
        threading.Thread(target=self.detect_emotion, daemon=True).start()

    def detect_emotion(self):
        try:
            result = DeepFace.analyze(
                img_path=self.current_frame,
                actions=["age", "gender", "emotion"],
                enforce_detection=False
            )

            face = result[0] if isinstance(result, list) else result

            gender = (
                max(face["gender"], key=face["gender"].get)
                if isinstance(face["gender"], dict)
                else face["gender"]
            )

            age = face["age"]
            emotions = face["emotion"]
            emotion = max(emotions, key=emotions.get)

            #if emotion == "fear" and emotions["fear"] < 20:
            #    emotion = "neutral"
                
            if emotion == "happy": emotion = "heureux"
            if emotion == "sad": emotion ="triste",
            if emotion == "angry": emotion ="en colère",
            if emotion == "fear": emotion ="apeuré",
            if emotion == "surprise": emotion ="surpris",
            if emotion == "neutral": emotion ="neutre",
            if emotion == "disgust": emotion ="dégoûté"

            text = (
                f"{'Un homme' if gender.lower() == 'man' else 'Une femme'}, "
                f"environ {age} ans, semble {emotion}."
            )

            self.result_label.config(text=text)
            self.speak(text)

        except Exception as e:
            self.result_label.config(text=f"Erreur: {e}")

        self.analyzing = False

    # =====================
    # 🔊 Voice
    # =====================
    def speak(self, text):
        if os.path.exists(AUDIO_FILE):
            os.remove(AUDIO_FILE)

        tts = gTTS(text, lang="fr")
        tts.save(AUDIO_FILE)
        os.startfile(AUDIO_FILE)

    # =====================
    # ❌ Quit
    # =====================
    def close(self):
        self.cap.release()
        self.root.destroy()


# =====================
# 🚀 Launch
# =====================
if __name__ == "__main__":
    root = tk.Tk()
    app = EmotionApp(root)
    root.mainloop()
