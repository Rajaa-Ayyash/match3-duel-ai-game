$ErrorActionPreference = "Stop"

$RootDir = (
    Resolve-Path "$PSScriptRoot\..\.."
).Path

$Python = Join-Path `
    $RootDir `
    "ai-backend\.venv\Scripts\python.exe"

$SpecFile = Join-Path `
    $PSScriptRoot `
    "Backend.spec"

$DistDir = Join-Path `
    $PSScriptRoot `
    "dist"

$BuildDir = Join-Path `
    $PSScriptRoot `
    "build"

if (-not (Test-Path $Python)) {
    throw "Backend Python environment not found."
}

if (-not (Test-Path $SpecFile)) {
    throw "Backend.spec not found."
}

Write-Host "========================================"
Write-Host "Building Match-3 Duel AI Backend"
Write-Host "========================================"

Push-Location (Join-Path $RootDir "ai-backend")

try {

    & $Python -m PyInstaller `
        --noconfirm `
        --clean `
        --distpath $DistDir `
        --workpath $BuildDir `
        $SpecFile

    if ($LASTEXITCODE -ne 0) {
        throw "Backend build failed."
    }

}
finally {
    Pop-Location
}

$BackendExe = Join-Path `
    $DistDir `
    "Backend\Backend.exe"

if (-not (Test-Path $BackendExe)) {
    throw "Backend.exe was not generated."
}

Write-Host ""
Write-Host "Backend build completed successfully."
Write-Host "Executable: $BackendExe"