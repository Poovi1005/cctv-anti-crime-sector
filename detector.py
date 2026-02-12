from ultralytics import YOLO
import cv2
import time
from app.database import log_event

class SecurityDetector:
    def __init__(self, model_path='yolov8n.pt'):
        print("Loading YOLO model...")
        self.model = YOLO(model_path)
        # Classes we care about (COCO dataset indices)
        # 0: person, 24: backpack, 26: handbag, 28: suitcase, 39: bottle, 41: cup, 42: fork, 43: knife, 67: cell phone, 76: scissors
        # Note: YOLOv8 model classes might differ slightly if custom trained, but assuming standard COCO model.
        # COCO IDs: https://github.com/ultralytics/ultralytics/blob/main/ultralytics/cfg/datasets/coco.yaml
        self.target_classes = [0, 24, 26, 28, 43, 67, 76] 
        self.threat_map = {
            'knife': 'HIGH',
            'scissors': 'MEDIUM', # Downgrade scissors for realism unless huge
            'backpack': 'MEDIUM', # Suspicious bag
            'suitcase': 'MEDIUM',
            'person': 'NONE',
            'cell phone': 'LOW',
            'bottle': 'LOW'
        }
        self.last_logged = 0

    def detect(self, frame):
        results = self.model(frame, stream=True, verbose=False)
        
        detected_objects = []
        
        for r in results:
            boxes = r.boxes
            for box in boxes:
                # Bounding Box
                x1, y1, x2, y2 = box.xyxy[0]
                x1, y1, x2, y2 = int(x1), int(y1), int(x2), int(y2)
                
                # Class and Confidence
                cls = int(box.cls[0])
                conf = float(box.conf[0])
                
                if cls not in self.target_classes and conf < 0.5:
                    continue
                    
                class_name = self.model.names[cls]
                threat_level = self.threat_map.get(class_name, 'LOW')
                
                # Filter out low confidence
                if conf < 0.4:
                     continue

                # Context Awareness Logic (Simple Mock)
                # In real app, 'Zone' would be determined by camera ID or polygon region
                current_zone = "Main Hallway" 
                
                if threat_level == 'HIGH':
                    color = (0, 0, 255) # Red
                elif threat_level == 'MEDIUM':
                    color = (0, 255, 255) # Yellow
                else:
                    color = (0, 255, 0) # Green

                # Draw Box
                cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)
                cv2.putText(frame, f"{class_name} {conf:.2f} [{threat_level}]", (x1, y1 - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 2)
                
                detected_objects.append({
                    'name': class_name,
                    'confidence': conf,
                    'threat': threat_level
                })
                
                # Log Threshold (Simple Debounce)
                if threat_level in ['MEDIUM', 'HIGH'] and (time.time() - self.last_logged > 2.0):
                    log_event(class_name, conf, current_zone, threat_level)
                    self.last_logged = time.time()

        return frame, detected_objects
