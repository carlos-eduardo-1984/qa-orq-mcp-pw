# Sobe o servidor LangGraph. Uso: .\scripts\dev.ps1 [-Tunnel] [-Port 2024]
param([switch]$Tunnel, [int]$Port = 2024)
Set-Location (Join-Path $PSScriptRoot "..")
. .\.venv\Scripts\Activate.ps1
$args2 = @("dev", "--no-browser", "--port", $Port)
if ($Tunnel) { $args2 += "--tunnel" }
langgraph @args2
