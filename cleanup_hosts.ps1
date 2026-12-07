# Personal Liberty - Hosts File Cleanup Script
# This script removes all website blocks added by Personal Liberty
# Run with administrator privileges

param(
    [switch]$Silent,
    [switch]$Uninstall,
    [switch]$ClearEdgeNetworkState,
    [switch]$ForceCloseEdge
)

$ErrorActionPreference = "Stop"

# Markers used by the application
$MARKER_START = "# === Personal Liberty BLOCK START ==="
$MARKER_END = "# === Personal Liberty BLOCK END ==="
$script:EdgeCleanupBlockedByRunningEdge = $false

# Hosts file path
$hostsPath = Join-Path $env:SystemRoot "System32\drivers\etc\hosts"

function Write-Log {
    param([string]$Message)
    if (-not $Silent) {
        Write-Host $Message
    }
}

function Remove-ManagedLines([string]$Content) {
    $result = [Text.StringBuilder]::new()
    $inside = $false
    foreach ($match in [regex]::Matches($Content, '([^\r\n]*)(\r\n|\r|\n|$)')) {
        $line = $match.Groups[1].Value
        if ([string]::Equals($line, $MARKER_START, [StringComparison]::Ordinal)) {
            if ($inside) { throw "Nested Personal Liberty block markers." }
            $inside = $true
        } elseif ([string]::Equals($line, $MARKER_END, [StringComparison]::Ordinal)) {
            if (-not $inside) { throw "Unmatched Personal Liberty end marker." }
            $inside = $false
        } elseif (-not $inside) {
            $null = $result.Append($match.Value)
        }
    }
    if ($inside) { throw "Missing Personal Liberty end marker." }
    return $result.ToString()
}

function Remove-PersonalLibertyBlocks([string]$Path = $hostsPath) {
    $temporary = $null
    try {
        try {
            $bytes = [IO.File]::ReadAllBytes($Path)
        } catch [IO.FileNotFoundException] {
            return $true
        }

        # A one-to-one byte mapping preserves unusual comments and mixed line
        # endings. The app always appends ASCII markers, even to a legacy file.
        $encoding = [Text.Encoding]::GetEncoding(28591)
        $raw = $encoding.GetString($bytes)
        $bom = ''
        if ($raw.StartsWith($encoding.GetString([byte[]](0xEF,0xBB,0xBF)), [StringComparison]::Ordinal)) {
            $bom = $raw.Substring(0,3)
        }
        $clean = $bom + (Remove-ManagedLines $raw.Substring($bom.Length))

        # Earlier cleanup tools and editors can transcode the whole file to
        # UTF-16. Scan those complete marker lines in their original encoding.
        if ($bytes.Length -ge 2 -and (
            ($bytes[0] -eq 0xFF -and $bytes[1] -eq 0xFE) -or
            ($bytes[0] -eq 0xFE -and $bytes[1] -eq 0xFF))) {
            $unicode = [Text.UnicodeEncoding]::new(($bytes[0] -eq 0xFE), $true, $true)
            if ($clean.Contains($encoding.GetString($unicode.GetBytes($MARKER_START))) -or
                $clean.Contains($encoding.GetString($unicode.GetBytes($MARKER_END)))) {
                $body = $unicode.GetString($encoding.GetBytes($clean.Substring(2)))
                $clean = $clean.Substring(0,2) + $encoding.GetString($unicode.GetBytes((Remove-ManagedLines $body)))
            }
        }

        if ([string]::Equals($clean, $raw, [StringComparison]::Ordinal)) {
            return $true
        }

        $temporary = Join-Path ([IO.Path]::GetDirectoryName($Path)) ([IO.Path]::GetRandomFileName())
        $backup = "$Path.pf_backup_$([Guid]::NewGuid().ToString('N'))"
        [IO.File]::WriteAllBytes($temporary, $encoding.GetBytes($clean))
        # ReplaceFile preserves the destination ACL and backs up the original
        # as part of the same operation. Failure leaves the original in place.
        [IO.File]::Replace($temporary, $Path, $backup)
        $script:HostsWereChanged = $true
        Write-Log "Personal Liberty blocks removed. Backup: $backup"
        return $true
    } catch {
        Write-Log "Error cleaning hosts file: $_"
        return $false
    } finally {
        if ($temporary -and [IO.File]::Exists($temporary)) {
            [IO.File]::Delete($temporary)
        }
    }
}

function Clear-DnsCache {
    try {
        Write-Log "Flushing DNS cache..."
        $null = & (Join-Path $env:SystemRoot "System32\ipconfig.exe") /flushdns 2>&1
        if ($LASTEXITCODE -ne 0) { throw "ipconfig exited with code $LASTEXITCODE" }
        Write-Log "DNS cache flushed successfully."
        return $true
    }
    catch {
        Write-Log "Warning: Could not flush DNS cache: $_"
        return $false
    }
}

