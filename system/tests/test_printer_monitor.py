from unittest.mock import Mock

from settings import settings
import pytest
import time

from notifications.email_handler import PrinterAlertEmailHandler
import utils.handle_failure
from utils.handle_failure import AlertResponse
from utils.logic_loop import logic_loop
from printers.klipper_moonraker import KlipperMoonrakerPrinter


@pytest.mark.parametrize("value",[True,False])
def test_monitor_returns_printer_printing_status(monkeypatch,value,printer):
    monkeypatch.setattr(KlipperMoonrakerPrinter,"is_printing",Mock(return_value=value))
    assert printer.is_printing() == value


def test_monitor_delegates_stop_command_to_printer(monkeypatch,printer):
    stop_print = Mock()
    monkeypatch.setattr(KlipperMoonrakerPrinter,"stop_print",stop_print)
    printer.stop_print()
    stop_print.assert_called_once()


def test_monitor_requests_frame_from_camera(printer):
    get_frame = Mock()
    camera = Mock()
    camera.get_frame = get_frame
    printer.camera = camera

    printer.get_frame()
    get_frame.assert_called_once()


@pytest.mark.parametrize("value",[5,6])
#When value is 5, printer.score will return 100 (5x10x2), which is not considered a failure.
#When value is 6, printer.score will return 120
def test_monitor_flags_failure_only_when_score_exceeds_100(monkeypatch,value,printer):
    def fake_send_image(*args):
        return 10,None
    def fake_handle_failure():
        printer.set_failure_status(True)

    monkeypatch.setattr(printer,"handle_failure",fake_handle_failure)
    monkeypatch.setattr("utils.printer_monitor.send_image_yolo26",fake_send_image)
    monkeypatch.setattr("utils.printer_monitor.send_image_rfdetr",fake_send_image)

    for _ in range(value):
        printer.process_one_frame(False)

    if value == 5:
        assert printer.printer_failed == False
    else:
        assert printer.printer_failed == True

def test_monitor_creates_one_failure_handler(monkeypatch, printer):
   
    constructor = Mock()
    monkeypatch.setattr("utils.printer_monitor.FailureHandler", constructor)
    monkeypatch.setattr("utils.printer_monitor.threading.Thread", Mock())

    printer.handle_failure()
    printer.handle_failure()


    constructor.assert_called_once_with(printer.last_frame, printer.printer_name)

def test_monitor_stop_immediately(monkeypatch,printer):
    monkeypatch.setattr(settings,"action_when_failure_detected",settings.FailureAction.SEND_COMMAND_IMMEDIATELY)
    monkeypatch.setattr(settings,"printer_command_when_failure_detected",settings.PrinterCommand.STOP)

    pause_print = Mock()
    monkeypatch.setattr(KlipperMoonrakerPrinter,"pause_print",pause_print)

    send_email = Mock()
    monkeypatch.setattr(PrinterAlertEmailHandler,"send_email",send_email)

    stop_print = Mock()
    monkeypatch.setattr(KlipperMoonrakerPrinter,"stop_print",stop_print)
    
    printer.handle_failure()

    send_email.assert_not_called()
    stop_print.assert_called_once()
    pause_print.assert_not_called()
    printer.printer.get_job_id.assert_not_called()


def test_pause_printer_SEND_COMMAND_IMMEDIATELY(monkeypatch, printer):
    monkeypatch.setattr(settings,"action_when_failure_detected",settings.FailureAction.SEND_COMMAND_IMMEDIATELY)
    monkeypatch.setattr(settings,"printer_command_when_failure_detected",settings.PrinterCommand.PAUSE)

    send_email = Mock()
    monkeypatch.setattr(PrinterAlertEmailHandler,"send_email",send_email)

    stop_print = Mock()
    monkeypatch.setattr(KlipperMoonrakerPrinter,"stop_print",stop_print)

    pause_print = Mock()
    monkeypatch.setattr(KlipperMoonrakerPrinter,"pause_print",pause_print)

    printer.handle_failure()

    time.sleep(0.5)

    send_email.assert_not_called()
    stop_print.assert_not_called()
    pause_print.assert_called_once()

