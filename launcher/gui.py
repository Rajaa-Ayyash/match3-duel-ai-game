"""Match-3 Duel desktop launcher. Uses the existing launcher.main.Launcher."""
from __future__ import annotations

import argparse
import json
import logging
import re
import sys
import threading
from pathlib import Path

from PySide6.QtCore import QObject, QLockFile, Qt, QTimer, QUrl, Signal, Slot
from PySide6.QtGui import QCloseEvent, QDesktopServices
from PySide6.QtWidgets import QApplication, QMainWindow, QMessageBox
from PySide6.QtWebChannel import QWebChannel
from PySide6.QtWebEngineCore import QWebEnginePage, QWebEngineSettings
from PySide6.QtWebEngineWidgets import QWebEngineView

from launcher.config import (
    DATA_DIR, GAME_EXECUTABLE, IS_PACKAGED, LOGS_DIR, ROOT_DIR,
    initialize_directories,
)
from launcher.main import Launcher

UI_DIR = Path(__file__).resolve().parent / "ui"
LOG = logging.getLogger("match3.gui")
STEP_PATTERN = re.compile(r"^\[(\d+)/8\]\s*(.*)")
DOWNLOAD_PATTERN = re.compile(r"^(.+?):\s*(\d{1,3})%$")


def default_game_path():
    """Prefer the normal distribution, then Rajaa's existing export folder."""
    normal = Path(GAME_EXECUTABLE)
    if normal.exists() or IS_PACKAGED:
        return normal
    platform = "windows" if sys.platform == "win32" else "macos"
    sibling = Path(ROOT_DIR).parent / "match3-distribution" / platform / "game"
    candidates = [sibling / "Match3Duel.exe"] if sys.platform == "win32" else [
        sibling / "Match3Duel.app", sibling / "Match-3 Duel.app"
    ]
    for candidate in candidates:
        if candidate.exists():
            return candidate
    return normal


class LocalPage(QWebEnginePage):
    """Keep the bundled desktop UI isolated from remote pages."""

    def acceptNavigationRequest(self, url, navigation_type, is_main_frame):
        if not is_main_frame:
            return url.scheme() in ("file", "qrc", "data", "about")
        if url.scheme() == "file":
            try:
                return Path(url.toLocalFile()).resolve() == (UI_DIR / "index.html").resolve()
            except OSError:
                return False
        return url.scheme() == "about"

    def createWindow(self, window_type):
        return None


class LauncherBridge(QObject):
    stateChanged = Signal(str)
    workerEvent = Signal(str, object)

    def __init__(self, window, game_path, use_packaged_backend):
        super().__init__(window)
        self.window = window
        self.game_path = game_path
        self.use_packaged_backend = use_packaged_backend
        self.session = None
        self.worker = None
        self.close_after_cleanup = False
        self.state = {
            "phase": "idle",
            "step": 0,
            "completed": 0,
            "message": "First setup may download around 4.3 GB if no AI files exist yet.",
            "download": None,
        }
        self.workerEvent.connect(self.on_worker_event, Qt.ConnectionType.QueuedConnection)

    def update(self, **changes):
        self.state.update(changes)
        self.requestState()

    @Slot()
    def requestState(self):
        self.stateChanged.emit(json.dumps(self.state, ensure_ascii=False))

    def report_progress(self, message):
        # The existing Launcher calls this on the background worker.
        self.workerEvent.emit("progress", str(message))

    def start_worker(self, operation):
        self.worker = threading.Thread(
            target=operation, name="match3-launcher-worker", daemon=False
        )
        self.worker.start()

    def cleanup_session(self):
        if self.session is not None:
            self.session.shutdown()
            self.session = None

    @Slot()
    def prepare(self):
        if self.state["phase"] not in ("idle", "error", "finished"):
            return
        if self.worker is not None and self.worker.is_alive():
            return
        self.update(
            phase="preparing", step=0, completed=0,
            message="Initializing Match-3 Duel...", download=None,
        )
        def job():
            outcome = ("ready", None)
            try:
                self.cleanup_session()
                self.session = Launcher(
                    progress=self.report_progress,
                    game_path=self.game_path,
                    use_packaged_backend=self.use_packaged_backend,
                )
                self.session.prepare()
            except Exception as exc:
                LOG.exception("Preparation failed")
                try:
                    self.cleanup_session()
                except Exception:
                    LOG.exception("Cleanup after preparation failed")
                outcome = ("error", str(exc) or type(exc).__name__)
            self.workerEvent.emit(*outcome)
        self.start_worker(job)

    @Slot()
    def play(self):
        if self.state["phase"] != "ready" or self.session is None:
            return
        if self.worker is not None and self.worker.is_alive():
            return
        self.update(phase="playing", message="Launching Match-3 Duel...", download=None)
        def job():
            error = None
            try:
                result = self.session.play()
                if result not in (None, 0):
                    raise RuntimeError(f"Game exited with code {result}.")
            except Exception as exc:
                LOG.exception("Game session failed")
                error = str(exc) or type(exc).__name__
            finally:
                self.workerEvent.emit("cleaning", None)
                try:
                    self.cleanup_session()
                except Exception as exc:
                    LOG.exception("Could not stop managed services")
                    error = error or f"Cleanup failed: {exc}"
            self.workerEvent.emit("error" if error else "finished", error)
        self.start_worker(job)

    @Slot(str, object)
    def on_worker_event(self, kind, payload):
        if kind == "progress":
            changes = {"message": payload}
            step = STEP_PATTERN.match(payload)
            download = DOWNLOAD_PATTERN.match(payload)
            if step and self.state["phase"] == "preparing":
                number = max(1, min(8, int(step.group(1))))
                changes.update(step=number, completed=number-1, download=None)
            elif download and self.state["phase"] == "preparing":
                changes["download"] = {
                    "name": download.group(1),
                    "percent": max(0, min(100, int(download.group(2)))),
                }
            elif not download:
                changes["download"] = None
            self.update(**changes)
            return
        # Terminal events are emitted immediately before the worker exits.
        # Joining here prevents a race where the UI starts a new operation
        # just before the previous worker has actually returned.
        if kind in ("ready", "finished", "error", "closed"):
            if self.worker is not None:
                self.worker.join()
                self.worker = None
        if kind == "ready":
            self.update(phase="ready", step=8, completed=8,
                        message="All services are ready. Enter the arena!", download=None)
        elif kind == "cleaning":
            self.update(phase="cleaning", message="Stopping managed services...", download=None)
        elif kind == "finished":
            self.update(phase="finished", step=0, completed=0,
                        message="Game closed successfully. Managed services stopped.", download=None)
        elif kind == "error":
            self.update(phase="error", message=payload or "An unexpected error occurred.", download=None)
            if self.close_after_cleanup:
                self.close_after_cleanup = False
                QMessageBox.warning(self.window, "Match-3 Duel", self.state["message"])
        elif kind == "closed":
            self.window.allow_close = True
            QTimer.singleShot(0, self.window.close)

    def request_close(self):
        phrase = self.state["phase"]
        if phrase in ("preparing", "cleaning"):
            QMessageBox.information(
                self.window, "Match-3 Duel",
                "Please wait for the current setup or cleanup to finish before closing.",
            )
            return
        if phrase == "playing":
            QMessageBox.information(
                self.window, "Match-3 Duel",
                "Close the game first. The launcher will stop its managed services automatically.",
            )
            return
        if self.worker is not None and self.worker.is_alive():
            return
        if self.session is None:
            self.window.allow_close = True
            QTimer.singleShot(0, self.window.close)
            return
        self.close_after_cleanup = True
        self.update(phase="cleaning", message="Stopping managed services...", download=None)
        def job():
            try:
                self.cleanup_session()
            except Exception as exc:
                LOG.exception("Cleanup failed")
                self.workerEvent.emit("error", str(exc))
            else:
                self.workerEvent.emit("closed", None)
        self.start_worker(job)

    @Slot()
    def closeWindow(self):
        self.request_close()

    @Slot()
    def minimize(self):
        self.window.showMinimized()

    @Slot()
    def beginMove(self):
        handle = self.window.windowHandle()
        if handle is not None:
            handle.startSystemMove()

    @Slot()
    def openLogs(self):
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(LOGS_DIR.resolve())))


