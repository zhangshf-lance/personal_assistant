import subprocess
from pathlib import Path

from .constants import BASE_DIR


class TrayBridge:
    def __init__(self, title, on_restore, on_exit):
        self.title = title
        self.on_restore = on_restore
        self.on_exit = on_exit
        self.process = None
        self.signal_dir = BASE_DIR / ".tray"
        self.restore_file = self.signal_dir / "restore.signal"
        self.exit_file = self.signal_dir / "exit.signal"
        self.script = BASE_DIR / "tray_helper.ps1"

    def show(self):
        self.signal_dir.mkdir(exist_ok=True)
        for path in (self.restore_file, self.exit_file):
            try:
                path.unlink()
            except FileNotFoundError:
                pass
        if self.process and self.process.poll() is None:
            return
        self.process = subprocess.Popen(
            [
                "powershell.exe",
                "-NoProfile",
                "-ExecutionPolicy",
                "Bypass",
                "-WindowStyle",
                "Hidden",
                "-File",
                str(self.script),
                "-SignalDir",
                str(self.signal_dir),
                "-Title",
                self.title,
            ],
            cwd=str(BASE_DIR),
            creationflags=subprocess.CREATE_NO_WINDOW,
        )

    def hide(self):
        if self.process and self.process.poll() is None:
            self.process.terminate()
        self.process = None

    def poll(self):
        if self.restore_file.exists():
            self._unlink(self.restore_file)
            self.on_restore()
        if self.exit_file.exists():
            self._unlink(self.exit_file)
            self.on_exit()

    def _unlink(self, path):
        try:
            path.unlink()
        except FileNotFoundError:
            pass