def test_stop_printer_SEND_COMMAND_IMMEDIATELY(monkeypatch, printer):
    monkeypatch.setattr(settings,"action_when_failure_detected",settings.FailureAction.SEND_COMMAND_IMMEDIATELY)
    monkeypatch.setattr(settings,"printer_command_when_failure_detected",settings.PrinterCommand.STOP)

    send_email = Mock()
    monkeypatch.setattr(PrinterAlertEmailHandler,"send_email",send_email)

    stop_print = Mock()
    monkeypatch.setattr(KlipperMoonrakerPrinter,"stop_print",stop_print)

    pause_print = Mock()
    monkeypatch.setattr(KlipperMoonrakerPrinter,"pause_print",pause_print)

    printer.handle_failure()

    time.sleep(0.5)

    send_email.assert_not_called()
    stop_print.assert_called_once()
    pause_print.assert_not_called()

def test_stop_printer_SEND_COMMAND_AFTER_CONFIRMATION_RESPONSE_RECEIVED(monkeypatch, printer):
    monkeypatch.setattr(settings,"action_when_failure_detected",settings.FailureAction.SEND_COMMAND_AFTER_CONFIRMATION)
    monkeypatch.setattr(settings,"printer_command_when_failure_detected",settings.PrinterCommand.STOP)
    #AlertResponse.CONFIRMED = 1
    def fake_handle_failure(self, *args, **kwargs):
        self.response = 1

    monkeypatch.setattr(utils.handle_failure.FailureHandler, "handle_failure", fake_handle_failure)

    #Run the alert worker synchronously instead of in a real thread
    class FakeThread:
        def __init__(self, target=None, args=(), kwargs=None):
            self._target = target

        def start(self):
            self._target()

    monkeypatch.setattr("utils.printer_monitor.threading.Thread", FakeThread)

    send_email = Mock()
    monkeypatch.setattr(PrinterAlertEmailHandler,"send_email",send_email)

    stop_print = Mock(return_value=True)
    monkeypatch.setattr(KlipperMoonrakerPrinter,"stop_print",stop_print)

    pause_print = Mock()
    monkeypatch.setattr(KlipperMoonrakerPrinter,"pause_print",pause_print)

    printer.handle_failure()  #creates the FailureHandler and runs the alert worker
    printer.handle_failure()  #acts on the CONFIRMED response

    send_email.assert_not_called()
    stop_print.assert_called_once()
    pause_print.assert_not_called()
    assert printer.printer_failed is False

def test_stop_printer_SEND_COMMAND_AFTER_CONFIRMATION_SEND_ALERT_FAILED(monkeypatch, printer):
    monkeypatch.setattr(settings,"action_when_failure_detected",settings.FailureAction.SEND_COMMAND_AFTER_CONFIRMATION)
    monkeypatch.setattr(settings,"printer_command_when_failure_detected",settings.PrinterCommand.STOP)
    #SEND_ALERT_FAILED = 2 

    def fake_handle_failure(self, *args, **kwargs):
        self.response = 2

    monkeypatch.setattr(utils.handle_failure.FailureHandler, "handle_failure", fake_handle_failure)

    send_email = Mock()
    monkeypatch.setattr(PrinterAlertEmailHandler,"send_email",send_email)

    stop_print = Mock()
    monkeypatch.setattr(KlipperMoonrakerPrinter,"stop_print",stop_print)

    pause_print = Mock()
    monkeypatch.setattr(KlipperMoonrakerPrinter,"pause_print",pause_print)

    printer.handle_failure()

    send_email.assert_not_called()
    stop_print.assert_not_called()
    pause_print.assert_not_called()


