param([string]$Version = "0.1.0")
$ErrorActionPreference = "Stop"
$root = Split-Path $PSScriptRoot -Parent
Set-Location $root
New-Item -ItemType Directory -Force (Join-Path $root "build"), (Join-Path $root "dist") | Out-Null
$options = @(
    '--noconfirm', '--windowed', '--onedir', '--name', 'Launcher',
    '--workpath', (Join-Path $root 'build/pyinstaller'),
    '--distpath', (Join-Path $root 'dist'),
    '--specpath', (Join-Path $root 'build'),
    '--paths', (Join-Path $root 'src'),
    '--add-data', "$(Join-Path $PSScriptRoot 'edition.txt');installer",
    '--add-data', "$(Join-Path $root 'src/templates');templates",
    '--add-data', "$(Join-Path $root 'src/static');static",
    '--add-data', "$(Join-Path $root 'src/taxonomy.json');.",
    '--hidden-import', 'defusedxml.ElementTree'
)
python -m PyInstaller @options (Join-Path $PSScriptRoot 'launcher.py')
if ($LASTEXITCODE -ne 0) { throw "Launcher packaging failed." }
$launcher = Join-Path $root "dist/Launcher"
Copy-Item -Recurse (Join-Path $root "sample_data") (Join-Path $launcher "sample_data") -Force
Copy-Item -Recurse (Join-Path $root "prompts") (Join-Path $launcher "prompts") -Force
$iscc = Join-Path ${env:ProgramFiles(x86)} "Inno Setup 6/ISCC.exe"
if (!(Test-Path $iscc)) { $iscc = "ISCC.exe" }
& $iscc "/DReleaseVersion=$Version" (Join-Path $PSScriptRoot "setup.iss")
if ($LASTEXITCODE -ne 0) { throw "Installer compilation failed." }
