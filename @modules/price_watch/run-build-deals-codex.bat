@echo off
REM AI Web-Auto - Codex build-deals check. Double-click to run. This is separate from the existing scheduled Claude task.
REM   1) one price-watch cycle: eBay only (Buy It Now + auctions)
REM      -> dashboard with the opportunity banner (offers at or under each deal price get a check mark + chime)
REM   2) config_check: selectable eBay listings priced with the 64GB options SELECTED on the listing page
REM   3) Codex (local analysis) analyzes and writes the HTML report, which then opens
REM Read-only: nothing is bought, bid on, carted or messaged. The deal monitor page reads the STEP lines of the log.
REM Needs: Chrome open with AI Web-Auto loaded (unpacked), window not hidden.
REM The ws-port.txt override tells the extension to switch to port 8767 automatically.
setlocal
cd /d "%~dp0..\.."
if /i not "%~1"=="--guarded" (
  venv\Scripts\python @modules\price_watch\run_guard.py run-build-deals-codex.bat
  exit /b
)
set PYTHONIOENCODING=utf-8
set PORTFILE=ai-web-auto-extension\ws-port.txt
echo 8767> "%PORTFILE%"
for /f %%i in ('powershell -NoProfile -Command "Get-Date -Format yyyy-MM-dd-HHmm"') do set TS=%%i
set D=@modules\price_watch\@downloads
set W=%D%\watch-build-deals
set OUTDIR=%D%\build-deals-codex-reports
if not exist "%OUTDIR%" mkdir "%OUTDIR%"
set LOG=%OUTDIR%\run-%TS%.log
set REPORT=%OUTDIR%\report-%TS%.html
echo [%date% %time%] build-deals run %TS% > "%LOG%"

echo STEP 1/3 price watch: eBay >> "%LOG%"
venv\Scripts\python @modules\price_watch\price_watch.py @modules\price_watch\watches\build-deals.json --once --port 8767 >> "%LOG%" 2>&1
echo price_watch exit code %errorlevel% >> "%LOG%"
echo STEP 2/3 config check: selectable eBay listings priced with the 64GB options selected >> "%LOG%"
venv\Scripts\python @modules\price_watch\config_check.py @modules\price_watch\watches\build-deals.json --port 8767 >> "%LOG%" 2>&1
echo config_check exit code %errorlevel% >> "%LOG%"
if exist "%W%\compare.json" copy /y "%W%\compare.json" "%OUTDIR%\compare-%TS%.json" > nul

echo STEP 3/3 Codex analysis and report >> "%LOG%"
REM Prefer the newer Codex bundled with the VS Code extension; fall back to the npm CLI.
set "CODEX=%APPDATA%\npm\codex.cmd"
for /f "delims=" %%F in ('dir /b /ad /o-n "%USERPROFILE%\.vscode\extensions\openai.chatgpt-*" 2^>nul') do if not defined CODEX_BUNDLED if exist "%USERPROFILE%\.vscode\extensions\%%F\bin\windows-x86_64\codex.exe" set "CODEX_BUNDLED=%USERPROFILE%\.vscode\extensions\%%F\bin\windows-x86_64\codex.exe"
if defined CODEX_BUNDLED set "CODEX=%CODEX_BUNDLED%"
(type @modules\price_watch\build-deals-analysis-codex.md & echo. & echo REPORT_PATH=%REPORT% & echo RUN_LOG=%LOG%) | call "%CODEX%" exec --sandbox workspace-write -c approval_policy=never --color never - >> "%LOG%" 2>&1
echo codex exit code %errorlevel% >> "%LOG%"

if exist "%REPORT%" (start "" "%REPORT%") else (start "" "%W%\dashboard.html")
echo DONE %date% %time% >> "%LOG%"
endlocal
