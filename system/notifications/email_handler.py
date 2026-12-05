import json
import os
import re
import secrets
import tempfile
import time
from datetime import timezone
from pathlib import Path

import cv2
import yagmail
from imap_tools import AND, MailBox



class PrinterAlertEmailHandler:
    def __init__(self):
        self.success = None

        self.random_id = None
        self.timestamp = None

        config_path = Path(__file__).resolve().parent.parent / "configurations" / "email_config.json"
        with open(config_path) as f:
            data = json.load(f)

        self.TO_EMAILS = [entry["email"] for entry in data["receiving_emails"]]

        sender = data["sender_email"][0]
        self.EMAIL_ADDRESS = sender["email_address"]
        self.EMAIL_PASSWORD = sender["email_password"]
        self.SMTP_SERVER = sender["smtp"]
        self.IMAP_SERVER = sender["imap"]

        # yagmail opens the SMTP connection lazily on the first send
        self.yag = yagmail.SMTP(self.EMAIL_ADDRESS, self.EMAIL_PASSWORD,
                                host=self.SMTP_SERVER, port=465)


    def send_email(self, to, subject, body, attachment_path=None):
        try:
            self.yag.send(to=to, subject=subject, contents=body,
                          attachments=[attachment_path] if attachment_path else None)
            return True
        except Exception as e:
            print(f"Error sending email: {e}")
            return False



    def send_alert(self, image, printer_name: str, TEST: bool = False) -> bool:
        self.random_id = None
        self.timestamp = None
        self.results = []
        alert_id = self.random_8_digit_id()
        subject = f'Print anomaly detected. ID={alert_id}'
        body = (
            f'If you want to confirm the command to printer - „{printer_name}“, '
            'reply to this email without changing the subject.'
        )
        if TEST:
            subject = f'SDS test email. ID={alert_id}'
            body = 'Reply to this email without changing the subject to complete the SDS email test.'

        # yagmail attaches files by path, so encode the frame once and reuse it
        attachment_path = None if TEST else self._frame_to_temp_jpg(image)
        try:            
            #looping through all TO_EMAILS sending emails. the result is stored in "results". one successful email is required
            #to consider that send_alert was a success
            for recipient in self.TO_EMAILS:
                self.results.append(self.send_email(recipient, subject, body, attachment_path))

            if any(self.results):
                self.random_id = alert_id
                self.timestamp = int(time.time())
                return any(self.results)
            if not all(self.results):
                return False
        finally:
            if attachment_path and os.path.exists(attachment_path):
                os.remove(attachment_path)



    def check_for_user_response(self, printer_name: str) -> bool:
        if self.random_id is None or self.timestamp is None:
            return False

        subject_token = f'ID={self.random_id}'
        subject_pattern = re.compile(rf'\b{re.escape(subject_token)}\b', re.IGNORECASE)
        try:
            with MailBox(self.IMAP_SERVER).login(self.EMAIL_ADDRESS, self.EMAIL_PASSWORD) as box:
                for sender in self.TO_EMAILS:
                    criteria = AND(from_=sender, subject=subject_token)
                    for msg in box.fetch(criteria, reverse=True, mark_seen=False, headers_only=True):
                        if msg.from_.casefold() != sender.casefold() or not subject_pattern.search(msg.subject):
                            continue

                        sent_at = msg.date
                        if sent_at.tzinfo is None:
                            sent_at = sent_at.replace(tzinfo=timezone.utc)
                        if sent_at.timestamp() < self.timestamp:
                            continue

                        self.random_id = None
                        self.timestamp = None
                        return True

            return False

        except Exception as e:
            print(f"Error checking replies: {e}")
            return False

    def send_alert_test(self) -> bool:
        if not self.send_alert(None, 'SDS test', TEST=True):
            print('Could not send the SDS test email.')
            return False

        print(f'Test email sent (ID={self.random_id}). Reply without changing the subject within 2 minutes.')
        deadline = time.monotonic() + 120
        while time.monotonic() < deadline:
            if self.check_for_user_response('SDS test'):
                print('Test reply received. Sending and receiving both passed.')
                return True
            time.sleep(min(5, max(0, deadline - time.monotonic())))

        self.random_id = None
        self.timestamp = None
        print('Test email sent, but no matching reply arrived within 2 minutes.')
        return False

    @staticmethod
    def random_8_digit_id():
        return f"{secrets.randbelow(10**8):08d}"

    @staticmethod
    def _frame_to_temp_jpg(image):
        success, encoded_image = cv2.imencode('.jpg', image)
        if not success:
            print("Failed to encode image")
            return None
        fd, path = tempfile.mkstemp(suffix='.jpg')
        with os.fdopen(fd, 'wb') as f:
            f.write(encoded_image.tobytes())
        return path
