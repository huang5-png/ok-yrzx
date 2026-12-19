<#
录屏脚本（Windows / ffmpeg）：默认 gdigrab 桌面捕获 + NVENC，失败可手动选 x264。

用法：
  pwsh -NoProfile -ExecutionPolicy Bypass -File tools\record_ffmpeg.ps1
      等待按 F10 开始；再按 F10 正常结束并写出 MP4。
  ... -AutoStart -Seconds 20
      立即录制 20 秒后自动结束（适合命令行/测试）。
  ... -Fps 60 -Encoder nvenc -OutputDir D:\my_demo

说明：视频只录画面，不含系统/游戏声音；鼠标指针默认不录制。
      录制会抓取整个前台桌面，请先关闭聊天/浏览器等隐私窗口。
#>
param(
    [string]$OutputDir = "",
    [ValidateSet(24, 30, 60)]
    [int]$Fps = 30,
    [ValidateSet("auto", "nvenc", "x264")]
    [string]$Encoder = "auto",
    [ValidateRange(0, 7200)]
    [int]$Seconds = 0,
    [int]$Countdown = 0,
    [switch]$AutoStart
)

$ErrorActionPreference = "Stop"

$ffmpeg = if ($env:FFMPEG_PATH) { $env:FFMPEG_PATH } else { "C:\ffmpeg\bin\ffmpeg.exe" }
if (-not (Test-Path -LiteralPath $ffmpeg)) {
    $found = Get-Command ffmpeg -ErrorAction SilentlyContinue
    if ($found) { $ffmpeg = $found.Source } else { throw "找不到 ffmpeg.exe，请安装或设置 FFMPEG_PATH" }
}

$projectRoot = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot ".."))
if (-not $OutputDir) { $OutputDir = Join-Path $projectRoot "captures" }
$OutputDir = [IO.Path]::GetFullPath($OutputDir)
New-Item -ItemType Directory -Force -Path $OutputDir | Out-Null

Add-Type -TypeDefinition @"
using System;
using System.Runtime.InteropServices;
public static class OkYrzxRecorderKey {
    [DllImport("user32.dll")]
    public static extern short GetAsyncKeyState(int virtualKey);
}
"@

function Test-F10 {
    # VK_F10 = 0x79. High bit set means the key is currently held globally.
    return (([int][OkYrzxRecorderKey]::GetAsyncKeyState(0x79)) -band 0x8000) -ne 0
}

function Resolve-Encoder([string]$requested) {
    $list = (& $ffmpeg -hide_banner -encoders 2>$null | Out-String)
    $hasNvenc = $list -match "h264_nvenc"
    if ($requested -eq "nvenc" -and -not $hasNvenc) { throw "此 ffmpeg 不支持 h264_nvenc" }
    if ($requested -eq "auto") {
        if ($hasNvenc) { return "nvenc" } else { return "x264" }
    }
    return $requested
}

$chosen = Resolve-Encoder $Encoder
$timestamp = Get-Date -Format "yyyy-MM-dd_HH-mm-ss"
$outPath = Join-Path $OutputDir "ok-yrzx-$timestamp.mp4"
$logPath = [IO.Path]::ChangeExtension($outPath, ".log")
$encArgs = if ($chosen -eq "nvenc") {
    "-c:v h264_nvenc -preset p4 -tune hq -rc vbr -cq 19 -b:v 0 -maxrate 30M -bufsize 60M -pix_fmt yuv420p -g $($Fps * 2)"
} else {
    "-c:v libx264 -preset veryfast -crf 20 -pix_fmt yuv420p -g $($Fps * 2)"
}
$argLine = "-hide_banner -loglevel warning -nostats -y -thread_queue_size 512 -f gdigrab -framerate $Fps -draw_mouse 0 -i desktop $encArgs -r $Fps -movflags +faststart -an `"$outPath`""

Write-Host "ok-yrzx ffmpeg 录屏器"
Write-Host "  ffmpeg : $ffmpeg"
Write-Host "  编码器 : $chosen | $Fps fps | 2560x1440 桌面"
Write-Host "  输出   : $outPath"
if ($AutoStart) {
    if ($Countdown -gt 0) {
        Write-Host "倒计时 $Countdown 秒后自动开始..."
        Start-Sleep -Seconds $Countdown
    }
} else {
    Write-Host "`n等待按 F10 开始录制（全局热键，不需要切回本窗口）..."
    $wasDown = $false
    while ($true) {
        $down = Test-F10
        if ($down -and -not $wasDown) { break }
        $wasDown = $down
        Start-Sleep -Milliseconds 80
    }
}

