<#
    unlock_mf253v.ps1  -  ZTE MF253V (Mezon) LTE band unlock
    -----------------------------------------------------------------
    Removes the Mezon TDD-only band lock (B38+B40) on a ZTE MF253V by
    widening the LTE band mask via the modem's AT command interface.
    Reversible, does not touch IMEI/calibration. Backs up EFS first.

    USAGE (right-click the .bat, or from PowerShell):
        .\unlock_mf253v.ps1                 # apply default mask (Option A)
        .\unlock_mf253v.ps1 -Mask 1a0080800c5   # apply a custom hex mask
        .\unlock_mf253v.ps1 -Revert         # restore the saved original mask
        .\unlock_mf253v.ps1 -Yes            # skip the confirmation prompt
        .\unlock_mf253v.ps1 -SkipBackup     # skip the EFS backup (not advised)

    Requires: ZTE USB driver installed (see tools\drivers), modem on USB,
    powered on. The modem must expose the ZTE AT + Diagnostics COM ports
    (the MF253V does this by default; hardened units like the MF920V do not).
#>
[CmdletBinding()]
param(
    [string]$Mask = 'a0000800c5',   # Option A: B1+B3+B7+B8+B20 + B38+B40
    [switch]$Revert,
    [switch]$Yes,
    [switch]$SkipBackup
)

$ErrorActionPreference = 'Stop'
$qtools    = Join-Path $PSScriptRoot 'tools\qtools'
$backupDir = Join-Path $PSScriptRoot 'backup'
$null = New-Item -ItemType Directory -Force -Path $backupDir

function Info($m){ Write-Host $m -ForegroundColor Cyan }
function Ok($m){ Write-Host $m -ForegroundColor Green }
function Warn($m){ Write-Host $m -ForegroundColor Yellow }
function Die($m){ Write-Host $m -ForegroundColor Red; exit 1 }

function Decode-Mask([string]$hex){
    try { $v=[Convert]::ToUInt64($hex,16) } catch { return $hex }
    $b=@(); for($n=1;$n -le 43;$n++){ if( ($v -shr ($n-1)) -band 1 ){ $b+="B$n" } }
    if($b.Count){ return ($b -join '+') } else { return '(none)' }
}

# --- Send AT commands to a COM port and return the combined response text ---
function Send-AT([string]$port,[string[]]$cmds,[int]$ms=1200){
    $sp = New-Object System.IO.Ports.SerialPort $port,115200,None,8,one
    $sp.ReadTimeout=2000; $sp.WriteTimeout=2000; $sp.DtrEnable=$true; $sp.RtsEnable=$true
    try{
        $sp.Open(); Start-Sleep -Milliseconds 200; try{$sp.DiscardInBuffer()}catch{}
        $out=''
        foreach($c in $cmds){
            $sp.Write("$c`r"); Start-Sleep -Milliseconds $ms
            $chunk=''; try{ while($sp.BytesToRead -gt 0){ $chunk+=$sp.ReadExisting(); Start-Sleep -Milliseconds 70 } }catch{}
            $out += "$chunk`n"
        }
        return $out
    } catch { return "PORTERR: $($_.Exception.Message)" }
    finally { if($sp.IsOpen){$sp.Close()}; $sp.Dispose() }
}

# --- Find the ZTE AT/modem COM port (the one whose ATI says MF253) ---
function Find-ATPort {
    foreach($p in ([System.IO.Ports.SerialPort]::GetPortNames() | Sort-Object)){
        $r = Send-AT $p @('ATI') 600
        if($r -match 'MF253'){ return $p }
    }
    return $null
}

# --- Find the ZTE Diagnostics COM number (for qefs backup) ---
function Find-DiagNumber {
    $d = Get-CimInstance Win32_PnPEntity -EA SilentlyContinue |
         Where-Object { $_.Name -match 'ZTE Diagnostics Interface \(COM(\d+)\)' }
    if($d -and $d.Name -match '\(COM(\d+)\)'){ return [int]$Matches[1] }
    return $null
}

function Read-Mask([string]$port){
    $r = Send-AT $port @('AT+ZNLOCKBAND?')
    if($r -match '\+ZNLOCKBAND:\s*([0-9a-fA-F]+)\s*,\s*([0-9a-fA-F]+)'){ return $Matches[1] }
    return $null
}

Write-Host ''
Info '=== ZTE MF253V (Mezon) band-unlock ==='

# 1) Locate the modem
Info 'Locating the ZTE AT port...'
$at = Find-ATPort
if(-not $at){ Die 'No ZTE MF253V AT port found. Install the driver (tools\drivers), connect the modem, power it on, and retry.' }
$info = Send-AT $at @('ATI','AT+CGSN')
$imei = ''; if($info -match '(\d{15})'){ $imei = $Matches[1] }
Ok "Found MF253V on $at  (IMEI: $imei)"

