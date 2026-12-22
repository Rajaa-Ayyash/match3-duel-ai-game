#!/usr/bin/env bash
# Run on a native macOS host, never on Windows. No paid signing identity required.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
HERE="$ROOT/packaging/macos"
DIST="$HERE/dist"
BUILD="$HERE/build"
ARCH="$(uname -m)"
EXPECTED_ARCH="${1:-$ARCH}"
PYTHON="${PYTHON:-python3}"
PYINSTALLER_VERSION="6.22.3"
PIPER_VERSION="1.9.2"
QT_VERSION="6.12.1"
WHISPER_VERSION="v1.9.2"

GAME_COMMIT="b04e34fa33eb1a5012756190b7e367b9d6159fef"
GAME_SHA256="2fb45f50b4bc21d47073103761b7fe583d08155e0ec1e1151cd143c23afc33c6"
GAME_URL="https://raw.githubusercontent.com/RaghadSadAldeen/match3-duel/${GAME_COMMIT}/downloads/Match3Duel-macOS.zip"

if [[ "$(uname -s)" != "Darwin" || "$ARCH" != "$EXPECTED_ARCH" ]]; then
    echo "Native macOS $EXPECTED_ARCH is required; current architecture: $ARCH" >&2
    exit 1
fi
case "$ARCH" in arm64|x86_64) ;; *) echo "Unsupported architecture" >&2; exit 1;; esac
if [[ "$("$PYTHON" -c 'import platform; print(platform.machine())')" != "$ARCH" ]]; then
    echo "Python must have the same architecture as the runner." >&2
    exit 1
fi
export MACOSX_DEPLOYMENT_TARGET=14.0
export PYTHONUTF8=1
mkdir -p "$DIST" "$BUILD" "$BUILD/venvs" "$BUILD/inputs" "$BUILD/game"

echo "=== 1/7: Retrieve and validate the existing Godot export ==="
GAME_ZIP="${MATCH3_GAME_ZIP:-$BUILD/inputs/Match3Duel-macOS.zip}"
if [[ ! -f "$GAME_ZIP" ]]; then
    curl --fail --location --retry 3 --connect-timeout 30 \
        --output "$GAME_ZIP.part" "$GAME_URL"
    mv "$GAME_ZIP.part" "$GAME_ZIP"
fi
printf '%s  %s\n' "$GAME_SHA256" "$GAME_ZIP" | shasum -a 256 -c -
# The input is the pinned, verified archive from the team's existing export.
rm -rf "$BUILD/game/Match-3 Duel.app" "$BUILD/game/Match3Duel.app"
ditto -x -k "$GAME_ZIP" "$BUILD/game"
GAME="$BUILD/game/Match-3 Duel.app"
if [[ ! -d "$GAME" ]]; then
    echo "Expected 'Match-3 Duel.app' in the original export." >&2
    exit 1
