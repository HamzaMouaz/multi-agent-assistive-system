from flask import Flask, render_template, request, jsonify, Response
import os
from pathlib import Path
import cv2
import base64
import json
import sys
from io import StringIO
from graph import app as graph_app
import threading
from gtts import gTTS
import tempfile

app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = 50 * 1024 * 1024  # 50MB max

# Variables globales pour le streaming vidéo
video_cap = None
video_lock = threading.Lock()
current_frame = None

class LogCapture:
    """Capture les prints pour les afficher en temps réel"""
    def __init__(self):
        self.logs = []
        self.old_stdout = sys.stdout
    
    def write(self, text):
        if text and text.strip():
            self.logs.append(text.strip())
        self.old_stdout.write(text)
        self.old_stdout.flush()
    
    def flush(self):
        self.old_stdout.flush()

def image_to_base64(image_path):
    """Convertir une image en base64 pour l'affichage web"""
    try:
        with open(image_path, 'rb') as img_file:
            return base64.b64encode(img_file.read()).decode('utf-8')
    except:
        return None

def init_video_stream():
    """Initialiser le streaming vidéo"""
    global video_cap, current_frame
    try:
        video_path = Path(__file__).parent.parent / "V6.mp4"
        if not video_path.exists():
            video_path = "../V6.mp4"
        
        video_cap = cv2.VideoCapture(str(video_path))
        if not video_cap.isOpened():
            print("❌ Impossible d'ouvrir la vidéo")
            return False
        
        print("✅ Vidéo chargée pour streaming")
        return True
    except Exception as e:
        print(f"❌ Erreur vidéo: {e}")
        return False

def video_stream_thread():
    """Thread pour lire la vidéo en continu"""
    global video_cap, current_frame, video_lock
    
    if not video_cap or not video_cap.isOpened():
        return
    
    while True:
        ret, frame = video_cap.read()
        if not ret:
            # Redémarrer depuis le début
            video_cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
            continue
        
        with video_lock:
            current_frame = frame

def generate_mjpeg():
    """Générateur MJPEG pour le streaming"""
    global current_frame, video_lock
    
    while True:
        with video_lock:
            if current_frame is None:
                continue
            
            ret, buffer = cv2.imencode('.jpg', current_frame)
            frame_bytes = buffer.tobytes()
        
        yield (b'--frame\r\n'
               b'Content-Type: image/jpeg\r\n'
               b'Content-Length: ' + str(len(frame_bytes)).encode() + b'\r\n\r\n'
               + frame_bytes + b'\r\n')

def generate_voice_message(found):
    """Générer un message vocal avec gTTS"""
    try:
        if found:
            message = "Bravo! Le produit a été détecté avec succès."
        else:
            message = "Désolé, le produit n'a pas été trouvé."
        
        # Générer le fichier audio
        tts = gTTS(text=message, lang='fr', slow=False)
        
        # Sauvegarder dans un dossier temporaire
        audio_dir = Path(__file__).parent / "static" / "audio"
        audio_dir.mkdir(parents=True, exist_ok=True)
        
        audio_file = audio_dir / "result.mp3"
        tts.save(str(audio_file))
        
        return f"/static/audio/result.mp3"
    except Exception as e:
        print(f"⚠️ Erreur génération voix: {e}")
        return None

def generate_welcome_message():
    """Générer le message de bienvenue vocal"""
    try:
        message = """Bienvenue dans votre assistance pour faire vos courses.
Veuillez me dire le premier produit que vous souhaitez acheter.
Une fois terminé, je vous demanderai le produit suivant."""
        
        # Générer le fichier audio
        tts = gTTS(text=message, lang='fr', slow=False)
        
        # Sauvegarder dans un dossier temporaire
        audio_dir = Path(__file__).parent / "static" / "audio"
        audio_dir.mkdir(parents=True, exist_ok=True)
        
        audio_file = audio_dir / "welcome.mp3"
        tts.save(str(audio_file))
        
        print(f"✅ Message de bienvenue généré: {audio_file}")
        return f"/static/audio/welcome.mp3"
    except Exception as e:
        print(f"❌ Erreur génération message bienvenue: {e}")
        return None

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/welcome', methods=['GET'])
def get_welcome():
    """Endpoint pour obtenir le message de bienvenue vocal"""
    import time
    # Ajouter un timestamp pour éviter le cache navigateur
    voice_url = generate_welcome_message()
    if voice_url:
        return jsonify({'voice_url': f"{voice_url}?t={int(time.time())}"})
    return jsonify({'voice_url': None})

