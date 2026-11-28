@echo off
cd /d "%~dp0"
if not exist runtime.json (
  echo Please copy runtime.example.json to runtime.json and configure Python and model paths.
  pause
  exit /b 1
)
start "" http://127.0.0.1:5773
powershell -NoProfile -Command "$toneCueConfig = Get-Content -LiteralPath .\runtime.json -Raw | ConvertFrom-Json; & $toneCueConfig.python .\app.py"
pause
