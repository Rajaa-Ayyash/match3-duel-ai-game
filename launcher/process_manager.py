import os
import subprocess
import threading
from pathlib import Path

from launcher.config import LOGS_DIR, IS_WINDOWS


class ProcessManager:

    def __init__(self):
        self.processes = {}
        self.lock = threading.RLock()

        LOGS_DIR.mkdir(parents=True, exist_ok=True)

    def start(self, name, command, cwd=None, env=None):

        with self.lock:

            if self.is_running(name):
                return self.processes[name]

            log_path = LOGS_DIR / f"{name}.log"

            process_env = os.environ.copy()

            if env:
                process_env.update(env)

            options = {}

            if IS_WINDOWS:
                options["creationflags"] = (
                    subprocess.CREATE_NO_WINDOW
                )

            with open(log_path, "ab") as log_file:

                process = subprocess.Popen(
                    [str(arg) for arg in command],
                    cwd=str(cwd) if cwd else None,
                    env=process_env,
                    stdout=log_file,
                    stderr=subprocess.STDOUT,
                    stdin=subprocess.DEVNULL,
                    shell=False,
                    **options
                )

            self.processes[name] = process

            return process

    def is_running(self, name):

        with self.lock:
            process = self.processes.get(name)

            return (
                process is not None
                and process.poll() is None
            )

    def stop(self, name, timeout=10):

        with self.lock:

            process = self.processes.get(name)

            if process is None:
                return

            if process.poll() is None:

                process.terminate()

                try:
                    process.wait(timeout=timeout)

                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait(timeout=timeout)

            self.processes.pop(name, None)

    def stop_all(self):

        with self.lock:

            for name in reversed(list(self.processes)):
                self.stop(name)

    def get_log_path(self, name):

        return LOGS_DIR / f"{name}.log"