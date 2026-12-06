from settings import settings

from utils.services import send_image_rfdetr, send_image_yolo26
import threading
import numpy as np
import cv2
import time

from utils.tools import draw_boxes_yolo26, calculate_score
from utils.protocols import PrinterProtocol, CameraProtocol
from typing import Optional
from utils.handle_failure import AlertResponse, FailureHandler


#debug settings
TEST_IMAGE = False
SEND_EMAIL = True
CHECK_PRINTING_STATUS = True
CHECK_EMAILS = True

if TEST_IMAGE:
    print("WARNING, test image is enabled, camera won't be used!")
if not SEND_EMAIL:
    print("WARNING, email sending is disabled!")
if not CHECK_PRINTING_STATUS:
    print("WARNING, printer printing status won't be checked!")
if not CHECK_EMAILS:
    print("WARNING, email checking is disabled!")

class PrinterMonitor:
    def __init__(self, printer_name,
                camera: CameraProtocol,
                printer: PrinterProtocol,

):

        self.printer: str = printer
        self.camera = camera
        self.job_id: Optional[str] = None
        self.printer_name = printer_name
        self.fps_prev_time = time.time()
        self.score: int = 0
        self.score_job_id: Optional[str] = None
        self.is_printer_online_last_check: int = 0
        self.last_failure_check: int = 0
        self.print_started: bool = False
        self.camera_available: bool = True
        self.printer_failed: bool = False
        self.failurehandler: Optional[FailureHandler] = None
        self.last_frame = None

    def handle_failure(self) -> None:
        """Start the alert worker or act on its latest response."""
        # --- SEND_COMMAND_IMMEDIATELY
        if settings.action_when_failure_detected is settings.FailureAction.SEND_COMMAND_IMMEDIATELY:
            if not self._execute_printer_command(settings.printer_command_when_failure_detected):
                print(f"[{self.printer_name}] command not confirmed")
            self.clear_job()
            return
        #----------

        if self.failurehandler is None:
            self.failurehandler = FailureHandler(self.last_frame, self.printer_name)
            self.printer_failed = True
            self.job_id = self.get_job_id()
            threading.Thread(target=self.failurehandler.handle_failure).start()
            return

        # worker may have not started yet, return none
        command = self._printer_command_after_confirmation(self.failurehandler.response)
        if command is None:
            return

        #if command is none, clear status
        if command is settings.PrinterCommand.NONE:
            self.clear_job()
            return

        #if job changed during failure, clear status
        if self.job_id != self.get_job_id() or self.job_id is None:
            self.clear_job()
            return

        if not self._execute_printer_command(command):
            print(f"[{self.printer_name}] Command not confirmed")

        self.clear_job()



    def _printer_command_after_confirmation(self,response):
        if response == AlertResponse.CONFIRMED:
            return settings.printer_command_when_failure_detected
        elif response == AlertResponse.SEND_FAILED:
            print(f"[{self.printer_name}] Sending the alert failed")
            return settings.printer_command_failed_to_send_alert
        elif response == AlertResponse.EXPIRED:
            print(f"[{self.printer_name}] No confirmation received")
            return settings.printer_command_response_not_received
        else:
            return

    def _execute_printer_command(self, command: settings.PrinterCommand) -> Optional[bool]:
        if command is settings.PrinterCommand.STOP:
            if self.stop_print():
                self.clear_job()
                return True
        if command is settings.PrinterCommand.PAUSE:
            if self.pause_print():
                self.clear_job()
                return True
        return False
    
    def set_failure_status(self, Status: bool) -> None:
        self.printer_failed = Status

    def is_ready_for_monitoring(self, Interval: int) -> bool:
        """
        Check whether the printer is ready for monitoring.
        Args:
            interval (int): Monitoring interval in seconds.
        Returns:
            bool: True if ready for monitoring, False otherwise.
        """
        return all([not self.printer_failed,
            self.print_started,
            self.camera_available,
            self.is_process_one_frame_due(Interval)]
        )

    def is_printing(self) -> bool:
        was_unreachable = self.print_started is None
        self.print_started = self.printer.is_printing()

        if not self.print_started:
            if self.print_started is False:
                self.score = 0
                self.score_job_id = None
                self.clear_job()
            try:
                cv2.destroyWindow(f"{self.printer_name}_YOLO26")
                cv2.destroyWindow(f"{self.printer_name}_RFDETR")
            except:
                pass
            return False

        active_job_id = self.get_job_id()
        if active_job_id != self.score_job_id or (was_unreachable and active_job_id is None):
            self.score = 0
        self.score_job_id = active_job_id
        return True

    def get_frame(self) -> Optional[np.ndarray]:
        """
        Returns:
            numpy.ndarray
        """
        return self.camera.get_frame()

    def stop_print(self) -> Optional[bool]:
        """
        If printer stop successfull returns True, else False
        """
        print(f"[{self.printer_name}] Stopping printer!")
        return self.printer.stop_print()

    def pause_print(self) -> Optional[bool]:
        """
        If printer pause successfull returns True, else False
        """
        print(f"[{self.printer_name}] Pausing printer!")
        return self.printer.pause_print()

    def get_job_id(self) -> Optional[str]:
        return self.printer.get_job_id()

    def process_one_frame(self,SHOW_DETECTIONS: bool) -> None:
        if not self.printer_failed:
            if TEST_IMAGE:
                frame = cv2.imread("test.jpg")
            else:
                self.last_frame = self.camera.get_frame()

            detection_count_yolo26, boxes_yolo26 = send_image_yolo26(self.last_frame)
            detection_count_rfdetr, boxes_rfdetr = send_image_rfdetr(self.last_frame)

            print(detection_count_yolo26)
            print(detection_count_rfdetr)


            self.score = calculate_score(self.score, detection_count_yolo26, detection_count_rfdetr)

            current_time = time.time()
            fps = 1.0 / (current_time - self.fps_prev_time)
            self.fps_prev_time = current_time

            if SHOW_DETECTIONS and self.last_frame is not None:
                cv2.imshow(f"{self.printer_name}_RFDETR",draw_boxes_yolo26(self.last_frame.copy(), boxes_rfdetr))
                cv2.imshow(f"{self.printer_name}_YOLO26",draw_boxes_yolo26(self.last_frame.copy(), boxes_yolo26))

            print(f"[{self.printer_name}] failure score = {self.score}, FPS = {fps:.2f}")

            if self.score > 100:
                self.score = 0
                self.handle_failure()

    def is_printer_online_check_due(self, interval: int) -> bool:

        diff = time.time() - self.is_printer_online_last_check
        if diff > interval:
            self.is_printer_online_last_check = time.time()
            return True
        else:
            return False

    def is_process_one_frame_due(self, interval: int) -> bool:

        diff = time.time() - self.last_failure_check
        if diff > interval:
            self.last_failure_check = time.time()
            return True
        else:
            return False

    def clear_job(self):
        if self.failurehandler is not None:
            self.failurehandler.stopped = True
        self.failurehandler = None
        self.printer_failed = False
        self.job_id = None
        self.score = 0