@app.route('/video_stream')
def video_stream():
    """Endpoint MJPEG pour le streaming vidéo"""
    return Response(generate_mjpeg(),
                    mimetype='multipart/x-mixed-replace; boundary=frame')

@app.route('/api/search', methods=['POST'])
def search():
    """API pour lancer le workflow complet"""
    global execution_logs
    execution_logs = []
    
    data = request.json
    product = data.get('product', '').strip()
    
    if not product:
        return jsonify({'error': 'Veuillez entrer un produit'}), 400
    
    try:
        # Capturer les logs
        log_capture = LogCapture()
        old_stdout = sys.stdout
        old_input = __builtins__.input if isinstance(__builtins__, dict) else __builtins__.input
        
        sys.stdout = log_capture
        
        # Remplacer input par une fonction qui retourne "non" (pas de nouveau produit)
        def mock_input(prompt=""):
            if prompt:
                log_capture.write(prompt)
            return "non"  # Toujours répondre "non" pour terminer le workflow
        
        if isinstance(__builtins__, dict):
            __builtins__['input'] = mock_input
        else:
            __builtins__.input = mock_input
        
        # Créer l'état initial
        state = {
            "user_goal": product,
            "plan": [],
            "current_step": 0,
            "event": None,
            "emotion_checked": False,
            "reasoner": None,
            "finished": False,
            "awaiting_user_input": False
        }
        
        # Exécuter le workflow complet
        try:
            result = graph_app.invoke(state)
            state.update(result)
        finally:
            # Restaurer stdout et input TOUJOURS (même en cas d'erreur)
            sys.stdout = old_stdout
            sys.stderr = sys.__stderr__
            if isinstance(__builtins__, dict):
                __builtins__['input'] = old_input
            else:
                __builtins__.input = old_input
        
        execution_logs = log_capture.logs
        
        # Préparer la réponse
        crops_dir = Path(__file__).parent / "packages_crops"
        clean_name = product.replace(" ", "_").replace("/", "_").lower()
        image_path = crops_dir / f"{clean_name}.jpg"
        found = image_path.exists()
        
        # Générer le message vocal
        voice_url = generate_voice_message(found)
        
        response_data = {
            'found': found,
            'product': product,
            'logs': log_capture.logs,
            'voice_url': voice_url,  # Ajouter l'URL du fichier audio
            'state': {
                'plan': state.get('plan', []),
                'current_step': state.get('current_step', 0),
                'emotion_checked': state.get('emotion_checked', False)
            }
        }
        
        # Chercher les résultats de détection
        perception_data = state.get('perception_data', {})
        if perception_data:
            response_data['detection'] = {
                'found': perception_data.get('found', False),
                'num_packages': perception_data.get('num_packages', 0),
                'search_time': perception_data.get('search_time', 0)
            }
        
        # Charger l'image du produit si trouvé
        if image_path.exists():
            response_data['main_image'] = image_to_base64(str(image_path))
        
        # Charger toutes les images du dossier produit
        target_dir = crops_dir / clean_name
        if target_dir.exists():
            images = sorted(list(target_dir.glob("*.jpg")))
            response_data['packages'] = [
                {
                    'name': img.name,
                    'data': image_to_base64(str(img))
                }
                for img in images
            ]
        
        return jsonify(response_data)
    
    except Exception as e:
        sys.stdout = old_stdout
        sys.stderr = sys.__stderr__
        return jsonify({'error': str(e), 'logs': log_capture.logs if 'log_capture' in locals() else []}), 500

if __name__ == '__main__':
    # Initialiser le streaming vidéo
    if init_video_stream():
        thread = threading.Thread(target=video_stream_thread, daemon=True)
        thread.start()
        print("🎥 Streaming vidéo démarré")
    
    app.run(debug=True, port=5000)