class LauncherWindow(QMainWindow):
    def __init__(self, game_path, use_packaged_backend):
        super().__init__()
        self.allow_close = False
        self.setWindowTitle("Match-3 Duel")
        # Native frame is retained to allow Windows snapping, dragging,
        # resizing and accessibility. The header also contains quick controls.
        self.setMinimumSize(800, 625)
        screen = QApplication.primaryScreen()
        if screen is not None:
            available = screen.availableGeometry()
            self.resize(min(1200, available.width() - 48),
                        min(760, available.height() - 65))
        else:
            self.resize(1160, 720)

        self.view = QWebEngineView(self)
        self.page = LocalPage(self.view)
        self.view.setPage(self.page)
        settings = self.page.settings()
        settings.setAttribute(QWebEngineSettings.WebAttribute.LocalContentCanAccessRemoteUrls, False)
        settings.setAttribute(QWebEngineSettings.WebAttribute.LocalContentCanAccessFileUrls, True)
        settings.setAttribute(QWebEngineSettings.WebAttribute.JavascriptCanOpenWindows, False)
        self.view.setContextMenuPolicy(Qt.ContextMenuPolicy.NoContextMenu)
        self.channel = QWebChannel(self.page)
        self.bridge = LauncherBridge(self, game_path, use_packaged_backend)
        self.channel.registerObject("launcher", self.bridge)
        self.page.setWebChannel(self.channel)
        self.setCentralWidget(self.view)
        self.view.load(QUrl.fromLocalFile(str(UI_DIR / "index.html")))
        self.view.loadFinished.connect(self.check_load)

    @Slot(bool)
    def check_load(self, success):
        if not success:
            QMessageBox.critical(self, "Match-3 Duel", "Launcher interface failed to load.")

    def closeEvent(self, event: QCloseEvent):
        if self.allow_close:
            event.accept()
        else:
            event.ignore()
            self.bridge.request_close()


def main():
    parser = argparse.ArgumentParser(description="Match-3 Duel desktop launcher")
    parser.add_argument("--game-path", type=Path, default=None)
    parser.add_argument("--development-backend", action="store_true",
                        help="Use the source Python backend instead of the packaged executable")
    args = parser.parse_args()
    app = QApplication([sys.argv[0]])
    app.setApplicationName("Match-3 Duel")
    initialize_directories()
    logging.basicConfig(
        filename=str(LOGS_DIR / "gui.log"), level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        encoding="utf-8",
    )
    if not (UI_DIR / "index.html").is_file():
        QMessageBox.critical(None, "Match-3 Duel", "The launcher UI files are missing.")
        return 1
    lock = QLockFile(str(DATA_DIR / "launcher-gui.lock"))
    lock.setStaleLockTime(0)
    if not lock.tryLock(0):
        QMessageBox.information(None, "Match-3 Duel", "Another launcher window is already running.")
        return 1
    try:
        window = LauncherWindow(
            game_path=(args.game_path or default_game_path()).resolve(),
            use_packaged_backend=(IS_PACKAGED or not args.development_backend),
        )
        window.show()
        return app.exec()
    finally:
        lock.unlock()


if __name__ == "__main__":
    raise SystemExit(main())