# 2) Read current mask
$cur = Read-Mask $at
if(-not $cur){ Die "Could not read AT+ZNLOCKBAND? on $at." }
Info ("Current band lock : $cur  =  " + (Decode-Mask $cur))

# 3) Save the original mask once (never overwrite an existing record)
$origFile = Join-Path $backupDir ("original_mask_{0}.txt" -f ($(if($imei){$imei}else{'unknown'})))
if(-not (Test-Path $origFile)){
    "ORIGINAL AT+ZNLOCKBAND (before any change): $cur   [$(Decode-Mask $cur)]`nIMEI: $imei`nSaved: $(Get-Date -Format s)" |
        Set-Content -Encoding utf8 $origFile
    Ok "Saved original mask -> $origFile"
} else {
    Warn "Original-mask record already exists -> $origFile (kept)"
}

# 4) Decide target mask
if($Revert){
    if(Test-Path $origFile){
        $line = (Get-Content $origFile | Select-Object -First 1)
        if($line -match '([0-9a-fA-F]{6,})'){ $Mask = $Matches[1] }
    }
    Warn "REVERT mode: restoring original mask $Mask ($(Decode-Mask $Mask))"
}
$Mask = $Mask.ToLower().TrimStart('0x')
Info ("Target band mask  : $Mask  =  " + (Decode-Mask $Mask))

if($cur -eq $Mask){ Ok 'Already set to the target mask - nothing to do.'; exit 0 }

# 5) Back up EFS (calibration/NV) before writing
if(-not $SkipBackup){
    $diag = Find-DiagNumber
    if($diag){
        $efs = Join-Path $backupDir 'efs.mbn'
        Info "Backing up EFS via diag COM$diag -> $efs ..."
        $p = Start-Process -FilePath (Join-Path $qtools 'qefs.exe') -ArgumentList "-p $diag -be" `
              -WorkingDirectory $backupDir -NoNewWindow -PassThru -RedirectStandardOutput "$backupDir\qefs_out.txt" -RedirectStandardError "$backupDir\qefs_err.txt"
        if(-not $p.WaitForExit(240000)){ $p.Kill(); Warn 'EFS backup timed out.' }
        if((Test-Path $efs) -and ((Get-Item $efs).Length -gt 100000)){ Ok ("EFS backup OK ({0:N0} bytes)" -f (Get-Item $efs).Length) }
        else { Warn 'EFS backup looks incomplete - review backup\qefs_out.txt before continuing.' }
    } else {
        Warn 'ZTE Diagnostics COM port not found - skipping EFS backup. (The change is still reversible via the saved mask.)'
    }
}

# 6) Confirm
if(-not $Yes){
    Write-Host ''
    Warn "About to write:  AT+ZNLOCKBAND=1,0,$Mask,0"
    Warn "  from  $cur ($(Decode-Mask $cur))"
    Warn "  to    $Mask ($(Decode-Mask $Mask))"
    $ans = Read-Host 'Type YES to proceed'
    if($ans -ne 'YES'){ Die 'Aborted by user.' }
}

# 7) Apply
Info 'Writing new band mask...'
$w = Send-AT $at @("AT+ZNLOCKBAND=1,0,$Mask,0")
if($w -notmatch 'OK'){ Die "Write did not return OK. Response: $w" }
$after = Read-Mask $at
if($after -ne $Mask){ Die "Read-back mismatch: got '$after', expected '$Mask'. No reset performed." }
Ok "Stored: $after ($(Decode-Mask $after))"

# 8) Reset the modem to apply and verify persistence
Info 'Resetting modem (AT+CFUN=1,1) and waiting for re-enumeration...'
[void](Send-AT $at @('AT+CFUN=1,1') 800)
Start-Sleep -Seconds 6
$at2 = $null
for($i=0;$i -lt 20;$i++){ Start-Sleep -Seconds 4; $at2 = Find-ATPort; if($at2){ break } }
if(-not $at2){ Warn 'Modem not back on USB yet. Re-run with no args later to confirm the value persisted.'; exit 0 }
$final = Read-Mask $at2
Info ("After reset on $at2 : $final  =  " + (Decode-Mask $final))
if($final -eq $Mask){ Ok 'SUCCESS - band mask changed and persisted across reset.' }
else { Warn "Value after reset is '$final' (expected '$Mask'). Investigate." }

Write-Host ''
Info 'Next: insert a SIM (ideally one on an FDD band the Mezon lock never had),'
Info 'power-cycle, and check it now registers on an FDD band (web UI status or AT^SYSINFO).'
Info "To undo:  .\unlock_mf253v.ps1 -Revert"