$psi = New-Object System.Diagnostics.ProcessStartInfo
$psi.FileName = $ffmpeg
$psi.Arguments = $argLine
$psi.UseShellExecute = $false
$psi.CreateNoWindow = $true
$psi.RedirectStandardInput = $true
$psi.RedirectStandardError = $true
$proc = New-Object System.Diagnostics.Process
$proc.StartInfo = $psi
[void]$proc.Start()
$errTask = $proc.StandardError.ReadToEndAsync()
$startedAt = Get-Date
$deadline = if ($Seconds -gt 0) { $startedAt.AddSeconds($Seconds) } else { $null }
Write-Host "● 正在录制... 再按 F10 正常停止。" + $(if ($deadline) { "（将在 $Seconds 秒后自动停止）" } else { "" })
$wasDown = $true
$stopReason = ""
$finishedNormally = $false

try {
    while (-not $proc.HasExited) {
        $down = Test-F10
        if ($down -and -not $wasDown) { $stopReason = "F10"; break }
        $wasDown = $down
        if ($deadline -and (Get-Date) -ge $deadline) { $stopReason = "定时"; break }
        Start-Sleep -Milliseconds 80
    }
    if (-not $proc.HasExited) {
        Write-Host "■ 收到停止($stopReason)，正在封装 MP4..."
        # ffmpeg interactive 'q' flushes final frames and writes the moov atom.
        $proc.StandardInput.WriteLine("q")
        $proc.StandardInput.Flush()
        if (-not $proc.WaitForExit(15000)) {
            Write-Warning "ffmpeg 15秒内未退出，强制结束（文件可能不完整）"
            $proc.Kill()
            [void]$proc.WaitForExit(5000)
        }
    }
    $finishedNormally = $true
} finally {
    if ($proc -and -not $proc.HasExited) {
        try {
            $proc.StandardInput.WriteLine("q")
            $proc.StandardInput.Flush()
            [void]$proc.WaitForExit(8000)
        } catch {}
        if (-not $proc.HasExited) { try { $proc.Kill() } catch {} }
    }
    $stderrText = ""
    if ($errTask) {
        try { $stderrText = $errTask.Result } catch {}
    }
    if ($stderrText) {
        [IO.File]::WriteAllText($logPath, $stderrText, [Text.UTF8Encoding]::new($false))
    }
    if ($proc) {
        $elapsed = (Get-Date) - $startedAt
        if ($finishedNormally -and $proc.ExitCode -eq 0 -and (Test-Path -LiteralPath $outPath) -and (Get-Item -LiteralPath $outPath).Length -gt 0) {
            $sizeMb = [Math]::Round((Get-Item -LiteralPath $outPath).Length / 1MB, 2)
            Write-Host "`n✓ 录制完成：$outPath"
            Write-Host "  时长约 $([Math]::Round($elapsed.TotalSeconds,1)) 秒 | 大小 $sizeMb MB | 编码 $chosen"
            if (Test-Path -LiteralPath $logPath) { Write-Host "  编码器诊断：$logPath" }
        } else {
            Write-Warning "录制未正常完成（ffmpeg exit=$($proc.ExitCode)）。请查看：$logPath"
            if ($stderrText) {
                Write-Host ($stderrText -split "`r?`n" | Select-Object -Last 6 | Out-String)
                [IO.File]::WriteAllText($logPath, $stderrText, [Text.UTF8Encoding]::new($false))
            }
        }
    }
}
