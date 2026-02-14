from ultralytics import YOLO
from IPython.display import Image, display
import cv2
import time
from collections import deque
import threading
from ollama import chat
import operator
from typing import Annotated, List, TypedDict, Union, Dict, Any
from langchain_core.messages import BaseMessage, HumanMessage, AIMessage
from langgraph.graph import StateGraph, END

from typing import Annotated, List, TypedDict, Union, Dict, Any
model = YOLO("./agents/modele_yolo11/train/weights/best.pt")
model_person = YOLO("yolov8n.pt")
import json
def iou(boxA, boxB):
    xA = max(boxA[0], boxB[0])
    yA = max(boxA[1], boxB[1])
    xB = min(boxA[2], boxB[2])
    yB = min(boxA[3], boxB[3])

    interW = max(0, xB - xA)
    interH = max(0, yB - yA)
    interArea = interW * interH

    areaA = (boxA[2] - boxA[0]) * (boxA[3] - boxA[1])
    areaB = (boxB[2] - boxB[0]) * (boxB[3] - boxB[1])

    union = areaA + areaB - interArea
    return interArea / union if union > 0 else 0
# --- Mock Tools ---
def detect_objects(cap_obj=None, max_crops: int = 200, crop_cooldown: float = 0.3,
                   target_object: str = None, max_search_time: int = 300, goal="") -> Dict[str, Any]:
    """
    Real-time object detection using YOLO on camera feed with Qwen analysis.
    Optionally searches for a specific target object with timeout.
    
    Args:
        cap_obj: OpenCV video capture object (uses global cap if None)
        max_crops: Maximum number of crops to save
        crop_cooldown: Cooldown in seconds between crops
        target_object: Optional target object to search for (string match, case-insensitive)
        max_search_time: Maximum search time in seconds if target_object is specified (default 60)
        
    Returns:
        Dictionary with detection results, descriptions, saved crops, and optionally found status
    """
    import os
    target_object = goal
    # Use global camera if not provided
    camera = cap_obj if cap_obj is not None else cap
    
    # Définir le chemin absolu du dossier packages_crops
    crops_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "packages_crops")
    
    # Vérifier que la caméra est disponible
    if camera is None or not camera.isOpened():
        print(f"\n  [Tool] ❌ Erreur: Caméra non disponible")
        return {
            "description": "Erreur: Caméra non disponible ou non initialisée",
            "detected_objects": "0 packages detected",
            "bboxes": [],
            "crops": [],
            "num_packages": 0,
            "all_detections": [],
            "found": False
        }
    
    # Create packages directory
    os.makedirs(crops_dir, exist_ok=True)
    
    print(f"\n  [Tool] 👀 Starting real-time object detection...")
    if target_object:
        print(f"  🎯 Searching for target: '{target_object}' (timeout: {max_search_time}s)")
    print("  🎥 Press 'q' to stop detection gracefully")
    print(f"  📦 Crops will be saved to {crops_dir}/")
    
    # Detection parameters
    last_crop_time = 0
    crop_history = deque(maxlen=10)
    frame_count = 0
    crop_count = 0
    all_detections = []
    all_descriptions = []
    local_stop_event = threading.Event()
    found = False
    search_start_time = time.time()
    
    def check_quit_local():
        """Local thread to check for 'q' key"""
        while not local_stop_event.is_set():
            try:
                if cv2.waitKey(1) & 0xFF == ord('q'):
                    local_stop_event.set()
                    print("  ⏹️ Stop requested by 'q' key")
            except Exception:
                pass
            time.sleep(0.01)
    
    # Start local quit check thread
    quit_thread = threading.Thread(target=check_quit_local, daemon=True)
    quit_thread.start()
    last_detections = [] 
    while True:
        # Check timeout if searching for target object
        if target_object and (time.time() - search_start_time) > max_search_time:
            print(f"  ⏱️ Search timeout ({max_search_time}s) reached for '{target_object}'")
            print(f"  📊 Debug: Traité {frame_count} frames, {crop_count} crops détectés")
            local_stop_event.set()
            break
        MAX_CAMERA_FAILS = 10   # nombre d'échecs tolérés
        camera_fails = 0
        
        ret, frame = camera.read()
        if not ret:
            print(f"  ❌ Camera disconnected (après {frame_count} frames)")
            break
        
        if local_stop_event.is_set():
            print("  ⏹️ Detection stopped")
            break
        
        frame_count += 1

        # Detection optimized (every 5 frames)
        if frame_count % 5 == 0 and crop_count < max_crops:
            try:
                # Detect persons
                #persons = model_person(frame, conf=0.5, verbose=False)[0].boxes
                #person_boxes = [list(map(int, box.xyxy[0])) for box in persons if int(box.cls[0]) == 0]
                
                # Detect packages - LOWERED CONFIDENCE FOR MORE DETECTIONS
                packages = model(frame, conf=0.3, verbose=False)[0].boxes  # ⬇️ 0.5 → 0.3
                min_area = 800  # ⬇️ 2000 → 800 (smaller objects)
                
                for box in packages:
                    x1, y1, x2, y2 = map(int, box.xyxy[0])
                    pkg_box = [x1, y1, x2, y2]
                    w, h = x2 - x1, y2 - y1
                    
                    # Filter: packages too close to persons or too small
                    #if any(iou(pkg_box, pbox) > 0.2 for pbox in person_boxes) or w * h < min_area:
                        #continue
                    
                    bbox_hash = f"{x1}_{y1}_{x2}_{y2}"
                    # Avoid duplicates
                    if bbox_hash in crop_history or (time.time() - last_crop_time) < crop_cooldown:
                        continue
                    
                    # Crop & save
                    crop = frame[y1:y2, x1:x2]
                    
                    # Si on cherche un target_object, créer un sous-dossier avec son nom
                    if target_object:
                        # Nettoyer le nom pour créer un dossier valide
                        clean_target = target_object.replace(" ", "_").replace("/", "_").lower()
                        target_crops_dir = os.path.join(crops_dir, clean_target)
                        os.makedirs(target_crops_dir, exist_ok=True)
                        crop_name = os.path.join(target_crops_dir, f"package_{crop_count}.jpg")
                    else:
                        crop_name = os.path.join(crops_dir, f"package_{crop_count}.jpg")
                    
                    cv2.imwrite(crop_name, crop)
                    
                    # Qwen analysis
                    if target_object:
                        # Prompt with target object search
                        prompt = f"""Tu vois un crop d'image d'un package/produit.

TÂCHE:
1. Donne une courte description du produit + le texte principal écrit dessus
2. Détermine si cet objet correspond ou contient: "{target_object}"

RÉPONSE (JSON STRICT):
{{
  "description": "description courte du produit",
  "found": true ou false
}}

Si ce n'est pas un package, répond:
{{"description": "non", "found": false}}"""
                    else:
                        print("kekeke")
                        # Regular prompt without target search
                        prompt = """Tu vois un crop d'image. Si c'est un package de produit, donne une courte description + le texte principal écrit dessus. 
Si ce n'est pas un package, répond juste : non."""
                    
                    try:
                        response = chat(
                            model='qwen3-vl:235b-cloud',
                            messages=[
                                {
                                    'role': 'user',
                                    'content': prompt,
                                    'images': [crop_name],
                                }
                            ],
                        )
                        qwen_raw = response.message.content
                        print(f"  🔍 Qwen raw: {qwen_raw}")
                        
                        # Parse JSON response (robust parsing for markdown code blocks)
                        qwen_description = "Unable to parse response"
                        qwen_found = False
                        
                        if target_object:
                            # Try to extract JSON from response
                            try:
                                # Remove markdown code blocks if present
                                json_text = qwen_raw
                                if "```json" in json_text:
                                    json_text = json_text.split("```json")[1].split("```")[0]
                                elif "```" in json_text:
                                    json_text = json_text.split("```")[1].split("```")[0]
                                
                                json_text = json_text.strip()
                                qwen_dict = json.loads(json_text)
                                
                                qwen_description = qwen_dict.get("description", "Unable to parse")
                                qwen_found = qwen_dict.get("found", False)
                                
                                print(f"  📦 Parsed - Description: {qwen_description}, Found: {qwen_found}")
                                
                                # Sauvegarder l'image du target_object trouvé
                                if target_object and qwen_found:
                                    clean_target = target_object.replace(" ", "_").replace("/", "_").lower()
                                    target_image_path = os.path.join(crops_dir, f"{clean_target}.jpg")
                                    cv2.imwrite(target_image_path, crop)
                                    print(f"  💾 Target object image saved to: {target_image_path}")
                                #return True
                            except json.JSONDecodeError as je:
                                print(f"  ⚠️ JSON parsing failed: {str(je)}")
                                print(f"     Attempted to parse: {json_text}")
                                qwen_description = qwen_raw
                                qwen_found = False
                        else:
                            # Non-target mode: use raw response as description
                            qwen_description = qwen_raw
                            qwen_found = False
                        
                        all_descriptions.append(qwen_description)
                        
                    except Exception as e:
                        print(f"  ⚠️ Qwen analysis failed: {str(e)}")
                        qwen_description = f"Unable to analyze: {str(e)}"
                        qwen_found = False
                    
                    # Update history and counters
                    crop_history.append(bbox_hash)
                    last_crop_time = time.time()
                    crop_count += 1
                    all_detections.append({
                        "bbox": [x1, y1, x2, y2],
                        "confidence": float(box.conf[0]),
                        "crop_path": crop_name,
                        "description": qwen_description
                    })
                    print(f"  ✅ #{crop_count}: {crop_name}")
                    
                    # Check if target object found (using Qwen's decision)
                    if target_object and qwen_found:
                        found = True
                        print(f"  🎉 TARGET FOUND: '{target_object}' detected in package {crop_count}!")
                        local_stop_event.set()
                        break
                    
                    if crop_count >= max_crops:
                        print("  🎯 MAX CROPS reached")
                        break
                
                # Real-time display with stats
                display_frame = frame.copy()
                detection=all_detections[-1]
                #for detection in all_detections:
                x1, y1, x2, y2 = detection["bbox"]
                cv2.rectangle(display_frame, (x1, y1), (x2, y2), (0, 255, 0), 2)

                # Redimensionner la frame pour l'affichage (plus léger)
                display_frame = cv2.resize(display_frame, (640, 480))

                cv2.putText(display_frame, f"Crops: {crop_count}/{max_crops}", (10, 30), 
                           cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
                if target_object:
                    elapsed = int(time.time() - search_start_time)
                    cv2.putText(display_frame, f"Search: {target_object} ({elapsed}s)", (10, 70),
                               cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 165, 0), 2)
                cv2.putText(display_frame, "'q' = STOP", (10, 110), 
                           cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)
                cv2.putText(display_frame, f"Frames: {frame_count}", (10, 150),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 0), 2)

                # Affichage désactivé en WSL (cause Segmentation fault)
                pass
                
            except Exception as e:
                print(f"  ⚠️ Detection error: {str(e)}")
        else:
            display_frame = frame.copy()
            if len(all_detections)>0:
                detection=all_detections[-1]
                #for detection in all_detections:
                x1, y1, x2, y2 = detection["bbox"]
                cv2.rectangle(display_frame, (x1, y1), (x2, y2), (0, 255, 0), 2)
            # Redimensionner la frame pour l'affichage (plus léger)
            display_frame = cv2.resize(display_frame, (640, 480))

            cv2.putText(display_frame, f"Crops: {crop_count}/{max_crops}", (10, 30), 
                        cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
            if target_object:
                elapsed = int(time.time() - search_start_time)
                cv2.putText(display_frame, f"Search: {target_object} ({elapsed}s)", (10, 70),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 165, 0), 2)
            cv2.putText(display_frame, "'q' = STOP", (10, 110), 
                        cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)
            cv2.putText(display_frame, f"Frames: {frame_count}", (10, 150),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 0), 2)

            # Affichage désactivé en WSL (cause Segmentation fault)
            pass
            
        
        # Double check for stop
        try:
            if cv2.waitKey(1) & 0xFF == ord('q') or local_stop_event.is_set():
                break
        except Exception:
            pass
        
        if crop_count >= max_crops:
            break
        
        if found:
            break
    
    # Cleanup
    try:
        cv2.destroyAllWindows()
    except Exception:
        pass
    local_stop_event.set()

    
