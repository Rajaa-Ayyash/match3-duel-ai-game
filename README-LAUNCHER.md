# Match-3 Duel — Desktop Launcher

This package adds an original animated Qt desktop interface to the existing
`feature/automatic-launcher` branch. It does not replace existing launcher
modules, backend files, AI models, or the exported Godot game.

## Preview (no installation)

Open `launcher/ui/index.html` in a browser. The preview is explicitly marked
DESIGN PREVIEW. Prepare and Play demonstrate the visual states only.

## Run on Rajaa's Windows development machine

1. Extract the ZIP into `C:\Dev\Gaming\match3-duel-ai-game`.
   The new `launcher\gui.py`, `launcher\requirements-gui.txt`, and
   `launcher\ui\` should be inside your existing `launcher\` directory.
2. In the VS Code PowerShell terminal, from the repository root, run:

```powershell
python -m pip install -r .\launcher\requirements-gui.txt
python -m launcher.gui --game-path "C:\Dev\Gaming\match3-distribution\windows\game\Match3Duel.exe"
```

The GUI uses the packaged backend and Piper worker from your existing
`packaging\windows\dist` and calls `Launcher.prepare()`, `Launcher.play()`,
and `Launcher.shutdown()` from `launcher.main`. It does not reimplement the
AI provisioning logic. It requires the previously built Backend and Piper
Worker and the current launcher branch.

Use **Prepare game** to start the real setup. On first run there may be several
GB of downloads, depending on files already installed. Existing files should
be reused according to your existing provisioning logic. **Play Match-3 Duel**
becomes available after successful preparation. Closing the game shuts down
the services owned by the launcher. The launcher may then prepare again.

If setup fails, the error is displayed and you can retry. **Logs** opens the
application log directory. Close a running game normally before closing its
launcher. While setup is executing, closing is temporarily blocked to avoid
interrupting a download or leaving subprocesses behind.

The progress bar measures **completed preparation steps**, not a byte-weighted
percentage. Whenever your existing downloader emits a file percentage, a
separate transfer bar appears. Native Ollama pull progress currently remains
in the CLI; the relevant stage is marked Working until it completes.

### Development mode

Only if you want the source backend:
```powershell
python -m launcher.gui --development-backend --game-path "C:\Dev\Gaming\match3-distribution\windows\game\Match3Duel.exe"
```

### Distribution

This is the source integration and preview, not a final Windows installer or
macOS package. Before publishing, build the GUI as a native executable with
PyInstaller, include `launcher/ui` as bundled data and Qt WebEngine runtime
resources, and test on a fresh Windows machine. Build and test the separate
macOS package on macOS. No desktop GUI can be launched from the browser preview.

Fonts: Cormorant Garamond and Inter, both distributed under the SIL Open Font
License included in `launcher/ui/assets`. Game images are the supplied
Match-3 Duel screenshots.
