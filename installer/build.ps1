param([string]$Version = "0.1.0")
$ErrorActionPreference = "Stop"
Set-Location (Split-Path $PSScriptRoot -Parent)
New-Item -ItemType Directory -Force build,dist | Out-Null
$options = @('--noconfirm','--windowed','--onedir','--name','Launcher','--workpath','build/pyinstaller','--distpath','dist','--specpath','build','--paths','src','--add-data','installer/edition.txt:installer','--add-data','src/templates:templates','--add-data','src/static:static','--add-data','src/taxonomy.json:.','--hidden-import','defusedxml.ElementTree')
python -m PyInstaller @options installer/launcher.py
if ($LASTEXITCODE -ne 0) { throw "Launcher packaging failed." }
Copy-Item -Recurse sample_data dist/Launcher/sample_data -Force
Copy-Item -Recurse prompts dist/Launcher/prompts -Force
$iscc = Join-Path ${env:ProgramFiles(x86)} "Inno Setup 6/ISCC.exe"
if (!(Test-Path $iscc)) { $iscc = "ISCC.exe" }
& $iscc "/DReleaseVersion=$Version" installer/setup.iss
if ($LASTEXITCODE -ne 0) { throw "Installer compilation failed." }
