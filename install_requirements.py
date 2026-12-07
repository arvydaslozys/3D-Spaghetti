import subprocess
import sys
import venv

from project_layout import ENVIRONMENTS, ROOT, venv_python


def main():
    if sys.version_info[:2] not in {(3, 11), (3, 12)}:
        sys.exit("Run this installer with Python 3.11 or 3.12.")

    failed = []
    for component, venv_name in ENVIRONMENTS.items():
        directory = ROOT / component
        environment = directory / venv_name
        python = venv_python(component)

        if not python.is_file():
            print(f"Creating {component}/{venv_name}", flush=True)
            venv.EnvBuilder(with_pip=True).create(environment)

        print(f"Installing requirements for {component}", flush=True)
        result = subprocess.run(
            [str(python), "-m", "pip", "install", "-r", "requirements.txt"],
            cwd=directory,
        )
        if result.returncode:
            failed.append(component)

    if failed:
        sys.exit(f"Dependency installation failed for: {', '.join(failed)}.")


if __name__ == "__main__":
    main()
