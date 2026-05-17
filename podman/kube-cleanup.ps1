# Stop Podman Kubernetes deployment

Write-Host "=== Stopping Podman Kubernetes deployment ===" -ForegroundColor Yellow

$ProjectDir = Split-Path -Parent $PSScriptRoot

Set-Location "$ProjectDir\kubernetes"

podman kube down podman-kube.yaml

Write-Host ""
Write-Host "=== Cleaning up images ===" -ForegroundColor Yellow

$images = @("localhost/api:latest", "localhost/celery-worker:latest", "localhost/nginx-proxy:latest")

foreach ($image in $images) {
    podman rmi $image 2>$null
}

Write-Host ""
Write-Host "=== Cleanup complete ===" -ForegroundColor Green

Set-Location $PSScriptRoot
