from unittest.mock import Mock

import numpy as np
import pytest

from printers.klipper_moonraker import KlipperMoonrakerPrinter
from utils.printer_monitor import PrinterMonitor

baseClass = KlipperMoonrakerPrinter("192.168.5.2","TEST")


@pytest.fixture()
def fake_camera():
    class FakeCamera():
        def __init__(self, printer_ip = "192.168.5.2"):
            self.camera_url = printer_ip

        def get_frame(self) -> "np.ndarray":
            return np.zeros((100, 100, 3), dtype=np.uint8)
    return FakeCamera

@pytest.fixture()
def printer(fake_camera, monkeypatch):

    monkeypatch.setattr(baseClass, "get_job_id", Mock(return_value="000001"))
    printer = PrinterMonitor(
    printer_name="TEST",
    camera=fake_camera(),
    printer=baseClass,
    )
    printer.last_frame = np.zeros((100, 100, 3), dtype=np.uint8)
    return printer