# Generate final summary
    final_description = f"""
🎯 DETECTION SUMMARY:
- Total packages detected: {crop_count}
- Total frames processed: {frame_count}
- Crops saved to: packages_crops/
{f"- Target object '{target_object}': {'✅ FOUND' if found else '❌ NOT FOUND'}" if target_object else ""}

📋 DETAILED DESCRIPTIONS:
{chr(10).join([f"  • Package {i+1}: {desc}" for i, desc in enumerate(all_descriptions)])}
"""
    
    print(f"\n✅ Detection complete: {crop_count} packages saved")
    
    result = {
        "description": final_description,
        "detected_objects": f"{crop_count} packages detected",
        "bboxes": [d["bbox"] for d in all_detections],
        "crops": [d["crop_path"] for d in all_detections],
        "num_packages": crop_count,
        "all_detections": all_detections
    }
    
    # Add search result if target object was specified
    if target_object:
        result["found"] = found
        result["search_time"] = time.time() - search_start_time
    
    return result

def analyze_emotions(image_path: str) -> Dict[str, Any]:
    """Mock emotion detection."""
    print(f"\n  [Tool] 😊 Analyzing emotions in {image_path}...")
    return {"emotions": [{"label": "happy", "score": 0.9}]}

def move_to(location: str):
    """Mock navigation."""
    print(f"\n  [Tool] 🚶 Moving to {location}...")
    return f"Arrived at {location}"



