#Requires -Version 5.1
<#
    coco-ww-GB stealth launcher (flat layout edition)
    --------------------------------------------------
    扁平结构：main.py / config.py / ok / src / python 都在根目录，
    没有 ok-ww 的 data\apps\ok-ww\working 那一层。路径全部相对脚本自身。
    每次启动都会核对影子运行时；整包改名/搬家后自动把链接改指到新路径。

    用法：
      双击 "启动 coco-ww (隐蔽模式).bat"      正常启动（带自检）
      启动 ... .bat -SkipCheck                跳过自检，快 5~8 秒
      启动 ... .bat -NoLaunch                 只建影子 + 自检，不启动
      启动 ... .bat -Yes                      有暴露项也照常启动
      启动 ... .bat -Restore                  不再走影子（回到原版启动方式）
      启动 ... .bat -Restore -Purge           连同 stealthfw 包一起删掉
#>
[CmdletBinding()]
param(
    [switch]$Yes,
    [switch]$SkipCheck,
    [switch]$NoLaunch,
    [switch]$Restore,
    [switch]$Purge
)

$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$python = Join-Path $root 'python\python.exe'
$fwInit = Join-Path $root 'stealthfw\__init__.py'
$stateTxt = Join-Path $root 'stealth_shadow.txt'
$launch = Join-Path $root 'stealth_launch.cmd'

function Write-Step($text) { Write-Host "== $text ==" -ForegroundColor Cyan }
function Write-Ok($text)   { Write-Host "   [ok]   $text" -ForegroundColor Green }
function Write-Warn($text) { Write-Host "   [warn] $text" -ForegroundColor Yellow }
function Write-Bad($text)  { Write-Host "   [fail] $text" -ForegroundColor Red }

Write-Host ''
Write-Host '  coco-ww-GB stealth launcher' -ForegroundColor White
Write-Host '  ----------------------------' -ForegroundColor DarkGray

Write-Step 'locate install'
foreach ($required in @((Join-Path $root 'main.py'), $python, $fwInit)) {
    if (-not (Test-Path $required)) { Write-Bad "missing: $required"; exit 2 }
}
Write-Ok $root

$isAdmin = ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole(
    [Security.Principal.WindowsBuiltInRole]::Administrator)
if ($isAdmin) { Write-Ok 'administrator' }
elseif (-not $Yes) {
    Write-Bad 'not elevated: start through the .bat so it can ask for admin'
    exit 2
}

function Read-Shadow {
    if (-not (Test-Path -LiteralPath $stateTxt)) { return $null }
    $lines = @(Get-Content -LiteralPath $stateTxt -Encoding UTF8)
    if ($lines.Count -lt 3) { return $null }
    return [pscustomobject]@{ Host = $lines[0]; Loader = $lines[1]; App = $lines[2] }
}

if ($Restore -or $Purge) {
    Write-Step 'stop using the shadow runtime'
    $shadow = Read-Shadow
    if ($shadow) {
        foreach ($junction in @('app', 'Lib', 'DLLs', 'Scripts', 'tcl')) {
            $link = Join-Path (Split-Path -Parent $shadow.Host) $junction
            if (Test-Path $link) { cmd /c rmdir "$link" | Out-Null }
        }
        $shadowRoot = Split-Path -Parent $shadow.Host
        if (Test-Path $shadowRoot) {
            Remove-Item $shadowRoot -Recurse -Force -ErrorAction SilentlyContinue
            Write-Ok "removed $shadowRoot"
        }
    }
    foreach ($generated in @($launch, $stateTxt)) {
        if (Test-Path $generated) { Remove-Item $generated -Force; Write-Ok "removed $generated" }
    }
    if ($Purge) {
        foreach ($own in @((Join-Path $root 'stealth_main.py'), (Join-Path $root 'stealthfw'),
                           (Join-Path $root 'stealth.json'))) {
            if (Test-Path $own) { Remove-Item $own -Recurse -Force; Write-Ok "removed $own" }
        }
    }
    Write-Host ''
    Write-Host '  next start (original mode): python\pythonw.exe -X utf8 main.py' -ForegroundColor Green
    Write-Host '  back to stealth: 启动 coco-ww (隐蔽模式).bat' -ForegroundColor Green
    exit 0
}

Write-Step 'shadow runtime'
# 必须在 root 目录下调用 -m stealthfw（包就在那里）；PS 5.1 在 Stop 模式下会把
# 子进程 stderr 当终止性错误，所以临时切成 Continue，避免兜底逻辑被自己噎死。
function Invoke-FramePython {
    param([string[]]$Arguments)
    $lines = @()
    $code = -1
    $previous = $ErrorActionPreference
    $ErrorActionPreference = 'Continue'
    Push-Location $root
    try {
        $lines = @(& $python @Arguments 2>&1 | ForEach-Object { "$_" })
        $code = $LASTEXITCODE
    } catch {
        $lines = @("cannot run python.exe: $($_.Exception.Message)")
    } finally {
        Pop-Location
        $ErrorActionPreference = $previous
    }
    return [pscustomobject]@{ Code = $code; Lines = $lines }
}

# 每次启动都核对一遍。links 对时 repair 什么都不做；整包改名/搬家后指错时当场改指。
$repair = Invoke-FramePython @('-m', 'stealthfw', 'repair')
$shadow = Read-Shadow
$ready = ($repair.Code -eq 0) -and $shadow -and
         [IO.File]::Exists($shadow.Host) -and [IO.File]::Exists($shadow.Loader) -and
         [IO.Directory]::Exists($shadow.App) -and (Test-Path $launch)
