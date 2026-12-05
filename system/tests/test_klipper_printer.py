from unittest.mock import Mock

import cv2
import numpy as np
import pytest
import requests

from camera.camera import KlipperMoonrakerCamera
from printers.klipper_moonraker import KlipperMoonrakerPrinter


@pytest.mark.parametrize(
    "status, expected", [("in_progress", "000001"), ("completed", None)]
)
def test_get_job_id_only_returns_active_job(monkeypatch, status, expected):
    printer = KlipperMoonrakerPrinter("printer.invalid", "TEST")
    response = Mock()
    response.json.return_value = {
        "result": {"jobs": [{"job_id": "000001", "status": status}]}
    }
    get = Mock(return_value=response)
    monkeypatch.setattr(requests, "get", get)

    assert printer.get_job_id() == expected
    get.assert_called_once_with(
        "http://printer.invalid:7125/server/history/list",
        params={"limit": 1, "order": "desc"},
        timeout=5,
    )


@pytest.mark.parametrize("ret,frame,expected", [
(False, None, None),
(True, np.zeros((100, 100, 3), dtype=np.uint8), np.zeros((100, 100, 3), dtype=np.uint8))])
def test_get_frame_returns_image_on_success_and_none_on_read_failure(monkeypatch, ret, frame, expected):

    class FakeCapture:
        def read(self):
            return ret, frame

        def release(self):
            pass

    monkeypatch.setattr(cv2, "VideoCapture", lambda *args: FakeCapture())

    camera = KlipperMoonrakerCamera("camera.local")

    result = camera.get_frame()
    
    if expected is None:
        assert result is None
    else:
        np.testing.assert_array_equal(result, expected)

def test_get_frame_returns_none_when_capture_fails(monkeypatch):
    class FakeCapture:
        def read(self):
            return False, None

        def release(self):
            pass

    monkeypatch.setattr(cv2, "VideoCapture", lambda *args: FakeCapture())
    camera = KlipperMoonrakerCamera("192.168.5.2")
    assert camera.get_frame() is None


@pytest.mark.parametrize(
    "statuses, expected",
    [([True] * 5, False), ([None] * 5, None), ([None, False], True)],
)
def test_stop_print_only_retries_status_after_post_timeout(monkeypatch, statuses, expected):
    printer = KlipperMoonrakerPrinter("printer.invalid", "TEST")
    post = Mock(side_effect=requests.Timeout())
    status_check = Mock(side_effect=statuses)
    monkeypatch.setattr(requests, "post", post)
    monkeypatch.setattr(printer, "is_printing", status_check)
    monkeypatch.setattr("printers.klipper_moonraker.time.sleep", Mock())

    assert printer.stop_print() is expected
    post.assert_called_once_with(
        "http://printer.invalid:7125/printer/gcode/script",
        json={"script": "M112"},
        timeout=5,
        allow_redirects=False,
    )
    assert status_check.call_count == len(statuses)


def test_pause_print_returns_false_when_rejected(monkeypatch):
    printer = KlipperMoonrakerPrinter("192.168.5.2", "TEST")

    response = requests.Response()
    response.status_code = 400

    def rejected_post(*args, **kwargs):
        raise requests.HTTPError(response=response)

    monkeypatch.setattr(requests, "post", rejected_post)
    assert printer.pause_print() is False


def test_pause_print_returns_none_when_post_times_out_and_status_unknown(monkeypatch):
    printer = KlipperMoonrakerPrinter("192.168.5.2", "TEST")

    def timeout(*args, **kwargs):
        raise requests.Timeout("timed out")

    monkeypatch.setattr(requests, "post", timeout)
    monkeypatch.setattr(requests, "get", timeout)
    assert printer.pause_print() is None
