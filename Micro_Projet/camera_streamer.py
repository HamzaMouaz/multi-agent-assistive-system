"""
Serveur MJPEG pour streamer la caméra Windows
À lancer sur Windows (pas dans WSL)
"""
import cv2
import threading
from flask import Flask, Response
from datetime import datetime
import argparse

app = Flask(__name__)

class CameraCapture:
    def __init__(self, camera_index=0):
        self.cap = cv2.VideoCapture(camera_index)
        self.frame = None
        self.lock = threading.Lock()
        
        if not self.cap.isOpened():
            raise RuntimeError("Impossible d'ouvrir la caméra")
        
        # Configurer la caméra
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        self.cap.set(cv2.CAP_PROP_FPS, 30)
        
        # Démarrer le thread de capture
        self.thread = threading.Thread(target=self.capture_frames, daemon=True)
        self.thread.start()
    
    def capture_frames(self):
        while True:
            ret, frame = self.cap.read()
            if ret:
                with self.lock:
                    self.frame = frame
    
    def get_frame(self):
        with self.lock:
            if self.frame is None:
                return None
            ret, buffer = cv2.imencode('.jpg', self.frame)
            return buffer.tobytes()
    
    def release(self):
        self.cap.release()

camera = None

def init_camera():
    global camera
    try:
        camera = CameraCapture(0)
        print("✅ Caméra initialisée")
    except Exception as e:
        print(f"❌ Erreur caméra: {e}")
        return False
    return True

def generate_frames():
    while True:
        frame_bytes = camera.get_frame()
        if frame_bytes is None:
            continue
        yield (b'--frame\r\n'
               b'Content-Type: image/jpeg\r\n'
               b'Content-Length: ' + str(len(frame_bytes)).encode() + b'\r\n\r\n'
               + frame_bytes + b'\r\n')

@app.route('/video_feed')
def video_feed():
    """Endpoint MJPEG pour le flux vidéo"""
    return Response(generate_frames(),
                    mimetype='multipart/x-mixed-replace; boundary=frame')

@app.route('/capture')
def capture_single_frame():
    """Capturer une seule frame en base64"""
    import base64
    frame_bytes = camera.get_frame()
    if frame_bytes is None:
        return {'error': 'Pas de frame disponible'}, 500
    
    b64_frame = base64.b64encode(frame_bytes).decode('utf-8')
    return {
        'frame': b64_frame,
        'timestamp': datetime.now().isoformat()
    }

@app.route('/health')
def health():
    return {'status': 'ok', 'timestamp': datetime.now().isoformat()}

if __name__ == '__main__':
    print("🎥 Démarrage du serveur MJPEG...")
    
    if not init_camera():
        print("Impossible de démarrer sans caméra")
        exit(1)
    
    print("\n✅ Le serveur est disponible sur:")
    print("   • Flux MJPEG: http://127.0.0.1:5001/video_feed")
    print("   • Capture unique: http://127.0.0.1:5001/capture")
    print("   • Santé: http://127.0.0.1:5001/health")
    print("\nPour WSL, utilise: http://172.17.0.1:5001/video_feed\n")
    
    try:
        app.run(host='0.0.0.0', port=5001, debug=False)
    finally:
        camera.release()
