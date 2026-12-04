from utils.printer_monitor import PrinterMonitor
import threading
import cv2
import time
from utils.startup_display import hello
from settings.settings import PROCESS_ONE_FRAME_INTERVAL, PRINTER_ONLINE_CHECK_INTERVAL

SHOW_DETECTIONS = True



def logic_loop(printers):
    for printer in printers:
        # checking if the printer is printing and if the camera is available every PRINTER_ONLINE_CHECK_INTERVAL
        if printer.is_printer_online_check_due(PRINTER_ONLINE_CHECK_INTERVAL):

            #checks if the printer is currently printing. If not, sets the variable print_started to False. Then printer is skipped for monitoring until next check
            if not printer.is_printing():
                continue
        if printer.is_ready_for_monitoring(PROCESS_ONE_FRAME_INTERVAL):
            printer.process_one_frame(SHOW_DETECTIONS)
            cv2.waitKey(1)

        if printer.printer_failed and printer.print_started:
            printer.handle_failure()