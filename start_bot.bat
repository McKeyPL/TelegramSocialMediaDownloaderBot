@echo off
setlocal
set "BOT_DIR=%~dp0."
set "PATH=%BOT_DIR%\tools\media;%PATH%"
set "BOT_PYTHON=%BOT_DIR%\.venv\Scripts\python.exe"
call "%BOT_DIR%\scripts\ensure_venv.bat" || exit /b 1
"%BOT_PYTHON%" "%BOT_DIR%\scripts\update_media_tools.py" || exit /b 1
"%BOT_PYTHON%" "%BOT_DIR%\run_bot.py" --data-dir "%BOT_DIR%" %*
exit /b %ERRORLEVEL%