# 🔧 CHARGER LA VIDÉO avant de tester
print("🎬 Chargement de la vidéo v6.mp4...\n")

# Fermer l'ancienne source si elle existe
try:
    if 'cap' in globals() and cap is not None and cap.isOpened():
        cap.release()
        print("✅ Ancienne source fermée")
except Exception as e:
    print(f"⚠️ Erreur lors de la fermeture: {e}")

# Ouvrir la vidéo
import cv2
import time
import os

cap = None
video_path = "../V6.mp4"

# Vérifier si le fichier existe
if os.path.exists(video_path):
    try:
        cap = cv2.VideoCapture(video_path)
        
        if cap.isOpened():
            # Obtenir les propriétés de la vidéo
            frame_width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
            frame_height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
            fps = cap.get(cv2.CAP_PROP_FPS)
            total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            
            # Test: lire une frame
            ret, frame = cap.read()
            if ret and frame is not None:
                print(f"✅ VIDÉO CHARGÉE: {video_path}")
                print(f"   ✓ Résolution: {frame_width}x{frame_height}")
                print(f"   ✓ FPS: {fps}")
                print(f"   ✓ Total frames: {total_frames}")
                print(f"   ✓ Frame reçue: {frame.shape}")
                # Réinitialiser au début
                cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
            else:
                print(f"❌ Impossible de lire la vidéo")
                cap.release()
                cap = None
        else:
            print(f"❌ Impossible d'ouvrir la vidéo")
            cap = None
    except Exception as e:
        print(f"❌ Erreur lors de l'ouverture: {str(e)}")
        cap = None
