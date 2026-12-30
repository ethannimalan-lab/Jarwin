"""One-time download. Never invoked during webcam operation."""
import hashlib
from urllib.request import urlopen

from config import MODEL

URL = ("https://storage.googleapis.com/mediapipe-models/hand_landmarker/"
       "hand_landmarker/float16/1/hand_landmarker.task")
SHA256 = "fbc2a30080c3c557093b5ddfc334698132eb341044ccee322ccf8bcf3607cde1"


def valid(data):
    return hashlib.sha256(data).hexdigest() == SHA256


if __name__ == "__main__":
    if not MODEL.exists() or not valid(MODEL.read_bytes()):
        with urlopen(URL, timeout=60) as response:
            data = response.read()
        if not valid(data):
            raise SystemExit("Unexpected model checksum")
        MODEL.write_bytes(data)
    print("Hand Landmarker model verified")
