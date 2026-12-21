# Create the venv, install dependencies, and prepare .env. Usage: .\scripts\setup.ps1
$ErrorActionPreference = "Stop"
Set-Location (Join-Path $PSScriptRoot "..")

if (-not (Test-Path .venv)) { python -m venv .venv }
. .\.venv\Scripts\Activate.ps1

python -m pip install --upgrade pip
pip install -e ".[dev]"          # Do not use pip install -U on LangGraph packages.
npm install
npm exec -- playwright install chromium

if (-not (Test-Path .env)) { Copy-Item .env.example .env; Write-Host "Criado .env: preencha as chaves." }
pip check
Write-Host "`nReady. Open in VS Code with: code ."
