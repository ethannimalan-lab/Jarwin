"""Only the most recent decoded frame is available to the consumer."""
from threading import Event, Thread
from queue import Queue, Empty
from time import perf_counter

import cv2


class Camera:
    def __init__(self, settings):
        self.cfg = settings
        self.frames = Queue(maxsize=1)
        self.stop = Event()
        self.thread = Thread(target=self.capture, daemon=True)

    def publish(self, data):
        try:
            self.frames.get_nowait()
        except Empty:
            pass
        self.frames.put_nowait(data)

    def capture(self):
        c = self.cfg
        try:
            for backend in (cv2.CAP_DSHOW, cv2.CAP_MSMF):
                cap = cv2.VideoCapture(c.camera, backend)
                try:
                    if not cap.isOpened():
                        continue
                    cap.set(cv2.CAP_PROP_FRAME_WIDTH, c.width)
                    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, c.height)
                    cap.set(cv2.CAP_PROP_FPS, c.fps)
                    started = False
                    while not self.stop.is_set():
                        ok, frame = cap.read()
                        if not ok:
                            if started:
                                raise RuntimeError("Camera disconnected")
                            break
                        self.publish((perf_counter(), frame))
                        started = True
                    if self.stop.is_set():
                        return
                finally:
                    cap.release()
            raise RuntimeError(f"Cannot read camera {c.camera}. Check privacy settings or change camera in config.toml.")
        except Exception as error:
            self.publish(error)

    def read(self):
        try:
            result = self.frames.get(timeout=0.02)
        except Empty:
            return None
        if isinstance(result, Exception):
            raise result
        return result

    def __enter__(self):
        self.thread.start()
        return self

    def __exit__(self, *args):
        self.stop.set()
        self.thread.join(timeout=2)