function Clear-EdgeNetworkState {
    if (-not $ClearEdgeNetworkState) {
        return $true
    }

    try {
        Write-Log "Clearing Microsoft Edge network state..."

        $edgeProcesses = Get-Process -Name "msedge" -ErrorAction SilentlyContinue
        if ($edgeProcesses) {
            if ($ForceCloseEdge) {
                Write-Log "Closing Microsoft Edge..."
                $edgeProcesses | Stop-Process -Force -ErrorAction SilentlyContinue
                Start-Sleep -Seconds 2
            } else {
                Write-Log "Microsoft Edge is still running."
                Write-Log "Close Edge and run again, or add -ForceCloseEdge to close it automatically."
                $script:EdgeCleanupBlockedByRunningEdge = $true
                return $false
            }
        }

        $edgeRoot = Join-Path $env:LOCALAPPDATA "Microsoft\Edge\User Data"
        if (-not (Test-Path $edgeRoot)) {
            Write-Log "Edge user data folder not found."
            return $true
        }

        $timestamp = Get-Date -Format 'yyyyMMdd_HHmmss'
        $backupRoot = Join-Path $env:TEMP "PersonalLiberty_EdgeNetworkBackup_$timestamp"
        $patterns = @(
            "Network Persistent State",
            "Network Persistent State*.TMP",
            "Reporting and NEL",
            "Reporting and NEL-journal",
            "SCT Auditing Pending Reports"
        )

        $movedCount = 0
        $profiles = Get-ChildItem -LiteralPath $edgeRoot -Directory -ErrorAction SilentlyContinue |
            Where-Object { Test-Path (Join-Path $_.FullName "Network") }

        foreach ($profile in $profiles) {
            $networkDir = Join-Path $profile.FullName "Network"
            $profileBackup = Join-Path $backupRoot $profile.Name

            foreach ($pattern in $patterns) {
                $files = Get-ChildItem -LiteralPath $networkDir -Filter $pattern -File -Force -ErrorAction SilentlyContinue
                foreach ($file in $files) {
                    if (-not (Test-Path $profileBackup)) {
                        New-Item -ItemType Directory -Path $profileBackup -Force | Out-Null
                    }
                    $destination = Join-Path $profileBackup $file.Name
                    Move-Item -LiteralPath $file.FullName -Destination $destination -Force
                    $movedCount++
                }
            }
        }

        if ($movedCount -gt 0) {
            Write-Log "Moved $movedCount Edge network state file(s) to: $backupRoot"
            Write-Log "Edge will recreate these files on next launch."
        } else {
            Write-Log "No Edge network state files needed cleanup."
        }

        return $true
    }
    catch {
        Write-Log "Warning: Could not clear Edge network state: $_"
        return $false
    }
}

function Remove-StartupShortcut {
    try {
        # Remove startup folder shortcut
        $startupPath = Join-Path $env:APPDATA "Microsoft\Windows\Start Menu\Programs\Startup\PersonalLiberty.lnk"
        if (Test-Path $startupPath) {
            Remove-Item $startupPath -Force
            Write-Log "Removed startup shortcut."
        }
        
        # Remove No-UAC desktop shortcut
        $desktopPath = Join-Path ([Environment]::GetFolderPath("Desktop")) "Personal Liberty (No UAC).lnk"
        if (Test-Path $desktopPath) {
            Remove-Item $desktopPath -Force
            Write-Log "Removed No-UAC desktop shortcut."
        }
        
        return $true
    }
    catch {
        Write-Log "Warning: Could not remove shortcuts: $_"
        return $false
    }
}

# Allow tests to call the same cleanup routine on a temporary hosts file.
if ($MyInvocation.InvocationName -eq '.') { return }

# The app writes system-wide hosts entries and may be running in another
# Windows session. Let it release them and save its profile before cleanup.
if (Get-Process -Name "PersonalLiberty" -ErrorAction SilentlyContinue) {
    Write-Log "Close Personal Liberty before cleaning up its blocks."
    exit 1
}

$script:HostsWereChanged = $false
if (-not (Remove-PersonalLibertyBlocks)) { exit 1 }

if ($Uninstall) {
    # A per-user Light Mode install can be removed without elevation when
    # there were no system-wide blocks to clean up.
    if ($script:HostsWereChanged -and -not (Clear-DnsCache)) { exit 1 }
    exit 0
}

$startupClean = Remove-StartupShortcut
$dnsClean = Clear-DnsCache
$edgeClean = Clear-EdgeNetworkState
if ($startupClean -and $dnsClean -and $edgeClean) {
    Write-Log "Cleanup completed successfully."
    exit 0
}
if ($startupClean -and $dnsClean -and $script:EdgeCleanupBlockedByRunningEdge) {
    Write-Log "Close Edge and rerun with -ClearEdgeNetworkState."
    exit 2
}
Write-Log "Cleanup failed."
exit 1