def test_old_print_confirmation_does_not_command_new_print(monkeypatch, printer):
    monkeypatch.setattr(settings,"action_when_failure_detected",settings.FailureAction.SEND_COMMAND_AFTER_CONFIRMATION)
    monkeypatch.setattr(settings,"printer_command_when_failure_detected",settings.PrinterCommand.STOP)

    stop_print = Mock()
    monkeypatch.setattr(KlipperMoonrakerPrinter,"stop_print",stop_print)
    pause_print = Mock()
    monkeypatch.setattr(KlipperMoonrakerPrinter,"pause_print",pause_print)

    #Thread that never runs the handler: the user confirms late, after the print ended.
    class FakeThread:
        def __init__(self, target=None, args=(), kwargs=None):
            self._target = target

        def start(self):
            pass

    monkeypatch.setattr("utils.printer_monitor.threading.Thread", FakeThread)

    handlers = []
    class FakeHandler:
        def __init__(self, frame, name):
            self.response = None
            handlers.append(self)

        def handle_failure(self):
            pass

    monkeypatch.setattr("utils.printer_monitor.FailureHandler", FakeHandler)

    #Print A: failure detected, alert handler waiting for confirmation
    monkeypatch.setattr(KlipperMoonrakerPrinter,"is_printing",Mock(return_value=True))
    printer.handle_failure()
    assert printer.failurehandler is not None

    #Print A ends: the pending state must be cleared
    monkeypatch.setattr(KlipperMoonrakerPrinter,"is_printing",Mock(return_value=False))
    printer.is_printing()
    assert printer.failurehandler is None
    assert printer.printer_failed is False

    #Print B starts
    monkeypatch.setattr(KlipperMoonrakerPrinter,"is_printing",Mock(return_value=True))
    printer.is_printing()

    #Print A's late CONFIRMED arrives; print B must not receive any command
    handlers[0].response = AlertResponse.CONFIRMED
    printer.handle_failure()

    stop_print.assert_not_called()
    pause_print.assert_not_called()

def test_unreachable_printer_does_not_clear_failure_state(monkeypatch, printer):
    monkeypatch.setattr(KlipperMoonrakerPrinter,"is_printing",Mock(return_value=None))

    printer.print_started = True
    printer.printer_failed = True
    printer.score = 50
    handler = Mock()
    printer.failurehandler = handler

    assert printer.is_printing() is False

    #None means unknown, not finished: state must survive
    assert printer.printer_failed is True
    assert printer.score == 50
    assert printer.failurehandler is handler


@pytest.mark.parametrize(
    "first_job, next_job, disconnected, expected_score",
    [
        ("000001", "000002", True, 0),
        ("000001", "000001", True, 95),
        (None, None, True, 0),
        ("000001", "000002", False, 0),
        ("000001", "000001", False, 95),
    ],
)
def test_monitor_checks_score_job_before_processing_next_frame(
    monkeypatch, printer, first_job, next_job, disconnected, expected_score
):
    states = [True, None, True] if disconnected else [True, True]
    monkeypatch.setattr(printer.printer, "is_printing", Mock(side_effect=states))
    monkeypatch.setattr(printer.printer, "get_job_id", Mock(side_effect=[first_job, next_job]))
    monkeypatch.setattr(printer, "is_printer_online_check_due", Mock(return_value=True))
    monkeypatch.setattr("utils.logic_loop.cv2.waitKey", Mock())
    observed_scores = []
    monkeypatch.setattr(printer, "process_one_frame", lambda _: observed_scores.append(printer.score))

    assert printer.is_printing()
    printer.score = 95
    if disconnected:
        logic_loop([printer])
        assert observed_scores == []

    logic_loop([printer])

    assert observed_scores == [expected_score]


@pytest.mark.parametrize(
    "alert_job_id, active_job_id",
    [("000001", "000002"), ("000001", None), (None, None)],
)
def test_confirmation_skips_command_without_matching_job_after_reconnect(
    monkeypatch, printer, alert_job_id, active_job_id
):
    monkeypatch.setattr(settings, "action_when_failure_detected", settings.FailureAction.SEND_COMMAND_AFTER_CONFIRMATION)
    monkeypatch.setattr(settings, "printer_command_when_failure_detected", settings.PrinterCommand.PAUSE)
    monkeypatch.setattr(printer.printer, "is_printing", Mock(side_effect=[None, True]))
    monkeypatch.setattr(printer, "is_printer_online_check_due", Mock(return_value=True))
    monkeypatch.setattr(printer.printer, "get_job_id", Mock(return_value=active_job_id))
    pause_print = Mock()
    stop_print = Mock()
    monkeypatch.setattr(printer.printer, "pause_print", pause_print)
    monkeypatch.setattr(printer.printer, "stop_print", stop_print)
    printer.failurehandler = Mock(response=AlertResponse.CONFIRMED)
    printer.printer_failed = True
    printer.job_id = alert_job_id

    logic_loop([printer])
    assert printer.failurehandler is not None
    logic_loop([printer])

    pause_print.assert_not_called()
    stop_print.assert_not_called()
    assert printer.failurehandler is None
    assert printer.job_id is None
