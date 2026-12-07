import os
from pathlib import Path


ROOT = Path(__file__).resolve().parent
ENVIRONMENTS = {
    "service_rfdetr": ".rfdetrvenv",
    "service_yolo26": ".yolo26venv",
    "system": ".venv",
}


def venv_python(component):
    environment = ROOT / component / ENVIRONMENTS[component]
    if os.name == "nt":
        return environment / "Scripts" / "python.exe"
    return environment / "bin" / "python"
