@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"
where pwsh >nul 2>nul
if %errorlevel%==0 (
    pwsh -NoLogo -NoProfile -ExecutionPolicy Bypass -File "%~dp0tools\record_ffmpeg.ps1" %*
) else (
    powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0tools\record_ffmpeg.ps1" %*
)
echo.
echo 录制器已结束。文件默认保存在 %~dp0captures\
pause
