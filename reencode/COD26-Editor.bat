@echo off
rem Live mode: retrieves the current players folder, then opens the editor in the browser.
rem Extra arguments pass through, for example --players PATH, --data PATH, --account ID or --no-browser.
title COD26 settings editor - use Close app in the page or press Ctrl+C to stop
cd /d "%~dp0"
set "PY=python"
where python >nul 2>nul || set "PY=py -3"
%PY% -B menu_editor.py %*
echo.
echo Editor stopped.
pause
