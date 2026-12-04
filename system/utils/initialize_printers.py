from utils.printer_monitor import PrinterMonitor
from printers.klipper_moonraker import KlipperMoonrakerPrinter
from camera.camera import KlipperMoonrakerCamera, UsbCamera
import json
from pathlib import Path






def init_printers() -> list[PrinterMonitor] :
    configurations_dir = Path(__file__).resolve().parent.parent / "configurations"
    config_path = configurations_dir / "printer_configurations.json"
    with config_path.open(encoding="utf-8") as file:
        data = json.load(file)

    printermonitors = []

    for printers in data["printers"]:

        printer = None
        camera = None
        printer_name = printers["printer_name"]
        printer_ip = printers["printer_ip"]
        printer_type = printers["printer_type"]
        camera_type = printers["camera"]["type"]
        if camera_type.upper() == "USB":
            camera_idx = printers["camera"]["idx"]


        #camera init

        if camera_type.upper() == "USB":
            camera = UsbCamera(printers["camera"]["idx"])
        elif camera_type.upper() == "NETWORK" and printer_type.upper() == "KLIPPER_MOONRAKER":
            camera = KlipperMoonrakerCamera(printer_ip)
        else:
            raise ValueError(f"Unsupported camera type: {camera_type}")


        #printer init
        if printer_type.upper() == "KLIPPER_MOONRAKER":
            printertype = KlipperMoonrakerPrinter(printer_ip,printer_name)
        else:
            raise ValueError(f"Unsupported printer type: {printer_type}")


        printer = PrinterMonitor(
            printer_name = printer_name,
            camera = camera,
            printer = printertype,
        )

        printermonitors.append(printer)


    return printermonitors