else:
    print(f"\n❌ ERREUR: Fichier '{video_path}' non trouvé!")
    print("   Vérifier:")
    print(f"   - Le fichier v6.mp4 existe dans le répertoire courant?")
    print(f"   - Le chemin complet: {os.path.abspath(video_path)}")
    cap = None

if cap is None or not cap.isOpened():
    print("❌ Impossible de charger la vidéo")
else:
    print("✅ Vidéo prête pour utilisation")



from agents.state import AgentState
def object_detection_node(state: AgentState):
    """
    Object detection node that searches for a target object with timeout.
    
    Monitors Qwen descriptions in real-time to find the target object.
    Times out after 60 seconds if object not found.
    
    Args:
        state: AgentState containing user_goal and plan
        
    Returns:
        Updated state with detection results and found status
    """
    print("\n--- OBJECT DETECTION AGENT ---")
    
    plan = state["plan"]
    idx = state["current_step"]
    user_goal = state.get("user_goal", "")
    
    # Extract target object from user goal (simple heuristic)
    # Looking for patterns like "je veux", "chercher", "trouver"
    target_object = None
    if user_goal:
        # Remove common French words to extract product name
        goal_lower = user_goal.lower()
        stop_words = ["je", "veux", "acheter", "un", "une", "des", "du", "de", "la", "le", "les"]
        words = [w.strip() for w in goal_lower.replace(",", "").replace(".", "").split() 
                 if w.strip() and w.strip() not in stop_words]
        if words:
            target_object =" ".join(words)  # Take last significant word as target
    
    print(f"  🎯 Target object: {target_object if target_object else 'None (scanning mode)'}")
    
    # Call detect_objects with target object and timeout
    results = detect_objects(
        cap_obj=cap, 
        max_crops=200,      # Augmenté de 50 à 200
        crop_cooldown=0.5,  # Réduit de 2.0 à 0.5 secondes
        target_object=target_object,
        max_search_time=300, # ⬆️ 120 → 300 secondes
        goal=goal_lower
    )
    
    # Extract detection success status
    found = results.get("found", False) if target_object else None
    search_time = results.get("search_time", 0) if target_object else None
    
    # Build detailed message
    if target_object:
        if found:
            success_msg = f"✅ TARGET FOUND: '{target_object}' detected after {search_time:.1f}s"
        else:
            success_msg = f"❌ TARGET NOT FOUND: '{target_object}' not detected after {search_time:.1f}s"
    else:
        success_msg = "🔍 Scanning complete (no specific target)"
    
    print(f"  {success_msg}")
    
    if(found== False):
        print("Objet non trouvé, est ce que je te cherche une personne pour vous aidez?")
        return {
            "current_step": len(plan) + 1, 
            "perception_data": results,
            "detection_success": found,
            "detection_target": target_object,
            "messages": [AIMessage(content=f"{success_msg}\n\n{results['description']}")]
    }
    else:
        return {
            "current_step": idx + 1, 
            "perception_data": results,
            "detection_success": found,
            "detection_target": target_object,
            "messages": [AIMessage(content=f"{success_msg}\n\n{results['description']}")]
        }
    

# object_detection_node(state = {
#     "user_goal": "Trouver du daily gha gel hydoalcolique ",
#     #"messages": [HumanMessage(content="Trouver du daily liquide vaisselle")],
#     "plan": ["detect_objects"],
#     "current_step": 0,
#     "perception_data": {},
#     "finished": False,
#     "interrupt_signal": False,
#     "next_agent": " "
# })