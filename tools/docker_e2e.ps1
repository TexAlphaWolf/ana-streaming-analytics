# End to end for the streamstat image, from PowerShell: version, then aggregate a small stream.
# Cross-platform (also runs under pwsh on Linux in CI). Uses a read-only mount and stdout only - no writable mounts.
param([string]$Image = "streamstat")
$ErrorActionPreference = "Continue"

$ver = (docker run --rm $Image --version | Out-String).Trim()
if ($ver -ne "streamstat 1.0.0") { throw "bad version: $ver" }

$tmp = Join-Path ([System.IO.Path]::GetTempPath()) "streamstat-e2e"
if (Test-Path $tmp) { Remove-Item -Recurse -Force $tmp }
New-Item -ItemType Directory -Force -Path $tmp | Out-Null
$stream = Join-Path $tmp "s.jsonl"
@(
  '{"ts":0,"key":"web","value":10}',
  '{"ts":1,"key":"web","value":20}',
  '{"ts":3,"key":"api","value":5}',
  '{"ts":6,"key":"web","value":30}'
) | Set-Content -Path $stream

$out = docker run --rm -v "${stream}:/data/s.jsonl:ro" $Image aggregate /data/s.jsonl --size 5 -f json | Out-String
if ($out -notmatch '"windows": 2' -or $out -notmatch '"events": 4') { throw "unexpected output: $out" }

docker run --rm $Image aggregate /data/missing.jsonl --size 5 2>&1 | Out-Null
if ($LASTEXITCODE -ne 2) { throw "expected exit 2 for missing file, got $LASTEXITCODE" }

Remove-Item -Recurse -Force $tmp
Write-Host "docker e2e ok"
exit 0
