@echo off
setlocal
title Disk Refresh & Bit-Rot Verifier (Read-Only)

set "EXE=%~dp0disk_refresh.exe"
if not exist "%EXE%" (
    echo [ERROR] disk_refresh.exe not found next to this script!
    echo Expected: "%EXE%"
    pause
    exit /b 1
)

if "%~1"=="" (
    "%EXE%"
) else (
    echo %~1 | findstr /b "-" >nul
    if errorlevel 1 (
        "%EXE%" -path "%~1" %2 %3 %4 %5 %6
    ) else (
        "%EXE%" %*
    )
)

set "RC=%ERRORLEVEL%"
echo.
if not "%RC%"=="0" (
    echo [!] Completed with warnings/errors (exit code %RC%). Review output above.
)
pause
exit /b %RC%