if (-not $ready) {
    Write-Warn "first pass failed (exit=$($repair.Code)), retrying with --force"
    $repair = Invoke-FramePython @('-m', 'stealthfw', 'repair', '--force')
    $shadow = Read-Shadow
    $ready = ($repair.Code -eq 0) -and $shadow -and
             [IO.File]::Exists($shadow.Host) -and [IO.File]::Exists($shadow.Loader) -and
             [IO.Directory]::Exists($shadow.App) -and (Test-Path $launch)
}
if ($ready) {
    Write-Ok "host $($shadow.Host)"
    # Host exe neutralization (v2.0.2.21, ported from OKWW-GB): after rewriting the
    # version resource the hash no longer matches the original pythonw, so add the
    # shadow dir to Defender exclusions to hedge against antivirus false positives.
    # Only affects Defender; failure does not block launch.
    $shadowRoot = Split-Path -Parent $shadow.Host
    try {
        $existing = @()
        try {
            $existing = @((Get-MpPreference -ErrorAction Stop).ExclusionPath)
        } catch { }
        if ($existing -notcontains $shadowRoot) {
            Add-MpPreference -ExclusionPath $shadowRoot -ErrorAction Stop
            Write-Ok "defender exclusion: $shadowRoot"
        } else {
            Write-Ok "defender exclusion exists: $shadowRoot"
        }
    } catch {
        Write-Warn "defender exclusion not added (launch continues): $($_.Exception.Message)"
    }
} else {
    Write-Bad "shadow runtime not ready (python exit=$($repair.Code)). Real output:"
    $repair.Lines | Select-Object -First 30 | ForEach-Object { Write-Host "   $_" -ForegroundColor DarkGray }
    Write-Host ''
    Write-Host '   check order (most likely first):' -ForegroundColor White
    Write-Host '   1. antivirus blocked creating links or writing %LOCALAPPDATA% - add an exclusion'
    Write-Host '   2. path contains CJK characters or spaces - use a plain ASCII path'
    Write-Host '   3. disk almost full (link layout is nearly free; falls back to a real copy ~600MB only if link creation fails)'
    Write-Host '   4. shadow dir under %LOCALAPPDATA% was edited by hand - delete it'
    Write-Host ''
    exit 4
}

if ($SkipCheck) {
    Write-Step 'selfcheck skipped (-SkipCheck)'
} else {
    Write-Step 'selfcheck'
    $reportFile = Join-Path $env:TEMP ('~' + [guid]::NewGuid().ToString('N').Substring(0, 8) + '.json')
    try {
        Start-Process -FilePath $shadow.Host -WorkingDirectory $root -WindowStyle Hidden -Wait -ErrorAction Stop `
            -ArgumentList @('-X', 'utf8', '-m', 'stealthfw', 'selfcheck', '--json', '--out', "`"$reportFile`"")
    } catch {
        Write-Warn "selfcheck did not start: $($_.Exception.Message)"
    }
    if (-not (Test-Path $reportFile)) {
        Write-Warn 'no report produced (add -SkipCheck to skip)'
    } else {
        $report = Get-Content $reportFile -Raw -Encoding UTF8 | ConvertFrom-Json
        Remove-Item $reportFile -Force -ErrorAction SilentlyContinue
        foreach ($check in $report.checks) {
            $line = '{0,-20} {1}' -f $check.name, $check.detail
            if ($check.ok) { Write-Ok $line } else { Write-Bad $line }
        }
        $failures = @($report.failures)
        if ($failures.Count -eq 0) {
            Write-Ok 'no stable surface exposed'
        } else {
            Write-Bad "$($failures.Count) surface(s) still exposed"
            if (-not $Yes) {
                $answer = Read-Host '   start anyway? (y/N)'
                if ($answer -ne 'y' -and $answer -ne 'Y') { Write-Host '   cancelled.'; exit 3 }
            }
        }
        $ace = ($report.checks | Where-Object { $_.name -eq 'anti_cheat_present' }).detail
        if ($ace) { Write-Host "   ACE: $ace" -ForegroundColor DarkGray }
    }
}

if ($NoLaunch) {
    Write-Step 'no launch (-NoLaunch)'
    Write-Host "   manual start: $launch"
    exit 0
}

Write-Step 'start coco-ww-GB'
Start-Process -FilePath $launch -WorkingDirectory $root -WindowStyle Hidden
Start-Sleep -Seconds 5
$procName = [IO.Path]::GetFileNameWithoutExtension($shadow.Host)
$proc = Get-Process -Name $procName -ErrorAction SilentlyContinue | Select-Object -First 1
if ($proc) {
    Write-Ok "process $($proc.ProcessName).exe (PID $($proc.Id))"
    Write-Host "   image: $(try { $proc.Path } catch { 'access denied' })" -ForegroundColor DarkGray
    Write-Host "   title: $(if ($proc.MainWindowTitle) { $proc.MainWindowTitle } else { '(initialising)' })" -ForegroundColor DarkGray
} else {
    Write-Warn 'launch command sent, process not visible yet'
}

Write-Host ''
Write-Host '  kernel image-load callback / heap strings / behaviour statistics are' -ForegroundColor DarkYellow
Write-Host '  outside what a user-mode client can hide. This removes blacklist hits,' -ForegroundColor DarkYellow
Write-Host '  it does not guarantee the account stays safe.' -ForegroundColor DarkYellow
Write-Host ''
exit 0