fi
GAME_PLIST="$GAME/Contents/Info.plist"
GAME_NAME="$(/usr/libexec/PlistBuddy -c 'Print :CFBundleExecutable' "$GAME_PLIST")"
[[ "$GAME_NAME" != */* && -n "$GAME_NAME" ]]
GAME_BIN="$GAME/Contents/MacOS/$GAME_NAME"
test -f "$GAME_BIN"
chmod u+x "$GAME_BIN"
lipo "$GAME_BIN" -verify_arch "$ARCH"
if ! /usr/libexec/PlistBuddy -c 'Print :NSMicrophoneUsageDescription' "$GAME_PLIST" >/dev/null 2>&1; then
    /usr/libexec/PlistBuddy \
        -c 'Add :NSMicrophoneUsageDescription string Lumi voice chat uses your microphone.' "$GAME_PLIST"
fi
# The app is a student build; use an ad-hoc signature (not notarization).
# Preserve the existing entitlements if the exported binary already had them.
codesign --force --sign - --preserve-metadata=entitlements "$GAME"
codesign --verify --strict "$GAME"
if [[ -f "$GAME/Contents/Resources/icon.icns" ]]; then
    export MATCH3_GAME_ICON="$GAME/Contents/Resources/icon.icns"
fi

make_venv() {
    local path="$1"
    "$PYTHON" -m venv "$path"
    "$path/bin/python" -m pip install --disable-pip-version-check --upgrade pip
}
build_spec() {
    local python="$1" spec="$2" name="$3"
    "$python" -m PyInstaller --noconfirm --clean \
        --distpath "$DIST" --workpath "$BUILD/pyinstaller/$name" "$spec"
}

echo "=== 2/7: Native FastAPI backend ==="
make_venv "$BUILD/venvs/backend"
BACKEND_PY="$BUILD/venvs/backend/bin/python"
"$BACKEND_PY" -m pip install --disable-pip-version-check \
    -r "$ROOT/ai-backend/requirements.lock.txt" \
    "pyinstaller==$PYINSTALLER_VERSION"
# The existing Backend.spec uses platform-independent options, not .exe paths.
(
    cd "$ROOT/ai-backend"
    build_spec "$BACKEND_PY" "$ROOT/packaging/windows/Backend.spec" Backend
)
test -x "$DIST/Backend/Backend"
lipo "$DIST/Backend/Backend" -verify_arch "$ARCH"

echo "=== 3/7: Native Piper worker ==="
make_venv "$BUILD/venvs/piper"
PIPER_PY="$BUILD/venvs/piper/bin/python"
"$PIPER_PY" -m pip install --disable-pip-version-check \
    "piper-tts==$PIPER_VERSION" "onnxruntime" "pyinstaller==$PYINSTALLER_VERSION"
"$PIPER_PY" -c "from piper_tts import PiperVoice, SynthesisConfig; import onnxruntime; print('Piper imports OK')"
build_spec "$PIPER_PY" "$HERE/PiperWorker.spec" PiperWorker
test -x "$DIST/PiperWorker/PiperWorker"
lipo "$DIST/PiperWorker/PiperWorker" -verify_arch "$ARCH"

echo "=== 4/7: Build a portable CPU Whisper CLI ==="
WHISPER_SOURCE="$BUILD/whisper-src"
WHISPER_BUILD="$BUILD/whisper-build"
if [[ ! -d "$WHISPER_SOURCE/.git" ]]; then
    git clone --depth 1 --branch "$WHISPER_VERSION" \
        https://github.com/ggml-org/whisper.cpp.git "$WHISPER_SOURCE"
fi
test "$(git -C "$WHISPER_SOURCE" describe --tags --exact-match HEAD)" = "$WHISPER_VERSION"
cmake -S "$WHISPER_SOURCE" -B "$WHISPER_BUILD" \
    -DCMAKE_BUILD_TYPE=Release \
    -DCMAKE_OSX_DEPLOYMENT_TARGET=14.0 \
    -DCMAKE_OSX_ARCHITECTURES="$ARCH" \
    -DBUILD_SHARED_LIBS=OFF \
    -DGGML_NATIVE=OFF \
    -DGGML_BACKEND_DL=OFF \
    -DGGML_METAL=OFF \
    -DGGML_OPENMP=OFF \
    -DGGML_BLAS=OFF \
    -DWHISPER_BUILD_TESTS=OFF \
    -DWHISPER_BUILD_SERVER=OFF \
    -DWHISPER_BUILD_EXAMPLES=ON
cmake --build "$WHISPER_BUILD" --config Release --target whisper-cli --parallel 3
WHISPER="$WHISPER_BUILD/bin/whisper-cli"
test -x "$WHISPER"
lipo "$WHISPER" -verify_arch "$ARCH"
# Only system dynamic libraries may remain because the launcher copies the
# executable into the player's Application Support folder.
otool -L "$WHISPER"
if otool -L "$WHISPER" | tail -n +2 | awk 'NF {print $1}' | grep -Ev '^(/usr/lib/|/System/Library/)' ; then
    echo "Whisper has non-system dynamic dependencies; cannot bundle as a single CLI." >&2
    exit 1
fi
codesign --force --sign - "$WHISPER"
mkdir -p "$DIST/WhisperRuntime"
cp -p "$WHISPER" "$DIST/WhisperRuntime/whisper-cli"

echo "=== 5/7: Build the original animated launcher as a macOS app ==="
make_venv "$BUILD/venvs/gui"
GUI_PY="$BUILD/venvs/gui/bin/python"
"$GUI_PY" -m pip install --disable-pip-version-check \
    "PySide6==$QT_VERSION" "pyinstaller==$PYINSTALLER_VERSION" "certifi"
build_spec "$GUI_PY" "$HERE/Match3DuelLauncher.spec" Launcher
APP="$DIST/Match3DuelLauncher.app"
test -x "$APP/Contents/MacOS/Match3DuelLauncher"
lipo "$APP/Contents/MacOS/Match3DuelLauncher" -verify_arch "$ARCH"

echo "=== 6/7: Assemble the full self-contained app ==="
# config.py resolves this exact directory when launched inside Contents/MacOS.
# Keeping the payload inside the app avoids relying on sibling directories.
PAYLOAD="$APP/Contents/Resources/match3"
mkdir -p "$PAYLOAD/game" "$PAYLOAD/ai-backend" \
    "$PAYLOAD/runtime/piper" "$PAYLOAD/runtime/whisper"
ditto "$GAME" "$PAYLOAD/game/Match3Duel.app"
ditto "$DIST/Backend" "$PAYLOAD/ai-backend"
cp "$ROOT/ai-backend/Modelfile" "$PAYLOAD/ai-backend/Modelfile"
ditto "$DIST/PiperWorker" "$PAYLOAD/runtime/piper"
cp -p "$DIST/WhisperRuntime/whisper-cli" "$PAYLOAD/runtime/whisper/whisper-cli"
cp "$WHISPER_SOURCE/LICENSE" "$PAYLOAD/runtime/whisper/LICENSE"
test -d "$PAYLOAD/ai-backend/_internal/knowledge"
test -d "$PAYLOAD/ai-backend/_internal/prompts"
test -d "$PAYLOAD/runtime/piper/_internal"
test -f "$PAYLOAD/game/Match3Duel.app/Contents/Info.plist"
# PyInstaller already signs its collected Mach-O files and Qt helper bundles.
# After adding resources, re-seal the top-level app.
codesign --force --sign - "$APP"
codesign --verify --deep --strict "$APP"

echo "=== 7/7: Native smoke tests and release ZIP ==="
"$PYTHON" "$HERE/smoke_macos.py" "$APP"
# Optional clean-cache AI/model integration (expensive; opt in via CI).
if [[ "${MATCH3_FULL_AI_SMOKE:-false}" == "true" ]]; then
    "$GUI_PY" "$HERE/smoke_macos.py" "$APP" --full-ai
fi
RELEASE_DIR="$DIST/release"
mkdir -p "$RELEASE_DIR"
ZIP="$RELEASE_DIR/Match3Duel-macOS-$ARCH.zip"
rm -f "$ZIP" "$ZIP.sha256"
# ditto preserves executable permissions and symlinks in the Qt app bundle.
ditto -c -k --sequesterRsrc --keepParent "$APP" "$ZIP"
unzip -tq "$ZIP"
# Confirm the final archive can be moved/extracted and still resolve its payload.
VERIFY_DIR="$(mktemp -d "$BUILD/verify-package.XXXXXX")"
trap 'rm -rf "$VERIFY_DIR"' EXIT
ditto -x -k "$ZIP" "$VERIFY_DIR"
VERIFY_APP="$VERIFY_DIR/Match3DuelLauncher.app"
codesign --verify --deep --strict "$VERIFY_APP"
"$VERIFY_APP/Contents/MacOS/Match3DuelLauncher" --verify-package
"$VERIFY_APP/Contents/MacOS/Match3DuelLauncher" --verify-download-tls
rm -rf "$VERIFY_DIR"
trap - EXIT
(
    cd "$RELEASE_DIR"
    shasum -a 256 "$(basename "$ZIP")" > "$(basename "$ZIP").sha256"
)
ls -lh "$ZIP" "$ZIP.sha256"
echo "macOS package generated and native CLI/health checks passed."
echo "A real Mac gameplay and microphone test is still required before final release."
