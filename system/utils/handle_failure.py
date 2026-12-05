import time
from enum import IntEnum
from settings import settings

from notifications.email_handler import PrinterAlertEmailHandler


class AlertResponse(IntEnum):
    PENDING = 0
    CONFIRMED = 1
    SEND_FAILED = 2
    EXPIRED = 3


class FailureHandler:

    def __init__(self,
                 frame,
                 printer_name):

        self.frame = frame
        self.printer_name = printer_name
        self.stopped = False

        if settings.notification_type is settings.NotificationType.EMAIL:
            notificationhandler = PrinterAlertEmailHandler()
        else:
            raise ValueError(f"Unsupported notification type: {settings.notification_type}")

        self.notificationhandler = notificationhandler
        self.response = AlertResponse.PENDING
        self.attempts = 20

    # this method MUST be called only once in a thread!
    def handle_failure(self, NOTIFICATION_ONLY: bool = False) -> None:
        try:
            sent = self.notificationhandler.send_alert(self.frame, self.printer_name)
        except Exception as e:
            print(f"[{self.printer_name}] Alert failed: {e}")
            self.response = AlertResponse.SEND_FAILED
            return
        if not sent:
            self.response = AlertResponse.SEND_FAILED
            return

        if NOTIFICATION_ONLY:
            self.response = AlertResponse.CONFIRMED
            return

        for attempt in range(self.attempts):
            if self.stopped == True:
                return
            print(f"[{self.printer_name}] Checking reply ({attempt + 1}/20)...")
            #-------USER CONFRIMS FAILURE------#
            if self.notificationhandler.check_for_user_response(self.printer_name):
                self.response = AlertResponse.CONFIRMED
                print("Response received!")
                return
            time.sleep(5)
        self.response = AlertResponse.EXPIRED
