# The real run, on the user's PC with Docker Desktop:
#   1. build the streamstat image;
#   2. run the Redpanda lab (produce the demo stream to a topic, consume it back, aggregate and assert) via compose;
#   3. run the measurement (correctness, lateness, throughput, trap) and write docs/results.
# Usage: .\tools\run_real.ps1 [-Out docs/results]
param(
    [string]$Out = "docs/results"
)
$ErrorActionPreference = "Continue"

$root = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot "..")).Path
Set-Location $root
New-Item -ItemType Directory -Force -Path $Out | Out-Null

Write-Host "== image =="
docker build -t streamstat .
if ($LASTEXITCODE -ne 0) { Write-Host "docker build failed"; exit 1 }

Write-Host "== Redpanda lab (produce -> consume -> aggregate, via docker compose) =="
docker compose -f lab/docker-compose.yml up --build --abort-on-container-exit --exit-code-from runner
$labCode = $LASTEXITCODE
docker compose -f lab/docker-compose.yml down -v 2>&1 | Out-Host
if ($labCode -ne 0) { Write-Host "the lab run failed (exit $labCode)"; exit 1 }

Write-Host "== measure (correctness, lateness, throughput, trap) =="
$outAbs = (Resolve-Path -LiteralPath $Out).Path
docker run --rm -v "${outAbs}:/out" streamstat measure --out /out 2>&1 | Out-Host
if ($LASTEXITCODE -ne 0) { Write-Host "measure failed"; exit 1 }

$cpu = (Get-CimInstance Win32_Processor | Select-Object -First 1).Name
$ram = [math]::Round((Get-CimInstance Win32_ComputerSystem).TotalPhysicalMemory / 1GB)
[IO.File]::WriteAllText(
    (Join-Path $outAbs "machine.txt"),
    "$cpu, $ram GB RAM, $((Get-CimInstance Win32_OperatingSystem).Caption), Docker $((docker version --format '{{.Server.Version}}' 2>$null))`n"
)

$zip = "results.zip"
if (Test-Path $zip) { Remove-Item -Force $zip }
Compress-Archive -Path (Join-Path $Out "*") -DestinationPath $zip
Write-Host "done: $Out (and $zip)"
