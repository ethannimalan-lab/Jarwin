import cv2
import mediapipe as mp
import numpy as np
from mediapipe.tasks.python import vision

from config import MODEL


class Tracker:
    def __init__(self, cfg):
        options = vision.HandLandmarkerOptions(
            base_options=mp.tasks.BaseOptions(model_asset_buffer=MODEL.read_bytes()),
            running_mode=vision.RunningMode.VIDEO, num_hands=2,
            min_hand_detection_confidence=cfg.detection,
            min_hand_presence_confidence=cfg.presence,
            min_tracking_confidence=cfg.tracking,
        )
        self.model = vision.HandLandmarker.create_from_options(options)
        self.timestamp = -1

    def detect(self, frame, captured):
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
        self.timestamp = max(self.timestamp + 1, int(captured * 1000))
        result = self.model.detect_for_video(image, self.timestamp)
        h, w = frame.shape[:2]
        return [np.array([(p.x*w, p.y*h) for p in hand])
                for hand in result.hand_landmarks]

    def close(self):
        self.model.close()
