# Match-3 Duel — macOS distribution

This add-on creates native builds for Apple Silicon (arm64) and Intel
(x86_64) using GitHub-hosted macOS runners. It does not rebuild the Godot
export, change the Windows build, or publish a GitHub Release.

## Prerequisites in the existing branch

The original repository must already have the animated launcher from commit
`021cb26` or newer, plus the macOS runtime integration in
`launcher/macos_runtime.py`, `launcher/runtime_manager.py`, and
`launcher/config.py`. The latter sets the frozen macOS payload root to
`Contents/Resources/match3`.

The original game's public export is downloaded from Raghad Sa'd Aldeen's
repository at the fixed commit
`b04e34fa33eb1a5012756190b7e367b9d6159fef`. The build compares the ZIP's
SHA-256 to the verified local original before unpacking. Nothing is written
to that repository.

## Build from Windows using GitHub Actions

Extract the supplied integration ZIP into the existing project root.
Commit the macOS runtime changes and the new macOS packaging files,
including `.github/workflows/build-macos.yml`, to branch
`feature/automatic-launcher`. A push to this branch affecting those paths
starts the two macOS jobs. If Actions is disabled, enable it in the repository.

The workflow verifies the original game contains the targeted architecture,
installs native build dependencies, builds the FastAPI backend, Piper worker,
Whisper CLI and animated Qt launcher, adds the game inside the app bundle,
and performs native command-line and backend health tests. Successful jobs
produce two artifacts. Each artifact contains the distributable ZIP and its
SHA-256 file:

- `Match3Duel-macOS-arm64.zip` (Apple Silicon)
- `Match3Duel-macOS-x86_64.zip` (Intel)

On the GitHub Actions run, download the artifact for each architecture,
extract the Actions outer wrapper, and retain the inner ZIP. These inner
archives are the files for a future GitHub Release (not the outer
artifact wrapper). The workflow intentionally does not publish a release.

Standard public-repository runners have no compute charge. Private
repositories may draw from the account's included Actions minutes and incur
charges if that allowance is exceeded; check the repository's billing and
Actions eligibility before running.

### Optional extended AI test

The default build includes native CLI/import, package-path, code-signing,
archive, and FastAPI health checks. It deliberately does not pull multi-GB
AI models during each build.

To add a clean-cache end-to-end smoke test of actual English/Arabic speech
synthesis, recognition, chat, and post-match analysis, set the GitHub
repository Actions variable `MATCH3_FULL_AI_SMOKE` to `true` and rerun the
workflow (or select the workflow_dispatch input when available on the
default branch). This can take considerably longer and downloads several GB.
The extended test still does not test actual GUI gameplay or microphone
hardware.

For local macOS builds with Python 3.12, git, Xcode command-line tools and
CMake installed:
```bash
bash packaging/macos/build_macos.sh "$(uname -m)"
```

Set `MATCH3_GAME_ZIP` to the path to the original downloaded Mac export if
you want to reuse that local copy instead of downloading it again.

## User acceptance checks before publishing

Test each supported architecture on an actual Mac with macOS 14 or newer:
1. Extract the correct ZIP on macOS with Finder.
2. Open Match3DuelLauncher.app, then click Prepare game.
3. Wait for all eight steps. Internet access and several GB of free disk
   space are needed for the first AI setup.
4. Play the game. Check Lumi text and voice in English and Arabic and grant
   the OS microphone permission when prompted.
5. Complete a match and inspect the analysis screen.
6. Close the game; launcher-owned services should stop.
7. Start again and verify existing downloads are reused.

This is an ad-hoc-signed academic build, not a notarized or App Store app.
macOS may warn about an unidentified developer. Do not disable Gatekeeper
or other system-wide security checks. A trusted tester should follow Apple's
normal instructions for reviewing an unnotarized app, if their device policy
allows it. If the app is blocked or damaged, report the actual warning rather
than trying to bypass it. A Developer ID signature and notarization would be
needed for smoother public distribution.

Before public distribution, review third-party redistribution obligations.
The app embeds Qt/PySide6, Python, the Godot export, Piper/ONNX Runtime,
FastAPI dependencies, and Whisper. Ollama and voice/AI models download at
runtime. Keep required notices and licenses and satisfy the applicable
license terms for all bundled components.

## Technical layout

```
Match3DuelLauncher.app/
  Contents/
    MacOS/Match3DuelLauncher
    Frameworks/                 # PyInstaller / Qt
    Resources/
      launcher/ui/              # Shared animated Windows UI
      match3/
        game/Match3Duel.app
        ai-backend/Backend
        ai-backend/_internal/
        ai-backend/Modelfile
        runtime/piper/PiperWorker
        runtime/piper/_internal/
        runtime/whisper/whisper-cli
```

For on-device AI, macOS caches are stored under
`~/Library/Application Support/Match3Duel` and Ollama's model storage.
No Python or developer tooling is required for the end user.
