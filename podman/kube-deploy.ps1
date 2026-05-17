# Deploy to Podman Kubernetes (podman kube play)

Write-Host "=== Deploying to Podman Kubernetes (podman kube play) ===" -ForegroundColor Cyan

$ProjectDir = Split-Path -Parent $PSScriptRoot

Write-Host ""
Write-Host "[1/4] Building API image..." -ForegroundColor Yellow
Set-Location "$ProjectDir\api"
podman build -f Containerfile -t localhost/api:latest .

Write-Host ""
Write-Host "[2/4] Building Celery Worker image..." -ForegroundColor Yellow
Set-Location "$ProjectDir\celery_worker"
podman build -f Containerfile -t localhost/celery-worker:latest .

Write-Host ""
Write-Host "[3/4] Building Nginx Proxy image..." -ForegroundColor Yellow
Set-Location "$ProjectDir\nginx"
podman build -f Containerfile -t localhost/nginx-proxy:latest .

Write-Host ""
Write-Host "[4/4] Deploying with podman kube play..." -ForegroundColor Yellow
Set-Location "$ProjectDir\kubernetes"

podman kube play podman-kube.yaml

Write-Host ""
Write-Host "=== Deployment Complete! ===" -ForegroundColor Green
Write-Host ""
Write-Host "Services running:" -ForegroundColor Cyan
Write-Host "  - Nginx Proxy:    http://localhost:80"
Write-Host "  - API:            http://localhost:8000"
Write-Host "  - Redis:          localhost:6379"
Write-Host ""
Write-Host "API Documentation:" -ForegroundColor Cyan
Write-Host "  - Swagger UI:     http://localhost:8000/docs"
Write-Host ""
Write-Host "API Endpoints:" -ForegroundColor Cyan
Write-Host "  - v1 items:       http://localhost:8000/api/v1/items"
Write-Host "  - v2 items:       http://localhost:8000/api/v2/items"
Write-Host ""
Write-Host "To view pods:" -ForegroundColor Yellow
Write-Host "  podman pod ps"
Write-Host ""
Write-Host "To view containers:" -ForegroundColor Yellow
Write-Host "  podman ps"
Write-Host ""
Write-Host "To stop and remove:" -ForegroundColor Yellow
Write-Host "  podman kube down kubernetes/podman-kube.yaml"

Set-Location $PSScriptRoot
