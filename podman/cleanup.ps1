# Multi-Container App Cleanup (Windows PowerShell)

Write-Host "=== Stopping and cleaning up containers ===" -ForegroundColor Yellow

$containers = @("redis", "api", "celery-worker", "celery-worker-heavy", "nginx")

foreach ($container in $containers) {
    podman stop $container 2>$null
    podman rm $container 2>$null
}

Write-Host ""
Write-Host "=== Cleaning up images ===" -ForegroundColor Yellow

$images = @("api:latest", "celery-worker:latest", "nginx-proxy:latest")

foreach ($image in $images) {
    podman rmi $image 2>$null
}

Write-Host ""
Write-Host "=== Cleaning up volumes ===" -ForegroundColor Yellow

podman volume rm redis_data 2>$null
podman volume rm api_data 2>$null

Write-Host ""
Write-Host "=== Cleanup complete ===" -ForegroundColor Green
