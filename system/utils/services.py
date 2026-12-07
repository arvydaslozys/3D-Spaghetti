import cv2
import requests

API_URL_RFDETR = "http://localhost:8000/detect/rfdetr"
API_URL_YOL26 = "http://localhost:8001/detect/yolo26"
INFERENCE_TIMEOUT = (2, 30)


def send_image_rfdetr(frame):
    return _send_image(API_URL_RFDETR, frame)


def send_image_yolo26(frame):
    return _send_image(API_URL_YOL26, frame)


def _send_image(url, frame):
    if frame is None:
        print("frame is none")
        return None, []

    success, img_encoded = cv2.imencode(".jpg", frame)
    if not success:
        return None, []

    try:
        response = requests.post(
            url,
            files={"file": ("frame.jpg", img_encoded.tobytes(), "image/jpeg")},
            timeout=INFERENCE_TIMEOUT,
        )

        if response.status_code != 200:
            return None, []

        data = response.json()
        return data.get("count"), data.get("boxes", [])

    except requests.exceptions.RequestException:
        return None, []


