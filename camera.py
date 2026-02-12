import cv2
from app.detector import SecurityDetector

class VideoCamera:
    def __init__(self):
        # 0 is the default camera (Webcam)
        # Attempt to open camera
        self.video = cv2.VideoCapture(0)
        self.detector = SecurityDetector()
        
        if not self.video.isOpened():
            print("[WARNING] Camera not found! Swapping to CLOUD/MOCK Mode.")
            self.video = None

    def __del__(self):
        if self.video:
            self.video.release()

    def get_frame(self):
        if self.video:
            success, frame = self.video.read()
            if success:
                processed_frame, detections = self.detector.detect(frame)
                ret, jpeg = cv2.imencode('.jpg', processed_frame)
                return jpeg.tobytes(), detections
        
        # Fallback for Cloud/No-Camera (Generate a black frame)
        import numpy as np
        blank_frame = np.zeros((480, 640, 3), dtype=np.uint8)
        
        # Add visual noise or text to indicate system is live but blind
        cv2.putText(blank_frame, "NO SIGNAL", (220, 200), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 2)
        cv2.putText(blank_frame, "CLOUD SERVER MODE", (200, 240), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 1)
        
        # Add timestamp
        from datetime import datetime
        cv2.putText(blank_frame, datetime.now().strftime("%H:%M:%S"), (10, 470), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 1)

        ret, jpeg = cv2.imencode('.jpg', blank_frame)
        return jpeg.tobytes(), []
