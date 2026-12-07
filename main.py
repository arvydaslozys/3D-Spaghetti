import http.client
import json
import os
import socket
import subprocess
import sys
import time

from project_layout import ENVIRONMENTS, ROOT, venv_python


HOST = "127.0.0.1"
SERVICES = {
    "service_rfdetr": (8000, "/detect/rfdetr"),
    "service_yolo26": (8001, "/detect/yolo26"),
}
STARTUP_TIMEOUT = 120


def start(component, *args):
    print(f"Starting {component}", flush=True)
    isolation = (
        {"creationflags": subprocess.CREATE_NEW_PROCESS_GROUP}
        if os.name == "nt"
        else {"start_new_session": True}
    )
    return subprocess.Popen(
        [str(venv_python(component)), *args],
        cwd=ROOT / component,
        **isolation,
    )


def service_ready(port, route):
    connection = http.client.HTTPConnection(HOST, port, timeout=1)
    try:
        connection.request("GET", "/openapi.json")
        response = connection.getresponse()
        return response.status == 200 and route in json.load(response)["paths"]
    except (OSError, http.client.HTTPException, ValueError, KeyError):
        return False
    finally:
        connection.close()


def check_services(processes):
    for component in SERVICES:
        code = processes[component].poll()
        if code is not None:
            raise RuntimeError(f"{component} exited with code {code}.")


def wait_for_services(processes):
    pending = set(SERVICES)
    deadline = time.monotonic() + STARTUP_TIMEOUT
    while pending:
        check_services(processes)
        for component in sorted(pending):
            if service_ready(*SERVICES[component]):
                pending.remove(component)
        if pending and time.monotonic() >= deadline:
            names = ", ".join(sorted(pending))
            raise RuntimeError(f"Timed out waiting for {names}.")
        if pending:
            time.sleep(0.25)
    check_services(processes)


def stop_processes(processes):
    for process in processes:
        if process.poll() is None:
            process.terminate()
    for process in processes:
        try:
            process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()


def main():
    processes = {}
    try:
        for component in ENVIRONMENTS:
            python = venv_python(component)
            if not python.is_file():
                missing = python.relative_to(ROOT)
                raise RuntimeError(f"Missing {missing}. Run install_requirements.py first.")

        for port, _ in SERVICES.values():
            try:
                with socket.create_connection((HOST, port), timeout=1):
                    raise RuntimeError(f"Port {port} is already in use.")
            except ConnectionRefusedError:
                pass

        for component, (port, _) in SERVICES.items():
            processes[component] = start(
                component, "-m", "uvicorn", "main:app", "--host", HOST, "--port", str(port)
            )
        wait_for_services(processes)

        processes["system"] = system = start("system", "main.py")
        while system.poll() is None:
            check_services(processes)
            time.sleep(0.25)
        return system.returncode
    except KeyboardInterrupt:
        return 130
    except (OSError, RuntimeError) as error:
        print(error, file=sys.stderr)
        return 1
    finally:
        stop_processes(list(reversed(processes.values())))


if __name__ == "__main__":
    sys.exit(main())
