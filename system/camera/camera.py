import cv2
from typing import Optional
import numpy as np
import threading


# Bufferless VideoCapture adapted from Bruno Degomme and community (CC BY-SA 4.0).
# https://stackoverflow.com/a/69141497
class VideoCapture:
    def __init__(self, name):
        self.cap = cv2.VideoCapture(
            name,
            cv2.CAP_FFMPEG,
            [
                cv2.CAP_PROP_OPEN_TIMEOUT_MSEC, 2000,
                cv2.CAP_PROP_READ_TIMEOUT_MSEC, 2000,
            ],
        )
        self.lock = threading.Lock()
        self.stop_event = threading.Event()
        self.t = threading.Thread(target=self._reader)
        self.t.daemon = True
        self.t.start()

    # grab frames as soon as they are available
    def _reader(self):
        while not self.stop_event.is_set():
            with self.lock:
                ret = self.cap.grab()
            if not ret:
                break

    # retrieve latest frame
    def read(self):
        with self.lock:
            _, frame = self.cap.retrieve()
        return frame

    def release(self):
        self.stop_event.set()
        self.t.join()
        with self.lock:
            self.cap.release()


class UsbCamera:
    def __init__(self,camera_id):
        self.camera_id = camera_id

    def get_frame(self) -> Optional[np.ndarray]:
        cap = cv2.VideoCapture(self.camera_id)

        if not cap.isOpened():
            print("Error: Could not open camera.")
            return None

        try:
            ret, frame = cap.read()
            if not ret:
                print(f"Error: Could not read frame from camera_id - {self.camera_id}")
                return None
            return frame
        finally:
            cap.release()


class KlipperMoonrakerCamera:
    def __init__(self, printer_ip):
        self.camera_url = f"http://{printer_ip}/webcam/stream"
        self.cap = None

    def get_frame(self) -> Optional[np.ndarray]:
        if self.cap is None:
            self.cap = VideoCapture(self.camera_url)

        frame = self.cap.read()
        return frame

    def close(self) -> None:
        if self.cap is not None:
            self.cap.release()
            self.cap = None
