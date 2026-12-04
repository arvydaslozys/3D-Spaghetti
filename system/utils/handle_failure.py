import time
from settings import settings
from utils.protocols import NotificationHandlerProtocol

from notifications.email_handler import PrinterAlertEmailHandler

class FailureHandler:

    def __init__(self,
                 frame,
                 printer_name):

        self.frame = frame
        self.printer_name = printer_name

        if settings.notifcation_type is settings.NotificationType.EMAIL:
            notificationhandler = PrinterAlertEmailHandler()

        self.notificationhandler = notificationhandler
        self.response = 0
        self.attempts = 20

    def handle_failure(self, NOTIFICATION_ONLY: bool = False) -> None:
        RESPONSE_RECEIVED = 1
        SEND_ALERT_FAILED = 2

        if NOTIFICATION_ONLY:
            if not self.notificationhandler.send_alert(self.frame, self.printer_name):
                self.response = SEND_ALERT_FAILED
                return
            self.response = RESPONSE_RECEIVED
            return

        #if alert fails to send
        if not self.notificationhandler.send_alert(self.frame, self.printer_name):
            #debug statement
            self.response = SEND_ALERT_FAILED
            return
            
        for attempt in range(self.attempts):
            print(f"[{self.printer_name}] Checking reply ({attempt + 1}/20)...")
            #-------USER CONFRIMS FAILURE------#
            if self.notificationhandler.check_for_user_response(self.printer_name):
                self.response = RESPONSE_RECEIVED
                print("Response received!")
                return
            self.response = SEND_ALERT_FAILED
            time.sleep(5)
