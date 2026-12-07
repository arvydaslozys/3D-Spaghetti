import cv2
from typing import Optional
import json
from pathlib import Path
from settings import settings

def draw_boxes_rfdetr(frame, boxes):
    h, w = frame.shape[:2]

    for box in boxes:
        y1, x1, y2, x2 = map(int, box)

        x1_flipped = w - x2
        x2_flipped = w - x1

        cv2.rectangle(
            frame,
            (x1_flipped, y1),
            (x2_flipped, y2),
            (0, 0, 255),
            2
        )

    return frame

def draw_boxes_yolo26(frame, boxes):
    for box in boxes:
        x1, y1, x2, y2 = map(int, box)

        color = (0, 0, 255)

        cv2.rectangle(
            frame,
            (x1, y1),
            (x2, y2),
            color,
            2
        )

    return frame


def calculate_score(score: int,detection_count_1: Optional[int], detection_count_2: Optional[int]) -> int:
    if score is None:
        score = 0
    if detection_count_1 is None and detection_count_2 is None:
        print("Both models are returning None!")
        return score

    for count in (detection_count_1, detection_count_2):
        if count is None:
            continue

        if count < 5:
            score -= 10
        else:
            score += count

    return max(0, score)

def check_email_configuration():
    if settings.action_when_failure_detected == settings.FailureAction.SEND_COMMAND_IMMEDIATELY and settings.notification_type == settings.NotificationType.EMAIL:
        return True
    else:
        config_path = Path(__file__).resolve().parent.parent / "configurations" / "email_config.json"
        with open(config_path) as f:
            data = json.load(f)

        TO_EMAILS = [entry["email"] for entry in data["receiving_emails"]]
        sender = data["sender_email"][0]
        EMAIL_ADDRESS = sender["email_address"]
        EMAIL_PASSWORD = sender["email_password"]
        SMTP_SERVER = sender["smtp"]
        IMAP_SERVER = sender["imap"]

        if len(TO_EMAILS[0]) == 0:
            raise ValueError("Missing receiving emails")
        if len(EMAIL_PASSWORD) == 0:
            raise ValueError("Missing email password")
        if len(EMAIL_ADDRESS) == 0:
            raise ValueError("Missing sender email")
        if len(SMTP_SERVER) == 0 or len(IMAP_SERVER) == 0:
            raise ValueError("Invalid SMTP or IMAP configuration")
